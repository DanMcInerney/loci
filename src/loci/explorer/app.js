// The explorer page: asks the server for the map at a world time (as believed at a record time), draws it, and lets a person move through
// time, look at one look or one thing, search, filter, and look through a sensor. It never writes; every request is a GET (explore.py).
import { api, coalesced } from "./api.js";
import { clear, h, iso, ms } from "./format.js";
import { LookView } from "./look-view.js";
import { MapView } from "./map.js";
import { showError, showLook, showThing } from "./inspector.js";
import { clearResults, initSidebar, setKinds, setResults, setThings } from "./sidebar.js";
import { on, state } from "./state.js";
import { Timeline } from "./timeline.js";
import { createWorld } from "./world.js";

const $ = (id) => document.getElementById(id);
const POLL_MS = 3000;
const CLICK_PX = 5;

const world = createWorld($("gl"));
const map = new MapView(world);
let timeline, lookView, fitted = false, polled = null;

// --- the map at a time -------------------------------------------------------------------------------------------------------------

const holdsAnything = (scene) => scene.things.length > 0 || scene.looks.length > 0;

// Ask for the scene at the chosen times; if the person moved on meanwhile, ask once more for the latest choice (also when this one failed).
const refreshScene = coalesced(async (due) => {
  try {
    state.scene = await api("/api/scene", { as_of: iso(state.asOf), known_at: state.knownAt });
    map.setScene(state.scene, !fitted);
    fitted = fitted || holdsAnything(state.scene);             // an empty place has nothing to fit: its first look still gets the camera
    setKinds(state.scene);
    afterRefresh();
    hud();
    if (state.selection?.type === "thing" && !due()) loadThing(state.selection.id);
  } catch (error) {
    hud(error);
  }
});

function afterRefresh() {
  setThings(state.scene, (t) => map.passes(t), selectThing);
  $("empty").hidden = holdsAnything(state.scene);
  $("empty").textContent = "Nothing has been remembered in this place yet. The map fills in as the agent writes; turn Live on to watch.";
}

function hud(error) {
  const s = state.scene;
  const box = $("hud");
  clear(box);
  if (!s) {                                                    // no map yet: the page has only the error to show
    $("empty").hidden = !error;
    if (error) $("empty").textContent = error.message;
    return;
  }
  const shown = s.things.filter((t) => t.frame === "map" && t.centre && map.passes(t)).length;
  box.append(h("div", {}, h("b", { text: "Map at " }), s.as_of.replace("T", " ").replace("Z", " UTC")),
             h("div", {}, `believed ${s.known_at ? "as of " + s.known_at.replace("T", " ").replace(/\.\d+Z/, " UTC") : "latest"}`),
             h("div", {}, `${shown} of ${s.things.length} things shown · ${s.looks_total} looks · grid ${s.grid_m} m`));
  if (error) box.append(h("div", { class: "error", text: error.message }));
}

function setAsOf(t) {
  state.asOf = t;
  timeline.setTime(t);
  refreshScene();
}

// --- looks and things --------------------------------------------------------------------------------------------------------------

// The inspector shows one selection. `token` is the latest request that may still show anything; `chosen` is true from a person choosing a
// thing until it first shows, so that first answer starts at its top and reports a failure, and a later refresh keeps their place in silence.
let token = 0, chosen = false;

function close() {
  token++;                                                     // what is on its way has nowhere to show
  state.selection = null;
  state.sightings = null;
  $("inspector").hidden = true;
  map.refresh();
  afterRefresh();
  timeline.draw();
}

const context = () => ({
  close, thing: selectThing, look: selectLook, focus: (handle) => map.focusThing(handle),
  sightings: (on) => { state.sightings = on ? state.currentThing.sightings : null; map.refresh(); },
  viewFrom: () => lookView.enter(state.currentLook, 0),
  believedThen: () => timeline.setKnown(state.currentLook.written),
});

async function loadThing(handle) {
  const mine = ++token;
  try {
    const detail = await api(`/api/thing/${encodeURIComponent(handle)}`, { as_of: iso(state.asOf), known_at: state.knownAt });
    if (mine !== token) return;
    state.currentThing = detail;
    if (state.sightings) state.sightings = detail.sightings;
    $("inspector").hidden = false;
    const scrolled = $("inspector").scrollTop;
    showThing($("inspector"), detail, context());
    $("inspector").scrollTop = chosen ? 0 : scrolled;
    chosen = false;
    map.refresh();
  } catch (error) {
    if (mine !== token || !chosen) return;
    chosen = false;
    $("inspector").hidden = false;
    showError($("inspector"), error, close);
  }
}

function selectThing(handle) {
  chosen = true;
  state.selection = { type: "thing", id: handle };
  state.sightings = null;
  map.refresh();
  afterRefresh();
  timeline.draw();
  loadThing(handle);
}

