# CubicMargin · v1.0.0-GA release candidate

CubicMargin is a managed pre-construction workspace for US commercial concrete estimators. Clients upload plans, specifications and addenda. A named civil engineer reconciles sources and measurements in Bluebeam Revu, checks the contractor's Excel template and releases the package. The service target is 48 hours after scope and complete inputs are confirmed.

Every delivery contains three core files and one RFI appendix in a single ZIP.

| File | Review purpose |
|---|---|
| 01 Marked Plans.pdf | Trace each quantity to the calibrated, color-coded plan |
| 02 Client Bid.xlsx | Apply verified quantities to mapped input cells and preserve client formulas |
| 03 Margin Shield.pdf | Review the one-page cited risk log and named sign-off |
| 04 Pre-Bid RFIs.pdf | Send approved clarification requests to the GC after review |

The contractor supplies all pricing. [Download synthetic inputs](public/samples/Apex-Test-Bid.zip) and [inspect an example delivery](public/samples/Apex-Deliverables.zip). Use only synthetic documents in the public Vercel sandbox. Its data, share links and identities are temporary. Its form validates input without sending email.

## Try the revision calculator

[Explore the illustrated bid](https://cubicmargin.vercel.app/) or [open the free calculator](https://cubicmargin.vercel.app/tools/slab-change). Enter the affected square feet and two thicknesses in inches. The Apex example shows how a 6″ to 8″ revision over 7,840.80 SF adds 48.40 CY. Rotate the section, compare net and gross changes and copy or export the result. The tool requires no account. Use the verified delivery process for contractual bid quantities.

Read the [studio guide](docs/STUDIO.md) for the story, design references, controls, asset workflow and proposed product experiments.

## Shadow audit

[Open intake](http://localhost:3000/shadow-audit) to request a $0 audit of one upcoming US commercial concrete bid. The offer is for qualifying teams bidding at least five jobs a month. Lower-volume teams can still submit for review. The public [Apex ZIP](public/samples/Apex-Deliverables.zip) downloads immediately without contact information. The Vercel demo accepts at most 4 MB of synthetic documents and offers a temporary status view without email or processing.

The production intake always creates a fresh isolated workspace. Operations must verify the contractor, scope and signed mutual NDA before starting review. See the [launch procedure](docs/DEPLOYMENT_RUNBOOK.md) and the [account-free API](docs/API_REFERENCE.md#account-free-shadow-audit). A tracking link grants status access only.

In Margin Shield, edit proposal qualifications before approval. Open the RFI pack to copy approved, verified language for the proposal letter. The risk and RFI PDFs include the same qualifications. On a delivered project or executive view, expand the benchmark to compare verified quantities with an estimate. Entries remain in browser memory only.

## Interface components

Run `npx shadcn@latest mcp init --client codex` for Codex setup instructions. The project registry aliases live in `components.json`. The homepage uses Aceternity Bento Grid, Magic UI Scroll Progress and shadcn controls in `apps/web/components/ui`. The site and blueprint views are illustrative. The numerical sample comes from Apex. Keep the UI import alias at `@/lib/utils` when adding components.

## Five-minute local walkthrough

Use Docker Compose v2 with BuildKit, Git and OpenSSL. Start in the repository root. First-time image downloads can take longer. These commands create a fresh local configuration only if one is absent.

```bash
test -e .env || (umask 077 && printf 'CM_PG_PASSWORD=%s\nCM_SESSION_KEY=%s\nAWS_ACCESS_KEY_ID=%s\nAWS_SECRET_ACCESS_KEY=%s\n' "$(openssl rand -hex 20)" "$(openssl rand -hex 32)" "$(openssl rand -hex 10)" "$(openssl rand -hex 24)" > .env)
docker compose up -d --build
docker compose ps
docker compose exec engine python scripts/seed_demo.py
docker compose exec engine python scripts/preflight_check.py --local
```

1. Wait for the services to start. The seed command creates a disposable organization, two training users and an Excel mapping. Keep the printed password private. Open [localhost:3000](http://localhost:3000) using this exact host for CORS.
2. Sign in as the estimator. Open **New Bid Package**, set a future US deadline, select Concrete Bid and upload the unzipped Drawings, Project Manual and Addendum 01 PDFs.
3. Sign in as the reviewer. Use Ctrl+K or Cmd+K to open the project and locate section `03 30 00`. Check both sides of the strength conflict. The compact sample manual uses physical page 22. Reconcile all findings, verify schedules, and calibrate relevant sheets. The sample raster sheet is S3.01, Pier Details, at 1/32 inch to one foot.
4. Import the marked PDF and CSV in **Bluebeam & Excel**. The sample already includes allowances. Enter zero concrete waste for the sample. Check the dry-run table and compile. Complete the eight checks and supply the measured reference, for example `S1.01 Grid A-B = 28'-0"`.
5. Return as the estimator, download the ZIP, copy the RFI email, open an executive link in a private window and revoke it. Stop the local stack with `docker compose down`. Volumes persist.

## Design and operations

The Next.js App Router entry points at the root expose `apps/web`. Next proxies JSON requests to FastAPI under `/service`. The browser sends document bytes directly to private storage. The production engine in `apps/engine` uses PostgreSQL, Redis, Celery, R2 and Resend. Shared extraction and report code lives under `backend`. Local Compose uses PostgreSQL 16, Redis, MinIO and offline extraction. The smaller seeded demo is isolated from that stack. Its Vercel workspace stores only synthetic training data in the regional Runtime Cache, with a 12-hour expiry and possible earlier eviction. Use the same browser when switching roles. Open an executive link in a separate browser for read-only review.

- [Architecture, measurements and security](docs/ARCHITECTURE.md)
- [Deployment, DNS, recovery and launch gates](docs/DEPLOYMENT_RUNBOOK.md)
- [QA engineer operating procedure](docs/QA_ENGINEER_SOP.md)
- [Client onboarding and the 48-hour bid test](docs/CLIENT_ONBOARDING_PLAYBOOK.md)
- [API and error reference](docs/API_REFERENCE.md)
- [Division 03 markup taxonomy](public/div03_taxonomy.json)

## Developer checks

Use Node 24, Python 3.12, uv and a system Chromium executable named `chromium`. Run from the repository root.

```bash
npm ci
uv venv --python 3.12 .venv
uv pip install -r backend/requirements-dev.txt
.venv/bin/python -m backend.fixtures
.venv/bin/ruff check .
.venv/bin/mypy
npm test
npm run test:web
npm run typecheck
npm run lint
npm run build
PYTHONPATH=. .venv/bin/python tests/hosted.py
```

With local Compose running, export the host URLs described in [the example](.env.example), including the local credentials. Use the same stack for the API and test runner. The integration script creates synthetic tenants and a private, disposable browser credential file. The SQL test rolls back its changes.

```bash
set -a
. ./.env
set +a
export APP_ENV=demo CM_NORMALIZED=1 AI_PROVIDER=offline STACK_API=http://127.0.0.1:8123
export DATABASE_URL="postgresql+asyncpg://concrete:${CM_PG_PASSWORD}@127.0.0.1:5441/cubicmargin"
export DATABASE_URL_UNPOOLED="$DATABASE_URL" REDIS_URL=redis://127.0.0.1:6391/0
export S3_ENDPOINT=http://127.0.0.1:9010 S3_BUCKET=cubicmargin AWS_DEFAULT_REGION=us-east-1
export CM_BROWSER_AUTH="$(mktemp -d)/accounts"
PYTHONPATH=. .venv/bin/python tests/system.py
PYTHONPATH=. .venv/bin/python tests/shadow_system.py
docker compose exec -T postgres psql -U concrete -d cubicmargin < tests/database_guard.sql
APP_URL=http://localhost:3000 .venv/bin/python tests/workflow.py
```

For the lightweight seeded demo use fresh shells with the Compose services stopped. Run `npm run api` and `npm run dev` in separate terminals with the default demo configuration. Choose a fictional account at `/login`. With Playwright installed, run `.venv/bin/python tests/studio.py` for the scroll narrative and calculator, `.venv/bin/python tests/workflow.py` for the end-to-end bid and `.venv/bin/python tests/landing.py` for the public intake, navigation, and responsive layout checks. Set `CM_CAPTURE` to an output directory to keep screenshots. Avoid inherited production credentials in any local process.

### Browser release checks

Run this against a disposable environment with Chromium, the generated Apex files and Playwright installed. Keep the local stack variables above for the normalized engine. For the public training deployment, start a clean shell without CM_BROWSER_AUTH and export `CM_HOSTED_DEMO=1 APP_URL=https://cubicmargin.vercel.app`. Each run creates and delivers a synthetic project. Never run this on a customer system.

```bash
for width in 1440 768 375
do
  CM_VIEWPORT="$width" .venv/bin/python tests/workflow.py || exit 1
done
```

The browser stays at 1440×900, 768×1024 or 375×812 for the complete journey. Omit CM_VIEWPORT for one run that switches widths during layout checks. CM_CAPTURE is an optional screenshot path prefix. CM_BUNDLE saves the downloaded archive.
