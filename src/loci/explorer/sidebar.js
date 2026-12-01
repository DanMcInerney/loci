// The left side: layer switches, filters, the list of things, search results, and the key. It changes `state.layers` and `state.filters`
// and says so; drawing is map.js's job.
import { clear, h, kindColor, kindWord } from "./format.js";
import { DYNAMICS, emit, state } from "./state.js";

const $ = (id) => document.getElementById(id);
const LAYERS = [["things", "Things"], ["doubt", "Doubt shells"], ["labels", "Labels"], ["track", "Track"], ["looks", "Looks"],
                ["free", "Free space"], ["unseen", "Never covered"], ["grid", "Grid"]];
const KEY = [["#ffc857", "latest look and the body"], ["#8fd0ff", "a look (older: dimmer)"], ["#3ddc97", "space the agent stated free"],
             ["#ff8a4c", "never inside any camera's cone"], ["#8fd0ff", "dashed edges: the sensor stated no vertical field", true], ["#b2c4dd", "box: a believed thing; shell: its 95% doubt"]];

export function initSidebar({ onSearch }) {
  const switches = $("layers");
  for (const [name, label] of LAYERS) {
    switches.append(h("label", { class: "check" }, h("input", { type: "checkbox", checked: state.layers[name], onchange: (e) => {
      state.layers[name] = e.target.checked;
      emit("layers");
    } }), label));
  }
  const chips = $("f-dynamics");
  for (const dynamics of DYNAMICS) {
    const chip = h("button", { class: "chip", type: "button", "aria-pressed": "true", text: dynamics, onclick: () => {
      const on = state.filters.dynamics.has(dynamics);
      if (on) state.filters.dynamics.delete(dynamics); else state.filters.dynamics.add(dynamics);
      chip.setAttribute("aria-pressed", String(!on));
      emit("filters");
    } });
    chips.append(chip);
  }
  $("f-kind").addEventListener("change", (e) => { state.filters.kind = e.target.value; emit("filters"); });
  $("f-doubt").addEventListener("input", (e) => { state.filters.doubt = Math.max(0, Number(e.target.value) || 0); emit("filters"); });
  const stale = () => {
    const n = parseFloat($("f-stale").value);
    state.filters.staleSeconds = Number.isFinite(n) ? n * Number($("f-stale-unit").value) : null;
    emit("filters");
  };
  $("f-stale").addEventListener("input", stale);
  $("f-stale-unit").addEventListener("change", stale);
  $("f-reset").addEventListener("click", () => {
    state.filters.kind = "";
    state.filters.dynamics = new Set(DYNAMICS);
    state.filters.doubt = 0;
    state.filters.staleSeconds = null;
    $("f-kind").value = "";
    $("f-doubt").value = 0;
    $("f-stale").value = "";
    chips.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", "true"));
    emit("filters");
  });
  $("search-form").addEventListener("submit", (e) => { e.preventDefault(); onSearch($("search").value.trim()); });
  const key = $("key");
  for (const [color, text, broken] of KEY) {
    key.append(h("div", {}, h("i", { style: broken ? `border-top:2px dashed ${color};height:0` : `background:${color}` }), text));
  }
}

// The kinds in the scene fill the kind filter; the current choice stays if it is still there.
export function setKinds(scene) {
  const select = $("f-kind");
  const kinds = [...new Set(scene.things.map((t) => kindWord(t.kind)))].sort();
  clear(select).append(h("option", { value: "", text: "all kinds" }), ...kinds.map((k) => h("option", { value: k, text: k })));
  select.value = kinds.includes(state.filters.kind) ? state.filters.kind : "";
}

// Every thing of the scene, placed first; those the filters hide are dimmed; those with no place in `map` say so.
export function setThings(scene, passes, onThing) {
  const list = clear($("things"));
  const placed = (t) => t.frame === "map" && t.centre !== null;
  const rows = [...scene.things].sort((a, b) => Number(placed(b)) - Number(placed(a)) || a.handle.localeCompare(b.handle));
  $("things-n").textContent = `${scene.things.length}`;
  for (const t of rows) {
    const note = !placed(t) ? (t.frame ? `in ${t.frame}, not drawn` : "unplaced") : t.p_present === null ? "" : `p ${t.p_present.toFixed(2)}`;
    const selected = state.selection?.type === "thing" && state.selection.id === t.handle;
    list.append(h("button", { class: "row-item" + (placed(t) && !passes(t) ? " dim" : ""), type: "button", "aria-current": selected ? "true" : "false", onclick: () => onThing(t.handle) },
                  h("span", { class: "swatch", style: `background:${kindColor(t.kind)}` }), h("span", { class: "id", text: t.handle }), h("span", { class: "meta", text: note })));
  }
  if (!rows.length) list.append(h("p", { class: "note", text: "No thing is believed yet." }));
}

// A search's answer: its words (including the nearest words on a miss) and the things it found.
export function setResults(reply, onThing, onClear) {
  $("results-section").hidden = false;
  const out = clear($("results"));
  const items = reply.data.items || [];
  out.append(h("p", { class: "note", text: items.length ? reply.text.split("\n")[0] : reply.text }));
  for (const item of items) {
    if (item.note) out.append(h("p", { class: "note", text: `Note: ${item.note}` }));
    else out.append(h("button", { class: "row-item", type: "button", onclick: () => onThing(item.id) },
                      h("span", { class: "swatch", style: `background:${kindColor(item.kind)}` }), h("span", { class: "id", text: item.id }),
                      h("span", { class: "meta", text: item.p_present === null ? "" : `p ${item.p_present.toFixed(2)}` })));
  }
  out.append(h("button", { class: "btn small ghost", type: "button", onclick: onClear }, "Clear results"));
}

export function clearResults() {
  $("results-section").hidden = true;
}
