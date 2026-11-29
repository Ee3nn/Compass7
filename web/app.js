"use strict";

const $ = (id) => document.getElementById(id);
const exportButtons = ["png", "xlsx", "ics"];
let catalog;
let directory;
let classContext = null;
let current = null;
let revision = 0;
let customColors = {};
const colorStorage = () => `compass7.ib${catalog.grade}-${catalog.class}.class-colors`;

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

function refreshWeek(tokSelections = current?.tokSelections || []) {
  revision++;
  $("export-message").textContent = "";
  const result = buildWeek(catalog, selectedIds(), tokSelections, true);
  current = result;
  const count = result.selections.length;
  $("selection-count").textContent = `${count} of 6 selected`;
  $("level-count").textContent = `${result.hlCount} HL / ${count - result.hlCount} SL`;
  const clashing = result.conflicts.length > 0;
  const issues = [result.selectionIssue, clashing ? `Clash: ${result.conflicts.join(", ")}. Change a subject or remove the overlapping TOK.` : ""].filter(Boolean);
  setError("selection-error", issues.join(" "));
  const remaining = [];
  if (count < 6) remaining.push(`Select ${6 - count} more subject${count === 5 ? "" : "s"}`);
  if (result.tokCount < 2) remaining.push(`Confirm ${2 - result.tokCount} more TOK period${result.tokCount === 1 ? "" : "s"}`);
  $("preview-status").textContent = result.canExport ? "Ready to export" : issues.length ? "Check highlighted selections" : remaining.join(" · ");
  $("preview-status").classList.toggle("generated", result.canExport);
  $("export-hint").textContent = result.canExport ? "Your timetable is ready to export." :
    issues.length ? "Resolve the selection warnings before exporting." : remaining.join(" · ");
  $("ib-count").textContent = result.ibPeriods;
  $("national-count").textContent = result.nationalPeriods;
  $("hl-sl").textContent = $("level-count").textContent;
  $("tok-count").textContent = `${result.tokCount} / 2 TOK confirmed`;
  $("warnings").replaceChildren(...result.warnings.map((w) => node("li", "", w)));
  renderColors(result);
  drawTable(result);
  exportButtons.forEach(id => { $(id).disabled = !result.canExport; });
}

function toggleTok(id) {
  const chosen = current.tokSelections;
  refreshWeek(chosen.includes(id) ? chosen.filter(key => key !== id) : [...chosen, id]);
  document.querySelector(`[data-tok="${id}"]`)?.focus({ preventScroll: true });
}

function classColor(label) {
  return customColors[label] || catalog.colors[label];
}

function ink(hex) {
  const [r, g, b] = hex.slice(1).match(/../g).map(c => parseInt(c, 16) / 255)
    .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * r + .7152 * g + .0722 * b < .179 ? "#ffffff" : "#000000";
}

function paint(element, label) {
  const color = classColor(label);
  element.style.backgroundColor = color;
  element.style.color = ink(color);
}

function storeColors() {
  try {
    localStorage.setItem(colorStorage(), JSON.stringify(customColors));
    $("color-note").textContent = "Saved in this browser. Colors also apply to PNG and Excel.";
  } catch {
    $("color-note").textContent = "Colors apply for this visit; your browser could not save them.";
  }
}

function renderColors(result) {
  const labels = new Set([...result.selections.map(c => c.label), "TOK",
    ...catalog.week.map(s => s.national).filter(Boolean)]);
  $("class-colors").replaceChildren(...[...labels].map(name => {
    const label = node("label", "color-choice");
    const input = node("input");
    input.type = "color";
    input.value = classColor(name);
    input.addEventListener("input", () => {
      customColors[name] = input.value;
      revision++;
      $("export-message").textContent = "";
      drawTable(current);
    });
    input.addEventListener("change", storeColors);
    label.append(input, document.createTextNode(name));
    return label;
  }));
}

function drawTable(result) {
  const table = $("timetable");
  table.replaceChildren(node("caption", "sr-only", `Grade ${result.grade} Class ${result.class} weekly timetable`));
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
      if (block.conflict) td.append(node("span", "conflict-label", "\u26a0 Time clash"));
      else if (block.lessons.length) paint(td, block.lessons[0].label);
      block.lessons.forEach((lesson) => {
        const label = node("div", "lesson", lesson.label);
        if (block.conflict) paint(label, lesson.label);
        td.append(label);
      });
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
        button.disabled = !option.confirmed && (option.blocked || option.dayTaken || full);
        button.style.borderLeft = `5px solid ${classColor("TOK")}`;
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
  ctx.fillText(`Grade ${result.grade} · Class ${result.class}`, 138, 60);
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
    const color = block.lessons.length ? classColor(block.lessons[0].label) : "#ffffff";
    ctx.fillStyle = color;
    ctx.fillRect(x, y, width, rowHeight * block.span);
    ctx.strokeStyle = "#dce5df";
    ctx.strokeRect(x, y, width, rowHeight * block.span);
    ctx.fillStyle = ink(color);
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
  if (!current?.canExport) {
    $("export-message").textContent = "Resolve clashes and confirm exactly two TOK periods before exporting.";
    return;
  }
  const version = revision;
  const payload = { ...classContext, selections: current.selections.map((c) => c.id), tokSelections: current.tokSelections };
  if (format === "xlsx") {
    const active = new Set(current.slots.flatMap(s => s.lessons.map(l => l.label)));
    payload.colors = Object.fromEntries(Object.entries(customColors).filter(([label]) => active.has(label)));
  }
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
    download(blob, `Compass7-IB${payload.grade}-${payload.class}.${format}`);
    $("export-message").textContent = `${format.toUpperCase()} download prepared.`;
  } catch (error) {
    $("export-message").textContent = `Export failed: ${error.message}`;
  }
}

