"use strict";

// Only the static build loads this adapter. Subject choices stay in the browser.
let timetableWorker;
let nextRequest = 0;
const pendingRequests = new Map();

window.pagesRequest = async (path, payload) => {
  if (path === "/api/catalog") return fetch("./catalog.json");
  if (!timetableWorker) {
    timetableWorker = new Worker("./worker.js");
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
