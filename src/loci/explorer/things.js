// A believed thing as drawn: a box (or cylinder) at its fused place and yaw, coloured by kind, with its doubt as a translucent shell at the
// 95% radius, a velocity arrow if it moves, and its handle as the label. A thing with no stated size is a small wireframe cube: the cube
// is a marker, not a measurement. A thing the agent believes gone (p_present under one half) is drawn faint.
import * as THREE from "three";
import { CSS2DObject } from "three/addons/renderers/CSS2DRenderer.js";
import { kindColor } from "./format.js";

const NOMINAL_M = 0.3;
const FLAT_M = 0.04;                                  // a thing with a footprint and no stated height is a plate on the floor (a room, a rug)
const RAD = Math.PI / 180;
export const SELECTED = 0x5ab0ff;
export const HIT = 0xffffff;

export function shapeOf(t) {
  const s = t.size || {};
  if (s.r != null) return { round: true, r: s.r, w: 2 * s.r, d: 2 * s.r, h: s.h ?? FLAT_M, stated: true };
  const w = s.w ?? s.d ?? NOMINAL_M, d = s.d ?? s.w ?? NOMINAL_M;
  return { round: false, w, d, h: s.h ?? (t.size != null ? FLAT_M : NOMINAL_M), stated: t.size != null };
}

function circle(radius, color, z = 0, opacity = 1) {
  const points = Array.from({ length: 64 }, (_, i) => new THREE.Vector3(Math.cos(i / 64 * 2 * Math.PI) * radius, Math.sin(i / 64 * 2 * Math.PI) * radius, z));
  return new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(points), new THREE.LineBasicMaterial({ color, transparent: opacity < 1, opacity }));
}

// One thing: { handle, root, parts: {box, shell, arrow, label, ring}, pick (meshes a click may hit), reach }.
export function buildThing(t) {
  const color = new THREE.Color(kindColor(t.kind));
  const sh = shapeOf(t);
  const faint = t.p_present !== null && t.p_present < 0.5;
  const root = new THREE.Group();
  root.position.set(t.centre[0], t.centre[1], t.z_known ? t.centre[2] : sh.h / 2);
  root.userData.handle = t.handle;
  const box = new THREE.Group();
  box.rotation.z = (t.yaw_deg || 0) * RAD;
  let geometry = sh.round ? new THREE.CylinderGeometry(sh.r, sh.r, sh.h, 28) : new THREE.BoxGeometry(sh.w, sh.d, sh.h);
  if (sh.round) geometry.rotateX(Math.PI / 2);
  const fill = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ color, transparent: true, depthWrite: false,
                                                                      opacity: faint ? 0.07 : sh.stated ? 0.3 : 0.1 }));
  const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geometry, 20), new THREE.LineBasicMaterial({ color, transparent: true, opacity: faint ? 0.4 : 1 }));
  box.add(fill, edges);

  const reach = Math.max(Math.hypot(sh.w, sh.d) / 2, t.within_m || 0);
  const pickProxy = new THREE.Mesh(new THREE.SphereGeometry(Math.max(0.12, Math.min(Math.hypot(sh.w, sh.d) / 2, 0.6)), 8, 6),
                                   new THREE.MeshBasicMaterial({ visible: false }));
  const shell = new THREE.Group();
  if ((t.within_m || 0) > 0.02) {
    shell.add(new THREE.Mesh(new THREE.SphereGeometry(t.within_m, 32, 20), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: faint ? 0.04 : 0.09, depthWrite: false })));
    shell.add(circle(t.within_m, color, -root.position.z + 0.012, 0.55));
  }

  const arrow = new THREE.Group();
  const v = t.velocity;
  if (v && v.speed_mps > 0.02) {
    const length = Math.min(4, Math.max(0.4, v.speed_mps * 4));
    arrow.add(new THREE.ArrowHelper(new THREE.Vector3(v.vx, v.vy, 0).normalize(), new THREE.Vector3(0, 0, 0), length, color.getHex(), 0.3 * length, 0.15 * length));
  }

  const ring = circle(reach + 0.1, SELECTED, -root.position.z + 0.03);
  ring.visible = false;
  const tag = document.createElement("div");
  tag.className = "tag" + (faint ? " faint" : "");
  tag.style.setProperty("--tag", color.getStyle());
  tag.textContent = t.handle + (v && v.speed_mps > 0.02 ? ` · ${v.speed_mps.toFixed(2)} m/s` : "");
  const label = new CSS2DObject(tag);
  const flat = sh.stated && t.size.h == null;
  label.position.set(flat ? -sh.w / 2 + 0.2 : 0, flat ? -sh.d / 2 + 0.2 : 0, sh.h / 2 + 0.06);      // a floor plate is named at its corner, clear of what stands on it
  (flat ? box : root).add(label);
  root.add(box, pickProxy, shell, arrow, ring);
  return { handle: t.handle, root, parts: { box, shell, arrow, label, ring }, pick: [fill, pickProxy], reach, tag, flat };
}

// Mark a drawn thing as selected, a search hit, or neither.
export function mark(entry, selected, hit) {
  entry.parts.ring.visible = selected || hit;
  entry.parts.ring.material.color.setHex(selected ? SELECTED : HIT);
  entry.tag.classList.toggle("sel", selected);
  entry.tag.classList.toggle("hit", hit && !selected);
}
