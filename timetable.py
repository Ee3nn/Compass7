"""Source-backed timetable generation and portable exports."""

from datetime import date, datetime, time, timedelta, timezone
from io import BytesIO
from colorsys import hls_to_rgb
import json
from pathlib import Path
import re
from uuid import NAMESPACE_URL, uuid5
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOMS = range(1, 11)
DATA_FILES = tuple(f"data/ib11-{room}.json" for room in ROOMS)
ROOM_DATA = {room: json.loads((Path(__file__).parent / filename).read_text(encoding="utf-8"))
             for room, filename in zip(ROOMS, DATA_FILES)}
NATIONAL = {"地理", "物理", "化学", "生物", "语文", "历史", "思想政治", "体育与健康", "Class meeting"}
HL_MIN = 3
HL_MAX = 4


def course(key, label, subject, level, *aliases):
    return {"id": key, "label": label, "subject": subject, "level": level, "aliases": list(aliases)}


GROUPS = [
    {"id": "g1", "name": "Language A", "courses": [
        course("ll-h", "LL HL", "ll", "HL", "L&L H1", "L&L H2"),
        course("ll-s", "LL SL", "ll", "SL", "L&L S1", "L&L S2"),
        course("lit-h", "LIT HL", "lit", "HL", "Lit H1", "Lit H2"),
        course("lit-s", "LIT SL", "lit", "SL", "Lit S1", "Lit S2"),
    ]},
    {"id": "g2", "name": "English", "courses": [
        course("eb-h", "EB HL", "eb", "HL", "EB H"),
        course("eb-s", "EB SL", "eb", "SL", "EB S"),
        course("ea-h", "EA LIT HL", "ea-lit", "HL", "EA Lit H"),
    ]},
    {"id": "g3", "name": "Individuals & societies", "courses": [
        course("eco-h1", "ECO HL1", "eco", "HL", "Eco H1"),
        course("eco-s1", "ECO SL1", "eco", "SL", "Eco S1"),
        course("bus-h1", "BUS HL1", "bus", "HL", "BM H1"),
        course("bus-s1", "BUS SL1", "bus", "SL", "BM S1"),
        course("geo-h1", "GEO HL1", "geo", "HL", "Geo H1"),
        course("geo-s1", "GEO SL1", "geo", "SL", "Geo S1"),
        course("psy-h1", "PSY HL1", "psy", "HL", "Psy H1"),
        course("psy-s1", "PSY SL1", "psy", "SL", "Psy S1"),
        course("phi-h1", "PHI HL1", "phi", "HL", "Phi H1", "Phi HS1"),
        course("phi-s1", "PHI SL1", "phi", "SL", "Phi HS1"),
        course("ess-h3", "ESS HL1 (G3)", "ess", "HL", "ESS HL1(G3)"),
        course("ess-s3", "ESS SL1 (G3)", "ess", "SL", "ESS S1(G3)"),
    ]},
    {"id": "g4", "name": "Sciences / arts", "courses": [
        course("phy-h1", "PHY HL1", "phy", "HL", "Phy H1"),
        course("phy-s1", "PHY SL1", "phy", "SL", "Phy S1"),
        course("chem-h1", "CHEM HL1", "chem", "HL", "Chem H1"),
        course("chem-s1", "CHEM SL1", "chem", "SL", "Chem S1"),
        course("bio-h1", "BIO HL1", "bio", "HL", "Bio H1"),
        course("bio-s1", "BIO SL1", "bio", "SL", "Bio S1"),
        course("ess-s4", "ESS SL1 (G4)", "ess", "SL", "ESS S1(G4)"),
        course("va-s1", "VA SL1 (G4-1)", "va", "SL", "VA S1(G4)"),
    ]},
    {"id": "g5", "name": "Mathematics", "courses": [
        course("maa-h", "MATH AA HL", "math", "HL", "MAA H1", "MAA H2"),
        course("maa-s2", "MATH AA SL · section S2", "math", "SL", "MAA S2"),
        course("maa-s1", "MATH AA SL · section S1", "math", "SL", "MAA S1"),
        course("mai-h", "MATH AI HL", "math", "HL", "MAI H1"),
        course("mai-s", "MATH AI SL", "math", "SL", "MAI S1"),
    ]},
    {"id": "g6", "name": "Additional subject", "courses": [
        course("va-h2", "VA HL2", "va", "HL", "VA H2"),
        course("mus-h2", "MUSIC HL2", "mus", "HL", "Mus H2", "Mus HS"),
        course("mus-s2", "MUSIC SL2", "mus", "SL", "Mus HS"),
        course("eco-h2", "ECO HL2", "eco", "HL", "Eco H2"),
        course("eco-s2", "ECO SL2", "eco", "SL", "Eco S2"),
        course("bus-h2", "BUS HL2", "bus", "HL", "BM H2"),
        course("geo-h2", "GEO HL2", "geo", "HL", "Geo H2"),
        course("geo-s2", "GEO SL2", "geo", "SL", "Geo S2"),
        course("his-h2", "HIS HL2", "his", "HL", "His H2", "His HS2"),
        course("his-s2", "HIS SL2", "his", "SL", "His HS2"),
        course("psy-h2", "PSY HL2", "psy", "HL", "Psy H2", "Psy HS2"),
        course("psy-s2", "PSY SL2", "psy", "SL", "Psy HS2"),
        course("phy-h2", "PHY HL2", "phy", "HL", "Phy H2"),
        course("phy-s2", "PHY SL2", "phy", "SL", "Phy S2"),
        course("chem-h2", "CHEM HL2", "chem", "HL", "Chem H2"),
        course("chem-s2", "CHEM SL2", "chem", "SL", "Chem S2"),
        course("bio-h2", "BIO HL2", "bio", "HL", "Bio H2"),
        course("bio-s2", "BIO SL2", "bio", "SL", "Bio S2"),
        course("cs-h2", "CS HL2", "cs", "HL", "CS HL"),
    ]},
]
EXAMPLE = ["ll-s", "eb-h", "ess-s3", "phy-s1", "maa-h", "cs-h2"]
ROOM_LABELS = {room: {e["label"] for slot in data["slots"] for e in slot["entries"]}
               for room, data in ROOM_DATA.items()}
