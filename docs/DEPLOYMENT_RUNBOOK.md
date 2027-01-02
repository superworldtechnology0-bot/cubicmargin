# Production rollout and recovery

The web project belongs on Vercel. The API, worker, scheduler and Caddy require a Linux host with Docker Engine, Compose v2, BuildKit and persistent Caddy volumes. PostgreSQL, Redis and object storage are external. Use a dedicated production account for each service. Confirm the processing region and retention agreement with the contractor before sending any files. Rotate credentials previously transmitted outside the secret manager.

## Configure the services once

### PostgreSQL and Redis

1. Create a Neon PostgreSQL 16 project close to the VM and choose a dedicated database and branch. Create a migration identity with DDL access. Create a runtime identity via SQL with LOGIN, NOSUPERUSER and NOBYPASSRLS. Set its password through a secure interactive client. Use the same database in both URLs.
2. Record the pooled runtime connection with sslmode=require in `DATABASE_URL`. Use the direct migration connection in `DATABASE_URL_UNPOOLED`. Encode special characters in passwords. The engine verifies the server certificate using the system trust store. Migrations must use the direct connection.
3. Give the runtime role schema USAGE and SELECT, INSERT, UPDATE and DELETE on application tables. Grant SELECT only on alembic_version. No application privileges are needed on cm_records. For a fresh database set default privileges as the migration role before applying the migration, then restrict the two administrative tables. Example role names below must match your installation.

```sql
GRANT USAGE ON SCHEMA public TO cm_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE cm_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO cm_runtime;
```

After first migration, before provisioning, use the direct migration connection.

```sql
REVOKE ALL ON cm_records, alembic_version FROM cm_runtime;
GRANT SELECT ON alembic_version TO cm_runtime;
```

4. Create a private persistent Redis instance supporting normal Redis TCP commands and Celery. Configure no-eviction, authentication, TLS and encrypted backups. Use a rediss URL with `?ssl_cert_reqs=required` for Celery. HTTP-only Redis endpoints are incompatible. Restrict network access to the VM.

### Private R2 bucket

Choose a dedicated empty bucket, disable r2.dev and all public custom domains and restrict the runtime token to object read and write for this bucket. Record the account S3 endpoint, bucket name, access key ID and secret access key in the protected host settings. Region is `auto`. Use an administrative Cloudflare login on a trusted workstation for configuration.

```bash
export S3_BUCKET=cubicmargin-private
npx --yes wrangler@4.177.0 login
npx --yes wrangler@4.177.0 r2 bucket create "$S3_BUCKET"
npx --yes wrangler@4.177.0 r2 bucket cors set "$S3_BUCKET" --file infra/r2-cors.json
npx --yes wrangler@4.177.0 r2 bucket cors list "$S3_BUCKET"
```

Skip creation for an existing bucket. CORS set replaces existing rules, so inspect them first for a shared installation. Only the exact web origin should be allowed. Verify a small signed PUT, a signed range GET and refusal of an unsigned GET against the same key. Remove old staging objects by their per-project prefix after a safe retry window. Inventory sealed objects separately and reconcile with project, template and drawing keys before retention cleanup. Preserve bid files for the contracted period.

### DNS, mail and model access

| Cloudflare name | Type | Target | Setting |
|---|---|---|---|
| @ | A or CNAME | Exact record displayed by Vercel for cubicmargin.com | DNS only during verification |
| api | A | VM public IPv4 | DNS only for Caddy |
| api | AAAA | VM IPv6 if reachable on both ports | Omit when unavailable |
| resend._domainkey | TXT | DKIM value supplied for the verified sender domain | DNS only |
| send | MX | Resend region-specific feedback host and priority | DNS only |
| send | TXT | Exact Resend SPF policy for this return path | Keep one SPF record per host |
| _dmarc | TXT | `v=DMARC1; p=none` during monitored rollout | Retain existing stricter policy |

