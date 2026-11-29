from io import BytesIO
import base64
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zipfile import ZipFile

from app import local_server
from import_timetable import SOURCE, extract
from pages.pages_bridge import respond
from timetable import (
    EXAMPLE, GROUPS, NATIONAL, ROOMS, ROOM_DATA, ROOM_LABELS, ValidationError,
    calendar, catalog, generate, slot_text, spreadsheet,
)

TOK = ["0:P5", "1:P1"]
DATA, SOURCE_LABELS = ROOM_DATA[8], ROOM_LABELS[8]


def selections_with_hl_count(count):
    pairs = [("ll-h", "ll-s"), ("eb-h", "eb-s"), ("eco-h1", "eco-s1"),
             ("phy-h1", "phy-s1"), ("maa-h", "maa-s2"), ("mus-h2", "mus-s2")]
    return [high if i < count else standard for i, (high, standard) in enumerate(pairs)]


class SourceTests(unittest.TestCase):
    @unittest.skipUnless(SOURCE.is_file(), "Original all-school workbook is local-only")
    def test_snapshot_matches_original_workbook(self):
        for room in ROOMS:
            with self.subTest(room=room):
                self.assertEqual(ROOM_DATA[room], extract(homeroom=room))
        self.assertEqual(DATA["rows"], [266, 283])
        self.assertEqual(len(DATA["slots"]), 60)

    def test_every_day_has_correct_periods_and_times(self):
        periods = ["Meeting", "P1", "P2", "P3", "P4", "P5", "Lunch", "P6", "P7", "P8", "P9", "P10"]
        for day in range(5):
            slots = DATA["slots"][day * 12:(day + 1) * 12]
            self.assertEqual([s["period"] for s in slots], periods)
            for slot in slots:
                self.assertEqual(slot["day"], day)
                self.assertLess(slot["start"], slot["end"])
            self.assertEqual((slots[5]["start"], slots[5]["end"]), ("11:05", "11:55"))
            self.assertEqual((slots[7]["start"], slots[7]["end"]), ("12:45", "13:25"))
            self.assertEqual((slots[-1]["start"], slots[-1]["end"]), ("15:45", "16:25"))

    def test_only_missing_pictured_courses_are_disabled(self):
        missing = [c["id"] for group in catalog()["groups"] for c in group["courses"] if not c["available"]]
        self.assertEqual(missing, ["eco-s2", "geo-s2"])