KNOWN_LABELS = NATIONAL | {"TOK"} | {a for g in GROUPS for c in g["courses"] for a in c["aliases"]}
for room, labels in ROOM_LABELS.items():
    if labels - KNOWN_LABELS:
        raise ValueError(f"Unmapped IB11.{room} entries: {labels - KNOWN_LABELS}")
    # H1/H2 (and S1/S2 for Language A) are homeroom-specific, not simultaneous sections.
    for c in [*GROUPS[0]["courses"], GROUPS[4]["courses"][0]]:
        if len(labels.intersection(c["aliases"])) > 1:
            raise ValueError(f"Ambiguous {c['label']} sections in IB11.{room}")


class ValidationError(ValueError):
    pass


def index_slot(source):
    labels = [entry["label"] for entry in source["entries"]]
    return {
        **{key: source[key] for key in ("day", "period", "start", "end")},
        "id": f"{source['day']}:{source['period']}",
        "courses": [c["id"] for g in GROUPS for c in g["courses"] if set(c["aliases"]).intersection(labels)],
        "national": " / ".join(label for label in labels if label in NATIONAL),
        "possibleTok": "TOK" in labels,
        "emptyLabel": "Lunch" if source["period"] == "Lunch" else "No selected lesson" if labels else "",
    }


WEEKS = {room: [index_slot(s) for s in data["slots"]] for room, data in ROOM_DATA.items()}


def class_colors():
    colors = {}
    for group_index, group in enumerate(GROUPS):
        for i, c in enumerate(group["courses"]):
            hue = (group_index * 60 + (i * 7) % 39) / 360
            rgb = hls_to_rgb(hue, .84 - (i % 3) * .045, .66)
            colors[c["label"]] = "#" + "".join(f"{round(channel * 255):02x}" for channel in rgb)
    national = sorted({slot["national"] for week in WEEKS.values() for slot in week if slot["national"]})
    for i, label in enumerate(national):
        rgb = hls_to_rgb((.58 + i * .382) % 1, .84, .34)
        colors[label] = "#" + "".join(f"{round(channel * 255):02x}" for channel in rgb)
    return {**colors, "TOK": "#f0c865"}


CLASS_COLORS = class_colors()
WEEK_NOTES = [
    "National Physics / Chemistry / Biology are kept together as a compulsory block.",
    "Unmatched elective slots are not confirmed free periods. Verify with school.",
]


def class_directory():
    return {"grades": [10, 11, 12], "classes": list(ROOMS),
            "availableClasses": [{"grade": 11, "class": room} for room in ROOMS]}


