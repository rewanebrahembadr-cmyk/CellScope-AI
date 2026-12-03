# Cloud deployment handoff

> **Status, 3 December 2026:** the platform is deployed to production at https://cellscope-ai-gilt.vercel.app, backed by a separate FastAPI project and Neon PostgreSQL. The Preview-only procedure below describes the earlier private rollout and is kept for reference.

Keep cloud services private until the project owner approves access and
publication. The supported Vercel path is a CLI Preview deployment of the
checked-out development revision. The production and GitHub default branches
can stay unchanged.

1. Use the linked Vercel project and an authorized Vercel token. Set
   VERCEL_PROJECT_ID and, for a team project only, VERCEL_TEAM_ID. Run
   python platform/cloud/vercel_project.py --apply from the private checkout.
   It configures platform/web, cross-root source files, and npm ci / npm run
   build. It checks that the production branch observed before and after agrees.
2. Provision the Render service from platform/cloud/render.yaml on the
   intended private development branch. Configure the Blueprint path when
   creating it. Use a persistent Neon database with TLS, initialize
   platform/db/schema.sql and platform/db/002_workspace.sql through the
   owner connection, and grant the application only table and sequence access
   required for its select/insert paths. Use a dedicated database runtime role.
3. Configure DATABASE_URL, CELLSCOPE_RESEARCH_TOKEN, and a distinct
   CELLSCOPE_IMPORT_TOKEN in the API host secrets. Configure the verified HTTPS
   URL as CELLSCOPE_API_ORIGIN in Vercel's Preview environment. Do not commit
   any tokens or connection strings. The public health endpoint is /health;
   /ready additionally checks configured authentication and database schema.
4. With the checkout linked to the same Vercel project, run vercel deploy
   from the repository root for a Preview deployment. Do not use --prod.
   Verify the deployed revision, same-origin proxy, unauthorized 401 and
   private no-store behavior before provisioning research artifacts.
5. Protect access to the preview using the approved Vercel account controls
   or an identity-aware proxy. Keep backend artifacts and checkpoints out of
   the deployment source. Import permitted data over HTTPS using a publisher
   credential from an authorized client using python platform/api/import_artifact.py /private/file.json --origin https://approved-api-host. Do not expose PostgreSQL through the
   web proxy.

Free tiers have quotas and sleep/idle behavior. The local memory probe is a
single-worker benchmark and does not certify an external host or concurrent load.
