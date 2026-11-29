# Compass7: Student Timetable Generator

Last updated: 2026-11-29
Project stage: All ten Grade 11 IB homerooms are implemented and verified locally,
including the Pages build. The grade-wide update has not been published.

## 1. Purpose

Create Compass7, an online tool used in a web browser, that turns a student's IBDP
course selections and their homeroom's general timetable into a personalized
timetable that can be viewed and exported.

The tool personalizes an existing school timetable; it does not initially
allocate teachers, rooms, or lesson times or generate a new school-wide schedule.

## 2. Confirmed requirements

| ID | Requirement |
| --- | --- |
| R01 | Serve IBDP students in Grade 11 and Grade 12. |
| R02 | Accept six IBDP subject selections, with a level specified for each subject. |
| R03 | Use the general timetable belonging to the student's homeroom. |
| R04 | Preserve national/non-IBDP courses requiring attendance by the entire homeroom, regardless of the student's IBDP selections. |
| R05 | Resolve IBDP blocks into the lessons relevant to the student's selected subjects and levels. |
| R06 | Display the resulting personalized timetable in a web browser. |
| R07 | Support exporting the timetable as an image. |
| R08 | Support exporting the timetable for use in Apple Calendar. |
| R09 | Support exporting the timetable as an Excel spreadsheet. |
| R10 | Allow only one subject from each of the six groups shown in the supplied image. |
| R11 | Support Grade 11 IB Classes 1–10 using each class's own workbook section. Exclude AL and OSSD. |
| R12 | Show national Physics/Chemistry/Biology together as a compulsory block, as confirmed for this prototype. |
| R13 | Show all potential TOK periods and assign attendance only after the student explicitly confirms a period. |
| R14 | Require at least 3 and at most 4 HL subjects among the six selected subjects (3 HL + 3 SL or 4 HL + 2 SL). |
| R15 | Validate as selections change and show whether export is ready. This replaces the earlier explicit Generate button. |
| R16 | Remove visible source entries and provenance details from the student interface and exported timetables; retain the underlying data internally. |
| R17 | Periods previously labelled "No source entry" are confirmed empty classes and must be left blank. |
| R18 | Name the tool Compass7, but display only the supplied compass image and adjacent 7 in the logo, without an extra Compass7 wordmark. |
| R19 | On opening, ask for grade (10–12) and class (1–10). Enable all ten IB classes in Grade 11 only. |
| R20 | Simplify the interface and combine matching double lessons into one larger timetable block. |
| R21 | Let students confirm and remove TOK periods; require exactly two confirmed TOK classes per week before any export. |
| R22 | Keep TOK as individual periods, never double blocks. Show overlapping potential TOK options but prevent confirmation until their lesson clash is resolved. |
| R23 | In final exports, every day-cell without a scheduled lesson must be blank, including unmatched electives, unconfirmed TOK, and lunch cells. Retain the day, period, and time headings. |
| R24 | Save project progress in `Ee3nn/Compass7` and host on GitHub Pages. The user approved all ten Grade 11 IB schedules for the public build; exclude other programs, grades and the all-school workbook. |
| R25 | Always show national lessons and all potential TOK periods on the live timetable. Add, replace or remove subject periods immediately. This supersedes the earlier blank subject-only draft. |
| R26 | Assign distinct default class colors, allow per-class customization in the preview, PNG and Excel, and remember colors in the same browser. |
| R27 | Flag simultaneous assigned lessons with a warning icon and red edges. If a new subject clashes with a confirmed TOK, keep both visible and block export until the student resolves it. |

### Supplied sources and follow-up decisions (2026-11-10)

- The user supplied the local-only `2026FirstSemesterTimeTable.xls`
  and a subject-group image. The workbook contains IB11.8 in Excel rows 266–283.
- The six visible image columns define the selection groups. Descriptive group
  headings in the UI are explanatory labels; the image's column headers were cropped.
- The green-highlighted example is LL SL, EB HL, ESS SL1 (G3), PHY SL1,
  MATH AA HL, and CS HL2.
- The user confirmed the grouped national-science and unassigned-TOK behavior above.
- The user will provide missing timetable information. Group 6 ECO SL2 and GEO
  SL2 appear in the image but have no matching IB11.8 workbook entries. The
  prototype displays them as unavailable pending that information; their periods
  are not inferred from HL courses.
