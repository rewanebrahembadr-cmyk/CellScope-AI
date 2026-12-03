# Private cloud deployment checklist

> **Status, 3 December 2026:** the platform is deployed to production at https://cellscope-ai-gilt.vercel.app, backed by a separate FastAPI project and Neon PostgreSQL. The Preview-only procedure below describes the earlier private rollout and is kept for reference.

The validated local architecture is Next.js behind same-origin rewrites,
FastAPI, and a private PostgreSQL instance. Deploy the web app to Vercel
as a **Preview deployment** from the checked-out source revision. Link the
existing project with the Vercel CLI. Configure the project root as
platform/web, allow source files outside the root, and use npm ci and npm
run build. The frontend imports research summaries and an API snapshot
from adjacent directories. Preview does not require changing the GitHub
default or Vercel production branch.

After provider authorization and project configuration, set
CELLSCOPE_API_ORIGIN to the approved backend HTTPS origin for Preview.
Run vercel deploy from the linked repository checkout. An unauthenticated
deployment must carry only an approved public shell. Apply an access
control layer for the intended audience before putting private content
behind a cloud endpoint. API catalog, notes, molecule and rankings
require a research token. Artifact import uses a separate publisher
token. Use the platform importer from a trusted host. Keep credentials
server-side except for the individual research token entered in the
private workspace. Never log request authorization headers or bodies.

Use the API Dockerfile on a Docker-based host such as Render. Inject the
Neon TLS PostgreSQL URL, CELLSCOPE_RESEARCH_TOKEN and
CELLSCOPE_IMPORT_TOKEN from provider secrets. Set the HTTP health check
to /ready and retain /health for liveness. Apply the reviewed PostgreSQL
schema through an owner/admin connection, then give the runtime account
only the permissions it needs for artifact and note insert/select and
sequence use. Restore research artifacts through the authenticated
importer. Keep the database off the web proxy. Exact external plan
limits, private-network controls and authorization remain owner gates.
