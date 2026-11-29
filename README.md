# Compass7: Grade 11 IB timetable generator

A browser timetable generator for **Grade 11 IB Classes 1–10**, using the supplied first-semester
workbook and the six course columns in the subject-group image. The entry screen
lists Grades 10–12; Grade 11 is enabled. Choose your homeroom to load its actual
subject sections, national lessons and TOK options. AL and OSSD are not included.
The logo uses only the user-supplied compass image and a 7 beside it, with no
additional Compass7 wordmark.

## Publish with GitHub Pages

The target repository is [Ee3nn/Compass7](https://github.com/Ee3nn/Compass7).
The Pages build runs generation and exports in the student's browser. Only static
files are fetched; subject choices and TOK confirmations are not sent to GitHub.
The live timetable, TOK updates and PNG use the small course-to-period
index already loaded with the class catalog. Only the first Excel or calendar
export loads the self-hosted Python runtime (roughly 12 MB before HTTP compression).

1. Sign in with an account that can write to the target repository. To publish
   the initial local commit, open the **existing** project folder in GitHub Desktop,
   verify `origin` points to `https://github.com/Ee3nn/Compass7.git`, and publish
   the `main` branch to that remote. With authenticated command-line Git, the
   equivalent command is `git push -u origin main`. Do not upload the folder
   manually: the all-school workbook and local build artifacts are deliberately ignored.
2. In [Settings → Pages](https://github.com/Ee3nn/Compass7/settings/pages), under
   **Build and deployment → Source**, select **GitHub Actions**. Do not select
   “Deploy from a branch”: `web/` alone does not include the browser engine.
3. In [Actions](https://github.com/Ee3nn/Compass7/actions), open **Deploy Compass7
   to Pages**. If the first push ran before Pages was enabled, choose **Run workflow**
   on `main`. Subsequent pushes to `main` test, build and deploy automatically.
4. Open the URL from the successful **deploy** job (expected:
   `https://ee3nn.github.io/Compass7/`). Check Grade 11 / Class 8, Load example,
   confirm Monday P5 and Tuesday P1, and try an export before sharing.

To preview the Pages build without GitHub, use a fresh output directory:

```powershell
python -m pip install -r requirements.txt
python build_pages.py --out .pages-preview\Compass7
python -m http.server 8080 --bind 127.0.0.1 --directory .pages-preview
```

Open `http://127.0.0.1:8080/Compass7/`. Serve only the build's parent directory,
not the repository. The build downloads a pinned, integrity-checked Pyodide
runtime; neither Node.js nor the original workbook is needed.

If a subject is selected but the counter stays at **0 of 6** and the grid is blank,
open the public site and hard refresh it (**Ctrl+Shift+R** in Chrome on Windows).
An outdated script or catalog can cause this after an update. One subject is enough
to preview its periods; exports require all six groups and two valid TOK periods.

## Alternative: managed Python hosting (PythonAnywhere)

This separate deployment uses a WSGI server instead of the Pages build.

1. Run `python package_site.py` to create `Compass7-site.zip`.
   It includes only the Python runtime code, five web
   assets, and the ten extracted **IB11** schedules. Do **not** upload the project
   folder or the all-school `.xls` workbook. Confirm you have permission to publish
   the included schedule and logo.
2. Sign in to your [PythonAnywhere account](https://www.pythonanywhere.com/).
   In **Files**, upload the ZIP to your home directory. In a **Bash console**, run:

   ```bash
   unzip -o ~/Compass7-site.zip -d ~/compass7
   ```

3. Go to **Web → Add a new web app → Manual configuration**. Choose Python **3.10
   or newer**. The runtime uses the standard library and Linux timezone data;
   no database, Flask installation, or workbook import is required.
4. Open the **WSGI configuration file** linked on the Web tab and replace the
   sample application with:

   ```python
   from pathlib import Path
   import sys

   sys.path.insert(0, str(Path.home() / "compass7"))
   from compass7_wsgi import application
   ```

5. Click **Reload** and enable **Force HTTPS** if offered. Open the HTTPS address
   shown on your **Web** tab. In a private browser window, select Grade 11 / Class 8,
   load the example and confirm TOK on two different days. Share the
   **verified Web-tab address**, not `127.0.0.1`. If you see a server error,
   check the Web tab's error log and verify the ZIP was extracted to `~/compass7`.

The URL is assigned by the host. A [free PythonAnywhere web app expires after
one month](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/); renew it
before expiry or select a suitable ongoing plan in your own account. No account,
subscription, or live URL is created by building the archive.

## Run on Windows

Requires Python 3.10 or later. No Node.js, build step, CDN, account, or external
API is needed.

```powershell
cd D:\Compass7
python -m pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:8000** in a browser. Keep the terminal running; press
Ctrl+C to stop. If that port is in use, run `python app.py --port 8001` instead.
This is a loopback-only test server, not a production or public school deployment.

1. Select **Grade 11** and **your class (1–10)**, then click **Continue** to see compulsory
   homeroom lessons and all possible TOK periods immediately.
2. Select a subject and level to see its periods immediately. Replacing or clearing
   a choice updates the grid. **Load example** previews the six highlighted choices.
3. Choose **3 or 4 HL subjects** among six distinct subjects. There is no Generate
   button: the week and export status update on every change. Under **Customize
   class colors**, set individual subject, national lesson and TOK colors. Colors
   are saved in this browser and included in PNG and Excel (not calendar events).
4. Click **Confirm TOK** on two marked periods on **different days**. Confirming
   one disables other TOK options on that day. Removing it makes that day's
   otherwise eligible options available again. Options overlapping lessons stay disabled.
   Click **Remove TOK** to undo a choice. A third selection is unavailable until
   a confirmed period is removed.
5. If a new subject overlaps an already confirmed TOK, both stay on the grid
   with a warning icon and red outline. Change the subject or remove TOK to resolve
   the clash. Once all six selections and both TOK periods are valid without clashes,
   download a PNG or an Excel `.xlsx` file.
6. For Apple Calendar, enter actual term dates, verify the IANA timezone, list
   holiday exclusions, and confirm the weekly pattern before downloading `.ics`.
   Import the file into a separate test calendar first.

No student names or accounts are collected. Selections stay in page memory and
are lost on reload. On Pages they are processed locally; in WSGI mode they are
sent to the app server but not persisted. Public hosting may keep HTTP access logs.
Changing subjects keeps confirmed TOK periods. Resetting selections or changing
class clears TOK. Each reload starts at class selection. Only color preferences persist.

## Source handling and known limits

- Each [class snapshot](data/) contains 60 slots from its own workbook section.
  The ten IB homerooms occupy rows **140–319**. Original labels, row/column references,
  and a source hash are retained.
  The original workbook is unchanged and is not served by the application.
  Source entries, row references, aliases, and metadata are not displayed in the
  student timetable or exports; internal provenance is retained for validation.
- Exactly six distinct subjects are required, one per pictured group, with
  **3 HL + 3 SL** or **4 HL + 2 SL**. The server enforces the same rule for
  generation and exports.
- Source aliases are explicit in [timetable.py](timetable.py): for example,
  BUS maps to BM, MATH AA HL to the homeroom's MAA H1 or H2, and CS HL2 to CS HL.
  Repeated labels across source rows are deduplicated within each period.
  Combined HS lessons count for both levels; HL-only extensions count only for HL.
- Math AA SL source sections **S1** and **S2** are separate choices, not combined.
  S1 overlaps some Language A lessons. Confirm the student's actual section
  with school; conflicts are visible and prevent exports.
- National Physics/Chemistry/Biology are displayed together as a compulsory
  block, as requested. Other homeroom-wide entries are always retained.
- All potential TOK periods are marked. They are never automatically assigned.
  Exactly two distinct, non-clashing periods must be confirmed before any export.
  The server validates this rule for PNG preparation, XLSX, and ICS, not just
  for button availability. Confirmed TOK lessons appear in all three exports;
  unconfirmed options are shown only in the interactive preview.
- Identical lessons in consecutive teaching periods are combined into double
  blocks, without crossing lunch or day boundaries. The preview uses row spans,
  PNG uses tall cells, Excel uses merged cells, and calendar exports use one event
  from the first period's start to the second period's end (including the short
  inter-period break). Counts still measure original periods. TOK never merges.
- Availability is checked per homeroom. For example, Math AI HL is unavailable
  for IB11.9 and IB11.10; Math AA SL S2 is absent in IB11.2, .3, .5, .9 and .10.
  Group 6 **ECO SL2** and **GEO SL2** have no matching Grade 11 IB workbook entries.
  They are disabled pending the additional timetable information the user will
  supply. Do not infer their periods from HL entries.
- Empty workbook periods are confirmed empty classes and are left blank in the
  preview, PNG, and Excel. Calendar exports create no events for them.
  The interactive preview retains unmatched-elective hints, lunch labels, and TOK
  choices. In PNG and Excel, every day-cell without a scheduled lesson is blank,
  including unselected electives, unconfirmed TOK, and lunch. Day, period, and
  time headings remain. This display change does not confirm unmatched slots as free.
- Calendar export repeats this weekly pattern within the chosen inclusive date
  range (maximum 367 days), with holiday exclusions. Explicit UTC occurrences
  preserve timezone/DST conversions without unbounded recurrence. Lunch,
  unassigned periods, and unconfirmed TOK are not calendar events.
- Every output is provisional. The full school selection policy, school approval of TOK choices,
  section assignments, term dates, and rotating-week rules still need confirmation.
- PNG and Excel include the entire week, including empty slots and confirmed TOK.
  Calendar includes scheduled lessons only. No live calendar synchronization.

## Rebuild source data and test

Run `python -m unittest discover -s tests -v` on any checkout. Only the original
workbook comparison skips when the local-only `.xls` file is absent. If you have
the original workbook locally, `python import_timetable.py` rebuilds the snapshot.
With Node.js 20+ available, `node --test tests/week.test.cjs` also checks the live
draft and compares the browser's finalized week with the Python export engine.
The importer needs `xlrd`; the Pages build and Windows calendar support use `tzdata`.
Ordinary generator use reads the checked-in JSON.

Tests compare the snapshot with the original workbook, exercise every available
course, verify compulsory lessons, check clashes and combined HL/SL labels,
validate TOK confirmation/removal and export gating, and verify shared double-period
boundaries, spreadsheet merged cells, calendar events/timezones/exclusions, and HTTP
endpoints. Class availability is validated by both browser and server.
Native Excel opening and Apple Calendar import must be checked on those applications
before claiming platform compatibility has been verified.

See [REQUIREMENTS.md](REQUIREMENTS.md) for confirmed scope, remaining decisions,
and validation history.