- The user supplied a compass image for Compass7 branding. An unchanged copy is
  stored at [web/compass.png](web/compass.png); the adjacent 7 is rendered by the UI.
- For the redesign, the user clarified that TOK does not have double classes and
  confirmed that a potential TOK period overlapping a selected lesson cannot be
  confirmed. Each marked period remains an individual choice.

### School timetable model

- Each homeroom has a general timetable.
- That timetable contains both compulsory homeroom-wide courses and IBDP blocks.
- An IBDP block can contain multiple subject-and-level options.
- Example: Monday, period 1 may offer Mathematics AA HL and Mathematics AA SL.
  A student selecting Mathematics AA HL should see the HL lesson, not the SL
  lesson, while retaining all compulsory homeroom-wide courses.
- Subject and level must be matched together; matching only the subject name is
  insufficient.

### Levels and sections

The supplied image specifies HL or SL per course, including some combined-level
classes. The user confirmed that exactly 3 or 4 of the six subjects must be HL.
This is enforced in the browser feedback and server generation/export validation.
Any additional school-specific selection rules remain unconfirmed.

The workbook contains two Math AA SL sections, MAA S1 and MAA S2. They are
presented separately rather than merged into one schedule. The student's correct
section assignment still needs school confirmation. S1 can clash with Language A.

## 3. Proposed user flow

The implemented multi-homeroom flow is:

1. Select grade and class on the entry screen, then Continue. All requested
   options are listed, but only Grade 11 IB Classes 1–10 are enabled. The server
   also rejects unsupported grade/class combinations.
2. Start with national lessons and all potential TOK periods. Select one subject
   per group, or load the example; selected subjects appear immediately.
3. Review the live HL/SL count and clash indicators. No Generate click is required.
4. Optionally customize class colors; they apply to the grid, PNG and spreadsheet.
5. Confirm exactly two non-clashing TOK periods. Remove a confirmed period to
   replace it; a third choice is disabled while two are confirmed.
6. Export once both TOK periods are confirmed and lesson clashes are resolved.
   Calendar export also requires date, timezone, and weekly-pattern confirmation.

Reloading starts at grade/class selection. Reset and change-class clear the choices,
but subject edits preserve confirmed TOK, even when they create a visible clash.
Only class color preferences are saved in local storage.

How the school's course catalog and general timetables are entered, imported,
maintained, and published for a production service remains undecided.

## 4. Proposed data requirements

The implementation will need to represent:

- Grade and homeroom.
- Available subject-and-level combinations.
- Student course selections; storing a student's identity is not currently required.
- Teaching days, period order, and period start/end times.
- General timetable entries, including whether attendance is compulsory for the
  homeroom or conditional on an IBDP course selection.
- The options offered within each IBDP block.
- Calendar date range, timezone, and repetition pattern for calendar exports.
- Confirmed TOK period IDs, validated against actual potential TOK entries.
- A shared double-lesson representation used by the preview and all exports.
- Teacher and room information only if available and requested.

The prototype uses ten [homeroom snapshots](data/) reproducibly extracted by
[import_timetable.py](import_timetable.py). Each stores 60 weekly slots, original
labels, source rows/columns, and the original workbook's SHA-256 hash.
Subject aliases are explicit in [timetable.py](timetable.py).
The original workbook is unchanged and is not publicly served.
Internal provenance is retained for validation, but per-cell source entries,
selection alias hints, row references, and export source metadata are no longer
shown to students.

Selections are held in browser memory. Pages renders the week from a compact slot
index shared with the Python generator. Only spreadsheet/calendar exports load Python in a worker, without
accounts, student identities or a database.
Production storage and maintenance remain undecided. The raw 60-slot timetable is
retained for matching and period counts; merged display blocks do not change it.

## 5. Generation and validation

Required behavior derived from the confirmed requirements:

- Include every compulsory homeroom-wide entry.
- Include every scheduled occurrence matching a selected subject and level.
- Exclude unselected alternatives from IBDP blocks.
- Preserve the general timetable's days and period positions.
- Refresh the whole timetable and recompute export access on every change; never
  silently remove confirmed TOK or hide an assigned clash.
