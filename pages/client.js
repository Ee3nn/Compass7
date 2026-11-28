"use strict";

// Only the static build loads this adapter. Subject choices stay in the browser.
let timetableWorker;
let nextRequest = 0;
const pendingRequests = new Map();
const catalogUrl = document.currentScript.dataset.catalog || "./catalog.json";

window.pagesRequest = async (path, payload) => {
  if (path === "/api/catalog") return fetch(catalogUrl, { cache: "no-cache" });
  if (path === "/api/generate" || path === "/api/export/png") {
    if (!catalog.availableClasses.some(c => c.grade === payload.grade && c.class === payload.class)) {
      throw new Error("Only Grade 11, Class 8 is available in this prototype.");
    }
    const result = buildWeek(catalog, payload.selections, payload.tokSelections);
    if (path === "/api/export/png" && !result.canExport) throw new Error("Resolve clashes and confirm exactly two TOK periods before exporting.");
    return Response.json(result);
  }
  if (!timetableWorker) {
    timetableWorker = new Worker("./worker.js" + new URL(catalogUrl, document.baseURI).search);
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
