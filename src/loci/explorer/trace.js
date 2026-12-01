// Everything about the robot and its looking: the ground grid and axes, the track and the body's footprint, a camera frustum for every
// look, stated free space, and the ground no camera ever held in its cone. Builders return THREE objects; map.js owns when they show.
import * as THREE from "three";
import { CSS2DObject } from "three/addons/renderers/CSS2DRenderer.js";
import { rotation } from "./world.js";

const RAD = Math.PI / 180;
const MAX_FRUSTA = 150;
const R95 = 2.4477;                                   // the 95% radius of a 2-D Gaussian, in sigma (placement.R95)
const OLD = new THREE.Color("#3a5a80"), NEW = new THREE.Color("#8fd0ff"), LATEST = new THREE.Color("#ffc857");
export const ACCENT = new THREE.Color("#5ab0ff");

const lines = (positions, color, opacity = 1) => {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  return new THREE.LineSegments(geometry, new THREE.LineBasicMaterial({ color, transparent: opacity < 1, opacity }));
};

// Dashed segments, for what a sensor did not state: `dash` metres on, a little less off.
function dashed(geometry, material, dash) {
  const found = new THREE.LineSegments(geometry, Object.assign(material, { dashSize: dash, gapSize: dash * 0.8 }));
  found.computeLineDistances();
  return found;
}

function tag(text, className = "axis-tag", color = "#ccd6e4") {
  const div = document.createElement("div");
  div.className = "tag " + className;
  div.style.setProperty("--tag", color);
  div.textContent = text;
  return new CSS2DObject(div);
}

// Lines every `step` metres over the bounds on the floor (z = 0), every tenth one brighter.
export function buildGrid(bounds, step) {
  const [lo, hi] = [bounds.min, bounds.max];
  const [x0, x1, y0, y1] = [Math.floor(lo[0] / step), Math.ceil(hi[0] / step), Math.floor(lo[1] / step), Math.ceil(hi[1] / step)];
  const minor = [], major = [];
  for (let i = x0; i <= x1; i++) (i % 10 === 0 ? major : minor).push(i * step, y0 * step, 0, i * step, y1 * step, 0);
  for (let j = y0; j <= y1; j++) (j % 10 === 0 ? major : minor).push(x0 * step, j * step, 0, x1 * step, j * step, 0);
  const group = new THREE.Group();
  group.add(lines(minor, 0x18222f), lines(major, 0x34455b));
  return group;
}

// The world frame: the origin (the robot's first look), x red, y green, z blue.
export function buildAxes(length) {
  const group = new THREE.Group();
  for (const [dir, color, name] of [[[1, 0, 0], 0xff6b6b, "x"], [[0, 1, 0], 0x4ddc8f, "y"], [[0, 0, 1], 0x5ab0ff, "z"]]) {
    group.add(new THREE.ArrowHelper(new THREE.Vector3(...dir), new THREE.Vector3(), length, color, length * 0.18, length * 0.08));
    const label = tag(name, `axis-tag axis-${name}`, `#${color.toString(16).padStart(6, "0")}`);
    label.pinned = true;
    label.position.set(...dir.map((v) => v * length * 1.12));
    group.add(label);
  }
  const origin = tag("origin (0, 0, 0)", "axis-tag axis-origin faint");
  origin.pinned = true;
  origin.position.set(0, 0, -length * 0.1);
  group.add(origin);
  return group;
}

// The robot's track: a line through each look's body pose, fading from old to new.
export function buildTrack(track) {
  const group = new THREE.Group();
  if (!track.length) return group;
  const positions = track.flatMap((p) => [p.x, p.y, p.z + 0.02]);
  const colors = track.flatMap((_, i) => { const c = OLD.clone().lerp(NEW, track.length > 1 ? i / (track.length - 1) : 1); return [c.r, c.g, c.b]; });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  group.add(new THREE.Line(geometry, new THREE.LineBasicMaterial({ vertexColors: true })));
  group.add(new THREE.Points(geometry, new THREE.PointsMaterial({ size: 5, sizeAttenuation: false, vertexColors: true })));
  return group;
}

