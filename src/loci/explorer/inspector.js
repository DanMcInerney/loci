// The inspector: one look or one thing, with everything the record holds about it. A look shows its files as stored, its time, pose
// and sensors, and every annotation that cites it; a thing shows who it is, where it is believed to be and why (its sightings), and every
// annotation about it. Annotations the agent later replaced or forgot stay on the page, marked, so a person sees what changed.
import { bytes, compact, degrees, fill, fixed, h, kindColor, metres, point, utc } from "./format.js";
import { state } from "./state.js";

const STATES = { "in force": "in-force", superseded: "superseded", forgotten: "forgotten" };

function link(text, onclick, title) {
  return h("button", { class: "link", type: "button", onclick, title }, text);
}

function section(title, ...body) {
  return h("section", {}, h("h2", { text: title }), ...body);
}

function pairs(rows) {
  const dl = h("dl", { class: "kv" });
  for (const [key, value] of rows) if (value !== null && value !== undefined && value !== "") dl.append(h("dt", { text: key }), h("dd", {}, value));
  return dl;
}

function header(title, sub, close) {
  return h("header", {}, h("div", {}, h("h1", { text: title }), h("div", { class: "sub", text: sub })),
           h("button", { class: "btn small close", type: "button", onclick: close }, "Close"));
}

const isThing = (handle) => state.scene?.things.some((t) => t.handle === handle);

// One annotation: what was said, about what, when it was written, and what became of it.
function annotation(a, ctx) {
  const later = state.asOf !== null && Date.parse(a.t) > state.asOf;
  const subject = isThing(a.subject) ? link(a.subject, () => ctx.thing(a.subject)) : h("span", { class: "attr", text: a.subject });
  return h("div", { class: `ann ${STATES[a.state]}` },
    h("div", { class: "top" }, h("span", { class: "attr", text: a.attribute.replace(/^loci\./, "") }), subject,
      h("span", { class: `badge ${STATES[a.state]}`, text: a.state }), later ? h("span", { class: "badge later", text: "after shown time" }) : null),
    h("div", { class: "value what", text: compact(a.value) + (a.uncertainty ? `   ± ${compact(a.uncertainty)}` : "") }),
    h("div", { class: "when" }, `world ${utc(a.t).slice(0, 19)} · written ${utc(a.recorded_at.slice(0, 23) + "Z").slice(0, 19)}`,
      a.look ? [" · look ", link(a.look.slice(0, 14) + "…", () => ctx.look(a.look), a.look)] : null));
}

function annotations(list, ctx) {
  const counts = list.reduce((n, a) => ({ ...n, [a.state]: (n[a.state] || 0) + 1 }), {});
  const summary = Object.entries(counts).map(([k, v]) => `${v} ${k}`).join(", ");
  return section(`Annotations (${list.length})`, summary ? h("p", { class: "note", text: summary }) : null,
                 ...list.map((a) => annotation(a, ctx)), list.length ? null : h("p", { class: "note", text: "No annotation cites this." }));
}

function fileBlock(f) {
  const stored = h("span", { class: "cap" }, `${f.name} · ${f.media_type} · ${bytes(f.bytes)}${f.sensor ? ` · sensor ${f.sensor}` : ""}`);
  if (f.media_type.startsWith("image/")) return h("div", { class: "file" }, h("a", { href: f.url, target: "_blank", rel: "noopener" }, h("img", { src: f.url, alt: f.name, loading: "lazy" })), stored);
  return h("div", { class: "file" }, h("a", { href: f.url, target: "_blank", rel: "noopener", download: f.name }, `Open ${f.name}`), h("div", {}, stored));
}

function poseBlock(pose) {
  const r = pose.resolved, said = pose.stated;
  const rows = [];
  if (r) {
    rows.push(["Resolved", `${r.frame}  (${[r.x, r.y, r.z].map((v) => fixed(v)).join(", ")})  yaw ${degrees(r.yaw_deg, 1)}`
      + `  pitch ${degrees(r.pitch_deg, 1)}  roll ${degrees(r.roll_deg, 1)}`]);
    rows.push(["Doubt", `±${metres(r.sigma_m)} position, ±${degrees(r.yaw_sigma_deg, 1)} yaw`]);
  } else rows.push(["Resolved", "no pose: positions stay in this look's own view frame"]);
  rows.push(["As stated", said ? compact(said.value) + (said.uncertainty ? `  ± ${compact(said.uncertainty)}` : "") : "not stated (first look, or \"same\")"]);
  return pairs(rows);
}

function viewsBlock(views, mounts) {
  const rows = views.map((v) => [v.sensor, `fov ${degrees(v.hfov_deg)} × ${v.vfov_deg === null ? "vertical not stated" : degrees(v.vfov_deg)}, range ${v.range_m === null ? "unbounded" : metres(v.range_m, 1)}; `
    + `at ${point(v.apex)} yaw ${degrees(v.yaw_deg, 1)} pitch ${degrees(v.pitch_deg, 1)} roll ${degrees(v.roll_deg, 1)}`]);
  if (mounts) rows.push(["Mount override", compact(mounts)]);
  if (!rows.length) return h("p", { class: "note", text: "No sensor named for this look's files, so no cone." });
  const unstated = views.some((v) => v.vfov_deg === null);
  return h("div", {}, pairs(rows), unstated ? h("p", { class: "note", text: "Dashed edges on the map: this sensor stated no vertical field of view, so loci treats its cone as unbounded "
    + "vertically and the page draws a nominal height (0.75 × the horizontal field)." }) : null);
}

