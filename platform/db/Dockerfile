FROM postgres:16
COPY --chmod=444 schema.sql /docker-entrypoint-initdb.d/001-schema.sql
COPY --chmod=444 002_workspace.sql /docker-entrypoint-initdb.d/002-workspace.sql
