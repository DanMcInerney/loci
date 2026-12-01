// The 3D stage: renderer, camera, orbit controls and WASD flight, labels, picking, and "look through a sensor". World frame as loci
// states it: right-handed, x the first facing, y left, z up, metres (LEDGER-AND-MENTAL-MAP.md §2.1), so z is up here too.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { CSS2DRenderer } from "three/addons/renderers/CSS2DRenderer.js";

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);

const RAD = Math.PI / 180;
const HOLD_MS = 120;
const KEYS = { KeyW: [1, 0, 0], KeyS: [-1, 0, 0], KeyA: [0, -1, 0], KeyD: [0, 1, 0], KeyE: [0, 0, 1], KeyQ: [0, 0, -1] };

// The body-to-world rotation of an attitude, as geometry.py states it: Rz(yaw) . Ry(-pitch) . Rx(roll), pitch up positive.
export function rotation(yawDeg, pitchDeg = 0, rollDeg = 0) {
  const [y, p, r] = [yawDeg * RAD, pitchDeg * RAD, rollDeg * RAD];
  const [cy, sy, cp, sp, cr, sr] = [Math.cos(y), Math.sin(y), Math.cos(p), Math.sin(p), Math.cos(r), Math.sin(r)];
  const yaw = new THREE.Matrix4().set(cy, -sy, 0, 0, sy, cy, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1);
  const pitch = new THREE.Matrix4().set(cp, 0, -sp, 0, 0, 1, 0, 0, sp, 0, cp, 0, 0, 0, 0, 1);
  const roll = new THREE.Matrix4().set(1, 0, 0, 0, 0, cr, -sr, 0, 0, sr, cr, 0, 0, 0, 0, 1);
  return yaw.multiply(pitch).multiply(roll);
}

export const vfovFor = (hfovDeg, aspect) => 2 * Math.atan(Math.tan(hfovDeg * RAD / 2) / aspect) / RAD;

export class World {
  constructor(host) {
    this.host = host;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setClearColor(0x070a0e, 1);
    host.append(this.renderer.domElement);
    const layer = document.createElement("div");
    layer.className = "labels";
    this.labels = new CSS2DRenderer({ element: layer });
    host.append(layer);
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(50, 1, 0.01, 1000);
    this.camera.up.set(0, 0, 1);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.screenSpacePanning = true;
    this.controls.addEventListener("change", () => this.invalidate());
    this.groups = {};
    this.size = 10;                                   // the scene's longest side: flight speed and clipping scale with it
    this.fixed = null;                                // {hfov} while looking through a sensor
    this.keys = new Set();
    this.holds = new Map();
    this.afterRender = [];                            // called after each frame that draws (label thinning)
    this.dirty = true;
    this.last = performance.now();
    new ResizeObserver(() => this.resize()).observe(host);
    window.addEventListener("keydown", (e) => this.key(e, true));
    window.addEventListener("keyup", (e) => this.key(e, false));
    window.addEventListener("blur", () => this.keys.clear());
    this.resize();
    requestAnimationFrame((now) => this.frame(now));
  }

  group(name) {
    if (!this.groups[name]) {
      this.groups[name] = new THREE.Group();
      this.groups[name].name = name;
      this.scene.add(this.groups[name]);
    }
    return this.groups[name];
  }

  // Remove and free everything in a group.
  clear(name) {
    const group = this.group(name);
    for (const child of [...group.children]) {
      child.traverse((o) => {
        if (o.isCSS2DObject) o.element.remove();          // the label renderer only drops the label of an object removed directly
        o.geometry?.dispose();
        const mats = Array.isArray(o.material) ? o.material : o.material ? [o.material] : [];
        for (const m of mats) { m.map?.dispose(); m.dispose(); }
      });
      group.remove(child);
    }
    this.invalidate();
  }

  invalidate() { this.dirty = true; }

  // A transparent canvas lets the stored frame behind it show through.
  transparent(on) {
    this.renderer.setClearAlpha(on ? 0 : 1);
    this.invalidate();
  }

  resize() {
    const width = Math.max(1, this.host.clientWidth), height = Math.max(1, this.host.clientHeight);
    this.renderer.setSize(width, height, false);
    this.labels.setSize(width, height);
    this.camera.aspect = width / height;
    if (this.fixed) this.camera.fov = vfovFor(this.fixed.hfov, this.camera.aspect);
    this.camera.updateProjectionMatrix();
    this.invalidate();
  }

