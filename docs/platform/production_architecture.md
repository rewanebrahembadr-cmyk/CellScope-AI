# V3 deployment and scientific data flows

~~~mermaid
flowchart LR
    R[Authorized researcher] --> P[Private HTTPS identity-aware proxy]
    P --> N[Next.js V3 web]
    N --> A[FastAPI research API]
    A --> D[(Private PostgreSQL volume)]
    U[Authorized publisher] --> I[Loopback artifact importer]
    I --> A
    M[Authorized original MLflow file store] --> X[Metadata and checkpoint hash exporter]
    X --> I
~~~

~~~mermaid
flowchart LR
    V[Verified V03 profiles] --> C[Original-space cosine retrieval]
    K[Original KNN checkpoint and historical replay] --> H[Historical IC50 research KNN]
    E[Independent reviewed assay evidence] --> Q[Separate reviewed gate]
    C --> S[Signed coordinate terms]
    H --> T[Additive neighbor terms]
    S --> F[Research report]
    T --> F
    C --> O[Offline precomputed cosine demo]
~~~

The historical path uses frozen fingerprints, conflict masks, kth-neighbor
ties and similarity-weighted sums. The OpenPhenom path scores original-space
morphology. Neither produces a binding probability. The advanced comparison
displays the observed GNN and gated-fusion validation results. Historical MLP
comparison and reconstruction experiments keep their own endpoints.