export function showLook(el, look, ctx) {
  const first = look.files[0]?.name;
  fill(el,
    header(first || look.id, look.id, ctx.close),
    pairs([["World time", utc(look.t)], ["Recorded", utc(look.recorded_at.slice(0, 23) + "Z")], ["Frame", look.frame]]),
    h("div", { class: "actions" },
      look.views.length ? h("button", { class: "btn primary", type: "button", onclick: ctx.viewFrom }, "View from this look") : null,
      h("button", { class: "btn", type: "button", onclick: ctx.believedThen, title: "Show the map as the agent believed it when this look was recorded" }, "Map as then believed")),
    section(`Files (${look.files.length})`, look.files.length ? h("div", { class: "files" }, look.files.map(fileBlock)) : h("p", { class: "note", text: "This look holds no file." })),
    section("Pose", poseBlock(look.pose)),
    section("Sensors", viewsBlock(look.views, look.mounts)),
    annotations(look.annotations, ctx));
}

function sightingsBlock(list, ctx) {
  if (!list.length) return h("p", { class: "note", text: "No placed sighting up to the shown time." });
  const table = h("table", { class: "grid" }, h("tr", {}, ["time", "look", "estimate", "± m"].map((c) => h("th", { text: c }))));
  for (const s of list) {
    table.append(h("tr", {}, h("td", { text: utc(s.t).slice(11, 23) }), h("td", {}, link(s.look.slice(0, 12) + "…", () => ctx.look(s.look), s.look)),
                  h("td", { text: s.frame === "map" ? point(s.estimate) : `${s.frame} ${point(s.estimate)}` }), h("td", { text: fixed(s.sigma_m) })));
  }
  return table;
}

function identityBlock(id, ctx) {
  const handles = (list) => list.length ? list.map((l) => link(l.with, () => ctx.thing(l.with))) : "none";
  const rows = [["Also known as", id.aliases.length ? id.aliases.join(", ") : "none"], ["Same as", handles(id.same)], ["Not the same as", handles(id.different)]];
  const hints = id.hints.map((x) => h("div", {}, link(x.a === ctx.handle ? x.b : x.a, () => ctx.thing(x.a === ctx.handle ? x.b : x.a)), ` may be the same (${x.why})`));
  return h("div", {}, pairs(rows), hints.length ? h("div", { class: "note" }, hints) : null);
}

export function showThing(el, d, ctx) {
  const b = d.believed;
  const ctxx = { ...ctx, handle: d.handle };
  const size = b.size ? ["w", "d", "h", "r"].filter((k) => k in b.size).map((k) => `${k} ${fixed(b.size[k])}`).join(", ") : null;
  const place = b.centre ? `${b.frame} ${point(b.centre)}${b.z_known ? "" : " (height not stated)"}  ±${metres(b.sigma_m)}, 95% within ${metres(b.within_m)}` : "no place stated in any frame";
  fill(el,
    header(d.handle, [d.kind, d.name && d.name !== d.kind ? `"${d.name}"` : null, d.dynamics].filter(Boolean).join(" · "), ctx.close),
    pairs([["Believed place", place], ["Size", size], ["Yaw", b.yaw_deg === null ? null : `${degrees(b.yaw_deg, 1)}${b.yaw_sigma_deg === null ? "" : ` ±${degrees(b.yaw_sigma_deg, 1)}`}`],
           ["Present", b.p_present === null ? null : `${fixed(b.p_present)} probability`], ["State", b.state],
           ["Last seen", b.last_seen ? utc(b.last_seen) : "never"], ["Fused from", `${b.estimates} estimate(s)`],
           ["Velocity", b.velocity ? `${fixed(b.velocity.speed_mps)} m/s, heading ${degrees(b.velocity.heading_deg)}` : null],
           ["Description", d.description], ["Attributes", Object.keys(d.attributes).length ? compact(d.attributes) : null]]),
    h("div", { class: "actions" },
      h("label", { class: "check" }, h("input", { type: "checkbox", checked: state.sightings !== null, onchange: (e) => ctx.sightings(e.target.checked) }), "Show sightings"),
      h("button", { class: "btn small", type: "button", onclick: () => ctx.focus(d.handle) }, "Focus")),
    section("Identity", identityBlock(d.identity, ctxx)),
    d.states.length ? section("State history", pairs(d.states.map((s) => [utc(s.t).slice(0, 19), s.value]))) : null,
    section(`Sightings (${d.sightings.length})`, sightingsBlock(d.sightings, ctxx)),
    annotations(d.annotations, ctxx));
  el.firstChild.querySelector("h1").style.color = kindColor(d.kind);
}

export function showError(el, error, close) {
  fill(el, header("Not found", "", close), h("div", { class: "error", text: error.message || String(error) }));
}
