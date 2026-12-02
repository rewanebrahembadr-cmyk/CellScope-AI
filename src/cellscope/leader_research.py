"""Bounded leader experiments. No test embeddings or labels are used."""

import json
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import torch
from torch import nn


def read_leader_cohort(root, budget=600, seed=42):
    compounds = pd.read_parquet(root / "03_Processed_Data/processed_compounds.parquet")
    if compounds.groupby("structural_group")["split"].nunique().gt(1).any():
        raise ValueError("Structural group overlap in the frozen handoff.")
    eligible = compounds[compounds.split.isin(["train", "validation"])].dropna(
        subset=["canonical_structure", "structural_group"]
    )
    # Pick one explicitly represented canonical structure per group. Preserve all
    # wells of that selected structure up to the cap. Do not pool distinct isomers.
    counts = eligible.groupby(["structural_group", "canonical_structure"]).size().rename("n").reset_index()
    representative = counts.sort_values(
        ["structural_group", "n", "canonical_structure"], ascending=[True, False, True]
    ).drop_duplicates("structural_group")
    eligible = eligible.merge(representative[["structural_group", "canonical_structure"]],
                              on=["structural_group", "canonical_structure"], validate="many_to_one")
    rng = np.random.default_rng(seed)
    pieces = []
    for split, limit in (("train", budget), ("validation", max(2, budget // 4))):
        local = eligible.loc[eligible.split.eq(split)]
        groups = sorted(local.structural_group.unique())
        if len(groups) < 2:
            raise ValueError(f"Insufficient {split} compound groups.")
        sampled = rng.choice(groups, min(limit, len(groups)), replace=False)
        pieces.append(local.loc[local.structural_group.isin(sampled)].sample(frac=1, random_state=seed)
                      .groupby("structural_group").head(6))
    wells = pd.concat(pieces)
    selected = wells["well_id"].tolist()
    embeddings = pq.read_table(root / "04_Engineered_Features/morphology_features.parquet",
                               filters=[("well_id", "in", selected)]).to_pandas()
    merged = wells.merge(embeddings, on="well_id", validate="one_to_one")
    if len(merged) != len(wells):
        raise ValueError("Missing matched morphology.")
    morphology = np.stack(merged["embedding"]).astype(np.float32)
    if morphology.shape[1] != 384 or not np.isfinite(morphology).all():
        raise ValueError("Unexpected morphology scale or schema.")
    chemistry = pd.read_parquet(root / "04_Engineered_Features/molecular_features.parquet",
                                columns=["canonical_structure", "morgan_2048"])
    frame = merged[["structural_group", "canonical_structure", "split"]].drop_duplicates()
    frame = frame.merge(chemistry, on="canonical_structure", validate="many_to_one")
    if not frame.groupby("split").size().reindex(["train", "validation"], fill_value=0).ge(2).all():
        raise ValueError("Insufficient matched chemistry coverage.")
    buckets = merged.groupby("structural_group").indices
    means = np.stack([morphology[buckets[group]].mean(axis=0) for group in frame.structural_group])
    fingerprints = np.stack(frame["morgan_2048"]).astype(np.float32)
    if fingerprints.shape[1] != 2048 or not np.isin(fingerprints, [0, 1]).all():
        raise ValueError("Expected 2048 binary fingerprint features.")
    return frame.reset_index(drop=True), means, fingerprints


def molecule_graph(smiles):
    from rdkit import Chem

    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None or not 0 < molecule.GetNumAtoms() <= 256:
        raise ValueError("Invalid structure or graph exceeds atom budget.")
    atoms = [[atom.GetAtomicNum() / 100, atom.GetTotalDegree() / 8, atom.GetFormalCharge() / 4,
              float(atom.GetIsAromatic()), float(atom.IsInRing()), atom.GetTotalNumHs() / 8,
              int(atom.GetChiralTag()) / 4] for atom in molecule.GetAtoms()]
    edges, bonds = [], []
    for bond in molecule.GetBonds():
        left, right = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        edges.extend([(left, right), (right, left)])
        attr = [bond.GetBondTypeAsDouble() / 3, float(bond.GetIsConjugated()), float(bond.IsInRing()),
                int(bond.GetStereo()) / 8]
        bonds.extend([attr, attr])
    return (torch.tensor(atoms, dtype=torch.float32), torch.tensor(edges, dtype=torch.long).reshape(-1, 2),
            torch.tensor(bonds, dtype=torch.float32).reshape(-1, 4))


def batch_graph(graphs, device):
    atoms, edges, bonds, groups = [], [], [], []
    offset = 0
    for index, (nodes, links, attributes) in enumerate(graphs):
        atoms.append(nodes)
        edges.append(links + offset)
        bonds.append(attributes)
        groups.append(torch.full((len(nodes),), index, dtype=torch.long))
        offset += len(nodes)
    return tuple(torch.cat(items).to(device) for items in (atoms, edges, bonds, groups))


class GraphEncoder(nn.Module):
    def __init__(self, width=48):
        super().__init__()
        self.atom = nn.Linear(7, width)
        self.messages = nn.ModuleList(nn.Linear(width + 4, width) for _ in range(2))
        self.updates = nn.ModuleList(nn.Linear(width * 2, width) for _ in range(2))

    def forward(self, graph, count):
        atoms, edges, bonds, groups = graph
        values = self.atom(atoms).relu()
        origin, target = edges.T
        degree = torch.bincount(target, minlength=len(atoms)).clamp_min(1).unsqueeze(1)
        for message, update in zip(self.messages, self.updates):
            aggregate = torch.zeros_like(values)
            aggregate.index_add_(0, target, message(torch.cat([values[origin], bonds], dim=1)).relu())
            values = update(torch.cat([values, aggregate / degree], dim=1)).relu()
        pooled = values.new_zeros(count, values.shape[1])
        pooled.index_add_(0, groups, values)
        return pooled / torch.bincount(groups, minlength=count).clamp_min(1).unsqueeze(1)


class GatedRetrieval(nn.Module):
    def __init__(self, variant):
        super().__init__()
        self.variant = variant
        self.graph = GraphEncoder()
        self.morphology = nn.Linear(384, 48)
        self.fingerprint = nn.Linear(2048, 48)
        self.gate = nn.Linear(96, 48)
        self.output = nn.Linear(48, 384)

    def forward(self, embeddings, fingerprints, graph):
        if self.variant == "fingerprint":
            return self.output(self.fingerprint(fingerprints).relu())
        chemistry = self.graph(graph, len(embeddings))
        if self.variant == "graph":
            return self.output(chemistry)
        morphology = self.morphology(embeddings).relu()
        weight = torch.sigmoid(self.gate(torch.cat([morphology, chemistry], dim=1)))
        return self.output(weight * morphology + (1 - weight) * chemistry)


def row_unit(values):
    values = np.asarray(values)
    norms = np.linalg.norm(values, axis=1, keepdims=True)
    if not np.isfinite(values).all() or (norms == 0).any():
        raise ValueError("Retrieval requires finite, nonzero representations.")
    return values / norms


def validation_retrieval(scores, groups, reference_ids, reviewed):
    order = np.argsort(-scores, axis=1, kind="stable")
    known = reviewed.groupby("structural_group")["reported_gene"].agg(set).to_dict()
    metrics = []
    for group, ranking in zip(groups, order):
        hits = known.get(group, set()).intersection(reference_ids)
        if not hits:
            continue
        observed = np.flatnonzero([reference_ids[i] in hits for i in ranking]) + 1
        metrics.append([np.sum(np.arange(1, len(observed) + 1) / observed) / len(hits),
                        (observed <= 5).sum() / len(hits), (observed <= 10).sum() / len(hits), 1 / observed[0]])
    return {
        "evaluated_groups": len(metrics), "eligible_groups": len(groups),
        **dict(zip(("macro_ap", "recall_at_5", "recall_at_10", "mrr"),
                   np.mean(metrics, axis=0).tolist() if metrics else [None] * 4)),
    }


def train_positive_siamese(morphology, frame, train, validation, target, ids, reviewed, device, seed):
    """Fit a shared residual encoder with positive pairs and an identity anchor."""
    index = {gene: i for i, gene in enumerate(ids)}
    compound = {frame.loc[i, "structural_group"]: i for i in train}
    accepted = reviewed.drop_duplicates(["structural_group", "reported_gene"])
    pairs = [(compound[group], index[gene])
             for group, gene in accepted[["structural_group", "reported_gene"]].itertuples(index=False)
             if group in compound and gene in index]
    if len({query for query, _ in pairs}) < 5:
        return None, {"status": "blocked_requires_five_reviewed_train_groups"}
    tick = time.perf_counter()
    torch.manual_seed(seed)
    encoder = nn.Sequential(nn.Linear(384, 32), nn.Tanh(), nn.Linear(32, 384)).to(device)
    x = torch.tensor(row_unit(morphology), dtype=torch.float32, device=device)
    y = torch.tensor(target, dtype=torch.float32, device=device)
    optimizer = torch.optim.Adam(encoder.parameters(), lr=0.001)
    rng = np.random.default_rng(seed)
    for _ in range(6):
        for batch in np.array_split(rng.permutation(len(pairs)), (len(pairs) + 31) // 32):
            query, reference = np.asarray(pairs)[batch].T
            original_q, original_r = x[query], y[reference]
            encoded_q = nn.functional.normalize(original_q + 0.15 * encoder(original_q))
            encoded_r = nn.functional.normalize(original_r + 0.15 * encoder(original_r))
            loss = 1 - nn.functional.cosine_similarity(encoded_q, encoded_r).mean()
            loss += 2 * ((encoded_q - original_q).square().sum(dim=1).mean()
                         + (encoded_r - original_r).square().sum(dim=1).mean())
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    training_seconds = time.perf_counter() - tick
    tick = time.perf_counter()
    with torch.no_grad():
        q = nn.functional.normalize(x[validation] + 0.15 * encoder(x[validation]))
        r = nn.functional.normalize(y + 0.15 * encoder(y))
        scores = (q @ r.T).cpu().numpy()
    return scores, {"training_seconds": training_seconds, "training_pairs": len(pairs),
                    "inference_seconds": time.perf_counter() - tick,
                    "objective": "Reviewed positive pairs with a residual identity anchor; no negative labels."}


def run_graph_experiments(root, budget=600, seed=42, epochs=12):
    started = time.perf_counter()
    frame, morphology, fingerprints = read_leader_cohort(root, budget, seed)
    no_graph = []
    graphs = []
    for index, smiles in enumerate(frame.canonical_structure):
        try:
            graphs.append(molecule_graph(smiles))
        except ValueError:
            no_graph.append(index)
    keep = ~frame.index.isin(no_graph)
    frame = frame.loc[keep].reset_index(drop=True)
    morphology, fingerprints = morphology[keep], fingerprints[keep]
    train = np.flatnonzero(frame.split.eq("train"))
    validation = np.flatnonzero(frame.split.eq("validation"))
    if min(len(train), len(validation)) < 2:
        raise ValueError("Insufficient eligible graph groups after validation.")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(seed)
    x = torch.tensor(row_unit(morphology), device=device, dtype=torch.float32)
    f = torch.tensor(fingerprints, device=device)
    outputs, records = {}, {}
    rng = np.random.default_rng(seed)
    for name in ("fingerprint", "graph", "gated"):
        model = GatedRetrieval(name).to(device)
        optimizer = torch.optim.Adam(model.parameters(), lr=0.002)
        tick = time.perf_counter()
        for _ in range(epochs):
            for batch in np.array_split(rng.permutation(train), (len(train) + 31) // 32):
                # Mask the raw morphology input in the fusion branch so the
                # reconstruction objective cannot always copy the target.
                query = x[batch] * (torch.rand_like(x[batch]) >= 0.35)
                result = model(query, f[batch], batch_graph([graphs[i] for i in batch], device))
                loss = 1 - nn.functional.cosine_similarity(result, x[batch]).mean()
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
        elapsed = time.perf_counter() - tick
        model.eval()
        tick = time.perf_counter()
        with torch.no_grad():
            predicted = np.concatenate([
                model(x[batch], f[batch], batch_graph([graphs[i] for i in batch], device)).cpu().numpy()
                for batch in np.array_split(validation, (len(validation) + 31) // 32)
            ])
        inference = time.perf_counter() - tick
        outputs[name] = row_unit(predicted)
        records[name] = {"validation_morphology_cosine": float((outputs[name] * row_unit(morphology[validation])).sum(axis=1).mean()),
                         "training_seconds": elapsed, "inference_seconds": inference}
    models = {"raw_morphology_cosine": row_unit(morphology[validation]), **outputs}
    reviewed_path = root / "_approved_inputs/reviewed_positive_pairs.csv"
    if reviewed_path.is_file():
        reviewed = pd.read_csv(reviewed_path, dtype="string")
        if not {"structural_group", "reported_gene", "evidence"} <= set(reviewed.columns):
            raise ValueError("Reviewed positive file requires structural_group, reported_gene and evidence.")
        local = frame.iloc[validation].structural_group
        reviewed = reviewed.dropna(subset=["structural_group", "reported_gene", "evidence"])
        reviewed = reviewed.loc[reviewed["evidence"].str.strip().ne("")]
        reference = pd.read_parquet(root / "04_Engineered_Features/gene_reference_profiles.parquet")
        reference = reference.sort_values("reported_gene")
        if not reference.reported_gene.is_unique:
            raise ValueError("Duplicate gene reference identifiers.")
        ids = reference.reported_gene.tolist()
        target = row_unit(np.stack(reference.embedding))
        scores = {name: vectors @ target.T for name, vectors in models.items()}
        scores["random"] = rng.random((len(local), len(ids)))
        siamese, details = train_positive_siamese(
            morphology, frame, train, validation, target, ids, reviewed, device, seed
        )
        if siamese is not None:
            scores["positive_siamese"] = siamese
        retrieval = {name: validation_retrieval(values, local, ids, reviewed)
                     for name, values in scores.items()}
    else:
        details = {"status": "blocked_pending_reviewed_positive_pairs"}
        retrieval = {"status": "blocked_pending_reviewed_positive_pairs"}
    return {"siamese": details, "train_groups": len(train), "validation_groups": len(validation), "graph_exclusions": len(no_graph),
            "seed": seed, "epochs": epochs, "device": str(device), "runtime_seconds": time.perf_counter() - started,
            "models": records, "validation_retrieval": retrieval,
            "objective": "Self-supervised reconstruction of original morphology; no interaction negatives or test data."}


def save_leader_report(destination, report):
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


def microscopy_transfer(root, image_dir, seed=42, cap=48):
    """Fit an image-to-original-space adapter on a bounded authorized CYX subset."""
    from sklearn.linear_model import Ridge
    from tifffile import TiffFile
    from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

    tick = time.perf_counter()
    manifest = pd.read_csv(image_dir / "manifest.csv", dtype="string")
    fields = ["well_id", "relative_path", "channel_order"]
    if manifest[fields].isna().any().any() or manifest["well_id"].duplicated().any():
        raise ValueError("Image manifest requires unique wells, paths and verified channel ordering.")
    compounds = pd.read_parquet(root / "03_Processed_Data/processed_compounds.parquet",
                                columns=["well_id", "structural_group", "split"])
    if compounds.groupby("structural_group")["split"].nunique().gt(1).any():
        raise ValueError("Structural group overlap.")
    matched = manifest.merge(compounds, on="well_id", validate="one_to_one")
    matched = matched[matched.split.isin(["train", "validation"])].sample(frac=1, random_state=seed)
    matched = matched.drop_duplicates("structural_group").groupby("split").head(cap)
    if not matched.groupby("split").size().reindex(["train", "validation"], fill_value=0).ge(2).all():
        raise ValueError("At least two matched groups are needed per training and validation split.")
    channel_sets = {tuple(json.loads(value)) for value in matched.channel_order}
    if len(channel_sets) != 1:
        raise ValueError("Require a common verified channel order.")
    channel_order = next(iter(channel_sets))
    if not 1 <= len(channel_order) <= 8 or len(set(channel_order)) != len(channel_order):
        raise ValueError("Require one to eight uniquely named channels.")
    choices = []
    for row in matched.itertuples():
        file = (image_dir / row.relative_path).resolve()
        if not file.is_relative_to(image_dir.resolve()) or file.suffix.lower() not in {".tif", ".tiff"}:
            raise ValueError("Image must be a TIFF within the approved directory.")
        with TiffFile(file) as image:
            series = image.series[0]
            if (series.axes != "CYX" or series.shape[0] != len(channel_order)
                    or np.prod(series.shape) > 8_000_000):
                raise ValueError("Require bounded CYX microscopy TIFF with verified channels.")
        choices.append(file)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    base = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.DEFAULT).features.to(device).eval()
    representations = []
    for file in choices:
        with TiffFile(file) as image:
            pixels = image.series[0].asarray().astype(np.float32)
        low, high = np.quantile(pixels, [0.01, 0.99], axis=(1, 2))
        scale = np.maximum(high - low, 1e-6)
        pixels = np.clip((pixels - low[:, None, None]) / scale[:, None, None], 0, 1)
        values = torch.tensor(pixels[:, None], dtype=torch.float32).repeat(1, 3, 1, 1)
        values = nn.functional.interpolate(values, (224, 224), mode="bilinear", align_corners=False,
                                           antialias=True)
        mean = torch.tensor([0.485, 0.456, 0.406]).reshape(1, 3, 1, 1)
        std = torch.tensor([0.229, 0.224, 0.225]).reshape(1, 3, 1, 1)
        with torch.inference_mode():
            representations.append(base(((values - mean) / std).to(device)).mean(dim=(2, 3)).flatten().cpu().numpy())
    vector = np.stack(representations)
    embeddings = pq.read_table(root / "04_Engineered_Features/morphology_features.parquet",
                               filters=[("well_id", "in", matched.well_id.tolist())]).to_pandas()
    original = np.stack(embeddings.set_index("well_id").loc[matched.well_id, "embedding"])
    train, validation = matched.split.eq("train").to_numpy(), matched.split.eq("validation").to_numpy()
    adapter = Ridge(alpha=10).fit(vector[train], original[train])
    projected = row_unit(adapter.predict(vector[validation]))
    baseline = row_unit(original[validation])
    report = {"train_groups": int(train.sum()), "validation_groups": int(validation.sum()),
              "channel_count": len(channel_order), "device": str(device), "runtime_seconds": time.perf_counter() - tick,
              "projection_to_openphenom_cosine": float((projected * baseline).sum(axis=1).mean()),
              "method": "Frozen ImageNet MobileNet per channel, concatenation, training-only ridge adapter"}
    positives = root / "_approved_inputs/reviewed_positive_pairs.csv"
    if positives.is_file():
        annotations = pd.read_csv(positives, dtype="string").dropna(subset=["evidence"])
        annotations = annotations.loc[annotations["evidence"].str.strip().ne("")]
        reference = pd.read_parquet(root / "04_Engineered_Features/gene_reference_profiles.parquet")
        ids = reference.reported_gene.tolist()
        target = row_unit(np.stack(reference.embedding))
        report["matched_well_retrieval"] = {
            name: validation_retrieval(values @ target.T, matched.loc[validation, "structural_group"],
                                      ids, annotations)
            for name, values in (("image_projection", projected), ("raw_openphenom", baseline))
        }
    return report