def catalog(homeroom=8):
    data = ROOM_DATA[homeroom]
    return {
        **class_directory(),
        "grade": 11, "class": homeroom, "homeroom": data["homeroom"], "days": data["days"],
        "week": WEEKS[homeroom], "notes": WEEK_NOTES, "source": data["source"],
        "sourceRows": data["rows"], "example": EXAMPLE, "colors": CLASS_COLORS,
        "hlRange": {"min": HL_MIN, "max": HL_MAX},
        "groups": [
            {**group, "courses": [
                {**c, "available": bool(ROOM_LABELS[homeroom].intersection(c["aliases"]))}
                for c in group["courses"]
            ]} for group in GROUPS
        ],
    }


def generate(selections, tok_selections=None, grade=11, homeroom=8):
    if type(grade) is not int or type(homeroom) is not int or grade != 11 or homeroom not in ROOMS:
        raise ValidationError("Choose a Grade 11 IB homeroom from 1 to 10.")
    data = ROOM_DATA[homeroom]
    if not isinstance(selections, list) or len(selections) != 6:
        raise ValidationError("Select exactly one course from each of the six groups.")
    chosen = []
    for group, key in zip(GROUPS, selections):
        match = next((c for c in group["courses"] if c["id"] == key), None)
        if match is None:
            raise ValidationError(f"Choose an available course in Group {len(chosen) + 1}.")
        if not ROOM_LABELS[homeroom].intersection(match["aliases"]):
            raise ValidationError(f"{match['label']} is unavailable for {data['homeroom']}.")
        chosen.append(match)
    # Six subjects means selecting the same subject in two blocks is not sufficient.
    subjects = [c["subject"] for c in chosen]
    if len(set(subjects)) != 6:
        raise ValidationError("Choose six distinct subjects; the same subject cannot fill two groups.")
    hl_count = sum(c["level"] == "HL" for c in chosen)
    if not HL_MIN <= hl_count <= HL_MAX:
        raise ValidationError(
            f"You selected {hl_count} HL subjects. Choose {HL_MIN} or {HL_MAX} HL subjects "
            "among your six subjects."
        )
    slots = []
    conflicts = []
    counts = {c["id"]: 0 for c in chosen}
    for source, period in zip(data["slots"], WEEKS[homeroom]):
        national = period["national"]
        matched = [c for c in chosen if c["id"] in period["courses"]]
        for c in matched:
            counts[c["id"]] += 1
        lessons = [{"label": national, "kind": "national"}] if national else []
        lessons += [{"label": c["label"], "kind": "ib", "group": i + 1}
                    for i, c in enumerate(chosen) if c in matched]
        conflict = len(matched) > 1 or bool(national and matched)
        if conflict:
            conflicts.append(f"{data['days'][source['day']]} {source['period']}")
        slots.append({
            **source, "lessons": lessons, "conflict": conflict,
            "id": period["id"], "possibleTok": period["possibleTok"],
            "tokConfirmed": False, "tokBlocked": bool(lessons),
            "emptyLabel": period["emptyLabel"],
        })
    if tok_selections is None:
        tok_selections = []
    if not isinstance(tok_selections, list) or not all(isinstance(key, str) for key in tok_selections):
        raise ValidationError("TOK selections must be a list of period IDs.")
    if len(tok_selections) > 2:
        raise ValidationError("A week has exactly two TOK classes. Remove one before choosing another.")
    if len(set(tok_selections)) != len(tok_selections):
        raise ValidationError("Choose two different TOK periods.")
    by_id = {slot["id"]: slot for slot in slots}
    tok_days = set()
    for key in tok_selections:
        slot = by_id.get(key)
        if slot is None or not slot["possibleTok"]:
            raise ValidationError("Choose TOK only from the marked potential periods.")
        if slot["tokBlocked"]:
            raise ValidationError(f"TOK clashes with a lesson on {data['days'][slot['day']]} {slot['period']}.")
        if slot["day"] in tok_days:
            raise ValidationError(f"TOK is already scheduled on {data['days'][slot['day']]}. Choose a different day.")
        tok_days.add(slot["day"])
        slot["tokConfirmed"] = True
        slot["lessons"] = [{"label": "TOK", "kind": "tok"}]
    warnings = WEEK_NOTES.copy()
    if len(tok_selections) != 2:
        warnings.insert(0, "Confirm exactly two TOK periods on different days before exporting.")
    if conflicts:
        warnings.insert(0, "Clashing selections: " + ", ".join(conflicts) + ". Resolve these before exporting.")
    return {
        "homeroom": data["homeroom"], "grade": grade, "class": homeroom,
        "days": data["days"], "selections": chosen,
        "slots": slots, "counts": counts, "warnings": warnings, "conflicts": conflicts,
        "blocks": lesson_blocks(slots, tok_days),
        "tokSelections": [slot["id"] for slot in slots if slot["tokConfirmed"]],
        "tokCount": len(tok_selections),
        "canExport": len(tok_selections) == 2 and not conflicts,
        "hlCount": hl_count,
        "ibPeriods": sum(counts.values()),
        "nationalPeriods": sum(any(l["kind"] == "national" for l in s["lessons"]) for s in slots),
    }


