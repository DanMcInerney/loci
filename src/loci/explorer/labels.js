// Dense scenes: labels that would sit on top of one another are thinned. Each frame that draws, the labels are taken in order of
// importance (pinned ones first: the axes, the selected thing, search hits, the thing under the mouse; then those nearest the camera,
// floor plates last) and one is kept only if its box on screen is clear of every label kept before it. The rest are hidden, not removed:
// move the camera, or put the mouse on a thing, and its label comes back.
import * as THREE from "three";

const GAP_PX = 3;

export class Labels {
  constructor(world, pinned) {
    this.world = world;
    this.pinned = pinned;                       // (item) => true when the item must show whatever it overlaps
    this.items = [];                            // {object (a CSS2DObject), rank (smaller is more important), handle?}
    this.at = new THREE.Vector3();
    world.afterRender.push(() => this.place());
  }

  set(items) {
    this.items = items;
    this.world.invalidate();
  }

  place() {
    const { world } = this;
    const live = [];
    for (const item of this.items) {
      const { object } = item;
      if (!object.visible || object.element.style.display === "none") continue;
      object.getWorldPosition(this.at);
      const p = world.project(this.at);
      if (p.behind) continue;
      live.push({ item, x: p.x, y: p.y, depth: this.at.distanceTo(world.camera.position), pinned: object.pinned || this.pinned(item) });
    }
    live.sort((a, b) => Number(b.pinned) - Number(a.pinned) || a.item.rank - b.item.rank || a.depth - b.depth);
    const kept = [];
    for (const label of live) {
      const { element } = label.item.object;
      const [w, h] = [element.offsetWidth, element.offsetHeight];
      const box = [label.x - w / 2, label.y - h / 2, label.x + w / 2, label.y + h / 2];
      const clear = label.pinned || !kept.some((k) => box[0] < k[2] + GAP_PX && box[2] > k[0] - GAP_PX && box[1] < k[3] + GAP_PX && box[3] > k[1] - GAP_PX);
      element.style.visibility = clear ? "visible" : "hidden";
      if (clear) kept.push(box);
    }
  }
}