class GenerationTests(unittest.TestCase):
    def test_hl_count_boundaries(self):
        for count in range(7):
            with self.subTest(hl=count):
                selections = selections_with_hl_count(count)
                if count in (3, 4):
                    self.assertEqual(generate(selections)["hlCount"], count)
                else:
                    with self.assertRaisesRegex(ValidationError, f"You selected {count} HL subjects"):
                        generate(selections)

    def test_highlighted_example(self):
        result = generate(EXAMPLE)
        self.assertEqual(result["conflicts"], [])
        self.assertEqual(result["counts"], dict(zip(EXAMPLE, [4, 6, 4, 4, 6, 6])))
        self.assertEqual(result["ibPeriods"], 30)
        self.assertEqual(result["nationalPeriods"], 10)
        self.assertEqual(result["hlCount"], 3)

    def test_compulsory_courses_preserved_in_every_source_slot(self):
        result = generate(EXAMPLE)
        for raw, slot in zip(DATA["slots"], result["slots"]):
            expected = [e["label"] for e in raw["entries"] if e["label"] in NATIONAL]
            actual = [l["label"] for l in slot["lessons"] if l["kind"] == "national"]
            self.assertEqual(actual, [" / ".join(expected)] if expected else [])
        self.assertEqual(result["slots"][3]["lessons"][0]["label"], "物理 / 化学 / 生物")
        self.assertEqual(result["slots"][56]["lessons"][0]["label"], "Class meeting")

    def test_every_available_course_matches_exact_source_occurrences(self):
        tested = set()
        for group_index, group in enumerate(GROUPS):
            for course in group["courses"]:
                if not SOURCE_LABELS.intersection(course["aliases"]):
                    continue
                selections = EXAMPLE.copy()
                selections[group_index] = course["id"]
                # Avoid using the same subject in a different group.
                for other_index, other_group in enumerate(GROUPS):
                    if other_index == group_index:
                        continue
                    selected = next(c for c in other_group["courses"] if c["id"] == selections[other_index])
                    if selected["subject"] == course["subject"]:
                        replacement = next(c for c in other_group["courses"]
                                           if c["subject"] != course["subject"] and
                                           SOURCE_LABELS.intersection(c["aliases"]))
                        selections[other_index] = replacement["id"]
                chosen = [next(c for c in g["courses"] if c["id"] == key)
                          for g, key in zip(GROUPS, selections)]
                if sum(c["level"] == "HL" for c in chosen) < 3:
                    self.assertNotEqual(group_index, 0)
                    selections[0] = "ll-h"
                result = generate(selections)
                self.assertEqual([key for block in result["blocks"] for key in block["slotIds"]],
                                 [slot["id"] for slot in result["slots"]])
                for block in result["blocks"]:
                    if block["span"] == 2:
                        originals = [slot for slot in result["slots"] if slot["id"] in block["slotIds"]]
                        self.assertTrue(all(slot["lessons"] == block["lessons"] and
                                            slot["day"] == block["day"] for slot in originals))
                expected = 0
                for source, slot in zip(DATA["slots"], result["slots"]):
                    has_source = bool({e["label"] for e in source["entries"]}.intersection(course["aliases"]))
                    found = [l for l in slot["lessons"] if l["label"] == course["label"]]
                    self.assertEqual(len(found), int(has_source), (course["id"], source["column"]))
                    expected += has_source
                self.assertEqual(result["counts"][course["id"]], expected)
                tested.add(course["id"])
        self.assertEqual(len(tested), 49)

    def test_no_unselected_hl_lessons_for_sl_student(self):
        result = generate(EXAMPLE)
        self.assertFalse(any(l["label"] == "PHY HL1" for s in result["slots"] for l in s["lessons"]))
        self.assertFalse(result["slots"][8]["lessons"])
        self.assertTrue(result["slots"][8]["possibleTok"])

    def test_math_sections_are_not_combined(self):
        sl2 = EXAMPLE.copy()
        sl2[4] = "maa-s2"
        sl2[2] = "ess-h3"
        result = generate(sl2)
        self.assertEqual(result["counts"]["maa-s2"], 4)
        self.assertEqual(result["conflicts"], [])
        sl1 = EXAMPLE.copy()
        sl1[4] = "maa-s1"
        sl1[2] = "ess-h3"
        result = generate(sl1)
        self.assertEqual(result["counts"]["maa-s1"], 4)
        self.assertEqual(len(result["conflicts"]), 4)
        with self.assertRaises(ValidationError):
            spreadsheet(result)
        with self.assertRaises(ValidationError):
            calendar(result, {})

    def test_combined_level_lessons_and_hl_extensions(self):
        selections = EXAMPLE.copy()
        selections[2] = "ess-h3"
        selections[5] = "mus-s2"
        self.assertEqual(generate(selections)["counts"]["mus-s2"], 4)
        selections[5] = "mus-h2"
        self.assertEqual(generate(selections)["counts"]["mus-h2"], 6)
        selections[2] = "phi-s1"
        self.assertEqual(generate(selections)["counts"]["phi-s1"], 4)
        selections[2] = "phi-h1"
        self.assertEqual(generate(selections)["counts"]["phi-h1"], 6)

    def test_tok_never_silently_assigned(self):
        result = generate(EXAMPLE)
        self.assertTrue(any(s["possibleTok"] for s in result["slots"]))
        self.assertFalse(any(l["label"] == "TOK" for s in result["slots"] for l in s["lessons"]))
        self.assertEqual(result["slots"][17]["emptyLabel"], "")
        self.assertEqual(result["slots"][0]["emptyLabel"], "")

    def test_export_text_is_blank_without_lessons_and_preview_hints_are_preserved(self):
        result = generate(EXAMPLE)
        empty_count = 0
        for slot in result["slots"]:
            if not slot["entries"] and slot["period"] != "Lunch":
                self.assertEqual(slot_text(slot), "")
                self.assertEqual(slot["lessons"], [])
                self.assertFalse(slot["possibleTok"])
                empty_count += 1
            elif slot["period"] == "Lunch":
                self.assertEqual(slot_text(slot), "")
                self.assertEqual(slot["emptyLabel"], "Lunch")
        self.assertEqual(empty_count, 9)
        self.assertEqual(slot_text(result["slots"][8]), "")
        self.assertEqual(result["slots"][8]["emptyLabel"], "No selected lesson")

    def test_invalid_missing_duplicate_and_wrong_group_inputs(self):
        duplicate = EXAMPLE.copy()
        duplicate[5] = "phy-h2"
        missing = EXAMPLE.copy()
        missing[5] = "eco-s2"
        wrong = EXAMPLE.copy()
        wrong[0] = "eb-h"
        for selections in [None, {}, "", [], EXAMPLE[:5], EXAMPLE + ["ll-h"], duplicate, missing, wrong]:
            with self.subTest(selections=selections), self.assertRaises(ValidationError):
                generate(selections)