- Keep the preview and all exports consistent.

Implemented prototype safeguards (school policy beyond the confirmed requirements
still requires review):

- Explain incomplete, duplicate, or unavailable course selections.
- Report missing or invalid timetable data instead of silently omitting lessons.
- Detect when multiple selected courses occupy the same block; do not silently
  choose one or present the result as conflict-free.
- Flag a selected course that has no matching lesson in the supplied timetable.
- Decide how to display blocks with no matching course. Whether these are free
  periods, study periods, or invalid selections requires school confirmation.
- Do not replace compulsory lessons with IBDP lessons if source data overlaps;
  report the conflict for correction.

The prototype requires six distinct subjects, interpreting the original
"six subjects" requirement to exclude selecting the same subject in two groups.
Clashes are displayed with all conflicting lessons and block exports.
Repeated rows with the same course label are counted once per period.
Combined HS entries apply to both levels; HL-only extensions apply only to HL.
The user confirmed that slots previously labelled "No source entry" are empty
classes. They are now blank in the browser, PNG, and Excel, with no calendar events.
In the interactive preview, unmatched electives still say "No selected lesson"
and need confirmation. Lunch labels remain visible there, and potential TOK
periods use the confirmation controls described below. In exports, all day-cells
without scheduled lessons are blank, not just initially empty workbook cells.
Blank Meeting cells are not invented as compulsory events.

### Double lessons

The implementation combines identical, non-conflicting lessons in consecutive
teaching periods of the same day into pairs. It does not combine empty cells,
different lessons, lunch boundaries, or TOK periods. A larger run is represented
as pairs plus any remaining single period. This is the prototype's interpretation
of double lessons; the original period order and times remain unchanged.

One shared block representation drives HTML row spans, tall PNG cells, Excel
merged cells, and calendar event boundaries. A merged calendar lesson runs from
the first period's start to the second period's end, including the short
inter-period break. Counts continue to measure individual teaching periods.

### TOK confirmation

- At most one TOK class is allowed per weekday. Confirming one period disables
  the other choices on that day; removing it restores otherwise eligible choices.
  Generation and all export requests reject two TOK periods on the same day.
- Every potential TOK period remains marked, including periods inside merged
  subject blocks. Options overlapping an IB or compulsory lesson are disabled.
- Confirming a period adds a TOK lesson; Remove restores the potential option.
- A weekly timetable must have exactly two confirmed TOK periods on different days before
  PNG, XLSX, or ICS export. The server enforces the rule for all formats, including
  the PNG preparation endpoint; it is not merely a disabled-button rule.
- Invalid period IDs, duplicate choices, more than two choices, and overlapping
  choices produce explicit errors rather than silently dropping selections.
- Confirmed TOK appears in all exports. Unconfirmed candidate buttons are only
  shown in the interactive preview, not exported as attendance assignments.
- Student confirmation does not imply school approval; the timetable remains
  provisional pending school verification of sections and TOK choices.

Exactly 3 or 4 HL subjects are required. Once six subjects are selected, an invalid
HL count is highlighted with the current count and instructions to re-choose.
There is no Generate button. Invalid distributions are also rejected by the server,
including direct spreadsheet/calendar export requests.

Export readiness updates automatically. A warning icon, red cell edges and a
list of affected periods identify clashes. Potential, unconfirmed TOK is not
counted as attendance. Confirmed TOK remains removable even if a later subject
overlaps it. Compulsory sciences remain one grouped homeroom class.

## 6. Export requirements

| Output | Confirmed goal | Implemented prototype format and details |
| --- | --- | --- |
| Image | Save the timetable as a photo/image | PNG with the compass-plus-7 logo, complete week, merged double-lesson cells, two confirmed TOK periods, and a provisional notice. All day-cells without lessons are blank. Generated and visually checked in the browser. |
| Apple Calendar | Use the timetable in Apple Calendar | `.ics` containing explicit UTC events over an inclusive user-entered range of up to 367 days, with IANA timezone conversion and date exclusions. Double lessons become single longer events; confirmed TOK remains two separate weekly events. No speculative TOK, blank slots, or lunch events. Native Apple Calendar import is not yet verified. |
| Excel | Open the timetable as an Excel spreadsheet | `.xlsx` containing lesson data, merged double-lesson cells, two confirmed TOK periods, and blank day-cells wherever no lesson is scheduled, without source metadata. ZIP/XML, merges, and cell values tested; native Excel opening is not yet verified. |

