"use strict";

// The catalog maps course IDs (including level and section) to actual class periods.
function buildWeek(catalog, ids, tokSelections = [], editing = false) {
  const { groups, days, week, hlRange } = catalog;
  if (!Array.isArray(ids) || ids.length !== groups.length) throw new Error("Choose one course from each group.");
  const selections = groups.flatMap((group, i) => {
    if (editing && !ids[i]) return [];
    const course = group.courses.find(c => c.id === ids[i] && c.available);
    if (!course) throw new Error(`Choose an available course in Group ${i + 1}.`);
    return [{ ...course, group: i + 1 }];
  });
  const hlCount = selections.filter(c => c.level === "HL").length;
  const complete = selections.length === groups.length;
  const selectionIssue = new Set(selections.map(c => c.subject)).size !== selections.length ?
    "Choose six distinct subjects; the same subject cannot fill two groups." :
    complete && (hlCount < hlRange.min || hlCount > hlRange.max) ?
      `You selected ${hlCount} HL subjects. Choose ${hlRange.min} or ${hlRange.max} HL subjects.` : "";
  if (!editing && selectionIssue) throw new Error(selectionIssue);
  const slots = week.map(({ courses, national, ...slot }) => {
    const lessons = selections.filter(c => courses.includes(c.id)).map(c => ({ label: c.label, kind: "ib", group: c.group }));
    if (national) lessons.unshift({ label: national, kind: "national" });
    return { ...slot, lessons, conflict: lessons.length > 1, emptyLabel: complete ? slot.emptyLabel : "",
      tokBlocked: !!lessons.length, tokConfirmed: false };
  });
  const tokDays = new Set();
  if (!Array.isArray(tokSelections) || tokSelections.length > 2 || new Set(tokSelections).size !== tokSelections.length) {
    throw new Error("Choose at most two distinct TOK periods.");
  }
  for (const id of tokSelections) {
    const slot = slots.find(s => s.id === id);
    if (!slot?.possibleTok) throw new Error("Choose TOK only from the marked potential periods.");
    if (slot.tokBlocked && !editing) throw new Error(`TOK clashes with a lesson on ${days[slot.day]} ${slot.period}.`);
    if (tokDays.has(slot.day)) throw new Error(`TOK is already scheduled on ${days[slot.day]}. Choose a different day.`);
    tokDays.add(slot.day);
    slot.tokConfirmed = true;
    slot.lessons.push({ label: "TOK", kind: "tok" });
    slot.conflict = slot.lessons.length > 1;
  }
  const conflicts = slots.filter(s => s.conflict).map(s => `${days[s.day]} ${s.period}`);
  const warnings = [...catalog.notes];
  if (tokSelections.length !== 2) warnings.unshift("Confirm exactly two TOK periods on different days before exporting.");
  if (conflicts.length) warnings.unshift(`Clashing selections: ${conflicts.join(", ")}. Resolve these before exporting.`);
  return {
    grade: catalog.grade, class: catalog.class, homeroom: catalog.homeroom,
    days, selections, hlCount, slots, conflicts, warnings, blocks: weekBlocks(slots, days.length, tokDays),
    ibPeriods: slots.reduce((n, s) => n + s.lessons.filter(l => l.kind === "ib").length, 0),
    nationalPeriods: slots.filter(s => s.lessons.some(l => l.kind === "national")).length,
    tokSelections: slots.filter(s => s.tokConfirmed).map(s => s.id), tokCount: tokSelections.length,
    selectionIssue, canExport: complete && !selectionIssue && !conflicts.length && tokSelections.length === 2,
  };
}

function weekBlocks(slots, dayCount, tokDays) {
  const blocks = [];
  for (let i = 0; i < slots.length;) {
    const first = slots[i], next = slots[i + 1];
    const lesson = first.lessons[0], other = next?.lessons[0];
    const pair = first.day === next?.day && /^P\d+$/.test(first.period) &&
      next.period === `P${Number(first.period.slice(1)) + 1}` && first.lessons.length === 1 &&
      next.lessons.length === 1 && lesson.kind !== "tok" &&
      other.kind === lesson.kind && other.label === lesson.label && other.group === lesson.group;
    const members = pair ? [first, next] : [first];
    blocks.push({
      id: first.id, day: first.day, index: i % (slots.length / dayCount), span: members.length,
      period: pair ? `${first.period}-${next.period}` : first.period, start: first.start, end: members.at(-1).end,
      slotIds: members.map(s => s.id), lessons: first.lessons, conflict: first.conflict, emptyLabel: first.emptyLabel,
      tokOptions: members.filter(s => s.possibleTok).map(s => ({
        id: s.id, period: s.period, start: s.start, end: s.end, confirmed: s.tokConfirmed,
        blocked: s.tokBlocked, dayTaken: tokDays.has(s.day) && !s.tokConfirmed,
      })),
    });
    i += members.length;
  }
  return blocks;
}