def lesson_blocks(slots, tok_days):
    """Share identical double-period boundaries across preview and every export."""
    blocks = []
    index = 0
    while index < len(slots):
        first = slots[index]
        members = [first]
        if index + 1 < len(slots):
            second = slots[index + 1]
            if (first["day"] == second["day"] and first["period"].startswith("P")
                    and second["period"].startswith("P")
                    and int(second["period"][1:]) == int(first["period"][1:]) + 1
                    and len(first["lessons"]) == 1 and first["lessons"] == second["lessons"]
                    and not first["conflict"] and not second["conflict"]
                    and first["lessons"][0]["kind"] != "tok"):
                members.append(second)
        blocks.append({
            "id": first["id"], "day": first["day"], "index": index % 12,
            "span": len(members), "start": first["start"], "end": members[-1]["end"],
            "period": first["period"] if len(members) == 1 else f"{first['period']}-{members[-1]['period']}",
            "slotIds": [slot["id"] for slot in members],
            "lessons": first["lessons"], "conflict": first["conflict"],
            "emptyLabel": first["emptyLabel"],
            "tokOptions": [
                {"id": slot["id"], "period": slot["period"], "start": slot["start"],
                 "end": slot["end"], "confirmed": slot["tokConfirmed"], "blocked": slot["tokBlocked"],
                 "dayTaken": slot["day"] in tok_days and not slot["tokConfirmed"]}
                for slot in members if slot["possibleTok"]
            ],
        })
        index += len(members)
    return blocks


def exportable(result):
    if result["conflicts"]:
        raise ValidationError("Resolve timetable clashes before exporting.")
    if result["tokCount"] != 2:
        raise ValidationError("Confirm exactly two TOK periods before exporting.")


def slot_text(slot):
    return " | ".join(lesson["label"] for lesson in slot["lessons"])


