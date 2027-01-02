# API reference

Use HTTPS at api.cubicmargin.com. The Next frontend proxies the same FastAPI paths with a `/service` prefix. Send JSON and include the exact permitted Origin on browser mutations. A successful JSON call returns 200 unless specified. IDs are UUID strings. A currency field never represents a contractor price.

**Access**. Public requires no account. Member means an active CLIENT_USER, QA_ENGINEER or ADMIN in the project organization. Staff means QA_ENGINEER or ADMIN in that organization. Client actions require CLIENT_USER. A JWT is issued as the Secure, HttpOnly, SameSite=Lax cookie `cm` with an eight-hour Redis session. The API also accepts an issued JWT as a Bearer credential. Log out to invalidate the session. Handle signed URLs and executive fragments like confidential credentials.

## Web and public endpoints

| Method and path | Access | Request and response |
|---|---|---|
| POST /api/lead | Public, Next | Lead body below. Returns ok=true on queue acceptance, demo=true on hosted demo validation. 422 invalid form, 429 throttled, 503 unavailable |
| GET /tools/slab-change | Public web page | Standalone calculator. The landing page embeds the same tool at /#lab |
| POST /tools/slab-change | Public engine endpoint | Area and two depths as strings, optional waste. See [calculator contract](#slab-revision-calculator) |
| POST /lead | Public | name, company, email, due (YYYY-MM-DD), bids and software strings. Returns ok=true. Enqueues operator and requester messages |
| GET /health/live | Public | Returns ok=true if API responds |
| GET /health/ready or /health | Public | Database, broker and bucket checks. Returns ok=true or 503 |
| GET /accounts | Public | demo=false, organization=true and empty choices in normalized mode |
| POST /login or /auth/login | Public | organization slug, account email and password strings. Sets cookie and returns name, org, role, organization_id and direct=true |
| GET /me | Member | Current identity with the same fields |
| POST /logout | Session | Invalidates current token and clears cookie. Returns an empty object |
| POST /share | Signed link | token string from the URL fragment. Returns title, location, signer, signed timestamp, grid, kpi array and approved risks with source names, sections, pages and quotes. No file handles or mutation rights |

## Templates and measurement

| Method and path | Access | Request and response |
|---|---|---|
| GET /tools | Staff | checks, clients and direct=true |
| POST /measure | Staff | shape, length, width and depth as imperial strings, optional waste percentage. Returns net, gross and form as decimal strings |
| GET /templates | Member | Array of id, org, name and mapping. Client mappings are hidden |
| POST /templates/presign-upload | Staff | Upload body with category CLIENT_TEMPLATE. Returns a grant. Private handle expires after 30 minutes |
| POST /preview | Staff | file_id. Confirms upload and returns sheets keyed by name, first 60 rows and 10 columns, and supported keys |
| POST /templates/dry-run | Staff | file_id, sheet and mapping. Returns inspection below |
| POST /templates | Staff | Same body. Validates cell targets and saves the template. Returns id |
| POST /projects/{id}/dry-run | Staff | template UUID. Inspects the full workbook with current quantities. Returns inspection below |

Mapping is an object such as `{"SOG_CY":"C12","REBAR_TONS":"C24"}`. Inspection returns safe, issues and rows of code, sheet, cell, state, before and after. A null after value means no quantity is ready. The compiler repeats validation independently. Cached spreadsheet calculation results are not proof of correctness.

## Project lifecycle

| Method and path | Access | Request and response |
|---|---|---|
| POST /projects | Client | title, gc, location, template UUID, optional notes, local due timestamp, zone (EST, CST, MST or PST), expected_files integer 2–100. Returns id |
| GET /projects | Member | Array of id, title, location, org, gc, due, zone, engineer, status and progress |
| GET /projects/{id} | Member | Summary plus docs, revision, notes, template, error, readiness and share_until. Staff receive sheets, schedules, risks and roll as available. Clients receive approved risks, comparisons, roll and sign-off after release |
| POST /projects/{id}/files/presign-upload | Owner or staff | Upload body. Owner submits source PDFs at intake. Staff submit marked plans and measurements during QA. Returns grant |
| POST /projects/{id}/files/{file_id}/confirm | Original uploader | Empty object. Checks the object and returns revision, status and SHA-256 on first confirmation. Resubmission of confirmed ID returns revision and status |
| GET /projects/{id}/file/{key} | Member | 307 redirect for authorized source ID or delivered marked, excel, report and bundle keys. Staff also have template, export, sheet-, thumb-, block-, vertical- and schedule- references |
| GET /projects/{id}/jobs | Staff | Array of type, status, progress, metrics and error |
| POST /projects/{id}/action/{verb} | Staff | Revision and verb-specific fields below. Returns updated detail |
| POST /projects/{id}/deliver | QA engineer | Same body as deliver action. Returns sealed project after all checks pass |
| GET /projects/{id}/rfi | Staff or released client | columns, numbered rows, copyable email and an exclusions array. Only approved grounded requests |
| GET /projects/{id}/rfi.pdf | Staff or released client | 307 to short-lived private branded PDF |
| POST /projects/{id}/share | Released client | Empty object. Returns token and expires. Replaces prior grant. Build the URL as the web origin plus `/share#` and the token |
| POST /projects/{id}/share/revoke | Released client | Empty object. Returns revoked=true. Future reads return 404 |

Upload body includes filename, size in bytes, category and optional revision_label. The latter is the source addendum UUID for a full revised CSV or XFDF. Leave it empty for Rev 0. Use DRAWINGS, SPEC_BOOK, ADDENDUM, QA_MARKED_PDF, BLUEBEAM_CSV or BLUEBEAM_XFDF. A grant returns file_id, url, headers and expires_in=900. PUT the exact bytes with the supplied Content-Type directly to the URL, then confirm. Exclude session cookies from the object request. Authorization is enforced again when issuing each download.

### Action payloads

Always include the latest integer revision. Refetch before retrying a 409.

| Verb | Additional fields |
|---|---|
| retry | Failed intake only |
| sheet | index, number, title, scale, calibrated, relevant, note |
| schedule | index, mark, shape, length, width, depth, rebar. For creation use index -1 and sheet_id |
| risk | To decide use id and decision approved or dismissed. For creation or edit use optional id, optional qualification (420 characters), title, severity, category, rfi, description, impact and citations. Each citation has file ID, physical page starting at 1, section and quote |
| upload | Optional waste and lap percentages. Recalculates from the confirmed current export |
| compile | template UUID and no_findings review if no active items remain |
| deliver | checks array of eight true booleans, calibration_reference_grid with a named reference, equals sign and dimension, optional final_notes |

### Errors and temporary sandbox

401 requires reauthentication. 403 indicates an invalid origin or role. 404 includes foreign project IDs, unavailable files and invalid or expired share links. 409 signals a stale revision or locked project. 422 covers malformed inputs and failed release checks. Validation responses have detail as a string or field-error list. The normalized API includes code on domain value errors, such as FormulaOverwriteGuardError or ImperialParseError. 429 signals a rate limit. 503 indicates an unavailable dependency. Inspect the job state after an interrupted request before resubmitting.

The disposable backend uses the same page routes and a narrower API. Vercel wraps it at `/api/demo?route=<encoded path>` for demo-only GET or POST calls. Login uses account aliases. Project creation, preview, template mapping, template dry-run and the upload action use multipart form data. The demo uses the deliver action and returns temporary files directly. The hosted adapter limits training uploads to 4 MB per request in the UI. Allow for earlier eviction of any demo workspace. A missing browser session returns 401. A missing workspace part returns 410. A compressed workspace over 16 MiB returns 413. Use a private window for a fresh workspace. Local-only GET /sample/{key} serves synthetic training files. Production disables this adapter. Never send a bid through the sandbox.

## Account-free shadow audit

Use the engine routes below through the web proxy at `/service`. The public page is `/shadow-audit`. The public sample download is `GET /samples/Apex-Deliverables.zip` on the web origin. It requires no login or lead form.

A contact includes name, role, company, email, project, local due time in ISO format without an offset, zone (`EST`, `CST`, `MST`, `PST`), bids (`1–4`, `5–10`, `11–20`, `20+`), boolean sitework and mandatory boolean nda. The zone selects a US region with daylight saving rules. The acknowledgment alone cannot authorize engineering review.

| Route | Access | Contract |
|---|---|---|
| POST /shadow/prepare | Public, production engine | Send contact and files with category, filename and byte size. Include one DRAWINGS and one SPEC_BOOK PDF, optional ADDENDUM PDFs and up to one CLIENT_TEMPLATE workbook. Up to 24 files, 500 MiB per PDF, 25 MiB per workbook and 1 GiB total. Returns a single-use token and ordered grants. PUT each file with its returned headers within 15 minutes. |
| POST /shadow/confirm | Holder of the preparation token | Send token within 30 minutes. Consumes the grant before checking sizes, types and contents and copying to private storage. On failure, prepare again. Creates an isolated company and intake project, a locked owner and an outbox message for each recipient. Returns id, status, zone, target, awaiting_nda and a signed status token. |
| POST /shadow/submit | Isolated demo only | Multipart contact JSON plus files named by category. Same receipt format. No mail or engineering work. Use the same demo browser and a maximum of 4 MiB combined. |
| POST /shadow/status | Holder of status token | Send token from the fragment of `/shadow-audit/status#…`. Returns receipt fields excluding the token, files and personal data. Valid for 30 days on the production engine. The training session may expire sooner. |
| POST /projects/{id}/action/confirm-nda | Staff in the project organization | After confirming the signed agreement and scope send current revision and signed=true. Queues document processing and records the reviewer. Downloads remain locked until then. |

Invalid fields return 422. An invalid, expired or reused grant returns 404. Rate limits return 429. A pending NDA blocks downloads with 403 and processing actions with 409. Do not record bearer tokens in access logs.

Proposal wording is generated only from approved and grounded conflicts, Division 01 traps and scope gaps. Editing resets review. The response includes numbered qualifications and source references. Both the one-page risk report and RFI attachment use the same generator. The optional benchmark runs locally using decimal subtraction and division. Zero baselines display N/A for relative change.

## Slab revision calculator

With the demo API running locally, submit a single constant-area revision.

```bash
curl -fsS http://127.0.0.1:8123/tools/slab-change \
  -H 'Content-Type: application/json' \
  -d '{"area":"7,840.80","before":"6","after":"8","waste":"0"}'
```

```json
{
  "original": "145.20",
  "revised": "193.60",
  "delta": "+48.40",
  "gross": "+48.40",
  "revised_gross": "193.60",
  "before_inches": "6.00",
  "after_inches": "8.00",
  "warning": ""
}
```

Use JSON strings and no extra fields. Area is positive SF with up to nine whole digits and four decimal places. Thousands separators must group three digits. Depths are positive inches without unit suffixes, up to 32 characters, including decimal or proper fractions such as `6 3/4`. Waste is a percentage from 0 to 100 inclusive, up to eight characters, default `"0"`. The UI offers 0 and 5 percent.

All volumes are in CY. `delta` is the net change. `gross` is the change including waste. `revised_gross` is the full revised volume with waste. Each output rounds independently to two decimals. A depth outside 3½–18 inches returns a warning. Invalid dimensions, malformed groupings, unknown keys, or volumes below 0.005 CY return 422. The normalized service limits each observed client host to 300 calls per minute and returns 429 when exceeded. A shared proxy can aggregate callers.

The browser uses `/service/tools/slab-change` or the temporary demo adapter. No auth, organization key, PDF or AI provider request is needed. The calculator writes no project data. See [the studio guide](STUDIO.md) for verification examples.
