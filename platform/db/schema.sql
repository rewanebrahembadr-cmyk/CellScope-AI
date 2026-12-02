BEGIN;
CREATE TABLE dataset_revision (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_uri text NOT NULL, revision text NOT NULL,
    sha256 text CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    usage_scope text NOT NULL, UNIQUE (source_uri, revision)
);
CREATE TABLE compound (
    id text PRIMARY KEY, structural_group text NOT NULL, canonical_smiles text
);
CREATE TABLE gene (
    namespace text NOT NULL, identifier text NOT NULL,
    PRIMARY KEY (namespace, identifier)
);
CREATE TABLE experiment_well (
    dataset_id bigint REFERENCES dataset_revision(id),
    well_id text, experiment_id text, plate_local_id text,
    compound_id text REFERENCES compound(id),
    concentration_um numeric CHECK (concentration_um >= 0),
    PRIMARY KEY (dataset_id, well_id)
);
CREATE INDEX well_batch ON experiment_well (dataset_id, experiment_id, plate_local_id);
CREATE TABLE evidence (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dataset_id bigint NOT NULL REFERENCES dataset_revision(id),
    compound_id text NOT NULL REFERENCES compound(id),
    gene_namespace text NOT NULL, gene_id text NOT NULL,
    endpoint text NOT NULL, measurement numeric, unit text,
    source_record text NOT NULL,
    review_state text NOT NULL CHECK (review_state IN ('candidate','reviewed','excluded')),
    FOREIGN KEY (gene_namespace, gene_id) REFERENCES gene(namespace, identifier)
);
CREATE TABLE split_assignment (
    dataset_id bigint REFERENCES dataset_revision(id),
    split_revision text, structural_group text,
    partition text NOT NULL CHECK (partition IN ('train','validation','test')),
    PRIMARY KEY (dataset_id, split_revision, structural_group)
);
CREATE TABLE experiment_run (
    id text PRIMARY KEY, dataset_id bigint NOT NULL REFERENCES dataset_revision(id),
    split_revision text NOT NULL, model_revision text NOT NULL,
    seed integer NOT NULL, config jsonb NOT NULL, metrics jsonb NOT NULL DEFAULT '{}',
    mlflow_run_id text UNIQUE, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE research_artifact (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id text NOT NULL REFERENCES experiment_run(id),
    uri text NOT NULL, category text NOT NULL,
    sha256 text CHECK (sha256 ~ '^[0-9a-f]{64}$'), UNIQUE(run_id, uri)
);
COMMIT;
