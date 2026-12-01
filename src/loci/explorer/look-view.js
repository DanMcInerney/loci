// "View from this look": the 3D camera goes to a sensor's pose and field of view, with the stored frame beside the view, and optionally
// behind the boxes at the same projection. The stored file is shown as it is; the overlay is only this page's layout.
import { h } from "./format.js";
import { emit, state } from "./state.js";

const $ = (id) => document.getElementById(id);

export class LookView {
  constructor(world, onExit) {
    this.world = world;
    this.onExit = onExit;
    this.look = null;
    this.file = null;
    this.aspect = null;                                     // width / height of the stored frame once it has loaded
    $("back").addEventListener("click", () => this.exit());
    $("overlay").addEventListener("change", (e) => { state.overlay = e.target.checked; this.apply(); });
    $("framecard-img").addEventListener("load", (e) => { this.aspect = e.target.naturalWidth / e.target.naturalHeight; this.layout(); });
    new ResizeObserver(() => this.layout()).observe($("viewport"));
  }

  // The first image of the look taken by this sensor, else the look's first image.
  frameFor(look, view) {
    const images = look.files.filter((f) => f.media_type.startsWith("image/"));
    return images.find((f) => f.sensor === view.sensor) || images[0] || null;
  }

  enter(look, index = 0) {
    const view = look.views[index];
    if (!view) return;
    this.look = look;
    this.file = this.frameFor(look, view);
    state.view = { look: look.id, index };
    this.aspect = null;
    const card = $("framecard");
    card.hidden = false;
    $("framecard-title").textContent = `${this.file ? this.file.name : look.id}  ·  ${view.sensor}`;
    const image = $("framecard-img");
    image.hidden = !this.file;
    if (this.file) image.src = this.file.url;
    $("overlay").disabled = !this.file;
    $("framecard-note").textContent = this.file ? "The frame is shown as stored; the overlay is drawn in this browser only." : "This look holds no image to show.";
    this.picker(look, index);
    this.world.lookThrough(view);
    this.apply();
  }

  // A look with several sensors offers each one's view.
  picker(look, index) {
    document.getElementById("view-sensor")?.remove();
    if (look.views.length < 2) return;
    const select = h("select", { id: "view-sensor", "aria-label": "Sensor" }, look.views.map((v, i) => h("option", { value: i, text: v.sensor, selected: i === index })));
    select.addEventListener("change", () => this.enter(look, Number(select.value)));
    $("framecard-title").after(select);
  }

  apply() {
    const behind = Boolean(state.view && state.overlay && this.file);
    const under = $("frame-under");
    under.hidden = !behind;
    if (behind) under.src = this.file.url;
    this.world.transparent(behind);
    $("overlay").checked = state.overlay;
    $("framecard").classList.toggle("compact", behind);          // the frame is already behind the boxes: the card gets out of its way
    this.layout();
    emit("layers");
  }

  // The stage is the whole viewport, or, with the frame behind, a box with the frame's shape so the projection and the frame agree.
  layout() {
    const stage = $("stage"), viewport = $("viewport");
    const behind = state.view && state.overlay && this.file && this.aspect;
    let [width, height] = [viewport.clientWidth, viewport.clientHeight];
    if (behind) [width, height] = width / height > this.aspect ? [height * this.aspect, height] : [width, width / this.aspect];
    stage.style.width = `${Math.floor(width)}px`;
    stage.style.height = `${Math.floor(height)}px`;
  }

  exit() {
    if (!state.view) return;
    state.view = null;
    this.look = this.file = null;
    $("framecard").hidden = true;
    $("frame-under").hidden = true;
    this.world.transparent(false);
    this.world.leaveSensor();
    this.layout();
    emit("layers");
    this.onExit();
  }
}
