# Running the first 48-hour bid test

## Before accepting confidential documents

- [ ] Identify the contractor, authorized estimator, commercial decision maker and GC. Confirm the job location, CSI Division 03 scope, bid timezone, RFI cutoff, quantity conventions and exclusions.
- [ ] Execute the NDA. Agree approved processing regions, named reviewers, subprocessors, AI retention terms, storage duration, deletion procedure and incident contacts. Document permission for the review team to process the bid.
- [ ] Confirm eligibility for the $0 shadow audit, turnaround start, source cutoff and escalation contact in writing. Keep billing with the commercial team.
- [ ] Complete [production readiness](DEPLOYMENT_RUNBOOK.md). Create separate estimator and QA identities inside the same new tenant. Confirm role access using a synthetic project and an independent organization before real intake. Never use the public demo for contractor work.

For account-free submissions, use the [shadow audit clearance procedure](DEPLOYMENT_RUNBOOK.md#first-shadow-audit). Review source-backed exclusions and the local estimate comparison together before discussing the optional monthly retainer.

## Hour 0 to 4 · Workbook and intake

Obtain a clean .xlsx copy through the agreed secure channel. Record the original filename, version, date and estimator-approved worksheet. Have the estimator identify input cells and client-owned unit rates. In Templates choose the workbook, worksheet and canonical key. Select its cell or enter an address. Inspect the dry-run list before saving. Keep one destination per quantity. For reinforcement choose the unit the workbook expects. Obtain explicit approval before replacing any nonempty input.

For training, map SOG_CY to Concrete C12, WF_SFCA to C18 and REBAR_TONS to C24. Attempt E28 and confirm the formula block. Verify a compiled test copy in Excel. Request a plain compatible copy when macros, protected sheets or unsupported external integrations are required.

The estimator opens New Bid Package, sets the deadline and uploads the full plans, manual and all addenda. Record the intake timestamp after the last confirmation. Check that the expected sheet and page counts and revision labels are present. Confirm the 48-hour target and review cutoff with the estimator.

## Hour 4 to 32 · Evidence and measurement

The assigned engineer follows the [QA SOP](QA_ENGINEER_SOP.md). Escalate a critical strength conflict or consequential addendum early enough for the GC to respond. Keep a log of source revisions and every clarification. The estimator owns all dollar pricing and commercial allowances. If new documents arrive while work is underway, agree a revised delivery window and create a replacement bid with the full source set.

## Hour 32 to 44 · Review

Have the reviewer compare plan markups, schedule marks, addendum quantities and the workbook backup by sheet. Confirm all unit conversions, exclusions and RFIs. Recalculate in Excel. Resolve outstanding questions or present a cited proposed assumption for the estimator's decision. Complete the engineer's eight checks and record the actual grid reference. Only the engineer signs.

## Hour 44 to 48 · Handoff

Verify the client received a portal link without attachments. Ask the estimator to check the marked PDF, populated workbook and one-page risk report. Show how to copy the RFI email or download the PDF appendix. The estimator reviews and sends any GC correspondence. Offer a seven-day executive link only to an authorized recipient. Explain that anyone holding it can view the summary and that revocation stops future reads. Confirm receipt before bid close, log any corrections and follow the agreed retention schedule.
