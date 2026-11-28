"use strict";

let engine;
async function loadEngine() {
  const runtime = new URL("./runtime/", self.location.href).href;
  importScripts(`${runtime}pyodide.js`);
  const py = await loadPyodide({ indexURL: runtime });
  const archive = await fetch("./engine.zip" + self.location.search, { cache: "no-cache" });
  if (!archive.ok) throw new Error(`Timetable data failed to load (${archive.status}).`);
  py.unpackArchive(await archive.arrayBuffer(), "zip", { extractDir: "/compass7" });
  py.runPython(`
import sys, zoneinfo
sys.path.insert(0, "/compass7")
zoneinfo.reset_tzpath(["/compass7/zones"])
from pages_bridge import respond
`);
  return py.globals.get("respond");
}

self.onmessage = async ({ data: { id, path, payload } }) => {
  try {
    const respond = await (engine ??= loadEngine().catch(error => { engine = undefined; throw error; }));
    const packet = JSON.parse(respond(path, JSON.stringify(payload)));
    const bytes = Uint8Array.from(atob(packet.base64), c => c.charCodeAt(0));
    self.postMessage({ id, status: packet.status, mime: packet.mime, body: bytes.buffer }, [bytes.buffer]);
  } catch (error) {
    self.postMessage({ id, error: `Timetable engine: ${error.message}` });
  }
};