def spreadsheet(result, colors=None):
    exportable(result)
    if colors is None:
        colors = {}
    if not isinstance(colors, dict) or any(
        label not in CLASS_COLORS or not isinstance(color, str) or not re.fullmatch(r"#[a-fA-F0-9]{6}", color)
        for label, color in colors.items()
    ):
        raise ValidationError("Class colors must be six-digit hex colors for known classes.")
    palette = {**CLASS_COLORS, **colors}
    fills = {}
    cell_styles = {}
    rows = [
        [f"Compass7 / {result['homeroom']} - PROVISIONAL timetable"],
        ["Two TOK periods confirmed by student; verify the timetable with school."],
        ["Courses", *[c["label"] for c in result["selections"]]],
        ["Period", "Time", *result["days"]],
    ]
    for index in range(12):
        slot = result["slots"][index]
        rows.append([slot["period"], f"{slot['start']}-{slot['end']}",
                     *[slot_text(result["slots"][day * 12 + index]) for day in range(5)]])
    merges = []
    for block in result["blocks"]:
        row, col = block["index"] + 4, block["day"] + 2
        if block["lessons"]:
            color = palette[block["lessons"][0]["label"]].upper()[1:]
            style = fills.setdefault(color, len(fills) + 2)
            for offset in range(block["span"]):
                cell_styles[row + offset + 1, col] = style
        if block["span"] == 2:
            rows[row + 1][col] = ""
            merges.append(f'<mergeCell ref="{chr(65 + col)}{row + 1}:{chr(65 + col)}{row + 2}"/>')
    merge_xml = f'<mergeCells count="{len(merges)}">{"".join(merges)}</mergeCells>' if merges else ""

    def cell(value, row, column):
        ref = f"{chr(65 + column)}{row}"
        style = cell_styles.get((row, column), 1)
        return f'<c r="{ref}" t="inlineStr" s="{style}"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>'

    sheet_rows = "".join(
        f'<row r="{r}" ht="60" customHeight="1">' +
        "".join(cell(value, r, c) for c, value in enumerate(values)) + "</row>"
        for r, values in enumerate(rows, 1)
    )
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    fill_xml = "".join(f'<fill><patternFill patternType="solid"><fgColor rgb="FF{color}"/><bgColor indexed="64"/></patternFill></fill>' for color in fills)
    def font_id(color):
        values = [int(color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        r, g, b = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in values]
        return int(.2126 * r + .7152 * g + .0722 * b < .179)

    style_xml = "".join(f'<xf numFmtId="0" fontId="{font_id(color)}" fillId="{index}" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment wrapText="1" vertical="center"/></xf>' for color, index in fills.items())
    parts = {
        "[Content_Types].xml": '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>''',
        "_rels/.rels": '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>''',
        "xl/workbook.xml": f'''<workbook xmlns="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="{result['homeroom']}" sheetId="1" r:id="rId1"/></sheets></workbook>''',
        "xl/_rels/workbook.xml.rels": '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>''',
        "xl/styles.xml": f'''<styleSheet xmlns="{ns}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>
<fills count="{2 + len(fills)}"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>{fill_xml}</fills>
<borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="{2 + len(fills)}"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment wrapText="1" vertical="center"/></xf>{style_xml}</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>''',
        "xl/worksheets/sheet1.xml": f'''<worksheet xmlns="{ns}"><sheetViews><sheetView workbookViewId="0"><pane ySplit="4" topLeftCell="A5" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols><col min="1" max="2" width="18" customWidth="1"/><col min="3" max="7" width="35" customWidth="1"/></cols><sheetData>{sheet_rows}</sheetData>{merge_xml}</worksheet>''',
    }
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        for name, content in parts.items():
            archive.writestr(name, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + content)
    return buffer.getvalue()


def calendar(result, settings):
    exportable(result)
    if not isinstance(settings, dict):
        raise ValidationError("Calendar settings are required.")
    try:
        first = date.fromisoformat(settings["start"])
        last = date.fromisoformat(settings["end"])
        zone_name = settings["timezone"]
        if not isinstance(zone_name, str) or not re.fullmatch(r"[A-Za-z0-9_+\-/]+", zone_name):
            raise ValueError("Invalid timezone")
        zone = ZoneInfo(zone_name)
        raw_exclusions = settings.get("exclude", [])
        if not isinstance(raw_exclusions, list):
            raise ValueError("Exclusions must be a list")
        excluded = {date.fromisoformat(value) for value in raw_exclusions}
    except (KeyError, ValueError, TypeError, ZoneInfoNotFoundError) as error:
        raise ValidationError("Enter valid dates, holiday dates, and an installed IANA timezone (for example Asia/Shanghai).") from error
    if last < first or (last - first).days > 366:
        raise ValidationError("Calendar date range must be ordered and no longer than 367 days.")
    if any(d < first or d > last for d in excluded):
        raise ValidationError("Every excluded date must be within the calendar date range.")

    def text(value):
        return value.replace("\\", "\\\\").replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,")

    def timestamp(day, clock):
        return datetime.combine(day, time.fromisoformat(clock), zone).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    room = result["homeroom"]
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Compass7//Timetable//EN",
             "CALSCALE:GREGORIAN", f"X-WR-CALNAME:Compass7 {room} - provisional"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    day = first
    events = 0
    while day <= last:
        if day.weekday() < 5 and day not in excluded:
            for slot in result["blocks"]:
                if slot["day"] != day.weekday() or not slot["lessons"]:
                    continue
                title = " / ".join(l["label"] for l in slot["lessons"])
                uid = uuid5(NAMESPACE_URL, f"{room}/{day}/{slot['period']}/{zone_name}/{title}")
                lines += ["BEGIN:VEVENT", f"UID:{uid}@compass.local", f"DTSTAMP:{stamp}",
                          f"DTSTART:{timestamp(day, slot['start'])}", f"DTEND:{timestamp(day, slot['end'])}",
                          "SUMMARY:" + text(title),
                          "DESCRIPTION:" + text(f"Compass7 PROVISIONAL {room}. Two TOK periods confirmed by student. "
                                                "Confirm with school."),
                          "END:VEVENT"]
                events += 1
        day += timedelta(days=1)
    if not events:
        raise ValidationError("This date range contains no lessons after exclusions.")
    lines.append("END:VCALENDAR")
    # RFC 5545 folds by UTF-8 octets, not Unicode character count.
    folded = []
    for line in lines:
        chunk = ""
        for char in line:
            if len((chunk + char).encode("utf-8")) > 75:
                folded.append(chunk)
                chunk = " "
            chunk += char
        folded.append(chunk)
    return ("\r\n".join(folded) + "\r\n").encode("utf-8")