// The body at the latest track pose: its stated footprint ({r} or {w, d}, with an optional height), its heading, and its position doubt.
export function buildBody(body, pose) {
  const group = new THREE.Group();
  group.position.set(pose.x, pose.y, pose.z);
  const ring = new THREE.Group();
  ring.rotation.z = pose.yaw_deg * RAD;
  const gold = LATEST.getHex();
  let reach = 0.15;
  if (body && (body.r != null || body.w != null || body.d != null)) {
    const h = body.h ?? 0.05;
    if (body.r != null) {
      reach = body.r;
      const cyl = new THREE.CylinderGeometry(body.r, body.r, h, 36);
      cyl.rotateX(Math.PI / 2);
      cyl.translate(0, 0, h / 2);
      ring.add(new THREE.Mesh(cyl, new THREE.MeshBasicMaterial({ color: gold, transparent: true, opacity: 0.2, depthWrite: false })),
               new THREE.LineSegments(new THREE.EdgesGeometry(cyl, 30), new THREE.LineBasicMaterial({ color: gold })));
    } else {
      const [w, d] = [body.w ?? body.d, body.d ?? body.w];
      reach = Math.hypot(w, d) / 2;
      const box = new THREE.BoxGeometry(w, d, h);
      box.translate(0, 0, h / 2);
      ring.add(new THREE.Mesh(box, new THREE.MeshBasicMaterial({ color: gold, transparent: true, opacity: 0.2, depthWrite: false })),
               new THREE.LineSegments(new THREE.EdgesGeometry(box), new THREE.LineBasicMaterial({ color: gold })));
    }
  } else {
    ring.add(new THREE.Mesh(new THREE.ConeGeometry(0.1, 0.25, 12).rotateZ(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: gold })));
  }
  ring.add(new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, 0.03), reach * 1.7 + 0.1, gold, 0.18, 0.1));
  group.add(ring);
  if (pose.sigma_m > 0.005) {
    const doubt = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(
      Array.from({ length: 48 }, (_, i) => new THREE.Vector3(Math.cos(i / 48 * 2 * Math.PI), Math.sin(i / 48 * 2 * Math.PI), 0.015).multiplyScalar(R95 * pose.sigma_m))),
      new THREE.LineBasicMaterial({ color: gold, transparent: true, opacity: 0.45 }));
    group.add(doubt);
  }
  return group;
}

