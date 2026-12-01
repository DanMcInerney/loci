// Small shared helpers: building DOM safely (agent text only ever goes in through textContent), colours by kind, and how numbers
// and times read. Metres and degrees throughout, as the server states them.

export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "style") node.style.cssText = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child.nodeType ? child : document.createTextNode(String(child)));
  }
  return node;
}

export function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
  return node;
}

// Replace a node's content with children, leaving out the empty ones.
export function fill(node, ...children) {
  clear(node).append(...children.flat().filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

// A kind keeps one hue wherever it appears: the hash of its last word ("red mug" and "mug" agree).
export function kindWord(kind) {
  const words = String(kind || "thing").toLowerCase().match(/[\p{L}\p{N}]+/gu) || ["thing"];
  return words[words.length - 1].replace(/s$/, "");
}

export function kindColor(kind) {
  let hash = 2166136261;
  for (const ch of kindWord(kind)) hash = Math.imul(hash ^ ch.codePointAt(0), 16777619) >>> 0;
  return `hsl(${hash % 360}, 66%, 62%)`;
}

export function fixed(value, digits = 2) {
  return value === null || value === undefined || !Number.isFinite(value) ? "?" : value.toFixed(digits);
}

export const metres = (value, digits = 2) => (value === null || value === undefined ? "?" : `${fixed(value, digits)} m`);
export const degrees = (value, digits = 0) => (value === null || value === undefined ? "?" : `${fixed(value, digits)}°`);
export const point = (p, digits = 2) => (p ? `(${p.map((v) => fixed(v, digits)).join(", ")})` : "?");

export function bytes(n) {
  if (n < 1024) return `${n} B`;
  return n < 1048576 ? `${(n / 1024).toFixed(1)} KiB` : `${(n / 1048576).toFixed(1)} MiB`;
}

// "2026-12-11T14:41:00.000Z" -> "2026-12-11 14:41:00.000 UTC" (the server states times in UTC to the millisecond)
export const utc = (iso) => (iso ? iso.replace("T", " ").replace("Z", " UTC") : "?");
export const ms = (iso) => Date.parse(iso);
export const iso = (millis) => new Date(millis).toISOString();

export function ago(seconds) {
  const s = Math.max(0, seconds);
  if (s < 90) return `${Math.round(s)} s`;
  if (s < 5400) return `${Math.round(s / 60)} min`;
  if (s < 129600) return `${Math.round(s / 3600)} h`;
  return `${Math.round(s / 86400)} d`;
}

// A value of a claim as one short line of JSON.
export function compact(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "string") return value;
  return JSON.stringify(value).replace(/","/g, '", "').replace(/":/g, '": ');
}