Use the actual labels Resend gives for the chosen sending subdomain. Check existing MX and TXT records before changing DNS. Verify the sender in Resend. Set CM_FROM to an address on the verified domain and CM_NOTIFY to the monitored operations mailbox. Confirm delivery using a controlled recipient. Review authentication results in the received message.

Select gemini, anthropic or openai with a structured-output, vision-capable model. Set AI_API_KEY, AI_MODEL and both contracted USD rates per million tokens. Set CM_ZDR_CONFIRMED=yes only after validating the actual provider account, endpoint and retention terms. An environment flag cannot create that agreement. Run a synthetic project and compare recorded model metrics and citations to provider usage and the original pages.

### Vercel and VM

Connect the main branch, repository root, Next.js preset, Node 24 and `npm run build`. Assign cubicmargin.com to this project. Set only the frontend production values `APP_ENV=production`, `CM_DEMO=0` and `CM_API_URL=https://api.cubicmargin.com`. Redeploy after environment changes. Keep previews isolated. Disable automatic promotion until the API checks below pass. The frontend reads the origin at build time. Do not upload the VM environment file to Vercel.

Allow inbound 80 and 443 to Caddy and restrict SSH to operators. Keep DB and Redis ports closed publicly. Reserve RAM for two PDF processes, temporary storage, the API and ZIP creation. Monitor actual peak memory with representative drawings. Place `.env.production` in the VM repository root with mode 0600, using [the example](../.env.production.example). Generate a fresh session secret with `openssl rand -hex 32`. Use the mounted scratch path. Never commit real values. Run `docker compose -f docker-compose.prod.yml config --quiet` to check interpolation without printing secrets.

### Configuration checklist

| Destination | Required settings |
|---|---|
| Vercel production | `APP_ENV=production`, `CM_DEMO=0`, `CM_API_URL=https://api.cubicmargin.com` |
| VM application | `APP_ENV=production`, `CM_DEMO=0`, `WEB_ORIGIN=https://cubicmargin.com`, `ALLOWED_ORIGINS=https://cubicmargin.com`, `CM_SCRATCH=/var/lib/cm/scratch`, `CM_SESSION_KEY`, `CM_OPERATIONS_ORG=cubicmargin` |
| VM connections | `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `REDIS_URL` |
| VM private R2 | `S3_ENDPOINT`, `S3_BUCKET`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION=auto` |
| VM extraction | `AI_PROVIDER`, `AI_MODEL`, `AI_API_KEY`, `AI_INPUT_USD_PER_MILLION`, `AI_OUTPUT_USD_PER_MILLION`, `CM_ZDR_CONFIRMED=yes` after contractual review |
| Optional shadow recipients | `FOUNDER_ALERT_EMAIL`, `QA_QUEUE_EMAIL`. Each defaults to `CM_NOTIFY`. Identical recipients are combined. |
| VM mail | `RESEND_API_KEY`, `CM_FROM`, `CM_NOTIFY` |

The isolated Vercel training adapter is disabled by the production settings. Keep all infrastructure credentials on the VM. Use the protected values in the host file, never in the browser bundle. System variables such as `VERCEL` come from the platform.

## Five launch steps

Start in the reviewed checkout on the VM. Use a protected deploy runner with access to Vercel for step 5. Vercel CLI must already be linked to the correct project. Use a clean frontend checkout on that runner. Verify backups and note the last good commit first.

1. Fetch and build the exact release.

```bash
git pull --ff-only origin main && docker compose -f docker-compose.prod.yml build engine worker scheduler migrate
```

2. Apply Alembic using the unpooled URL, then verify revision 0005. Apply the post-migration role restrictions above on first launch.

```bash
docker compose -f docker-compose.prod.yml run --rm migrate && docker compose -f docker-compose.prod.yml run --rm migrate alembic current
```

3. Provision the operations administrator interactively. Existing accounts are checked and never reset. Repeat with the customer flags below for each new company.

```bash
docker compose -f docker-compose.prod.yml run --rm --no-deps engine python scripts/seed_production.py
```

4. Start services, wait for Caddy to obtain TLS, check the API and run the preflight.