class TokAndBlockTests(unittest.TestCase):
    def test_confirm_remove_and_export_gate(self):
        for choices in ([], TOK[:1], TOK, TOK[1:], []):
            with self.subTest(tok=choices):
                result = generate(EXAMPLE, choices)
                self.assertEqual(result["tokCount"], len(choices))
                self.assertEqual(result["tokSelections"], choices)
                self.assertEqual(result["canExport"], len(choices) == 2)
                tok_slots = [s for s in result["slots"] if s["tokConfirmed"]]
                self.assertEqual([s["id"] for s in tok_slots], choices)
                self.assertTrue(all(s["lessons"] == [{"label": "TOK", "kind": "tok"}] for s in tok_slots))
                self.assertEqual(result["ibPeriods"], 30)
                self.assertEqual(result["nationalPeriods"], 10)
                if len(choices) < 2:
                    with self.assertRaisesRegex(ValidationError, "exactly two TOK"):
                        spreadsheet(result)
                    with self.assertRaisesRegex(ValidationError, "exactly two TOK"):
                        calendar(result, {})

    def test_invalid_tok_choices(self):
        for choices in (TOK + ["3:P9"], ["0:P5", "0:P5"], ["9:P9"], ["0:P2"],
                        ["0:P1"], ["3:P1"], "0:P5", {}, [1], [True]):
            with self.subTest(tok=choices), self.assertRaises(ValidationError):
                generate(EXAMPLE, choices)

    def test_all_potential_tok_options_remain_visible_in_blocks(self):
        result = generate(EXAMPLE)
        options = [o for b in result["blocks"] for o in b["tokOptions"]]
        self.assertEqual(len(options), 10)
        self.assertEqual(sum(o["blocked"] for o in options), 6)
        self.assertEqual({o["id"] for o in options}, {s["id"] for s in result["slots"] if s["possibleTok"]})
        thursday_double = next(b for b in result["blocks"] if b["id"] == "3:P1")
        self.assertEqual([o["id"] for o in thursday_double["tokOptions"]], ["3:P1", "3:P2"])

    def test_double_periods_preserve_every_slot_and_time(self):
        result = generate(EXAMPLE, TOK)
        self.assertEqual([key for b in result["blocks"] for key in b["slotIds"]],
                         [s["id"] for s in result["slots"]])
        doubles = [b for b in result["blocks"] if b["span"] == 2]
        self.assertEqual([(b["day"], b["period"]) for b in doubles],
                         [(0, "P9-P10"), (1, "P2-P3"), (2, "P9-P10"),
                          (3, "P1-P2"), (3, "P4-P5"), (4, "P4-P5")])
        for block in doubles:
            originals = [s for s in result["slots"] if s["id"] in block["slotIds"]]
            self.assertEqual(block["start"], originals[0]["start"])
            self.assertEqual(block["end"], originals[-1]["end"])
            self.assertTrue(all(s["day"] == block["day"] and s["lessons"] == block["lessons"] for s in originals))
            self.assertNotEqual(block["lessons"][0]["kind"], "tok")
            self.assertNotIn("Lunch", block["period"])

    def test_adjacent_tok_candidates_same_day_are_mutually_exclusive(self):
        selections = EXAMPLE.copy()
        selections[2], selections[5] = "ess-h3", "mus-s2"
        with self.assertRaisesRegex(ValidationError, "Choose a different day"):
            generate(selections, ["3:P1", "3:P2"])
        for choices in (["3:P1"], [], ["3:P2"]):
            options = {o["id"]: o for b in generate(selections, choices)["blocks"] for o in b["tokOptions"]}
            for key in ("3:P1", "3:P2"):
                self.assertFalse(options[key]["blocked"])  # Neither clashes with a subject.
                self.assertEqual(options[key]["dayTaken"], bool(choices) and key not in choices)
            self.assertFalse(options["1:P1"]["dayTaken"])

    def test_tok_revalidated_against_changed_subjects(self):
        selections = EXAMPLE.copy()
        selections[0] = "ll-h"
        with self.assertRaisesRegex(ValidationError, "TOK clashes"):
            generate(selections, TOK)


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.result = generate(EXAMPLE, TOK)
        self.settings = {"start": "2026-11-09", "end": "2026-11-13", "timezone": "Asia/Shanghai"}

    def test_custom_spreadsheet_colors_follow_lessons_not_empty_slots(self):
        palette = {"TOK": "#152535", "LL SL": "#adbeef", "地理": "#dfedfa"}
        with ZipFile(BytesIO(spreadsheet(self.result, palette))) as archive:
            ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
            styles = ElementTree.fromstring(archive.read("xl/styles.xml"))
            xfs, fills = styles.find(ns+"cellXfs"), styles.find(ns+"fills")
            sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
            cells = {c.get("r"): xfs[int(c.get("s"))] for c in sheet.iter(ns+"c")}
            for block in self.result["blocks"]:
                for offset in range(block["span"]):
                    xf = cells[f"{chr(67+block['day'])}{5+block['index']+offset}"]
                    fill = int(xf.get("fillId"))
                    if not block["lessons"]:
                        self.assertEqual(fill, 0)
                    else:
                        label = block["lessons"][0]["label"]
                        expected = palette.get(label, catalog()["colors"][label])
                        self.assertEqual(fills[fill].find(".//"+ns+"fgColor").get("rgb"), "FF"+expected[1:].upper())
        with self.assertRaises(ValidationError):
            spreadsheet(self.result, {"TOK": "not-a-color"})

    def test_spreadsheet_all_cells_match_preview(self):
        with ZipFile(BytesIO(spreadsheet(self.result))) as archive:
            self.assertIsNone(archive.testzip())
            for name in archive.namelist():
                ElementTree.fromstring(archive.read(name))
            root = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        cells = {c.attrib["r"]: c.find("s:is/s:t", ns).text or "" for c in root.findall(".//s:c", ns)}
        expected_merges = set()
        for block in self.result["blocks"]:
            column, row = chr(67 + block["day"]), 5 + block["index"]
            self.assertEqual(cells[f"{column}{row}"], slot_text(block))
            if not block["lessons"]:
                self.assertEqual(cells[f"{column}{row}"], "")
            if block["span"] == 2:
                self.assertEqual(cells[f"{column}{row + 1}"], "")
                expected_merges.add(f"{column}{row}:{column}{row + 1}")
        self.assertEqual({c.attrib["ref"] for c in root.findall(".//s:mergeCell", ns)}, expected_merges)
        self.assertEqual(sum(value == "TOK" for value in cells.values()), 2)
        self.assertIn("PROVISIONAL", cells["A1"])
        self.assertEqual(cells["C5"], "")
        self.assertNotIn("No source entry", cells.values())
        self.assertNotIn("No selected lesson", cells.values())
        self.assertEqual(cells["A11"], "Lunch")
        self.assertTrue(all(cells[f"{column}11"] == "" for column in "CDEFG"))
        self.assertFalse(any("Source" in value or DATA["source"] in value for value in cells.values()))

    def test_calendar_has_exact_times_and_counts(self):
        raw = calendar(self.result, self.settings)
        self.assertTrue(raw.endswith(b"\r\n"))
        self.assertTrue(all(len(line) <= 75 for line in raw.split(b"\r\n")))
        text = raw.decode("utf-8").replace("\r\n ", "")
        self.assertEqual(text.count("BEGIN:VEVENT"), 36)
        self.assertIn("DTSTART:20261109T022000Z", text)  # Monday P4, 10:20 Shanghai.
        self.assertIn("DTEND:20261109T030000Z", text)
        self.assertIn("SUMMARY:物理 / 化学 / 生物", text)
        self.assertEqual(text.count("SUMMARY:TOK\r\n"), 2)
        self.assertIn("DTSTART:20261109T070000Z", text)
        self.assertIn("DTEND:20261109T082500Z", text)  # Merged Monday P9-P10.
        self.assertNotIn("SUMMARY:Lunch", text)
        self.assertNotIn(DATA["source"], text)
        self.assertNotIn("RRULE", text)  # Bounded explicit occurrences avoid term-end ambiguity.

    def test_calendar_matches_every_preview_lesson(self):
        text = calendar(self.result, self.settings).decode("utf-8").replace("\r\n ", "")
        events = text.split("BEGIN:VEVENT\r\n")[1:]
        expected = [s for s in self.result["blocks"] if s["lessons"]]
        self.assertEqual(len(events), len(expected))
        for event, slot in zip(events, expected):
            summary = " / ".join(l["label"] for l in slot["lessons"])
            self.assertIn("SUMMARY:" + summary, event)
            self.assertIn(f"DTSTART:202611{9 + slot['day']:02}", event)

    def test_holidays_repetition_and_stable_unique_ids(self):
        settings = {**self.settings, "end": "2026-11-22", "exclude": ["2026-11-09"]}
        text = calendar(self.result, settings).decode()
        monday = sum(bool(s["lessons"]) for s in self.result["blocks"] if s["day"] == 0)
        self.assertEqual(text.count("BEGIN:VEVENT"), 72 - monday)
        self.assertNotIn("DTSTART:20261109", text)
        ids = [line for line in text.splitlines() if line.startswith("UID:")]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids, [line for line in calendar(self.result, settings).decode().splitlines() if line.startswith("UID:")])

    def test_dst_timezone_conversion(self):
        text = calendar(self.result, {"start": "2026-03-06", "end": "2026-03-09", "timezone": "America/New_York"}).decode()
        self.assertIn("DTSTART:20260306T130000Z", text)
        self.assertIn("DTSTART:20260309T120000Z", text)

    def test_invalid_calendar_settings(self):
        bad = [
            {}, None, {**self.settings, "timezone": "Invalid/Zone"},
            {**self.settings, "timezone": "../bad"}, {**self.settings, "end": "2026-11-08"},
            {**self.settings, "end": "2028-11-13"}, {**self.settings, "start": "2026-02-30"},
            {**self.settings, "exclude": "2026-11-09"},
            {**self.settings, "exclude": ["2026-12-25"]},
            {**self.settings, "start": "2026-11-14", "end": "2026-11-15"},
        ]
        for settings in bad:
            with self.subTest(settings=settings), self.assertRaises(ValidationError):
                calendar(self.result, settings)