  // Put the whole scene in view from above and behind its corner.
  fit(bounds) {
    const [lo, hi] = [bounds.min, bounds.max];
    const centre = new THREE.Vector3((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.3);
    this.size = Math.max(hi[0] - lo[0], hi[1] - lo[1], 2);
    this.camera.near = this.size / 2000;
    this.camera.far = this.size * 40;
    this.camera.updateProjectionMatrix();
    this.controls.target.copy(centre);
    this.camera.position.copy(centre).add(new THREE.Vector3(-0.55, -0.85, 0.75).multiplyScalar(this.size * 0.95));
    this.controls.update();
    this.invalidate();
  }

  frame(now) {
    requestAnimationFrame((t) => this.frame(t));
    const dt = Math.min(0.1, (now - this.last) / 1000);
    this.last = now;
    if (this.keys.size && !this.fixed) this.fly(dt);
    if (this.dirty) {
      this.dirty = false;
      this.renderer.render(this.scene, this.camera);
      this.labels.render(this.scene, this.camera);
      for (const fn of this.afterRender) fn();
    }
  }

  key(event, down) {
    this.shift = event.shiftKey;
    const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement?.tagName || "") && document.activeElement.type !== "range";
    if (!(event.code in KEYS) || typing || event.ctrlKey || event.metaKey || event.altKey) return;
    // A tap still moves: a key counts as held for at least HOLD_MS, so a press shorter than a frame is not lost.
    if (down) {
      this.keys.add(event.code);
      this.holds.set(event.code, performance.now() + HOLD_MS);
    } else {
      const wait = (this.holds.get(event.code) ?? 0) - performance.now();
      if (wait > 0) setTimeout(() => this.keys.delete(event.code), wait); else this.keys.delete(event.code);
    }
    event.preventDefault();
  }

  // WASD along the view, Q and E down and up; Shift for three times the speed. The orbit target moves with the camera.
  fly(dt) {
    const forward = this.camera.getWorldDirection(new THREE.Vector3());
    const right = new THREE.Vector3().crossVectors(forward, this.camera.up).normalize();
    const move = new THREE.Vector3();
    for (const code of this.keys) {
      const [f, r, u] = KEYS[code];
      move.addScaledVector(forward, f).addScaledVector(right, r).addScaledVector(this.camera.up, u);
    }
    move.multiplyScalar(this.size * 0.3 * dt * (this.shift ? 3 : 1));
    this.camera.position.add(move);
    this.controls.target.add(move);
    this.controls.update();
    this.invalidate();
  }

  // Where a world point lies on screen, in pixels of the stage; `behind` when it is not in front of the camera.
  project(vector) {
    const p = vector.clone().project(this.camera);
    return { x: (p.x + 1) / 2 * this.host.clientWidth, y: (1 - p.y) / 2 * this.host.clientHeight, behind: p.z > 1 || p.z < -1 };
  }

  pick(event, objects) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(((event.clientX - rect.left) / rect.width) * 2 - 1, -((event.clientY - rect.top) / rect.height) * 2 + 1);
    const ray = new THREE.Raycaster();
    ray.setFromCamera(ndc, this.camera);
    return ray.intersectObjects(objects, true)[0] || null;
  }

  // Look through a sensor: its position and attitude, and its horizontal field of view (the vertical one follows the stage's shape,
  // which the caller shapes like the stored frame when the frame is shown behind). Sensor axes: x ahead, y left, z up.
  lookThrough(view) {
    if (!this.fixed) this.saved = { position: this.camera.position.clone(), target: this.controls.target.clone(), fov: this.camera.fov };
    const m = rotation(view.yaw_deg, view.pitch_deg, view.roll_deg);
    const [ex, ey, ez] = [0, 1, 2].map((c) => new THREE.Vector3().setFromMatrixColumn(m, c));
    const basis = new THREE.Matrix4().makeBasis(ey.clone().negate(), ez, ex.clone().negate());      // camera: right, up, back
    this.camera.position.set(...view.apex);
    this.camera.quaternion.setFromRotationMatrix(basis);
    this.fixed = { hfov: view.hfov_deg };
    this.controls.enabled = false;
    this.resize();
  }

  leaveSensor() {
    if (!this.fixed) return;
    this.fixed = null;
    this.controls.enabled = true;
    this.camera.fov = this.saved.fov;
    this.camera.position.copy(this.saved.position);
    this.controls.target.copy(this.saved.target);
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.resize();
  }
}

export const createWorld = (host) => new World(host);