async function selectLook(id) {
  const mine = ++token;
  state.selection = { type: "look", id };
  state.sightings = null;
  map.refresh();
  timeline.draw();
  try {
    const detail = await api(`/api/look/${encodeURIComponent(id)}`, { known_at: state.knownAt });
    if (mine !== token) return;
    state.currentLook = detail;
    $("inspector").hidden = false;
    showLook($("inspector"), detail, context());
    $("inspector").scrollTop = 0;
    if (state.view) lookView.enter(detail, 0);
  } catch (error) {
    if (mine !== token) return;
    $("inspector").hidden = false;
    showError($("inspector"), error, close);
  }
}

// --- search ------------------------------------------------------------------------------------------------------------------------

let searches = 0;                                              // the latest search: an older answer arriving after it is dropped

function clearSearch() {
  searches++;
  state.highlights.clear();
  clearResults();
  map.refresh();
}

async function search(what) {
  if (!what) { clearSearch(); return; }
  const mine = ++searches;
  try {
    const reply = await api("/api/search", { what, as_of: iso(state.asOf), known_at: state.knownAt });
    if (mine !== searches) return;
    state.highlights = new Set((reply.data.items || []).filter((i) => i.id).map((i) => i.id));
    setResults(reply, (handle) => { selectThing(handle); map.focusThing(handle); }, clearSearch);
    map.refresh();
  } catch (error) {
    hud(error);
  }
}

// --- clicks in the 3D view -------------------------------------------------------------------------------------------------------

let down = null;
$("gl").addEventListener("pointerdown", (e) => { down = [e.clientX, e.clientY]; });
$("gl").addEventListener("pointerup", (e) => {
  if (!down || e.button !== 0 || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > CLICK_PX) return;
  const handle = map.thingAt(e);
  if (handle) selectThing(handle);
  else {
    const look = map.lookAt(e);
    if (look) selectLook(look);
  }
});
let hovered = 0;
$("gl").addEventListener("pointermove", (e) => {
  const now = performance.now();
  if (e.buttons || now - hovered < 80) return;
  hovered = now;
  map.setHover(map.thingAt(e));
});
$("gl").addEventListener("pointerleave", () => map.setHover(null));
window.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (state.view) lookView.exit(); else close();
});

// --- the record as it grows ----------------------------------------------------------------------------------------------------------

async function loadLooks() {
  const looks = [];
  let after = null;
  do {
    const page = await api("/api/looks", { limit: 1000, after });
    looks.push(...page.looks.map((l) => ({ ...l, t: ms(l.t) })));
    after = page.next;
  } while (after);
  state.looks = looks;
}

function applySummary(summary) {
  state.summary = summary;
  $("place").textContent = summary.place;
  $("counts").textContent = `${summary.counts.looks} looks · ${summary.counts.things} things · ${summary.counts.files} files`;
  if (summary.span) timeline.setSpan(ms(summary.span.first), ms(summary.span.last));
  if (summary.recorded) timeline.setKnownRange(summary.recorded_from, summary.recorded);
}

// The first load. Until a first scene has arrived every poll tries it again, so a page opened at a bad moment recovers by itself.
async function firstLoad() {
  const summary = await api("/api/summary");
  await loadLooks();
  polled = summary.tip.join();
  applySummary(summary);
  state.asOf = summary.span ? ms(summary.span.last) : Date.now();
  timeline.setTime(state.asOf);
  await refreshScene();
  if (state.scene) timeline.setClock(summary.recorded !== null && Date.now() - ms(summary.recorded) < 60000 ? "live" : "still");
}

// Every few seconds: has the record grown? If so, take the new looks; with Live on, follow the latest time. A tip counts as taken only
// once its looks are in, so a failed load is tried again on the next poll.
const poll = coalesced(async () => {
  try {
    if (!state.scene) { await firstLoad(); return; }
    const summary = await api("/api/summary");
    hud();                                                     // the server answered: an earlier error no longer stands
    if (summary.tip.join() === polled) return;
    await loadLooks();
    polled = summary.tip.join();
    applySummary(summary);
    if (state.clock === "live" && summary.span) setAsOf(ms(summary.span.last)); else timeline.draw();
  } catch (error) {
    hud(error);
  }
});

// --- start ---------------------------------------------------------------------------------------------------------------------------

async function start() {
  lookView = new LookView(world, () => { map.refresh(); });
  timeline = new Timeline({
    onTime: (t) => { state.asOf = t; refreshScene(); },
    onKnown: (known) => { state.knownAt = known; refreshScene(); if (state.selection?.type === "look") selectLook(state.selection.id); },
    onLook: (id, t) => { setAsOf(t); selectLook(id); },
  });
  initSidebar({ onSearch: search });
  on("layers", () => map.refresh());
  on("filters", () => { map.refresh(); afterRefresh(); hud(); });
  $("live").addEventListener("change", (e) => { timeline.setClock(e.target.checked ? "live" : "still"); if (e.target.checked) { polled = null; poll(); } });
  await poll();
  setInterval(poll, POLL_MS);
}

start();
