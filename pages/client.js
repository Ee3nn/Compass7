"use strict";

// Only the static build loads this adapter. Subject choices stay in the browser.
let timetableWorker;
let nextRequest = 0;
const pendingRequests = new Map();
const classesUrl = new URL(document.currentScript.dataset.classes, document.baseURI);

window.pagesRequest = async (path, payload) => {
  if (path === "/api/classes") return fetch(classesUrl, { cache: "no-cache" });
  const room = /^\/api\/catalog\/11\/([1-9]|10)$/.exec(path);
  if (room) return fetch(`./catalog-11-${room[1]}.json${classesUrl.search}`, { cache: "no-cache" });
  if (path === "/api/generate" || path === "/api/export/png") {
    if (catalog?.grade !== payload.grade || catalog?.class !== payload.class) {
      throw new Error("Select the matching Grade 11 homeroom first.");
    }
    const result = buildWeek(catalog, payload.selections, payload.tokSelections);
    if (path === "/api/export/png" && !result.canExport) throw new Error("Resolve clashes and confirm exactly two TOK periods before exporting.");
    return Response.json(result);
  }
  if (!timetableWorker) {
    timetableWorker = new Worker("./worker.js" + classesUrl.search);
    timetableWorker.onmessage = ({ data }) => {
      const request = pendingRequests.get(data.id);
      if (!request) return;
      pendingRequests.delete(data.id);
      if (data.error) request.reject(new Error(data.error));
      else request.resolve(new Response(data.body, { status: data.status, headers: { "Content-Type": data.mime } }));
    };
    timetableWorker.onerror = () => {
      for (const request of pendingRequests.values()) request.reject(new Error("Cannot load the timetable engine. Reload and try again."));
      pendingRequests.clear();
      timetableWorker.terminate();
      timetableWorker = null;
    };
  }
  const id = ++nextRequest;
  return new Promise((resolve, reject) => {
    pendingRequests.set(id, { resolve, reject });
    timetableWorker.postMessage({ id, path, payload });
  });
};
