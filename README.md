# CubicMargin

CubicMargin supports US commercial concrete estimators and their civil QA engineers. A contractor submits drawings, a project manual and addenda. The team measures in Bluebeam Revu, verifies the evidence and releases marked plans, a formula-preserved workbook and a one-page Margin Shield report. Contractors own the pricing.

## Try the synthetic bid

Use [the sample inputs](public/samples/Apex-Test-Bid.zip) and [sample output](public/samples/Apex-Deliverables.zip). The public Vercel sandbox is disposable. Anyone can select a demo identity. It uses temporary storage, offline extraction and a validation-only lead form. Sessions may reset when the function restarts. Keep confidential bids and real contact information out of it.

For the same seeded experience on a workstation use Node 24, Python 3.12 and uv from the repository root.

```bash
npm ci
uv venv --python 3.12 .venv
uv pip install -r backend/requirements.txt pytest playwright
.venv/bin/python -m backend.fixtures
npm run api
```

In another terminal run `npm run dev`. Open [localhost:3000](http://localhost:3000). The default API listens on port 8123. This lightweight demo uses SQLite in `.data`. Stop these local servers before running Compose on the same ports.

1. At `/login`, choose Lone Star Concrete and inspect Apex under `/portal`. Create a new test bid with a future deadline and the plans, manual and addendum from `.data/apex`.
2. Sign out and choose Senior Civil QA Engineer. Open the bid at `/workbench`. Compare each source link against its physical PDF page. The sample manual uses page 22. The marketing illustration uses a longer example.
3. Check every relevant sheet in Revu. The sample raster sheet is S3.01, Pier Details, at 1/32 inch to one foot. Resolve each finding and verify schedule dimensions. Use the supplied Bluebeam CSV and marked PDF.
4. Compile with the mapped workbook, check the quantities and formulas and complete all eight checks. Record a measured reference such as `S1.01 Grid A-B = 28'-0"`. Return as the client and download the ZIP.

## Application layout

- `apps/web` holds the Next.js App Router views, shared UI, PDF.js viewer, direct upload client and data hooks. The root `app` files expose the routes to Next.js and Vercel. Build from the repository root.
- `apps/engine` contains the normalized FastAPI service, tenant-aware SQLAlchemy transactions, JWT sessions, object storage, AI adapters, quantity engine, QA workflow and Celery tasks.
- `backend` contains shared PDF extraction and Excel/report compilation, Alembic migrations, fixtures and the separate lightweight demo. The production container runs `apps.engine.main:app` directly.
- `infra` holds Caddy and R2 configuration and the engine environment template. The frontend sends small API requests through `/service`. File bodies go directly to private object storage.

## Full local stack

Copy `.env.example` to `.env`. Supply separate random URL-safe values for the database password, session key and both MinIO keys. Use at least 32 random bytes for the session key. The Compose stack uses PostgreSQL 16, Redis, private MinIO, the API, two worker processes, one scheduler and Next.js. It uses offline extraction and captures email in the outbox. It starts without customer accounts.

```bash
docker compose up --build -d
docker compose ps
docker compose exec engine python -m apps.engine.provision --slug cubicmargin --name CubicMargin --tz America/Chicago --role ADMIN --email admin@example.test --full_name "Operations Admin"
docker compose exec engine python -m apps.engine.provision --slug example --name "Example Concrete" --tz America/Chicago --role QA_ENGINEER --email qa@example.test --full_name "Example Reviewer"
docker compose exec engine python -m apps.engine.provision --slug example --name "Example Concrete" --tz America/Chicago --role CLIENT_USER --email estimator@example.test --full_name "Example Estimator"
```

Each command prompts for a password of at least 14 characters. Use `http://localhost:3000` so the browser origin matches MinIO. Log in with the organization slug, email and password. Within the customer organization, QA must register an Excel template at `/workbench/templates` before a client can open a bid. Use the mapping in `backend/fixtures.py` for the sample. Signers must have the QA_ENGINEER role in that organization.

## Production rollout

1. Provision a fresh PostgreSQL 16 database, Redis with persistence and TLS, a private Cloudflare R2 bucket, an HTTPS host for the API and workers, a verified Resend sender and a provider account approved for the documents. Confirm retention terms for the selected model and endpoint. A configuration flag cannot change a provider contract.
2. On the Docker host copy `infra/production.env.example` to `.env.production` with mode 0600 or set `CM_ENGINE_ENV` to a protected environment file. Keep secrets off the frontend. Populate all empty entries. Use the Neon pooled URL for `DATABASE_URL` and a direct connection to the same database for `DATABASE_URL_UNPOOLED`. The runtime role must be subject to row policies. If migrations run as another role, grant runtime schema usage, SELECT on alembic_version and the necessary table privileges before provisioning. Keep DDL privileges with the migrator. Use a separate provisioning identity for account administration when possible.
3. Use the account's R2 S3 endpoint and region `auto`. Restrict access to the application bucket. Disable public access and apply [the CORS policy](infra/r2-cors.json). Expire abandoned objects under the per-project staging folders and define a separate retention policy for originals and released bids. The file API issues 15-minute PUTs locked to content type and length, checks object metadata, content and SHA-256, and copies confirmed uploads into separate keys. Downloads expire after 10 minutes. Treat signed URLs as confidential.
4. Set `AI_PROVIDER` to `gemini`, `anthropic` or `openai`, specify a compatible structured-output vision model and the contracted input/output rates in USD per million tokens. Set `CM_ZDR_CONFIRMED=yes` only after approval. Configure `CM_FROM` and `CM_NOTIFY` for delivery and internal alerts. Point the DNS record for api.cubicmargin.com at the host and allow inbound ports 80 and 443 for Caddy.
5. Build, migrate and create the operations organization. Substitute a real identity in the provisioning command. Repeat provisioning for a named reviewer and client in each customer organization using their shared slug and name.

```bash
docker compose -f docker-compose.prod.yml build engine worker scheduler migrate
docker compose -f docker-compose.prod.yml run --rm migrate
docker compose -f docker-compose.prod.yml run --rm --no-deps engine python -m apps.engine.provision --slug cubicmargin --name CubicMargin --tz America/Chicago --role ADMIN --email admin@example.test --full_name "Operations Admin"
docker compose -f docker-compose.prod.yml up -d
curl --fail https://api.cubicmargin.com/health
```

6. In Vercel use the repository root, Next.js and Node 24. Set `APP_ENV=production`, `CM_DEMO=0`, and `CM_API_URL=https://api.cubicmargin.com`. Rebuild and assign cubicmargin.com to the project. The production build needs the HTTPS API origin and disables the sandbox. Only the API host needs the provider keys.
7. Before accepting customer data, exercise both roles and a second organization with synthetic input on the configured domains. Test the largest intended upload on the actual network, range reads, model citations, retries, release, a formula comparison in Excel, all three downloads and delivery to a controlled mailbox. Confirm the production login has no demo users and the demo endpoint is disabled. Run a database and object restore drill. Roll back the web and engine images together to compatible revisions. Take a backup before schema changes.

Monitor failed or stale processing jobs, AI usage in `metrics_json`, unsent notification rows, worker memory, scratch space and storage growth. Run one Beat scheduler. It retries queued work and scans the notification outbox every 45 seconds. Investigate messages after eight attempts. Email contains a portal link and summary. Plans stay in the portal. Production validates configuration at startup, checks PostgreSQL permissions and schema revision, and connects to Redis and the bucket.

## Measurement and audit rules

Python Decimal handles imperial dimensions and quantity math. By default the normalized engine adds 5% for slabs and footings, 3% for walls and piers, and 12% for bar laps and waste on measured lengths. The seeded sample uses its own allowances. Export Revu measurements with Subject, Measurement, Unit and Sheet, or the equivalent XFDF attributes. See the [Division 03 reference](public/div03_taxonomy.json). Verify schedule marks before releasing the totals.

AI extracts source text and schedule fields. QA must check every relevant sheet, dimension and active citation. Scanned manuals with no searchable text require a searchable source for quote verification. Review irregular tables, raster title blocks and unsupported Revu custom fields manually. The workbook compiler uses live formulas, checks input cells before writing, verifies formulas after saving and appends two audit tabs. Use plain .xlsx templates and validate complex Excel features on a copy. The short report summarizes risks. The workbook retains the detailed log.

## Verification

```bash
npm run typecheck
npm run lint
npm run build
npm test
PYTHONPATH=. .venv/bin/python tests/hosted.py
```

For end-to-end tests use a disposable local stack with Chromium. Export the host-run settings in `.env.example` pointing at that stack, including the actual local database password and MinIO keys. Generate fixtures first. The integration test creates new test organizations and writes short-lived test credentials to a new file. Keep this file private and discard it after the run.

```bash
export STACK_API=http://127.0.0.1:8123
export CM_BROWSER_AUTH="$(mktemp -d)/accounts"
PYTHONPATH=. .venv/bin/python tests/system.py
docker compose exec -T postgres psql -U concrete -d cubicmargin < tests/database_guard.sql
APP_URL=http://localhost:3000 .venv/bin/python tests/workflow.py
```

The SQL test runs inside a rolled-back transaction on the disposable database. It checks tenant visibility and rejection of an incomplete delivery.