// A view's frustum as segments pushed onto `solid` and `dashedOut` (flat x, y, z lists): the four edges of the far plane joined to the apex,
// a pyramid `length` long. A sensor that sees all around (hfov >= 175) is a ring. A sensor that stated no vertical field (loci then
// treats it as unbounded) has its horizontal field drawn solid, as a fan at mid-height, and the nominal pyramid (0.75 x hfov) dashed.
function frustum(view, length, solid, dashedOut) {
  const m = rotation(view.yaw_deg, view.pitch_deg, view.roll_deg);
  const apex = new THREE.Vector3(...view.apex);
  const at = (x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(m).add(apex);
  const push = (out, ...vs) => vs.forEach((v) => out.push(v.x, v.y, v.z));
  if (view.hfov_deg >= 175) {
    const n = 24, ring = Array.from({ length: n }, (_, i) => at(length * Math.cos(i / n * 2 * Math.PI), length * Math.sin(i / n * 2 * Math.PI), 0));
    ring.forEach((p, i) => push(solid, p, ring[(i + 1) % n]));
    push(solid, apex, at(length, 0, 0));
    return;
  }
  const th = Math.tan(Math.min(view.hfov_deg, 170) * RAD / 2) * length;
  const stated = view.vfov_deg !== null && view.vfov_deg !== undefined;
  const tv = Math.tan(Math.min(stated ? view.vfov_deg : view.hfov_deg * 0.75, 170) * RAD / 2) * length;
  const c = [at(length, th, tv), at(length, -th, tv), at(length, -th, -tv), at(length, th, -tv)];
  c.forEach((p, i) => push(stated ? solid : dashedOut, apex, p, p, c[(i + 1) % 4]));
  if (!stated) push(solid, apex, at(length, th, 0), apex, at(length, -th, 0), at(length, th, 0), at(length, -th, 0));
}

// A small frustum for every look (never longer than `unit`, nor than the sensor's range; at most MAX_FRUSTA of them, evenly), one merged
// line object, and a point at each sensor for clicking. Colours run from old to new; the latest look is gold. Returns the object and the
// points that stand for looks.
export function buildLooks(looks, unit) {
  const solid = [], solidColors = [], broken = [], brokenColors = [], anchors = [];
  const apexes = [], apexColors = [];
  const stride = Math.ceil(looks.length / MAX_FRUSTA);                   // a thousand frusta are a smear: draw an even share, and a point for every look
  looks.forEach((look, index) => {
    const c = index === looks.length - 1 ? LATEST : OLD.clone().lerp(NEW, looks.length > 1 ? index / (looks.length - 1) : 1);
    for (const view of look.views) {
      const [before, beforeDashed] = [solid.length, broken.length];
      if (index % stride === 0 || index === looks.length - 1) frustum(view, Math.min(unit, view.range_m ?? unit), solid, broken);
      for (let i = before; i < solid.length; i += 3) solidColors.push(c.r, c.g, c.b);
      for (let i = beforeDashed; i < broken.length; i += 3) brokenColors.push(c.r, c.g, c.b);
      apexes.push(...view.apex);
      apexColors.push(c.r, c.g, c.b);
      anchors.push({ id: look.id, point: new THREE.Vector3(...view.apex) });
    }
  });
  const group = new THREE.Group();
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(solid, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(solidColors, 3));
  group.add(new THREE.LineSegments(geometry, new THREE.LineBasicMaterial({ vertexColors: true })));
  if (broken.length) {
    const gaps = new THREE.BufferGeometry();
    gaps.setAttribute("position", new THREE.Float32BufferAttribute(broken, 3));
    gaps.setAttribute("color", new THREE.Float32BufferAttribute(brokenColors, 3));
    group.add(dashed(gaps, new THREE.LineDashedMaterial({ vertexColors: true }), unit * 0.07));
  }
  const dots = new THREE.BufferGeometry();
  dots.setAttribute("position", new THREE.Float32BufferAttribute(apexes, 3));
  dots.setAttribute("color", new THREE.Float32BufferAttribute(apexColors, 3));
  group.add(new THREE.Points(dots, new THREE.PointsMaterial({ size: 6, sizeAttenuation: false, vertexColors: true })));
  return { group, anchors };
}

// The selected look: its frustum to the sensor's full range (a nominal length when the range is unbounded), in the accent colour.
export function buildSelectedLook(look, nominal) {
  const group = new THREE.Group();
  for (const view of look.views) {
    const [solid, broken] = [[], []];
    frustum(view, view.range_m ?? nominal, solid, broken);
    group.add(lines(solid, ACCENT.getHex()));
    if (broken.length) {
      const gaps = new THREE.BufferGeometry();
      gaps.setAttribute("position", new THREE.Float32BufferAttribute(broken, 3));
      group.add(dashed(gaps, new THREE.LineDashedMaterial({ color: ACCENT }), nominal * 0.06));
    }
    const ball = new THREE.Mesh(new THREE.SphereGeometry(nominal * 0.05, 12, 8), new THREE.MeshBasicMaterial({ color: ACCENT }));
    ball.position.set(...view.apex);
    group.add(ball);
  }
  return group;
}

// Stated free space: a translucent corridor on the floor from the body along its bearing, as long and wide as the agent said.
export function buildFree(free) {
  const group = new THREE.Group();
  for (const c of free) {
    const plane = new THREE.PlaneGeometry(c.length_m, c.width_m);
    const mesh = new THREE.Mesh(plane, new THREE.MeshBasicMaterial({ color: 0x3ddc97, transparent: true, opacity: 0.26, side: THREE.DoubleSide, depthWrite: false }));
    const edge = new THREE.LineSegments(new THREE.EdgesGeometry(plane), new THREE.LineBasicMaterial({ color: 0x3ddc97 }));
    const holder = new THREE.Group();
    holder.add(mesh, edge);
    const yaw = c.yaw_deg * RAD;
    holder.position.set(c.start[0] + Math.cos(yaw) * c.length_m / 2, c.start[1] + Math.sin(yaw) * c.length_m / 2, c.start[2] + 0.02);
    holder.rotation.z = yaw;
    group.add(holder);
  }
  return group;
}

// Never-covered ground: a texture of the server's bitmask (bit n of byte n >> 3, row-major from the origin), warm where no look's cone
// ever held the cell. A cone says a place was in a camera's view, not that it was seen, so the rest of the floor is not "seen" either.
export function buildCoverage(cov) {
  const bits = Uint8Array.from(atob(cov.covered), (ch) => ch.charCodeAt(0));
  const canvas = document.createElement("canvas");
  canvas.width = cov.cols;
  canvas.height = cov.rows;
  const context = canvas.getContext("2d");
  const image = context.createImageData(cov.cols, cov.rows);
  for (let n = 0; n < cov.cols * cov.rows; n++) {
    if (!((bits[n >> 3] >> (n & 7)) & 1)) image.data.set([255, 138, 76, 52], n * 4);
  }
  context.putImageData(image, 0, 0);
  const texture = new THREE.CanvasTexture(canvas);
  texture.flipY = false;
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.magFilter = texture.minFilter = THREE.NearestFilter;
  texture.generateMipmaps = false;
  const [width, depth] = [cov.cols * cov.cell_m, cov.rows * cov.cell_m];
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, depth), new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false }));
  mesh.position.set(cov.origin[0] + width / 2, cov.origin[1] + depth / 2, 0.004);
  return mesh;
}

// A thing's sightings: each estimate as a point with its 95% circle, coloured from its first sighting to its last.
export function buildSightings(sightings) {
  const group = new THREE.Group();
  const points = [], colors = [];
  sightings.forEach((s, index) => {
    if (s.frame !== "map") return;
    const c = OLD.clone().lerp(LATEST, sightings.length > 1 ? index / (sightings.length - 1) : 1);
    const [x, y, z] = [s.estimate[0], s.estimate[1], (s.estimate[2] ?? 0) + 0.04];
    points.push(x, y, z);
    colors.push(c.r, c.g, c.b);
    const ring = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(
      Array.from({ length: 40 }, (_, i) => new THREE.Vector3(x + Math.cos(i / 40 * 2 * Math.PI) * R95 * s.sigma_m, y + Math.sin(i / 40 * 2 * Math.PI) * R95 * s.sigma_m, z))),
      new THREE.LineBasicMaterial({ color: c, transparent: true, opacity: 0.8 }));
    group.add(ring);
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(points, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  group.add(new THREE.Points(geometry, new THREE.PointsMaterial({ size: 8, sizeAttenuation: false, vertexColors: true })));
  return group;
}
