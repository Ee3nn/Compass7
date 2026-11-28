const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { execFileSync } = require("node:child_process");

const build = vm.runInNewContext(fs.readFileSync("web/week.js", "utf8") + "\nbuildWeek");
const { catalog, cases } = JSON.parse(execFileSync("python", ["-c", `
import json
from timetable import EXAMPLE, catalog, generate
clash = [*EXAMPLE[:2], "ess-h3", EXAMPLE[3], "maa-s1", EXAMPLE[5]]
print(json.dumps({"catalog": catalog(), "cases": [
    generate(EXAMPLE), generate(EXAMPLE, ["0:P5", "1:P1"]), generate(clash)
]}))
`]));

test("draft starts blank and shows only the chosen level and section", () => {
  const ids = Array(6).fill("");
  const blank = build(catalog, ids, [], true);
  assert.equal(blank.blocks.length, 60);
  assert.ok(blank.blocks.every(b => !b.lessons.length && !b.emptyLabel && !b.tokOptions.length));
  for (const id of ["maa-s1", "maa-s2"]) {
    ids[4] = id;
    const draft = build(catalog, ids, [], true);
    const expected = catalog.week.filter(s => s.courses.includes(id)).map(s => s.id);
    assert.deepEqual(Array.from(draft.slots.filter(s => s.lessons.length), s => s.id), expected);
    assert.ok(draft.slots.every(s => s.lessons.every(l => l.group === 5 && l.kind === "ib")));
    assert.equal(draft.canExport, false);
  }
});

test("generated blocks, TOK choices, totals and clashes agree with Python exports", () => {
  for (const expected of cases) {
    const result = build(catalog, expected.selections.map(c => c.id), expected.tokSelections);
    for (const key of ["blocks", "conflicts", "warnings", "tokSelections", "canExport", "hlCount", "ibPeriods", "nationalPeriods"]) {
      assert.deepEqual(JSON.parse(JSON.stringify(result[key])), expected[key], key);
    }
  }
  assert.throws(() => build(catalog, catalog.example, ["0:P5", "0:P7"]), /different day/);
  assert.throws(() => build(catalog, catalog.example.with(1, "eb-s")), /HL subjects/);
  assert.throws(() => build(catalog, catalog.example.with(5, "phy-h2")), /distinct subjects/);
});
