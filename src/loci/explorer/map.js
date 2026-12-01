// The map in the 3D stage: builds a scene's objects (things, track, body, looks, free space, never-covered ground, grid), decides what
// shows (layer switches and filters), marks the selection and search hits, and answers clicks. It reads `state` and draws; it changes nothing.
import * as THREE from "three";
import { kindWord } from "./format.js";
import { Labels } from "./labels.js";
import { state } from "./state.js";
import { buildThing, mark } from "./things.js";
import * as trace from "./trace.js";

export class MapView {
  constructor(world) {
    this.world = world;
    this.entries = new Map();                 // handle -> drawn thing
    this.anchors = [];                        // {id, point}: where each look sits, for clicks
    this.looksById = new Map();
    this.unit = 0.5;                          // a frustum's nominal drawn length
    this.hover = null;                        // the handle under the mouse
    this.axisLabels = [];
    this.labels = new Labels(world, (item) => Boolean(item.handle) && (state.selection?.type === "thing" && state.selection.id === item.handle
                                                                       || state.highlights.has(item.handle) || this.hover === item.handle));
  }

  // Draw a scene afresh. `fit` also moves the camera to take it all in (the first scene).
  setScene(scene, fit) {
    const w = this.world;
    for (const name of ["grid", "things", "track", "body", "looks", "selection", "free", "coverage", "sightings"]) w.clear(name);
    const extent = Math.max(scene.bounds.max[0] - scene.bounds.min[0], scene.bounds.max[1] - scene.bounds.min[1]);
    this.unit = Math.min(0.9, Math.max(0.12, extent * 0.035));
    const axes = trace.buildAxes(Math.max(0.5, extent * 0.07));
    w.group("grid").add(trace.buildGrid(scene.bounds, scene.grid_m), axes);
    this.axisLabels = [];
    axes.traverse((o) => { if (o.isCSS2DObject) this.axisLabels.push({ object: o, rank: 0 }); });
    this.entries.clear();
    for (const thing of scene.things) {
      if (thing.frame !== "map" || !thing.centre) continue;
      const entry = buildThing(thing);
      entry.thing = thing;
      this.entries.set(thing.handle, entry);
      w.group("things").add(entry.root);
    }
    w.group("track").add(trace.buildTrack(scene.track));
    if (scene.track.length) w.group("body").add(trace.buildBody(state.summary?.body ?? null, scene.track[scene.track.length - 1]));
    const placed = scene.looks.filter((look) => look.frame === "map");
    this.looksById = new Map(scene.looks.map((look) => [look.id, look]));
    const looks = trace.buildLooks(placed, this.unit);
    this.anchors = looks.anchors;
    w.group("looks").add(looks.group);
    w.group("free").add(trace.buildFree(scene.free));
    w.group("coverage").add(trace.buildCoverage(scene.coverage));
    this.labels.set([...this.axisLabels, ...[...this.entries.values()].map((e) => ({ object: e.parts.label, handle: e.handle, rank: e.flat ? 1 : 0 }))]);
    if (fit) w.fit(scene.bounds);
    this.refresh();
  }

  passes(t) {
    const f = state.filters;
    if (f.kind && kindWord(t.kind) !== f.kind) return false;
    if (!f.dynamics.has(t.dynamics)) return false;
    if (f.doubt > 0 && !(t.within_m > f.doubt)) return false;
    if (f.staleSeconds !== null && t.last_seen && Date.parse(t.last_seen) > Date.parse(state.scene.as_of) - f.staleSeconds * 1000) return false;
    return true;
  }

  // Apply layer switches, filters, selection and search hits to what is drawn.
  refresh() {
    const { layers, selection, highlights } = state, w = this.world;
    for (const [handle, entry] of this.entries) {
      const shown = this.passes(entry.thing);
      entry.root.visible = shown;
      entry.parts.box.visible = entry.parts.arrow.visible = layers.things;
      entry.parts.shell.visible = layers.doubt;
      entry.parts.label.visible = shown && layers.labels;
      mark(entry, selection?.type === "thing" && selection.id === handle, highlights.has(handle));
    }
    const through = Boolean(state.view);                     // through a sensor, the other looks, the track, the body and the grid are in the way
    w.group("grid").visible = layers.grid && !through;
    for (const item of this.axisLabels) item.object.visible = layers.grid && !through;      // a label hides only itself, not with its group
    w.group("track").visible = w.group("body").visible = layers.track && !through;
    w.group("looks").visible = layers.looks && !through;
    w.group("free").visible = layers.free;
    w.group("coverage").visible = layers.unseen && !(state.view && state.overlay);
    w.clear("selection");
    if (selection?.type === "look" && this.looksById.has(selection.id) && state.view?.look !== selection.id) {
      w.group("selection").add(trace.buildSelectedLook(this.looksById.get(selection.id), this.unit * 3));
    }
    w.clear("sightings");
    if (state.sightings) w.group("sightings").add(trace.buildSightings(state.sightings));
    w.invalidate();
  }

  // The thing under the mouse shows its label even where labels are thinned.
  setHover(handle) {
    if (handle === this.hover) return;
    this.hover = handle;
    this.world.invalidate();
  }

  thingAt(event) {
    const meshes = [...this.entries.values()].filter((e) => e.root.visible && this.world.group("things").visible && e.parts.box.visible).flatMap((e) => e.pick);
    const hit = this.world.pick(event, meshes);
    for (let o = hit?.object; o; o = o.parent) if (o.userData.handle) return o.userData.handle;
    return null;
  }

  // The look whose sensor lies nearest the click on screen, within `pixels`.
  lookAt(event, pixels = 14) {
    if (!this.world.group("looks").visible) return null;
    const rect = this.world.renderer.domElement.getBoundingClientRect();
    const [x, y] = [event.clientX - rect.left, event.clientY - rect.top];
    let best = null, bestDistance = pixels;
    for (const anchor of this.anchors) {
      const p = this.world.project(anchor.point);
      const d = p.behind ? Infinity : Math.hypot(p.x - x, p.y - y);
      if (d < bestDistance) [best, bestDistance] = [anchor.id, d];
    }
    return best;
  }

  // Bring the camera to a point: nearer, looking at it, keeping the viewing direction.
  focus(point, distance) {
    const { camera, controls } = this.world;
    const direction = camera.position.clone().sub(controls.target).normalize();
    controls.target.copy(point);
    camera.position.copy(point).addScaledVector(direction, distance);
    controls.update();
    this.world.invalidate();
  }

  focusThing(handle) {
    const entry = this.entries.get(handle);
    if (entry) this.focus(entry.root.position, Math.max(2.5, entry.reach * 5));
  }

  focusLook(id) {
    const look = this.looksById.get(id);
    if (look?.views.length) this.focus(new THREE.Vector3(...look.views[0].apex), this.unit * 8);
  }
}
