// What the page knows, in one place, and a tiny event bus. Modules change `state` and `emit` what they changed; others `on` it.
export const DYNAMICS = ["fixed", "movable", "mobile", "transient"];

export const state = {
  summary: null,                 // GET /api/summary
  scene: null,                   // GET /api/scene at asOf, as believed at knownAt
  asOf: null,                    // world time shown, milliseconds
  knownAt: null,                 // record time the beliefs are cut at (ISO), null: latest
  looks: [],                     // the timeline: [{id, t (ms), files, annotations}], world-time order
  layers: { things: true, doubt: true, track: true, looks: true, free: true, unseen: true, labels: true, grid: true },
  filters: { kind: "", dynamics: new Set(DYNAMICS), doubt: 0, staleSeconds: null },
  selection: null,               // {type: "thing" | "look", id}
  highlights: new Set(),         // handles a search found
  sightings: null,               // the selected thing's sightings, when "Show sightings" is on
  clock: "still",                // what moves asOf, one at a time (Timeline.setClock): "still" the person, "play" playback, "live" the record's latest
  view: null,                    // {look, index} while looking through a sensor
  overlay: false,                // the stored frame behind the boxes
};

const listeners = new Map();

export function on(event, fn) {
  if (!listeners.has(event)) listeners.set(event, new Set());
  listeners.get(event).add(fn);
}

export function emit(event, detail) {
  for (const fn of listeners.get(event) || []) fn(detail);
}
