# Senior civil QA operating procedure

## Accept the assignment

Open the correct contractor organization and check the GC, project, bid time, time zone and RFI cutoff. Work from the displayed US deadline, including daylight saving time. Record the handoff time in IST separately. If the remaining time is under 12 hours, notify the lead and agree a review cutoff before continuing. Keep plans on the approved device and storage only.

Inventory every drawing, spec volume and numbered addendum against the invitation. Check page counts, issue dates and superseded sheets. Pause when a file is missing, unreadable, protected or from a different bid. Request a searchable manual when citations cannot be grounded. Do not close risks simply to complete a checklist.

## Calibrate and measure in Revu

1. Open the original sheet in Revu. Identify a printed structural grid dimension with unambiguous endpoints. A page fitted to paper can change the scale. Never trust a print label or a previous sheet's scale alone.
2. Use Revu's calibration tool between grid intersections and enter the exact known feet and inches. Test an independent dimension at right angles. Recheck viewports, enlarged details and every revised page separately. Stop on a discrepancy and obtain clarification.
3. In Sheets verify sheet number, title, scope, revision and printed scale. Record the grid and measured result in the note. Mark scale calibrated only after the independent check. Exclude an irrelevant sheet intentionally. Every measurement must reference an in-scope sheet.
4. Check footing, pier, grade beam, slab and wall schedules against their crops and plans. Record the unique mark, shape, dimensions and reinforcement. Correct a transcription before verifying the row. A round pier uses width for diameter. Check the resulting unit CY and SFCA.

## Tool Chest and export

Use [the canonical reference](../public/div03_taxonomy.json). Give each element family a consistent color and show the legend on the marked plan. Keep the original PDF and preserve editable Revu markups. Use the printed sheet number in Sheet or Page Label.

| Revu Subject | Unit | Required source |
|---|---|---|
| DIV03 &#124; SOG &#124; 6IN | SF | Slab extent and thickness |
| DIV03 &#124; WF &#124; WF-1 | LF | Continuous footing schedule |
| DIV03 &#124; SF &#124; F-1 | EA | Isolated spread footing mark |
| DIV03 &#124; WALL &#124; 12IN &#124; H10FT | LF | Thickness and height |
| DIV03 &#124; PIER &#124; P-1 | EA | Pier schedule |
| DIV03 &#124; GRADE_BEAM &#124; GB-1 | LF | Beam schedule |
| DIV03 &#124; CURB &#124; 6X18 | LF | Width and depth in inches |
| DIV03 &#124; EDGE_FORM &#124; 6IN | LF | Slab perimeter |
| DIV03 &#124; REBAR &#124; #5 | LF | ASTM size and bar run |

Export UTF-8 CSV with Subject, Measurement, Unit, Sheet, Thickness and Bar, or equivalent XFDF annotation fields. Compare counts against the Markups List. Set waste and lap to zero if the measured inputs already include them. Review every warning. SOG outside 3.5–18 inches, walls above 30 feet and supplied steel outside 30–300 lb/CY require investigation. Treat a missing reference or nonpositive quantity as a stop condition.

## Margin Shield and revision control

Press Ctrl+K or Cmd+K for project search. Inside a bid also search by sheet, CSI section or tab. In Margin Shield use J and K between findings, Enter for the source page, A to approve and D to dismiss. Shortcuts pause inside form fields and dialogs.

Check each verbatim quote, physical page, sheet or section and the actual applicability. Compare structural notes with Division 03. Check commercial conditions in Divisions 00 and 01, concrete interfaces in 07 and 31 and all addenda in order. For a conflict confirm both sources. Edit and reverify incorrect citations. Document exclusions and the GC decision needed. Dismiss only irrelevant or superseded findings with a review record. A verified quote can still support an incorrect interpretation.

Import the full original measurement set first under Rev 0. For each subsequent addendum select its PDF in Measurement revision and upload the full revised export. Compare the before and after evidence with the plan. Positive and negative quantities are cumulative against Rev 0. Replacing Rev 0 clears previous comparisons. Do not import incremental differences as a full export. Resolve suspected price impacts with the estimator. The platform supplies no dollar rates.

## Compile and sign

Check **Excel dry-run** on the correct template. Compare sheet, cell, previous value and proposed quantity for every mapping. Correct blocked cells, missing sheets, duplicates and existing errors in a copy authorized by the estimator. Open the compiled copy in Excel, perform a full recalculation and compare formula addresses and downstream totals. Check the two CM audit tabs. Use **Generate Pre-Bid RFI Pack** in Margin Shield or Bluebeam & Excel. Review the numbered email and PDF for exact citations and clear requests. Clients can also use **Copy Pre-Bid RFI** on each released finding. Copying never sends email. The one-page report refuses excess content rather than silently dropping findings. Consolidate related items with their evidence intact and escalate if the content cannot fit.

Only the named QA engineer may release the bid. Confirm all eight items.

- [ ] Scale was calibrated on every measured sheet.
- [ ] Units and all conversions are imperial.
- [ ] Structural notes and Division 03 have been reconciled.
- [ ] All numbered addenda are reconciled.
- [ ] Schedules match the plans.
- [ ] Color-coded PDF measurements can be traced.
- [ ] Client Excel formulas remain intact after recalculation.
- [ ] Exclusions and RFIs have been reviewed.

Enter a reference such as `S1.01 Grid A-B = 28'-0"`. Sign under your own account. Verify the portal ZIP, signed report and notification. A released bid is sealed. For a late revision create a clearly labeled replacement package and tell the estimator which delivery governs.

## Shadow audits and proposal wording

Verify the signed mutual NDA and confirm scope before clearing the intake hold. In Margin Shield, edit a conflict, Division 01 trap or exclusion to add proposal wording. Saving resets approval. Confirm the proposed basis with the estimator, then recheck its source pages. Open the RFI pack and inspect **Bid Proposal Exclusions & Qualifications** before signing. If a qualification would make the report illegible, consolidate the wording and compile again. Never add guessed rates or quantities.