These are prototype implementation choices, not a confirmed final export design.
Calendar generation assumes the supplied Monday–Friday pattern repeats throughout
the chosen dates; the user must explicitly confirm that assumption. Asia/Shanghai
is a visible editable default, not a confirmed school timezone. Term dates and
holidays are not invented. Additional formats and direct calendar synchronization
are not implemented.

## 7. Acceptance criteria

AC01–AC08 are implemented and covered by automated and/or browser checks for
IB11.8, subject to the source-data limitations described above. AC09 and AC10
have generated-file validation but remain pending native application verification.

- **AC01:** A student can specify six subjects, each with its selected level.
- **AC02:** Generation uses that student's homeroom timetable.
- **AC03:** All compulsory homeroom courses appear regardless of course selections.
- **AC04:** In a block offering Mathematics AA HL and Mathematics AA SL, selecting
  HL displays only HL; selecting SL displays only SL.
- **AC05:** Repeated lessons for a selected course all appear in their original slots.
- **AC06:** Changing a selection immediately updates the grid and export eligibility;
  homeroom and TOK remain visible with no separate generation step.
- **AC07:** Invalid or conflicting input produces an actionable message rather
  than a misleading, apparently complete timetable.
- **AC08:** The exported image contains the complete, readable personalized timetable.
- **AC09:** The calendar export imports into Apple Calendar with correct lesson
  dates, times, timezone, and agreed recurrence boundaries.
- **AC10:** The spreadsheet opens in Excel and contains the same lesson information
  as the preview.
- **AC11:** Of six selected subjects, 3 or 4 HL subjects are accepted; 0, 1, 2,
  5, or 6 HL subjects are rejected by generation and export endpoints.
- **AC12:** Show Ready to export only for six valid selections and two TOK on
  different days with no clashes. Invalid counts display corrective instructions.
- **AC13:** Source-entry details are absent from the student UI and exports;
  previously "No source entry" slots are blank, without removing any lessons,
  lunch labels, or interactive potential TOK choices.
- **AC14:** A new page presents grade/class selection, lists all requested values,
  and permits all ten Grade 11 IB homerooms. Unsupported combinations fail server validation.
- **AC15:** The Compass7 name and supplied compass-plus-7 brand mark appear in the UI;
  the PNG also includes the brand mark.
- **AC16:** Matching double lessons share one block across HTML, PNG, XLSX, and ICS,
  without changing raw periods, lesson counts, or merging TOK.
- **AC17:** All potential TOK periods are shown; overlapping periods cannot be
  confirmed. Confirm/remove actions update the preview and exports.
- **AC18:** Zero, one, three, duplicate, invalid, or clashing TOK selections cannot
  pass export validation. Exactly two valid periods unlock all formats; removing
  one locks exports again. Subject/class changes clear stale confirmations.

## 8. Decisions needed before implementation

1. Missing Group 6 ECO SL2 and GEO SL2 timetable data, which the user will supply.
2. Section assignments (especially Math AA SL) and any school-specific selection
   restrictions beyond the confirmed 3–4 HL requirement.
3. Whether courses can be shared across homerooms or grades.
4. Who maintains the source timetable and whether entry is manual, imported, or both.
5. Whether the supplied Monday–Friday, 10-period pattern repeats unchanged or
   uses a multi-week/day cycle. The supplied period times are extracted,
   including P5 at 11:05–11:55 and afternoon times normalized to 24-hour notation.
6. School verification of student-confirmed TOK times and the meaning of unmatched elective slots; any
   additional activities such as CAS not identified in the source.
7. School timezone, term dates, holidays, and timetable changes during a term.
8. Whether students need saved selections, accounts, or only a one-off generator.
9. Required device support, interface language(s), and visual/export preferences.
10. Hosting is GitHub Pages in the user's `Ee3nn/Compass7` repository. Ongoing
    schedule maintenance remains outstanding.

