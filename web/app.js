"use strict";

const $ = (id) => document.getElementById(id);
const exportButtons = ["png", "xlsx", "ics"];
let catalog;
let classContext = null;
let current = null;
let revision = 0;
let busy = false;

function node(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function setError(id, message) {
  $(id).textContent = message;
  $(id).hidden = !message;
}

async function request(path, payload) {
  const response = window.pagesRequest ? await window.pagesRequest(path, payload) : await fetch(path, payload === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const body = await response.json();
    throw new Error(body.error || `Request failed (${response.status}).`);
  }
  return response;
}

function selectedIds() {
  return catalog.groups.map((group) => $(group.id).value);
}

function updateButtons() {
  $("generate").disabled = busy || !classContext || selectedIds().some((id) => !id);
  $("generate").setAttribute("aria-busy", String(busy));
  exportButtons.forEach((id) => { $(id).disabled = busy || !current?.canExport; });
  document.querySelectorAll(".tok-button").forEach((button) => {
    button.disabled = busy || button.dataset.unavailable === "true";
  });
}

function invalidate() {
  revision += 1;
  busy = false;
  current = null;
  $("generation-success").hidden = true;
  $("generation-success").textContent = "";
  $("preview-panel").classList.remove("generation-complete");
  $("preview-status").className = "status";
  $("preview-status").textContent = "Live subject preview";
  $("export-message").textContent = "";
  $("tok-message").textContent = "";
  setError("selection-error", "");
  setError("tok-error", "");
  const draft = showDraft();
  const chosen = draft.selections;
  const hl = draft.hlCount;
  const valid = hl >= catalog.hlRange.min && hl <= catalog.hlRange.max;
  $("selection-count").textContent = `${chosen.length} of 6 selected`;
  $("level-count").textContent = `${hl} HL / ${chosen.length - hl} SL`;
  $("level-count").classList.toggle("invalid-levels", chosen.length === 6 && !valid);
  if (chosen.length === 6) {
    $("preview-status").textContent = valid ? "Ready to generate" : "Adjust HL subjects";
    if (!valid) setError("selection-error", `You selected ${hl} HL subjects. Choose 3 or 4 HL subjects, then generate again.`);
  }
  if (draft.conflicts.length) $("preview-status").textContent = `${draft.conflicts.length} timetable clashes`;
  updateButtons();
}

function showDraft() {
  $("result").hidden = true;
  $("tok-controls").hidden = true;
  $("draft-hint").hidden = false;
  const draft = buildWeek(catalog, selectedIds(), [], true);
  drawTable(draft);
  return draft;
}

async function generate(tokSelections = [], updatingTok = false) {
  if (!classContext) {
    setError("class-error", "Choose your grade and class first.");
    return;
  }
  const version = ++revision;
  const focusedTok = updatingTok ? document.activeElement?.getAttribute("data-tok") : null;
  busy = true;
  $("generation-success").hidden = true;
  $("preview-panel").classList.remove("generation-complete");
  setError("selection-error", "");
  setError("tok-error", "");
  $("export-message").textContent = "";
  if (!updatingTok) {
    if (current) showDraft();
    current = null;
  }
  updateButtons();
  $("preview-status").textContent = updatingTok ? "Updating TOK…" : "Generating…";
  try {
    const result = await (await request("/api/generate", {
      ...classContext, selections: selectedIds(), tokSelections,
    })).json();
    if (version !== revision) return;
    current = result;
    render(result, !updatingTok);
    if (updatingTok) $("tok-message").textContent = `${result.tokCount} of 2 TOK periods confirmed.`;
  } catch (error) {
    if (version !== revision) return;
    if (updatingTok && current) {
      render(current, false);
      setError("tok-error", error.message);
    } else {
      $("preview-status").textContent = "Check your selections";
      setError("selection-error", error.message);
    }
  } finally {
    if (version === revision) {
      busy = false;
      updateButtons();
      if (focusedTok) {
        const button = [...document.querySelectorAll(".tok-button")].find((item) => item.dataset.tok === focusedTok);
        if (button && !button.disabled) button.focus({ preventScroll: true });
      }
    }
  }
}

function toggleTok(id) {
  if (!current || busy) return;
  const chosen = current.tokSelections;
  const removing = chosen.includes(id);
  if (!removing && chosen.length >= 2) {
    setError("tok-error", "Remove a confirmed TOK period before choosing another.");
    return;
  }
  generate(removing ? chosen.filter((key) => key !== id) : [...chosen, id], true);
}

function render(result, celebrate) {
  $("draft-hint").hidden = true;
  $("tok-controls").hidden = false;
  $("result").hidden = false;
  $("preview-status").textContent = result.conflicts.length ? `${result.conflicts.length} timetable clashes` :
    result.canExport ? "Ready to export" : "Choose two TOK periods";
  $("preview-status").className = result.conflicts.length ? "status" : "status generated";
  if (result.conflicts.length) {
    setError("selection-error", "Some lessons clash. Re-choose the conflicting subjects or sections and generate again.");
  } else if (celebrate) {
    $("generation-success").textContent = `Timetable generated! ${result.hlCount} HL + ${6 - result.hlCount} SL. ${result.canExport ? "Two TOK periods confirmed." : "Now confirm your two TOK periods."}`;
    $("generation-success").hidden = false;
    $("preview-panel").classList.add("generation-complete");
  }
  $("ib-count").textContent = result.ibPeriods;
  $("national-count").textContent = result.nationalPeriods;
  $("hl-sl").textContent = `${result.hlCount} HL / ${6 - result.hlCount} SL`;
  $("tok-count").textContent = `${result.tokCount} / 2 TOK confirmed`;
  $("export-hint").textContent = result.conflicts.length ? "Resolve lesson clashes before exporting." :
    result.canExport ? "Two TOK periods confirmed. Your timetable is ready to export." :
      `Confirm ${2 - result.tokCount} more TOK ${result.tokCount === 1 ? "period" : "periods"} to unlock exports.`;
  $("warnings").replaceChildren(...result.warnings.map((w) => node("li", "", w)));
  drawTable(result);
  updateButtons();
}

function drawTable(result) {
  const table = $("timetable");
  table.replaceChildren(node("caption", "sr-only", "Grade 11 Class 8 weekly timetable"));
  const head = node("thead");
  const header = node("tr");
  ["Period", ...result.days].forEach((label) => {
    const th = node("th", "", label);
    th.scope = "col";
    header.append(th);
  });
  head.append(header);
  const body = node("tbody");
  for (let index = 0; index < 12; index += 1) {
    const slot = result.slots[index];
    const tr = node("tr", ["Lunch", "Meeting"].includes(slot.period) ? "break-row" : "");
    const th = node("th", "", slot.period);
    th.scope = "row";
    th.append(node("small", "", `${slot.start}–${slot.end}`));
    tr.append(th);
    for (let day = 0; day < 5; day += 1) {
      const block = result.blocks.find((b) => b.day === day && b.index === index);
      if (!block) continue;
      const kind = block.lessons[0]?.kind;
      const td = node("td", block.conflict ? "conflict" : kind === "tok" ? "tok-confirmed" : kind);
      td.rowSpan = block.span;
      td.dataset.slot = block.id;
      if (block.conflict) td.append(node("span", "conflict-label", "CLASH"));
      block.lessons.forEach((lesson) => td.append(node("div", "lesson", lesson.label)));
      if (block.span === 2) td.append(node("small", "block-time", `${block.period} · ${block.start}–${block.end}`));
      if (!block.lessons.length && !block.tokOptions.length && block.emptyLabel) {
        td.append(node("span", "empty-slot", block.emptyLabel));
      }
      block.tokOptions.forEach((option) => {
        const full = !option.confirmed && result.tokCount === 2;
        const text = option.confirmed ? `Remove TOK · ${option.period}` :
          option.blocked ? `Potential TOK · ${option.period} — lesson clash` :
          option.dayTaken ? `Potential TOK · ${option.period} — TOK already chosen today` :
            full ? `Potential TOK · ${option.period} — remove a TOK first` : `Confirm TOK · ${option.period}`;
        const button = node("button", `tok-button${option.confirmed ? " confirmed" : ""}`, text);
        button.type = "button";
        button.dataset.tok = option.id;
        button.dataset.unavailable = String(option.blocked || option.dayTaken || full);
        button.setAttribute("aria-label", `${text}, ${result.days[day]}, ${option.start}–${option.end}`);
        button.setAttribute("aria-pressed", String(option.confirmed));
        button.addEventListener("click", () => toggleTok(option.id));
        td.append(button);
      });
      tr.append(td);
    }
    body.append(tr);
  }
  table.append(head, body);
}

function download(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = node("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

function textLines(context, text, maxWidth) {
  const lines = [];
  let line = "";
  for (const char of text) {
    if (context.measureText(line + char).width > maxWidth && line) {
      lines.push(line);
      line = "";
    }
    line += char;
  }
  if (line) lines.push(line);
  return lines;
}

async function imageBlob(result) {
  if (!result.canExport) throw new Error("Resolve clashes and confirm exactly two TOK periods before exporting.");
  const canvas = node("canvas");
  canvas.width = 1640;
  canvas.height = 1510;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("This browser does not support image export.");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const icon = $("brand-compass");
  await icon.decode();
  ctx.drawImage(icon, 40, 22, 56, 48);
  ctx.fillStyle = "#233b36";
  ctx.font = "bold 30px 'Segoe UI', sans-serif";
  ctx.fillText("7", 98, 60);
  ctx.fillText("Grade 11 · Class 8", 138, 60);
  ctx.font = "19px 'Segoe UI', sans-serif";
  ctx.fillText("Two TOK periods confirmed by student. Provisional timetable — verify with school.", 40, 106);
  const subjectLines = textLines(ctx, result.selections.map((c) => c.label).join(" / "), 1540);
  subjectLines.forEach((line, i) => ctx.fillText(line, 40, 143 + i * 25));
  const top = 170 + subjectLines.length * 25;
  const periodWidth = 130;
  const width = 286;
  const rowHeight = 96;
  ctx.fillStyle = "#256c55";
  ctx.fillRect(40, top, periodWidth + width * 5, 48);
  ctx.fillStyle = "white";
  ["Period", ...result.days].forEach((label, i) => ctx.fillText(label, i ? 40 + periodWidth + (i - 1) * width + 12 : 52, top + 31));
  const bodyTop = top + 48;
  for (let index = 0; index < 12; index += 1) {
    const slot = result.slots[index];
    const y = bodyTop + index * rowHeight;
    ctx.fillStyle = "#f8faf8";
    ctx.fillRect(40, y, periodWidth, rowHeight);
    ctx.strokeStyle = "#dce5df";
    ctx.strokeRect(40, y, periodWidth, rowHeight);
    ctx.fillStyle = "#233b36";
    ctx.font = "19px 'Segoe UI', sans-serif";
    ctx.fillText(slot.period, 52, y + 28);
    ctx.font = "16px 'Segoe UI', sans-serif";
    ctx.fillText(slot.start, 52, y + 55);
    ctx.fillText(slot.end, 52, y + 78);
  }
  for (const block of result.blocks) {
    const x = 40 + periodWidth + block.day * width;
    const y = bodyTop + block.index * rowHeight;
    const kind = block.lessons[0]?.kind;
    ctx.fillStyle = kind === "tok" ? "#f7edd3" : kind === "national" ? "#f0f3f7" : kind ? "#eef6f1" : "#ffffff";
    ctx.fillRect(x, y, width, rowHeight * block.span);
    ctx.strokeStyle = "#dce5df";
    ctx.strokeRect(x, y, width, rowHeight * block.span);
    ctx.fillStyle = "#233b36";
    ctx.font = "19px 'Segoe UI', sans-serif";
    const text = block.lessons.map((l) => l.label).join(" / ");
    const lines = textLines(ctx, text, width - 24);
    if (lines.length * 25 + 30 > rowHeight * block.span) throw new Error("Lesson text does not fit in the image.");
    lines.forEach((line, i) => ctx.fillText(line, x + 12, y + 30 + i * 25));
    if (block.span === 2) {
      ctx.font = "16px 'Segoe UI', sans-serif";
      ctx.fillText(`${block.period} · ${block.start}–${block.end}`, x + 12, y + rowHeight * 2 - 20);
    }
  }
  const footer = bodyTop + 12 * rowHeight + 40;
  if (footer + 20 > canvas.height) throw new Error("Timetable exceeds the image size.");
  ctx.font = "17px 'Segoe UI', sans-serif";
  ctx.fillStyle = "#62736b";
  ctx.fillText("National sciences are grouped. Unmatched elective periods still need school confirmation.", 40, footer);
  return new Promise((resolve, reject) => canvas.toBlob((blob) =>
    blob ? resolve(blob) : reject(new Error("PNG export failed.")), "image/png"));
}

async function exportFile(format) {
  if (!current?.canExport || busy) {
    $("export-message").textContent = "Resolve clashes and confirm exactly two TOK periods before exporting.";
    return;
  }
  const version = revision;
  const payload = { ...classContext, selections: current.selections.map((c) => c.id), tokSelections: current.tokSelections };
  $("export-message").textContent = window.pagesRequest && format !== "png" ?
    "Preparing download… The first Excel or calendar export may take longer while the export tools load." : "Preparing download…";
  try {
    if (format === "ics") {
      if (!$("calendar-confirm").checked) throw new Error("Confirm the weekly schedule before exporting.");
      if (!$("start-date").value || !$("end-date").value) throw new Error("Choose the first and last calendar dates.");
      payload.calendar = {
        start: $("start-date").value, end: $("end-date").value, timezone: $("timezone").value.trim(),
        exclude: $("excluded-dates").value.split(",").map((s) => s.trim()).filter(Boolean),
      };
    }
    const response = await request(`/api/export/${format}`, payload);
    const blob = format === "png" ? await imageBlob(await response.json()) : await response.blob();
    if (version !== revision) throw new Error("Selections changed. Export the updated timetable instead.");
    download(blob, `Compass7-IB11-8.${format}`);
    $("export-message").textContent = `${format.toUpperCase()} download prepared.`;
  } catch (error) {
    $("export-message").textContent = `Export failed: ${error.message}`;
  }
}

function classAvailable() {
  return catalog.availableClasses.some((c) => c.grade === Number($("grade").value) && c.class === Number($("homeroom").value));
}

async function start() {
  try {
    catalog = await (await request("/api/catalog")).json();
    for (const [id, values, field] of [["grade", catalog.grades, "grade"], ["homeroom", catalog.classes, "class"]]) {
      for (const value of values) {
        const available = catalog.availableClasses.some((c) => c[field] === value);
        const option = node("option", "", `${value}${available ? "" : " — unavailable"}`);
        option.value = value;
        option.disabled = !available;
        $(id).append(option);
      }
      $(id).disabled = false;
      $(id).addEventListener("change", () => { $("continue").disabled = !classAvailable(); });
    }
    $("class-form").addEventListener("submit", (event) => {
      event.preventDefault();
      if (!classAvailable()) {
        setError("class-error", "Only Grade 11, Class 8 is available.");
        return;
      }
      classContext = { grade: Number($("grade").value), class: Number($("homeroom").value) };
      $("class-screen").hidden = true;
      $("workspace").hidden = false;
      $("class-controls").hidden = false;
      setError("class-error", "");
      invalidate();
      $("g1").focus();
    });
    $("change-class").addEventListener("click", () => {
      classContext = null;
      $("selection-form").reset();
      $("class-form").reset();
      $("continue").disabled = true;
      invalidate();
      $("workspace").hidden = true;
      $("class-controls").hidden = true;
      $("class-screen").hidden = false;
      $("grade").focus();
    });
    $("course-groups").replaceChildren(...catalog.groups.map((group, index) => {
      const wrapper = node("div", "course-group");
      const label = node("label");
      label.htmlFor = group.id;
      label.append(node("span", "group-number", index + 1), document.createTextNode(group.name));
      const select = node("select");
      select.id = group.id;
      select.name = group.id;
      select.required = true;
      const placeholder = node("option", "", "Choose subject + level");
      placeholder.value = "";
      select.append(placeholder);
      group.courses.forEach((course) => {
        const option = node("option", "", course.label + (course.available ? "" : " — unavailable"));
        option.value = course.id;
        option.disabled = !course.available;
        select.append(option);
      });
      select.addEventListener("change", invalidate);
      wrapper.append(label, select);
      return wrapper;
    }));
    $("example").disabled = false;
    $("example").addEventListener("click", () => {
      catalog.groups.forEach((group, i) => { $(group.id).value = catalog.example[i]; });
      invalidate();
    });
    $("reset").addEventListener("click", () => { $("selection-form").reset(); invalidate(); });
    $("selection-form").addEventListener("submit", (event) => {
      event.preventDefault();
      generate(current ? current.tokSelections : []);
    });
    exportButtons.forEach((id) => $(id).addEventListener("click", () => exportFile(id)));
  } catch (error) {
    setError("startup-error", `Could not load Compass7: ${error.message}. Check your connection and reload.`);
  }
}

start();
