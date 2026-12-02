CREATE TABLE IF NOT EXISTS platform_artifact (
    artifact_id text NOT NULL,
    revision text NOT NULL,
    payload jsonb NOT NULL,
    imported_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (artifact_id, revision)
);
CREATE TABLE IF NOT EXISTS platform_note (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    text text NOT NULL CHECK (length(text) BETWEEN 1 AND 5000),
    created_at timestamptz NOT NULL DEFAULT now()
);
