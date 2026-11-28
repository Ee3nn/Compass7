"""Rebuild the checked-in IB11.8 data from the supplied XLS workbook."""

import hashlib
import json
from pathlib import Path

import xlrd

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "2026FirstSemesterTimeTable.xls"
OUTPUT = ROOT / "data" / "ib11-8.json"


def extract(path=SOURCE):
    book = xlrd.open_workbook(path, formatting_info=True)
    sheet = book.sheet_by_index(0)
    start = next(r for r in range(sheet.nrows) if sheet.cell_value(r, 0) == "IB11.8")
    end = next(r for r in range(start + 1, sheet.nrows) if sheet.cell_value(r, 0))
    slots = []
    for column in range(1, 61):
        labels = {}
        for row in range(start, end):
            label = str(sheet.cell_value(row, column)).strip()
            if label:
                labels.setdefault(label, []).append(row + 1)
        period = str(sheet.cell_value(3, column))
        raw_time = str(sheet.cell_value(4, column))
        start_time, end_time = raw_time.split("-")

        def clock(value):
            hour, minute = map(int, value.split(":"))
            # The workbook uses unmarked 12-hour times after lunch.
            if column % 12 in (8, 9, 10, 11, 0) and hour < 8:
                hour += 12
            return f"{hour:02}:{minute:02}"

        slots.append({
            "day": (column - 1) // 12,
            "period": period,
            "start": clock(start_time),
            "end": clock(end_time),
            "sourceTime": raw_time,
            "column": column + 1,
            "entries": [{"label": label, "rows": rows} for label, rows in labels.items()],
        })
    return {
        "homeroom": "IB11.8",
        "source": path.name,
        "sourceSha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "sheet": sheet.name,
        "rows": [start + 1, end],
        "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
        "slots": slots,
    }


if __name__ == "__main__":
    data = extract()
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Extracted {len(data['slots'])} slots for {data['homeroom']} to {OUTPUT}")
