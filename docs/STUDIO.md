# CubicMargin studio guide

## A two-inch change, from drawing to bid

The opening question for an estimator is simple. **What changed, how much concrete does it add, and where can I check it?** The experience follows one dock slab from an illustrative frame to a calculation that the estimator can reproduce.

| Step | What to try | What to check |
|---|---|---|
| 1 · Locate | Switch between Site view and Blueprint on [the homepage](https://cubicmargin.vercel.app/). | The same blue slab stays registered in both views. The building is an illustration, without a measurement scale. |
| 2 · Isolate | Scroll, or use the down arrow. | The frame lifts. The dock changes from 6 to 8 inches across 7,840.80 SF in the example. |
| 3 · Quantify | Select **Show the quantity change**. | The section gains 48.40 CY net. Only the affected area belongs in this calculation. |
| 4 · Reproduce | Select **Try your own dimensions** or open the [standalone calculator](https://cubicmargin.vercel.app/tools/slab-change). | Drag the section sideways, use the rotation slider, set a new thickness and calculate. Copy the calculation or export one CSV row. |
| 5 · Verify | Open the [sample findings](https://cubicmargin.vercel.app/#shield), inspect the workbook and sheet tabs, then download the [sample package](https://cubicmargin.vercel.app/samples/Apex-Deliverables.zip). | A project review also needs the revision, location, relevant source pages and engineer approval. |
| 6 · Start a review | Use the public shadow audit form or sign in and create a bid package. | The linked Vercel environment is a temporary training sandbox. Use synthetic documents only, up to 4 MB. |

### Worked example

A revised slab has the same horizontal limits at both depths. Net cubic yards equal area in square feet times depth in inches divided by 324. The engine converts inches to feet and cubic feet to cubic yards before rounding. It subtracts the original unrounded volume from the revised volume, then rounds the result half up to 0.01 CY.

| Area | Before | After | Original CY | Revised CY | Net change | Change with 5% waste |
|---:|---:|---:|---:|---:|---:|---:|
| 7,840.80 SF | 6″ | 8″ | 145.20 | 193.60 | +48.40 | +50.82 |
| 324 SF | 8½″ | 6″ | 8.50 | 6.00 | −2.50 | −2.63 |
| 10 SF | 6″ | 8″ | 0.19 | 0.25 | +0.06 | +0.06 |

Enter mixed fractions as `8 1/2`. A change below zero means less material. A warning prompts review outside 3½–18 inches. If the footprint also changed, measure each revision separately. Revisit edge forms, reinforcing and placement requirements with an engineer. The calculator addresses concrete volume alone.

The number shown in the story is a public worked example. The [fixture](../apps/web/lib/dock.json) is checked against the engine on every backend test run. A custom calculation sends four scalar strings to [the public endpoint](API_REFERENCE.md#slab-revision-calculator). It creates no project, uploads no documents and cannot update an approved total. Changing an input hides stale copy and export controls. Use **Reset sample** to restore the example and **Reset slab view** to restore the camera.

## Art direction and research

| Reference reviewed | Design decision |
|---|---|
| [Apple product presentation](https://www.apple.com/macbook-pro/) and [Linear](https://linear.app/) | Introduce one object, isolate a detail, then explain its consequence. Keep the workspace denser so estimators can scan and compare. |
| [Architecture](https://www.awwwards.com/websites/architecture/) and [scrolling](https://www.awwwards.com/websites/scrolling/) collections, [Webflow scroll examples](https://webflow.com/blog/scroll-animation) | Use one orthographic camera and a short sequence with an explicit next step. The column grid stays readable during separation. |
| [Togal](https://www.togal.ai/) and [STACK](https://www.stackct.com/) | Version comparison is central to takeoff. Let a visitor reproduce a revision before asking for files or contact information. |
| [Beam AI](https://www.ibeam.ai/) | Make the reviewer's contribution visible through evidence, approved questions and the named certificate. |
| [Radix color roles](https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale) | Separate background, hairline, interaction, status and text colors. Each status has a written label. |

**Palette.** Cool paper `#F8FAFC` and white separate work surfaces. Slate `#0F172A` and `#475569` carry the text. Blueprint blue `#1D4ED8` marks primary actions and the revised material. The dark section view isolates the blue layer against pale concrete. Reserve red, amber and green for conflicts, review and verification. Geist guides the reading order. JetBrains Mono with tabular figures aligns technical data.

### Motion and accessibility

- [SiteHero](../apps/web/components/site-hero.tsx) uses [GSAP ScrollTrigger](https://gsap.com/docs/v3/Plugins/ScrollTrigger/) with a CSS sticky scene. Scroll is native and reversible. The first 30% identifies scope, the next 45% explains the revision and the last 25% shows the net change. Independent layers cover guides, shadows, foundations, slab, superstructure, dimensions and the result.
- An extra render of the uncovered slab removes the column shadows as the frame moves. Later transitions reveal the delivery cards and wipe from drawing to site. Keep quantities still while the user reads them.
- [GSAP matchMedia](https://gsap.com/docs/v3/GSAP/gsap.matchMedia()/) scopes animation cleanup. Reduced motion and windows shorter than 690 px use a compact scene. A keyboard skip link and the standalone tool give direct access. Follow [WCAG guidance for interaction-triggered motion](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html).
- [SlabModel](../apps/web/components/slab-model.tsx) projects a three-dimensional section with a Three.js orthographic camera onto SVG. Its depth is exaggerated for legibility. Rendering uses floating point only for display geometry. All bid quantities come from Python Decimal.

### Component system

The repository contains 61 shadcn UI modules, the mobile hook, Aceternity Bento Grid and Magic UI Scroll Progress. Import individual controls from `@/components/ui`. Use the shared button, card, sheet, menu, tooltip, tabs, toggle group, switch, slider, form controls, skeletons, progress, keyboard hints and Sonner notifications. Keep thin wrappers for project behavior. Custom work covers the illustrations, motion, layout and engineering content.

Use `npx shadcn add --all --dry-run` to inspect the registry against [components.json](../components.json). Review focused updates with `npx shadcn add button --diff` before accepting changes. Keep the existing button variants, accessible slider names and `@/lib/utils` import. Never overwrite the shared components wholesale. Unused registry components stay available for future work without importing them into the landing page.

### Rebuilding the visual assets

Committed WebP and SVG assets in `public/model` serve directly. No Blender installation is needed for Next.js or Vercel. To change the geometric model, use Blender 4.3 with Cycles and the project's Node dependencies. Run from the repository root.

```bash
mkdir -p ../studio
CM_RES=1480 CM_SAMPLES=22 blender -b -t 2 -P scripts/studio/model.py
node scripts/studio/export.mjs
```

The Blender script creates meshes, reinforcements, lighting and the shared camera. `CM_RENDER_DIR` overrides the intermediate directory for both commands. `CM_LAYERS` can select a comma-separated subset of `base,dock,frame,uncovered` for subsequent renders. Keep all four PNGs for export. The exporter uses Sharp and copies the matching SVG projections. Review layer alignment in both modes after each camera change.

### Acceptance checks

Follow the [developer setup](../README.md#developer-checks). Start the lightweight demo API and Next server in independent terminals. With synthetic fixtures and Chromium installed, run the following from the project root.

```bash
mkdir -p /tmp/cm-review/{story,public,bid}
CM_CAPTURE=/tmp/cm-review/story .venv/bin/python tests/studio.py
CM_CAPTURE=/tmp/cm-review/public .venv/bin/python tests/landing.py
CM_CAPTURE=/tmp/cm-review/bid/ .venv/bin/python tests/workflow.py
```

Inspect at 1440×900, 768×1024 and 375×812. Check reverse scrolling, both view buttons, keyboard rotation, reduced motion, legible sheet references and unobstructed exports. Verify a negative change and the CSV independently. Confirm that the QA route still requires the engineer and that revoking a link blocks executive access.

## Product opportunities for validation

These are proposed follow-ups. No delivery date or customer impact is implied.

| Priority | Problem and smallest useful experiment | Acceptance test |
|---|---|---|
| 1 · Addendum acknowledgments | An estimator needs to know who reconciled each revised scope before bid close. Link the two cited pages to one impact, owner, deadline and approval history. | A late revision reopens the affected scope. The readiness bar identifies the missing acknowledgment. No change can be silently marked reviewed. |
| 2 · Workbook mapping drift | A contractor inserts a row between bids. Compare sheet names, formulas, nearby labels and named ranges against the last accepted template before writing. | A shifted input pauses compilation and shows both labels. An engineer must approve a remap. Every original formula survives. |
| 3 · GC clarification register | Tie one numbered RFI to the approved assumption, GC reply, affected sheets and proposal wording. Start with manual reply entry. | An unresolved answer stays visible at release. A revised answer creates a new review event. No outbound message goes out automatically. |
| 4 · Calibrated revision comparison | Compare signed Revu exports using shared grid references and highlight changed marks on a read-only sheet. | Refuse comparisons when grids or calibration disagree. Trace every delta to both exported marks and their sheet revisions. |
| 5 · Bid versus pour review | Let a contractor import actual volume by placement and explain differences from approved quantities. | Keep estimate, approved changes, waste and actuals separate. Tenant-owned history stays private and never changes a signed bid. |

Start with the first two experiments. In a pilot, measure time from addendum receipt to acknowledgment, reopened findings per release and stale workbook mappings caught before compilation. Collect counts with consent. Exclude filenames, client names, document text and private links from analytics.
