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

test("live timetable includes homeroom and potential TOK before subjects are chosen", () => {
  const ids = Array(6).fill("");
  const blank = build(catalog, ids, [], true);
  assert.equal(blank.nationalPeriods, 10);
  assert.equal(blank.slots.filter(s => s.possibleTok).length, 10);
  assert.equal(blank.tokCount, 0);
  assert.equal(blank.ibPeriods, 0);
  for (const id of ["maa-s1", "maa-s2"]) {
    ids[4] = id;
    const draft = build(catalog, ids, [], true);
    const expected = catalog.week.filter(s => s.courses.includes(id)).map(s => s.id);
    assert.deepEqual(Array.from(draft.slots.filter(s => s.lessons.some(l => l.kind === "ib")), s => s.id), expected);
    assert.equal(draft.canExport, false);
  }
});

test("TOK survives edits; exports follow completeness, HL, distinct subjects and assigned clashes", () => {
  const tok = ["0:P5", "1:P1"];
  const live = (ids, choices = tok) => build(catalog, ids, choices, true);
  assert.equal(live(Array(6).fill("")).canExport, false);
  assert.equal(live(catalog.example).canExport, true);
  assert.equal(live(catalog.example, tok.slice(0, 1)).canExport, false);
  assert.equal(live(catalog.example.with(1, "eb-s")).canExport, false);
  assert.equal(live(catalog.example.with(5, "phy-h2")).canExport, false);
  const ids = catalog.example.with(0, "ll-h");
  const clash = live(ids);
  const slot = clash.slots.find(s => s.id === "0:P5" && s.conflict) || clash.slots.find(s => s.tokConfirmed && s.conflict);
  assert.ok(slot && slot.lessons.some(l => l.kind === "ib") && slot.lessons.some(l => l.kind === "tok"));
  assert.equal(clash.tokCount, 2);
  assert.equal(clash.canExport, false);
  assert.ok(!live(ids, tok.filter(id => id !== slot.id)).slots.find(s => s.id === slot.id).conflict);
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