function classAvailable() {
  return directory.availableClasses.some((c) => c.grade === Number($("grade").value) && c.class === Number($("homeroom").value));
}

async function start() {
  try {
    directory = await (await request("/api/classes")).json();
    if (typeof buildWeek !== "function" || !Array.isArray(directory.availableClasses)) {
      throw new Error("Missing or outdated timetable files. Hard refresh this page (Ctrl+Shift+R on Windows)");
    }
    for (const [id, values, field] of [["grade", directory.grades, "grade"], ["homeroom", directory.classes, "class"]]) {
      for (const value of values) {
        const available = directory.availableClasses.some((c) => c[field] === value);
        const option = node("option", "", `${value}${available ? "" : " — unavailable"}`);
        option.value = value;
        option.disabled = !available;
        $(id).append(option);
      }
      $(id).disabled = false;
      $(id).addEventListener("change", () => { $("continue").disabled = !classAvailable(); });
    }
    $("class-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!classAvailable()) {
        setError("class-error", "Choose a Grade 11 IB homeroom from 1 to 10.");
        return;
      }
      const context = { grade: Number($("grade").value), class: Number($("homeroom").value) };
      $("continue").disabled = $("grade").disabled = $("homeroom").disabled = true;
      $("continue").textContent = "Loading…";
      setError("class-error", "");
      try {
        const next = await (await request(`/api/catalog/${context.grade}/${context.class}`)).json();
        if (next.grade !== context.grade || next.class !== context.class || next.week?.length !== 60 || !next.colors?.TOK) {
          throw new Error("Missing or mismatched timetable data. Refresh and retry.");
        }
        catalog = next;
        classContext = context;
        prepareSubjects();
        refreshWeek([]);
      } catch (error) {
        classContext = current = catalog = null;
        setError("class-error", `Could not load IB${context.grade}.${context.class}: ${error.message}`);
        return;
      } finally {
        $("continue").disabled = $("grade").disabled = $("homeroom").disabled = false;
        $("continue").textContent = "Continue";
      }
      $("current-class").textContent = `Grade ${context.grade} · Class ${context.class}`;
      $("class-screen").hidden = true;
      $("workspace").hidden = false;
      $("class-controls").hidden = false;
      setError("class-error", "");
      $("g1").focus();
    });
    $("change-class").addEventListener("click", () => {
      classContext = null;
      $("selection-form").reset();
      $("class-form").reset();
      $("continue").disabled = true;
      revision++;
      current = null;
      $("workspace").hidden = true;
      $("class-controls").hidden = true;
      $("class-screen").hidden = false;
      $("grade").focus();
    });
    function prepareSubjects() {
      customColors = {};
      $("color-note").textContent = "Saved in this browser. Colors also apply to PNG and Excel.";
      try {
        const saved = JSON.parse(localStorage.getItem(colorStorage()) || "{}");
        customColors = Object.fromEntries(Object.entries(saved).filter(([k, v]) =>
          Object.hasOwn(catalog.colors, k) && typeof v === "string" && /^#[\da-f]{6}$/i.test(v)));
      } catch {
        $("color-note").textContent = "Saved colors could not be loaded. Default colors are in use.";
      }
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
      select.addEventListener("change", () => refreshWeek());
      wrapper.append(label, select);
      return wrapper;
      }));
    }
    $("example").disabled = false;
    $("example").addEventListener("click", () => {
      catalog.groups.forEach((group, i) => { $(group.id).value = catalog.example[i]; });
      refreshWeek();
    });
    $("reset").addEventListener("click", () => { $("selection-form").reset(); refreshWeek([]); });
    $("selection-form").addEventListener("submit", event => event.preventDefault());
    $("reset-colors").addEventListener("click", () => { customColors = {}; storeColors(); refreshWeek(); });
    exportButtons.forEach((id) => $(id).addEventListener("click", () => exportFile(id)));
  } catch (error) {
    setError("startup-error", `Could not load Compass7: ${error.message}. Check your connection and reload.`);
  }
}

start();
