# Architecture and engineering controls

## Request and document flow

1. Next.js handles the landing page, lead validation, authentication forms, portal, PDF.js viewer, workbench and executive review. The root routes delegate to `apps/web`. A production build needs a configured HTTPS API origin.
2. Caddy terminates TLS. FastAPI validates the origin, JWT, live Redis session, user status and organization. The client creates an intake with a tenant-owned workbook and expected document count. Each upload receives a private, random staging key. A 900-second S3v4 PUT locks content type and size. Each file must fit within 500 MiB.
3. Confirmation checks object metadata, reads the exact ETag version, computes SHA-256, inspects content and copies the confirmed file into a separate key. Reusing a PUT cannot replace the confirmed object. The final source confirmation queues the project. Downloads use authorized 600-second GET redirects. Keep links out of logs and tickets.
4. Two Celery processes handle indexing. Each recycles after ten tasks. The worker splits drawings, stores thumbnails and high-resolution crops, selects CSI content and validates structured provider output. Beat scans for stranded jobs and unsent email every 45 seconds. Job metrics retain token counts, model and contracted USD usage. A failed job returns to intake for investigation and retry.
5. Engineers calibrate each measured sheet in Revu, inspect source pages, reconcile schedules, approve findings and import CSV or XFDF measurements. A complete revised export references the project addendum ID. Each delta compares the displayed imperial totals with the clean Rev 0 snapshot using Decimal. Replacing the baseline resets comparisons. Warnings block compilation.
6. The compiler checks the selected template and produces a draft workbook and one-page report. Input changes invalidate compiled files. Delivery checks the source hashes, generates the signed report and approved RFI appendix, streams the archive, records the signer and enqueues the client notice in the same database transaction. A rollback cannot publish a partial delivery. Unreferenced objects require retention cleanup.

## Six invariants

| Control | Where enforced |
|---|---|
| Division 03 scope | Trade codes, markup taxonomy, concrete-specific extraction and a named civil review |
| Deterministic imperial math | `apps/engine/imperial.py` and `bluebeam.py` reject malformed and metric dimensions. Models transcribe evidence only |
| Source integrity | `backend/documents.py` matches normalized quotes and references against physical pages. A unique adjacent match corrects a page. Failed matches stay flagged and cannot be approved |
| Named release | Workbench and FastAPI require the complete eight checks, imperial grid, calibrated relevant sheets, schedules, resolved evidence, valid quantities and deliverables. A deferred PostgreSQL trigger checks the final transition |
| Formula safety | `backend/compiler.py` loads with data_only=False. Formula targets, duplicate mappings, pre-existing error markers and reserved worksheet conflicts block the operation. Formulas are compared again after serialization |
| Tenant boundaries | Tenant-filtered queries, composite references, transaction-local cm.organization, forced PostgreSQL row policies and private storage prefixes. Production rejects offline processing and incomplete configuration |

## Measurement contract

Parse feet, decimal feet and fractional inches. For example `14'-6 3/4"` is 14.5625 feet. Negative or zero lengths, improper fractions and mixed feet with 12 or more inches fail. Measurement arithmetic uses Decimal and half-up display rounding.

| Element | Net CY | SFCA |
|---|---|---|
| Continuous footing or grade beam | L × W × D / 27 | 2 × L × D |
| Isolated spread footing | L × W × D / 27 | 2 × (L + W) × D |
| Wall | L × thickness × H / 27 | 2 × L × H |
| Slab | SF × thickness / 27 | Perimeter × thickness |
| Rectangular pier | L × W × H / 27 | 2 × (L + W) × H |
| Round pier | π × diameter² × H / 108 | π × diameter × H |

Gross CY equals net CY times (1 + waste percent / 100). Defaults are 5% for slabs and footings and 3% for walls and piers. ASTM bar weights for #3 through #11 in order are 0.376, 0.668, 1.043, 1.502, 2.044, 2.670, 3.400, 4.303 and 5.313 lb/ft. Continuous bars use run length times count. Each direction in an orthogonal mat uses ceiling(span / spacing) + 1 bars along the opposite length. Apply the lap allowance once to lengths, default 12%. Divide pounds by 2,000 for US tons. Direct weight inputs already include allowances. No rate assumptions enter quantity calculations.

## Data and trust boundaries

Organizations provide login routing. Users, client templates and projects belong to one organization. Project files preserve versions. Processing jobs track progress. Drawing sheets, extracted schedules, spec parameters, risk log items and takeoff line items provide source lineage. QA signoffs and audit events record accountability. The notification outbox stores retriable mail. The original cm_records table belongs to the isolated demo. Migrations through 0005 add release constraints, revision snapshots, executive access state, isolated shadow intake metadata and editable proposal qualifications.

An eight-hour HttpOnly session is revocable through Redis. A customer reviewer needs a separate named QA account in that customer's organization. Frontend share URLs keep a signed random token in the fragment and submit it by POST. The server checks its age, stored digest, organization, project, and delivered state. One active link per project is permitted. New links replace previous grants. A viewer receives only KPIs, reviewed risks and the sign-off details. Revalidation occurs every 30 seconds and on focus. Revocation cannot recall a screenshot.

AI receives bounded selected text or image crops. Provider retention terms must be verified independently. Grounding proves that quoted words occur on the cited page. It cannot prove the interpretation or completeness of a scanned manual. Obtain searchable copies for image-only text and route uncertain schedules to a reviewer. Openpyxl preserves ordinary formulas but does not calculate Excel. Confirm recalculation and unsupported workbook features in native Excel.

## Public illustration and quantity boundary

The [studio experience](STUDIO.md) uses static Blender outputs and client-side GSAP for the structural sequence. The calculator uses a Three.js camera to project an illustrative section. Neither geometry is an input to takeoff. `apps/engine/slab_change.py` accepts scalar strings only and calls the shared imperial engine for both volumes. A public calculation requires no project or file handle. The UI can export or copy it locally. The public endpoint has no path into compilation, approval or delivery.