## 9. Current scope and implementation status

- Implemented a responsive browser UI, local Python HTTP server, source-backed
  generator, six-group validation, internal source validation, and PNG/XLSX/ICS generation.
- Added Compass7 branding, a class-first entry screen, a simpler full-width
  timetable, shared double-lesson grouping, and interactive two-period TOK confirmation.
- Each Grade 11 IB homeroom has its own source-backed catalog and six-group availability.
  Selecting a different class clears subject/TOK choices and loads that class's colors.
  Exports identify the selected homeroom in the file name, PNG heading, worksheet,
  calendar name and event identity. No other grades or programs are included.
- The primary deployment is a static Pages build with relative assets, self-hosted
  Pyodide loaded only for spreadsheet/calendar export, and bundled IANA timezone data. GitHub Actions
  tests and builds `main`, uploading only the allowlisted site output. The original
  workbook stays local. A loopback server and optional WSGI package are retained.
- The initial release (`eb7b867`) deployed successfully at `https://ee3nn.github.io/Compass7/`.
  Live-preview release `30cee90` has also deployed. Verified that the public site
  previews LL SL after one selection and generates the six-subject example.
- Pages validation: all 33 tests passed locally. A clean copy of the staged project
  also built successfully with 32 passes and only the private workbook comparison skipped.
- Live-preview validation: 33 Python tests and two JavaScript tests passed. Browser
  checks covered the empty grid, section changes, invalid HL counts, Generate, TOK
  and all three export formats. No Python worker started before the first Excel export.
- [README.md](README.md) documents startup, source rebuilding, tests, and limits.
- Runtime dependencies are recorded in [requirements.txt](requirements.txt);
  Node.js is not required.
- School-wide scheduling optimization, account synchronization, and additional
  export formats are outside the confirmed scope.

### Validation completed on 2026-11-10

- Initial prototype validation: **21 tests passed**.
- The extracted 60-slot JSON exactly matches the original workbook. All 49
  available options (including separate Math AA SL sections) were checked
  against their exact source occurrences.
- The highlighted example yields **30 IB periods + 10 compulsory homeroom
  periods**, 3 HL / 3 SL, and no clashes.
- Tests cover compulsory sciences and other national lessons, repeated source
  rows, unavailable/invalid selections, duplicate subjects, section conflicts,
  combined-level classes, TOK omission, and blank slots.
- XLSX cell content matches all 60 preview cells. Calendar tests cover exact
  event counts/times, exclusions, bounded repetitions, stable unique IDs,
  UTF-8 line folding, invalid input, and daylight-saving timezone conversion.
- Browser checks exercised example loading, SL substitution, four Math AA S1
  clashes, duplicate rejection, reset, failed-request recovery, export actions,
  and calendar confirmation/date validation.
- A mobile-width page overflow was found and fixed. At a 390 CSS-pixel viewport,
  the page fits while the timetable scrolls within its own container.
- PNG output was decoded and visually inspected at 1640 × 1427 pixels for the
  example, including all five days, all periods, and footer notices.
- The integrated browser prepared all three export blobs, but its download-event
  automation did not report a completed disk save. End-user save-dialog behavior
  remains unverified, as do native Excel opening and Apple Calendar import.
- No attendance-approved completeness claim is made while TOK, missing courses,
  section assignments, and calendar rules remain unresolved.

### HL validation and feedback follow-up (2026-11-10)

- `python -m unittest discover -s tests -q`: **23 tests passed**, retaining
  source/export coverage and adding all seven HL-count cases (0–6).
- Direct HTTP generation, XLSX, and ICS requests reject every invalid HL count.
- Browser checks verified explicit-click generation, successful 3-HL and 4-HL
  selections, corrective messages for 2-HL and 5-HL selections, and stale
  preview/success/export invalidation after edits.
- Existing clashes still block success and exports even when the HL count is valid.
- Verified the success banner/reveal and preview-highlight animation styles,
  visually inspected the checkmark message, and confirmed both animations are
  disabled under reduced-motion preferences.
- Mobile layout still fits a 390 CSS-pixel viewport. Restarted and verified the
  local server with the updated validation.

### Simplified timetable display follow-up (2026-11-10)