class PagesBridgeTests(unittest.TestCase):
    def test_worker_transports_binary_spreadsheet_and_validation_errors(self):
        payload = {"grade": 11, "class": 8, "selections": EXAMPLE}
        for choices in (TOK, ["0:P5", "0:P7"]):
            with self.subTest(choices=choices):
                reply = json.loads(respond("/api/export/xlsx", json.dumps({**payload, "tokSelections": choices})))
                body = base64.b64decode(reply["base64"], validate=True)
                if choices == TOK:
                    self.assertEqual(reply["status"], 200)
                    with ZipFile(BytesIO(body)) as workbook:
                        self.assertIn(b"mergeCells", workbook.read("xl/worksheets/sheet1.xml"))
                else:
                    self.assertEqual(reply["status"], 400)
                    self.assertIn("different day", json.loads(body)["error"])


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = local_server(0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def post(self, path, payload):
        payload = {"grade": 11, "class": 8, **payload}
        return urlopen(Request(self.base + path, json.dumps(payload).encode(),
                               {"Content-Type": "application/json"}), timeout=5)

    def test_static_catalog_and_generation(self):
        with urlopen(self.base, timeout=5) as response:
            self.assertIn(b"Grade 11", response.read())
        with urlopen(self.base + "/api/catalog", timeout=5) as response:
            data = json.load(response)
            self.assertEqual(data["homeroom"], "IB11.8")
            self.assertEqual(data["hlRange"], {"min": 3, "max": 4})
        with self.post("/api/generate", {"selections": EXAMPLE}) as response:
            self.assertEqual(json.load(response)["ibPeriods"], 30)

    def test_export_endpoints(self):
        for extension, signature in [("xlsx", b"PK"), ("ics", b"BEGIN:VCALENDAR"), ("png", b"{")]:
            with self.post("/api/export/" + extension, {
                "selections": EXAMPLE, "tokSelections": TOK,
                "calendar": {"start": "2026-11-09", "end": "2026-11-13", "timezone": "Asia/Shanghai"},
            }) as response:
                self.assertTrue(response.read().startswith(signature))
                if extension != "png":
                    self.assertIn(extension, response.headers["Content-Disposition"])

    def test_class_selection_and_icon(self):
        for grade, homeroom in [(10, 8), (12, 8), (11, 0), (11, 11), (11, True), (11, "8"), (None, None), ("11", 8), (True, 8)]:
            with self.subTest(grade=grade, homeroom=homeroom), self.assertRaises(HTTPError) as raised:
                self.post("/api/generate", {"selections": EXAMPLE, "grade": grade, "class": homeroom})
            self.assertEqual(raised.exception.code, 400)
        with urlopen(self.base + "/compass.png", timeout=5) as response:
            self.assertEqual(response.headers["Content-Type"], "image/png")
            self.assertTrue(response.read().startswith(b"\x89PNG"))
        with urlopen(self.base + "/api/catalog", timeout=5) as response:
            data = json.load(response)
            self.assertEqual(data["grades"], [10, 11, 12])
            self.assertEqual(data["classes"], list(range(1, 11)))
            self.assertEqual(data["availableClasses"], [{"grade": 11, "class": n} for n in range(1, 11)])

    def test_room_specific_catalog_and_exports_for_all_grade_11(self):
        opts = {"start": "2026-11-09", "end": "2026-11-13", "timezone": "Asia/Shanghai"}
        for room in ROOMS:
            with self.subTest(room=room):
                label = f"IB11.{room}"
                with urlopen(f"{self.base}/api/catalog/11/{room}", timeout=5) as response:
                    c = json.load(response)
                self.assertEqual(c["homeroom"], label)
                choices = {v["id"]: v for g in c["groups"] for v in g["courses"]}
                self.assertEqual(choices["mai-h"]["available"], room not in (9, 10))
                for period, raw in zip(c["week"], ROOM_DATA[room]["slots"], strict=True):
                    labels = [e["label"] for e in raw["entries"]]
                    self.assertEqual(period["national"], " / ".join(l for l in labels if l in NATIONAL))
                    self.assertEqual(period["possibleTok"], "TOK" in labels)
                    self.assertEqual(set(period["courses"]), {k for k, v in choices.items() if set(v["aliases"]).intersection(labels)})
                body = {"class": room, "selections": EXAMPLE, "tokSelections": ["0:P7", "1:P1"], "calendar": opts}
                with self.post("/api/export/png", body) as response:
                    result = json.load(response)
                    self.assertTrue(result["canExport"])
                    self.assertEqual(result["homeroom"], label)
                    self.assertEqual(result["slots"][0]["entries"], ROOM_DATA[room]["slots"][0]["entries"])
                with self.post("/api/export/xlsx", body) as response:
                    self.assertIn(f"IB11-{room}.xlsx", response.headers["Content-Disposition"])
                    with ZipFile(BytesIO(response.read())) as archive:
                        self.assertIn(f'name="{label}"'.encode(), archive.read("xl/workbook.xml"))
                with self.post("/api/export/ics", body) as response:
                    self.assertIn(f"IB11-{room}.ics", response.headers["Content-Disposition"])
                    self.assertIn(f"X-WR-CALNAME:Compass7 {label} -", response.read().decode())
        with self.assertRaises(HTTPError):
            self.post("/api/generate", {"class": 9, "selections": EXAMPLE[:4] + ["mai-h", "cs-h2"]})

    def test_all_exports_require_two_valid_tok_periods(self):
        for extension in ("png", "xlsx", "ics"):
            for choices in ([], TOK[:1], TOK + ["3:P9"], ["0:P1", "0:P5"], ["0:P5", "0:P7"]):
                with self.subTest(extension=extension, tok=choices), self.assertRaises(HTTPError) as raised:
                    self.post("/api/export/" + extension, {"selections": EXAMPLE, "tokSelections": choices})
                self.assertEqual(raised.exception.code, 400)

    def test_invalid_input_returns_explicit_error(self):
        with self.assertRaises(HTTPError) as raised:
            self.post("/api/generate", {"selections": []})
        self.assertEqual(raised.exception.code, 400)
        self.assertIn("six groups", json.load(raised.exception)["error"])

    def test_invalid_hl_count_blocks_generation_and_exports(self):
        for count in (0, 1, 2, 5, 6):
            for path in ("/api/generate", "/api/export/png", "/api/export/xlsx", "/api/export/ics"):
                with self.subTest(hl=count, path=path):
                    with self.assertRaises(HTTPError) as raised:
                        self.post(path, {"selections": selections_with_hl_count(count)})
                    self.assertEqual(raised.exception.code, 400)
                    self.assertIn(f"You selected {count} HL subjects", json.load(raised.exception)["error"])

    def test_workbook_not_served(self):
        with self.assertRaises(HTTPError) as raised:
            urlopen(self.base + "/2026FirstSemesterTimeTable.xls", timeout=5)
        self.assertEqual(raised.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
