// The timeline: a world-time slider over the whole record with a tick at every look, play and pause, and a second slider for knowledge
// time ("believed at": the record as it stood then). It only reports what the person chose; app.js asks the server for the map.
import { iso, ms, utc } from "./format.js";
import { state } from "./state.js";

const $ = (id) => document.getElementById(id);
const THUMB = 8;                                        // half the slider thumb: ticks line up with the values the thumb reaches
const PLAY_SECONDS = 24;                                // the whole record plays in this long at 1x

export class Timeline {
  constructor({ onTime, onKnown, onLook }) {
    this.onTime = onTime;
    this.onKnown = onKnown;
    this.onLook = onLook;
    this.slider = $("slider");
    this.known = $("known");
    this.canvas = $("ticks");
    this.first = 0;
    this.last = 1;
    this.playback = 0;                                  // which playback the animation frames belong to: a frame of an earlier one stops
    this.slider.addEventListener("input", () => { this.setClock("still"); this.onTime(Number(this.slider.value)); this.show(); });
    $("play").addEventListener("click", () => (state.clock === "play" ? this.setClock("still") : this.play()));
    $("prev").addEventListener("click", () => this.step(-1));
    $("next").addEventListener("click", () => this.step(1));
    this.canvas.addEventListener("click", (e) => this.clickTick(e));
    $("known-latest").addEventListener("change", () => this.knownChanged());
    this.known.addEventListener("input", () => this.knownChanged());
    window.addEventListener("keydown", (e) => {
      if (e.code === "Space" && !/^(INPUT|SELECT|BUTTON|TEXTAREA)$/.test(document.activeElement?.tagName || "")) { e.preventDefault(); $("play").click(); }
    });
    new ResizeObserver(() => this.draw()).observe(this.canvas);
  }

  // The record's world-time span (ms); keeps the thumb where it is in time.
  setSpan(first, last) {
    [this.first, this.last] = [first, Math.max(last, first + 1)];
    this.slider.min = this.first;
    this.slider.max = this.last;
    this.draw();
    this.show();
  }

  setKnownRange(from, to) {
    this.known.min = ms(from);
    this.known.max = ms(to);
    if ($("known-latest").checked) this.known.value = this.known.max;
    this.showKnown();
  }

  setTime(t) {
    this.slider.value = t;
    this.show();
  }

  show() {
    $("clock").textContent = utc(iso(Number(this.slider.value)));
    this.draw();
  }

  showKnown() {
    const latest = $("known-latest").checked;
    this.known.disabled = latest;
    $("known-clock").textContent = latest ? "latest" : utc(iso(Number(this.known.value)));
  }

  knownChanged() {
    const latest = $("known-latest").checked;
    if (latest) this.known.value = this.known.max;
    this.showKnown();
    // up to the last microsecond of the chosen millisecond: a record time is stored to the microsecond
    this.onKnown(latest ? null : iso(Number(this.known.value)).replace("Z", "999Z"));
  }

  // Jump the "believed at" slider to a record time (a look's `recorded_at`).
  setKnown(recordedAt) {
    $("known-latest").checked = false;
    this.known.value = Math.min(Number(this.known.max), Math.max(Number(this.known.min), ms(recordedAt)));
    this.showKnown();
    this.onKnown(recordedAt.length > 24 ? recordedAt : iso(ms(recordedAt)).replace("Z", "999Z"));
  }

  step(direction) {
    const t = Number(this.slider.value);
    const next = direction > 0 ? state.looks.find((look) => look.t > t + 0.5) : [...state.looks].reverse().find((look) => look.t < t - 0.5);
    if (next) { this.setClock("still"); this.onLook(next.id, next.t); }
  }

  clickTick(event) {
    const rect = this.canvas.getBoundingClientRect();
    let best = null, bestDistance = 7;
    for (const look of state.looks) {
      const d = Math.abs(this.x(look.t, rect.width) - (event.clientX - rect.left));
      if (d < bestDistance) [best, bestDistance] = [look, d];
    }
    if (best) { this.setClock("still"); this.onLook(best.id, best.t); }
  }

  x(t, width) {
    return THUMB + ((t - this.first) / (this.last - this.first)) * (width - 2 * THUMB);
  }

  // A tick for every look (taller where the agent annotated it), the selected look in the accent colour.
  draw() {
    const dpr = window.devicePixelRatio || 1, width = this.canvas.clientWidth, height = this.canvas.clientHeight;
    if (!width) return;
    this.canvas.width = Math.round(width * dpr);
    this.canvas.height = Math.round(height * dpr);
    const g = this.canvas.getContext("2d");
    g.scale(dpr, dpr);
    const selected = state.selection?.type === "look" ? state.selection.id : null;
    for (const look of state.looks) {
      const x = Math.round(this.x(look.t, width)) + 0.5;
      g.strokeStyle = look.id === selected ? "#5ab0ff" : look.annotations ? "#8fa4be" : "#4a586b";
      g.lineWidth = look.id === selected ? 2 : 1;
      g.beginPath();
      g.moveTo(x, height);
      g.lineTo(x, look.id === selected ? 0 : look.annotations ? 4 : 9);
      g.stroke();
    }
  }

  // What moves the time from now on (state.clock), and the two controls that show it: the one place it changes.
  setClock(clock) {
    state.clock = clock;
    $("play").textContent = clock === "play" ? "⏸" : "▶";
    $("live").checked = clock === "live";
  }

  play() {
    if (Number(this.slider.value) >= this.last) this.slider.value = this.first;
    this.setClock("play");
    const playback = ++this.playback;
    let before = performance.now();
    const tick = (now) => {
      if (playback !== this.playback || state.clock !== "play") return;
      const dt = (now - before) / 1000;
      before = now;
      const t = Math.min(this.last, Number(this.slider.value) + ((this.last - this.first) / PLAY_SECONDS) * Number($("speed").value) * dt);
      this.slider.value = t;
      this.show();
      this.onTime(t);
      if (t >= this.last) this.setClock("still"); else requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
}