- Removed per-cell source-entry expanders, selection source aliases, audit
  references, and source metadata from PNG/XLSX/ICS exports. Subject lesson counts
  remain available; the original workbook and extracted data remain intact.
- `python -m unittest discover -s tests -q`: **24 tests passed**, including blank
  period handling, spreadsheet cell consistency, removed export metadata, and all
  existing HL, conflict, lesson, and calendar tests.
- Browser verification found all **9** previously "No source entry" slots truly
  empty, no source-detail elements, and no placeholder/source-footer text in PNG
  drawing output. The example still has 30 IB periods, 10 homeroom periods, and
  all 10 possible TOK notices.
- Restarted and verified the local prototype. Native export compatibility and
  previously documented missing-course/TOK limitations remain unchanged.

### Compass7 redesign and TOK follow-up (2026-11-10)

- `python -m unittest discover -s tests -q`: **32 tests passed**.
- Tests cover all 49 available course options, preservation of every raw slot
  while merging, exact double-lesson ranges, separate TOK periods, confirmation
  and removal, overlaps, invalid IDs, duplicates, quota enforcement, and changed
  subject revalidation.
- Direct PNG-preparation/XLSX/ICS requests reject zero/one/invalid/overlapping TOK
  choices and unsupported class selections. Existing HL, compulsory lesson, blank
  period, timezone, holiday, and invalid-input tests still pass.
- The example still has 30 IB periods and 10 compulsory periods. Its 10 TOK
  candidates remain visible (6 overlap lessons); confirming Monday P5 and P7
  adds 2 TOK periods. Six double lessons produce 36 weekly calendar events from
  42 occupied original teaching periods. XLSX merge ranges and both TOK cells match.
- Browser checks verified entry gating, loaded compass image, explicit generation,
  six HTML double cells, all ten TOK controls, confirm/remove behavior, third-choice
  blocking, export gating, same-subject regeneration, subject/class resets, and
  explicit failed-request recovery.
- Keyboard activation retains focus on the TOK control after an update. Entry and
  timetable layouts fit a 390 CSS-pixel viewport; the table scrolls within its container.
- PNG decoded at 1640 × 1510 pixels and was visually checked: compass-plus-7 branding,
  all five days, six double cells, exactly two TOK labels, and no unconfirmed TOK
  attendance labels. The asset's hash matches the original attachment.
- Browser actions prepared PNG, XLSX, and ICS downloads. Completed disk saves and
  native Excel/Apple Calendar compatibility remain unverified, as previously noted.

### Logo and final-export cleanup (2026-11-10)

- Removed the duplicate Compass7 wordmark from the header logo and PNG title.
  The compass image and adjacent 7 remain; the product name is unchanged.
- PNG and Excel now leave all lesson-free day-cells blank, including unmatched
  elective, unconfirmed TOK, and lunch cells. Calendar already omitted those
  events. Day/period/time headings and interactive preview hints remain.
- `python -m unittest discover -s tests -q`: **32 tests passed**, with strengthened
  assertions for blank export cells and preserved lunch row headings.
- Browser verification confirmed the header brand contains only the image and 7.
  PNG drawing checks found all 18 lesson-free cells in the example contain no
  text, no "No selected lesson" labels, exactly one Lunch heading, and both
  confirmed TOK labels. The local server was restarted and verified.

## 10. Living-document maintenance

This file is the project's requirements source of truth. Project-level assistant
instructions in [AGENTS.md](AGENTS.md) require it to be reviewed and updated after
each future project task, including requirement decisions, implementation,
validation, and changes in scope.

Keep confirmed requirements, proposals, unresolved questions, implementation
status, and verified results distinct. Record substantive changes below; for a
task with no requirement change, record a brief outcome without inventing one.
Do not log every individual file read or tool call.

This is assistant-guided maintenance, not a background automation. Markdown
cannot update itself, and edits made outside an assistant that follows the
project instructions will require a later synchronization.

## 11. Change history