```bash
docker compose -f docker-compose.prod.yml up -d --wait && curl --retry 10 --retry-all-errors --retry-delay 5 --fail https://api.cubicmargin.com/health/ready && docker compose -f docker-compose.prod.yml exec -T engine python scripts/preflight_check.py
```

5. Promote the reviewed frontend and verify the public site.

```bash
npx vercel deploy --prod && curl --fail https://cubicmargin.com/service/health/ready && curl --fail https://cubicmargin.com/service/accounts
```

The accounts response must have demo=false. Confirm both HTTPS certificates in a normal browser. Open a controlled bid using the [onboarding checklist](CLIENT_ONBOARDING_PLAYBOOK.md). Verify the largest expected upload through the target network, provider extraction, the email inbox, formula recalculation, role separation, link revocation and all downloads before accepting paid bids.

### Customer provisioning

Use a unique slug and consistent name. The role and email are individual, even for the same company. Use a different password of at least 14 characters per account and deliver it through an approved secure channel.

```bash
docker compose -f docker-compose.prod.yml exec engine python scripts/seed_production.py --slug example --name "Example Concrete" --role QA_ENGINEER --tz America/Chicago
docker compose -f docker-compose.prod.yml exec engine python scripts/seed_production.py --slug example --name "Example Concrete" --role CLIENT_USER --tz America/Chicago
```

## Monitor, back up and recover

- Run `docker compose -f docker-compose.prod.yml ps` and `docker compose -f docker-compose.prod.yml logs --since 30m engine worker scheduler caddy`. Restrict log access. HTTP lines include route patterns, status and duration. Avoid recording request bodies, cookies or storage URLs.
- Alert on readiness failures, job failures, outbox attempts reaching eight, broker backlog, provider expenditure and storage growth. Check the worker before retrying a failed index. Keep exactly one scheduler.
- Enable Neon point-in-time restore and encrypted independent dumps. Use a protected PGSERVICE configuration pointing directly to the database, then `pg_dump --dbname=service=cm_backup --format=custom --file=cm-backup.dump`. Back up R2 objects and a manifest with checksums to separate protected storage. Preserve Caddy volumes and the secret manager configuration. Test restores on an isolated database and bucket. Disable outbound email in the recovery environment before starting workers.
- For rollback, stop intake and drain running work. Roll Vercel back to the previous verified deployment. Build the compatible engine revision in a separate checkout, point CM_ENGINE_ENV to the protected file and restart the stack. Preserve the additive migration unless a tested restore is necessary. When restoring, match object versions to the restored database and invalidate sessions before reopening. Check tenant access, release constraints, signed links and an actual workbook. Record recovery time and any missing work.

## First shadow audit

1. Use the company slug in the internal intake alert. Each submission gets a fresh tenant because a typed email or company name cannot establish identity. Confirm the real contact outside the app. Never merge accounts based on an intake form alone.
2. Provision a named engineer in that exact slug using the company name, local zone and customer provisioning commands above. Provision the verified client separately. The internal placeholder owner is inactive. Never share a staff password with a client.
3. Confirm scope, timing and the signed mutual NDA. Have the named reviewer open the project and select **Confirm signed NDA and start audit**. The initial 48-hour target is provisional until qualification. Neither the public tracker nor the submission itself runs extraction.
4. If the client supplied a workbook, download it from Bluebeam & Excel after clearance. Save an approved mapping under Templates and select that mapping before compiling. Raw client templates have no default cell targets. With no client template the engine creates a quantity-only workbook.
5. Verify the outbox, private tracking link and tenant isolation using synthetic files. Apply edge rate limits for public uploads. Expire abandoned R2 staging objects according to the retention agreement and reconcile orphaned sealed objects after failed confirmation.

For local acceptance use a disposable normalized engine with Redis, MinIO, the new migration and a test-only `CM_NOTIFY`. Run `PYTHONPATH=. .venv/bin/python tests/shadow_system.py` with the same engine settings and `STACK_API` set to its loopback origin. This creates synthetic organizations and users.
