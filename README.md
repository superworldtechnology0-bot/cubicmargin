# CubicMargin

CubicMargin is a Division 03 takeoff and specification review workspace for US commercial concrete subcontractors. Clients submit plans, a project manual and addenda. A civil QA engineer checks the sources and measurements, then releases marked plans, a populated Excel workbook and a one-page Margin Shield report. The contractor supplies all rates.

## Run the offline demo

Use Node 24, Python 3.12 and uv. Run these commands from the repository root.

```bash
npm ci
uv venv --python 3.12 .venv
uv pip install -r backend/requirements.txt pytest
.venv/bin/python -m backend.fixtures
npm run api
```

In a second terminal run `npm run dev` and visit [localhost:3000](http://localhost:3000). The default API listens on 127.0.0.1 port 8123. Next.js forwards requests under `/service` to FastAPI. The offline path uses a local SQLite database and private files under `.data`, FastAPI background tasks and deterministic extraction. No model key is required.

**Use synthetic documents only in demo mode.** Anyone with access can enter the demo accounts, including the staff accounts. The seeded organizations, engineer and signature are fictional. Use a disposable instance for automated browser tests.

1. Open `/login` and select Lone Star Concrete. Inspect the delivered Apex project under `/portal`. Northline Concrete has a separate organization.
2. Start a new package at `/portal/new`. Select a future due date and use the drawings, project manual and addendum in `.data/apex`. The command above also generates a live-formula bid template and example Revu files.
3. Sign out and choose Senior Civil QA Engineer. Open the new project under `/workbench`. The pre-seeded review project already has sample measurements and marked plans attached.
4. Check every relevant sheet against the grid in Revu. The raster sheet in the fixture is S3.01, Pier Details, at 1/32" = 1'-0". Click each finding's page link. Verify the source and resolve every finding. The physical page in the compact 25-page manual is 22. The landing page illustrates a longer manual on page 142.
5. Check the schedule rows and submit Bluebeam.csv and Marked Plans.pdf. Compile using the supplied mapping. Complete the eight checks and enter the calibration reference, such as `S1.01 Grid A-B = 28'-0"`. Sign in again as the client to retrieve the files.
6. Use `/workbench/templates` to preview and map a different workbook. Admin also has staff access.

[Download the synthetic output](public/samples/Apex-Deliverables.zip) or inspect the [sample export](public/samples/Bluebeam.csv).

## Measurement and review rules

- Revu provides the measurements. CSV headers are `Subject,Measurement,Unit,Sheet,Thickness,Bar`. Standardized XFDF uses the same names as lowercase annotation attributes. Use the Division 03 subject keys in `backend/quantities.py`. Map each measured subject to a separate input cell on one worksheet.
- The sample maps SOG_CY to C12, WF_SFCA to C18 and REBAR_TONS to C24. Slab SF requires an imperial thickness. Rebar LF requires a bar size from #3 to #11. Apply lap percentage to measured lengths and concrete waste to volumes. Direct weights already include any lap allowances.
- Decimal arithmetic produces the quantities. The compiler rejects missing mappings and formula targets. It compares formula contents before and after the write. Two audit sheets preserve the measurement breakdown and cited findings. Review complex Excel features independently because openpyxl may discard unsupported workbook objects.
- Offline extraction is rule-based. It targets explicit CSI section headers, slab strength conflicts, installation conditions, contractual requirements and revisions. Drawing tables need recognizable headers. Scanned pages require manual review and a searchable text layer for quote verification. Never assume all risks have been detected.
- Project changes invalidate compiled outputs. The server checks calibration, citations, active findings, files, formulas and all eight approvals. Large risk logs must be consolidated by the reviewer to fit a legible single page. Additional source details remain in the workbook.

## Run PostgreSQL, Redis, Celery and private MinIO

Copy `.env.example` to an ignored `.env` file. Set fresh local values for CM_PG_PASSWORD, AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY. Enable DATABASE_URL with the matching URL-encoded password, REDIS_URL, S3_ENDPOINT, S3_BUCKET and AWS_DEFAULT_REGION as documented there. Keep demo mode on for synthetic tests. Export the file in each terminal that runs Python.

```bash
set -a
source .env
set +a
docker compose up -d --wait
.venv/bin/python -m backend.bootstrap
.venv/bin/alembic upgrade head
.venv/bin/celery -A backend.service:queue worker -l INFO
```

Run `npm run api` in a separate terminal with the same exported settings and start Next.js as above. With REDIS_URL set, indexing requires a running worker. The local Compose file binds its service ports to loopback. The bucket bootstrap is for MinIO only.

## Verification

```bash
npm test
npm run typecheck
npm run lint
npm run build
npm start
```

For the following acceptance checks use a disposable running demo with the fixture files generated. The first command needs the full service stack. The browser test also runs against the offline stack.

```bash
STACK_API=http://127.0.0.1:8123 .venv/bin/python tests/stack.py
uv pip install playwright
.venv/bin/playwright install chromium
.venv/bin/python tests/workflow.py
```

## Temporary Vercel demonstration

When Vercel builds this repo without CM_API_URL, the web UI uses the Python function in api/demo.py. Each browser gets a temporary copy of the fixture database on the active function instance. Sessions and changes can disappear when requests move between instances or the instance recycles. Use the [test package](public/samples/Apex-Test-Bid.zip) and keep each upload request under 4 MB. The hosted demo validates the contact form without storing or forwarding personal details. Only the full API persists requests.

After generating the fixtures, run `PYTHONPATH=. .venv/bin/python tests/hosted.py` to check isolation locally. Run `CM_HOSTED_DEMO=1 APP_URL=https://your-demo.example .venv/bin/python tests/workflow.py` against an authorized disposable hosted demo.

## Production hosting

- Deploy Next.js on Vercel with the HTTPS origin of a separately deployed FastAPI service in CM_API_URL. Set it at build time and runtime. Run migrations, the API and a persistent Celery worker on infrastructure that can reach the same PostgreSQL, Redis and private storage services. The Next.js proxy has an aggregate 105 MB limit and the API accepts up to 100 MB per file. Confirm host request limits before large plan uploads. A dedicated upload path may be needed.
- Set CM_DEMO=0, use a new database, HTTPS and a random CM_SESSION_KEY of at least 32 characters. Password variables in the example need at least 14 characters per enabled account. The MVP uses a fixed account directory in backend/main.py. Provision real names and organization memberships and register client templates before using the service with customers.
- Use private R2 credentials and an account-specific S3 endpoint with region auto for hosted storage. Keep all secrets on the server, restrict bucket access, and configure retention and backups for files and database records.
- The worker defaults to CM_PROVIDER=replay. Set gemini or claude only after confirming contractual zero data retention, specifying CM_LLM_MODEL and CM_LLM_KEY, and setting CM_ZDR_CONFIRMED=yes. That flag is an operator acknowledgment. It cannot change a provider's policies. Only extracted text goes to the model, which drafts risks subject to source checks.
- The lead endpoint saves validated requests. The optional Resend notification stub uses RESEND_API_KEY, CM_NOTIFY and CM_FROM for internal lead and delivery alerts. It does not email attachments.