| Date | Action | Outcome |
| --- | --- | --- |
| 2026-11-05 | Initial requirements capture | Documented the requested generator and exports, identified open decisions, and added project instructions for future maintenance. No application implementation or testing performed. |
| 2026-11-10 | Built and tested the IB11.8 browser prototype | Extracted the supplied workbook, transcribed six course groups, recorded user decisions for national sciences/TOK and pending missing data, implemented generation and three export formats, and passed 21 automated tests plus browser checks. Native application imports and completed disk downloads remain unverified. |
| 2026-11-10 | Enforced 3–4 HL subjects and added generation feedback | Confirmed the HL quota, switched to explicit Generate clicks, added animated accessible success/corrective feedback, and enforced the rule for generation and exports. All 23 tests and targeted browser checks passed; existing source and native-export limitations remain. |
| 2026-11-10 | Removed visible source details and blanked empty classes | Confirmed the meaning of "No source entry", removed source/provenance displays and export metadata, and left empty classes blank while retaining lessons, lunch, and TOK notices. All 24 tests and targeted browser/PNG checks passed. |
| 2026-11-10 | Redesigned Compass7 and added TOK confirmation | Applied supplied compass branding, class-first entry, simpler UI, and shared double-lesson blocks. Added confirm/remove controls and server-enforced exactly-two-TOK export gating, with overlapping options blocked. All 32 tests and targeted browser, keyboard, mobile, and export checks passed; native export limitations remain. |
| 2026-11-10 | Simplified logo and blanked all lesson-free export cells | Kept only the compass-plus-7 logo and removed duplicate wordmark text. PNG/Excel now leave every cell without a scheduled lesson blank while retaining headings. All 32 tests and targeted browser/PNG checks passed. |
| 2026-11-28 | Started temporary local preview | Verified that the Compass7 home page returned HTTP 200 at `http://127.0.0.1:8000/`. No feature or requirement changes. |
| 2026-11-28 | Limited TOK to one class per day | The two weekly TOK classes must be on different days. Confirming a period disables alternatives that day; removing it restores eligible choices. Verified in the local browser; all 14 targeted TOK and export tests passed. |
| 2026-11-28 | Prepared persistent public hosting | User approved sharing IB11.8 via a site under their own account. Added a managed WSGI entry point, deployment ZIP excluding the all-school workbook, and hosting instructions. Seven HTTP tests passed and the extracted ZIP was smoke-tested locally. No hosting account, upload, or public URL was created. |
| 2026-11-28 | Prepared the first Git checkpoint and GitHub Pages build | Chose `Ee3nn/Compass7` and Pages rather than a separate Python host. Verified the example at `/Compass7/`, six merged lessons, same-day TOK rejection, a 1640 × 1510 PNG, XLSX bytes, and a 72-event calendar spanning a DST change. The repository excludes the all-school workbook. Public deployment awaits an account with write access. |
| 2026-11-28 | Added a live subject-only grid and removed Python startup from Generate | Confirmed the grid stays empty until subjects are chosen; homeroom lessons and TOK appear on Generate. Browser checks verified blank, select, replace, clear, and example states. First example generation displayed in about 40 ms on local Pages testing, with no Python worker. Initial release is online; this update is local. |
| 2026-11-28 | Investigated blank preview and disabled generation | Public release `30cee90` shows four LL SL periods and generates the highlighted example. The user confirmed the preview works in a fresh Chrome window. Added cache-versioned preview script/catalog URLs and an actionable startup error for outdated files; these safeguards have not been deployed. |
| 2026-11-28 | Replaced Generate with a live, color-coded timetable | National lessons and TOK options appear from the start. Edits preserve confirmed TOK, show both assigned classes and red warning edges on overlap, and gate export automatically. Preview, PNG and Excel support per-class colors saved in the browser. Locally passed 34 Python and 3 JS tests and checked the workflow in a Pages-build browser. This redesign has not been published. |
| 2026-11-28 | Clarified color picker location | In **Your week**, expand **Customize class colors** and click the swatch next to the class. Select an IB subject first to show its swatch. No behavior changes. |
| 2026-11-29 | Expanded Compass7 to all ten Grade 11 IB homerooms | User approved IB11.1–IB11.10 for the public build and excluded AL/OSSD. All 600 slots matched workbook rows 140–319. Verified per-room availability, TOK, class switching, and export identity. All 35 Python and 3 JS tests passed; the Pages browser reached export readiness in every class. Both hosting packages exclude the all-school workbook. Not deployed. |
