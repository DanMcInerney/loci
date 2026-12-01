# Research behind loci

Compiled 23 September 2026 from four research sweeps (reconstruction, objects and semantics, spatial agents and memory
stores, production libraries) plus hand checks. Items marked **(checked)** were re-verified against the primary source
for this design; the rest were opened by research agents. Licences are for **code / weights** separately; "SAFE" means
both are Apache, MIT or BSD. Many 2026 papers are preprints; code availability is noted.

---

## 1. Reconstruction from ordinary photos

### Feed-forward models (one pass over many photos)

| Model | Optional inputs | Metric | Notes | Licence code / weights |
| --- | --- | --- | --- | --- |
| [MapAnything](https://github.com/facebookresearch/map-anything) ([paper](https://arxiv.org/abs/2509.13414)) **(checked)** | intrinsics or rays, depth, poses, metric flag | yes | Best reported for 2–100 views; memory-efficient mode to about 2,000 views; wraps VGGT, Pi3X, DA3, MASt3R as alternative backends; install from git | Apache / **[Apache variant](https://huggingface.co/facebook/map-anything-apache)** (Jan 2026) and a CC BY-NC default: **SAFE with the Apache weights** |
| [Depth Anything 3](https://github.com/ByteDance-Seed/Depth-Anything-3) | poses + intrinsics | Nested; Metric-Large for single images | Claims +44% pose, +25% geometry over VGGT; use the retrained `-1.1` checkpoints; DA3-Streaming for long video | Apache / Giant and Large non-commercial; Base, Small, Metric, Mono Apache |
| [MoGe-2/3](https://github.com/microsoft/MoGe) | field of view | yes | Single image; MoGe-3 (Aug 2026) needs Triton, no macOS | MIT / MIT: **SAFE** |
| [VGGT](https://github.com/facebookresearch/vggt) | none | no | Poses, depth, points, tracks; memory fix May 2026 | custom / non-commercial (gated commercial variant) |
| [VGGT-Omega](https://github.com/facebookresearch/vggt-omega) ([paper](https://arxiv.org/abs/2605.15195)) | none documented | unverified | 100 frames 13.4 GB; reproduction checkpoint Sep 2026 | FAIR non-commercial |
| [Pi3 / Pi3X](https://github.com/yyfz/Pi3) | Pi3X: poses, intrinsics, depth | approximate | No fixed reference view | BSD code / non-commercial weights (conflicting cards) |
| WorldMirror 1/2 | poses, intrinsics, depth | unverified | Also normals and 3D Gaussians | Tencent licence excluding EU, UK, South Korea |
| Fast3R, VGG-T³ ([2602.23361](https://arxiv.org/abs/2602.23361)) | none | no | 1,000+ images per pass | non-commercial / unverified |

### Streaming and incremental

- **Revise the past (loop closure and global optimisation):** [VGGT-SLAM 2.0](https://github.com/MIT-SPARK/VGGT-SLAM)
  ([paper](https://arxiv.org/abs/2601.19887); BSD-2 code but pulls non-commercial VGGT weights and GPL SALAD),
  [VGGT-Long](https://github.com/DengKaiCQ/VGGT-Long), DA3-Streaming, MASt3R-SLAM (CC BY-NC-SA). 2026 successors with
  unverified code: [SURE-Map](https://arxiv.org/abs/2609.15795), [AMB3R-SLAM](https://arxiv.org/abs/2609.19518),
  [GeoWeaver](https://arxiv.org/abs/2608.17389), [ScaRF-SLAM](https://arxiv.org/abs/2606.00307),
  [BLASt3R](https://arxiv.org/abs/2609.05210).
- **Drift (state carried forward, never revised):** CUT3R, TTT3R, StreamVGGT, Point3R, Spann3R, LONG3R, SLAM3R (mostly
  CC BY-NC-SA).
- All SLAM-style systems assume sequential, high-overlap video. **Unordered photos taken at different times need
  retrieval-based structure from motion**, which is why loci's many-photo path is COLMAP-based.

### Classical and hybrid (the production core)

- **[COLMAP 4.x / pycolmap](https://github.com/colmap/colmap/releases) (checked)**: GLOMAP global mapper integrated;
  ALIKED + LightGlue via ONNX; EXIF gravity priors; pose and GPS priors; Caspar GPU bundle adjustment ("often 1–2 orders
  of magnitude faster than the Ceres CUDA backend"); multi-component mapping; LoMa features; AnyCalib single-image
  calibration. pycolmap wheels on Windows, macOS arm64 and Linux; CUDA wheels Linux-only. BSD.
- **[GLUEMAP](https://github.com/colmap/gluemap) (checked)**, CVPR 2026, BSD: feed-forward models (Pi3 default; Pi3X,
  VGGT, MapAnything supported) on local image groups, then rotation, intrinsics and similarity averaging, global bundle
  adjustment and SIFT track snapping. Claims classical accuracy and scale with feed-forward robustness on low overlap,
  repetition and weak texture. Its defaults are not licence-safe (Pi3 weights non-commercial, SALAD retrieval GPL).
- [LightGlue](https://github.com/cvg/LightGlue) (Apache), ALIKED (BSD); avoid SuperPoint (restrictive licence);
  [hloc](https://github.com/cvg/Hierarchical-Localization) (Apache).
- Rule of thumb from GLUEMAP's authors: feed-forward wins at low overlap and weak texture; classical wins in standard
  settings; combining them is state of the art.

---

## 2. Metric scale

- Multi-view metric: MapAnything (Apache weights). Single-image metric: MoGe-2/3 (MIT), Depth Anything 3 Metric-Large
  (Apache). UniDepthV2 (code non-commercial), Depth Pro (research-only terms), Metric3D v2 (weights unclear).
- EXIF focal length fixes intrinsics, not scale. Phone AR poses and GPS (COLMAP position priors, metres of error) give
  scale at room to forest scale.
- Object size priors: [Ponimatkin et al. 2025](https://arxiv.org/abs/2503.10307) (about 2,200 object types' typical
  sizes; median ratio across objects in a scene); [dual-quadric object SLAM](https://arxiv.org/abs/2202.04816);
  ["Language as Prior"](https://arxiv.org/abs/2601.01457). LLM size judgements alone are unreliable
  ([POSQA](https://arxiv.org/pdf/2310.13394)).
- Fusing cues with variances: [Scalix](https://arxiv.org/abs/2608.17553) does it inside monocular SLAM only. **No
  released system fuses EXIF, GPS, AR, learned metric depth, object sizes and stated anchors.**

## 3. Uncertainty

- Model outputs are confidence *scores* (VGGT, Pi3X, MapAnything, DA3, WorldMirror), not calibrated errors; MoGe gives a
  validity mask. None gives a pose covariance. A [VGGT uncertainty study](https://arxiv.org/abs/2606.16479) supports
  using the scores for filtering.
- Real covariances come from bundle adjustment (pycolmap covariance estimation, to verify at build time) or GTSAM
  marginals, under Gaussian assumptions.
- **No system turns these into calibrated intervals on answers.**

---

## 4. Objects and semantics

- **Segmentation:** [SAM 3 / 3.1](https://github.com/facebookresearch/sam3) (848M parameters; zero-shot LVIS mask AP
  48.8; SAM 3.1 about 7× faster at 128 objects; SAM License, gated; available through Hugging Face transformers).
  Licence-clean fallback: Grounding DINO or OWLv2 boxes + SAM 2.1 masks (Apache). Avoid for a redistributable default:
  YOLOE/YOLOE-26 (AGPL), Rex-Omni (research-only).
- **Lifting masks to consistent 3D instances:** ConceptGraphs (MIT; greedy match by point overlap + CLIP),
  [OVIR-3D](https://arxiv.org/abs/2311.02873) (match only if feature cosine and visible-part 3D IoU both agree),
  Open3DIS (BSD; superpoint merging), [MaskClustering](https://arxiv.org/abs/2401.07745) (view-consensus merging; no
  licence, reimplement from the paper), [OVI-MAP](https://arxiv.org/abs/2603.26541) (incremental, class-agnostic; MIT
  code, ROS-heavy). Feed-forward panoptic (PanSt3R, IGGT) are not both open-vocabulary and licence-clean yet.
  [SAM 3D Objects](https://github.com/facebookresearch/sam-3d-objects) generates unseen sides (not measured).
- **Language search:** per-scene fields (LERF, LangSplat, Feature-3DGS) need retraining per photo, so they do not suit
  an incremental store. One embedding per object works: [SigLIP 2](https://huggingface.co/blog/siglip2), PE-Core
  (Apache); DINOv2 (Apache) for re-identification.
- **Scene graphs and change:** [Hydra](https://github.com/MIT-SPARK/Hydra), [Khronos](https://github.com/MIT-SPARK/Khronos)
  (the only one found that detects objects appearing, vanishing or moving on revisits; ROS 2),
  [Spark-DSG](https://github.com/MIT-SPARK/Spark-DSG) (BSD, pip, no ROS).
- **Relations:** LLM-labelled edges (ConceptGraphs) are guesses. Geometric rules exist:
  [ReferIt3D Sr3D generators](https://github.com/referit3d/referit3d) (MIT) define *between* (footprint at least 51%
  inside the anchors' joint convex hull, little overlap with either, shared height), *on* (support, touching),
  *above/below*, and view-dependent relations only against an intrinsic front, with ambiguous bands rejected.
- The [LAF survey](https://arxiv.org/abs/2608.20659) (161 systems): association alone does not establish identity;
  rendered-view and native-3D evaluations disagree.

---

## 5. Spatial agents and memory stores

| System | Design | Persistence | Code |
| --- | --- | --- | --- |
| [Think3D](https://arxiv.org/abs/2601.13029) | Pi3 point cloud; the model renders new viewpoints (up to 3); 44.6 s per sample; no metric scale | Transcripts only | [spagent](https://github.com/zhangzaibin/spagent), no licence |
| [S-Agent](https://arxiv.org/abs/2606.20515) | Grounding → 3D lift (DA3 metric) → experts computing answers with confidence; raw poses and depth distract the model | Per question | "not open-sourced yet" |
| [SpatialClaw](https://arxiv.org/abs/2606.13673) **(checked)** | Stateful Python kernel preloaded with frames and perception/geometry primitives; code beats tool calls: 59.9% average over 20 benchmarks, +11.2 over recent spatial agents (no tools 53.4, single-pass code 55.2, JSON tools 56.7, multi-turn code 59.9 with one planner) | Per task | [NVlabs](https://github.com/NVlabs/SpatialClaw), licence "Other" |
| [VADAR](https://arxiv.org/abs/2502.06787), [pySpatial](https://arxiv.org/abs/2603.00905), [SpaceTools](https://arxiv.org/abs/2512.04069) | Agents write programs over depth, detection, reconstruction; SpaceTools trains a 3B tool user | Per question | mixed |
| [GPT4Scene](https://arxiv.org/abs/2501.01428) | Top-down render with object IDs shared with frames | Per scene | Apache |
| [3D-Mem](https://arxiv.org/abs/2411.17735) | Image snapshots of co-visible objects plus frontier snapshots | Across episodes, static scenes | MIT |
| [ReMEmbR](https://arxiv.org/abs/2409.13682) | Captions with position and time in a vector database | Appends only; duplicates accumulate | non-commercial |
| [Structured Interfaces](https://arxiv.org/abs/2510.16643) **(checked)** | Scene graph in Neo4j, queried in Cypher: 77% versus 33% for full JSON on large scenes; 2.4k versus 582k tokens | Static | GPL-3.0 |
| [FOUND-IT](https://arxiv.org/abs/2605.25371) | VGGT-SLAM 2.0 + keyframe CLIP memory; objects extracted on query and cached; can answer "not present" | Static | "upon publication" |
| [RieMind](https://arxiv.org/abs/2603.15386) | Typed tools over a **ground-truth** scene graph: GPT-4o VSI-Bench 35.3 → 85.2 (upper bound) | – | none |
| [MemS](https://github.com/darthjaja6/MemS) | Agent picks image measurements; scripts fit shapes with calibrated cameras into `scene.json` | File | MIT, one day old |

**With tools versus without (published):** multi-view and perspective benchmarks gain a lot (MindCube +7.7 to +15.3,
MMSI +4.5 to +13.4, DSI +17.6, ViewSpatial +14.4); VSI-Bench barely moves with real perception (+0.5 to +6.5) but gains
about 50 points with a ground-truth scene graph. **The bottleneck is reconstruction and association, not reasoning.**
[ReVSI](https://arxiv.org/abs/2604.24300) fixes VSI-Bench annotation errors and questions unanswerable from the frames
given.

### MCP servers in this space

- **[Open Reality](https://github.com/reality-opened/openreality) (checked)**, BSD-2 code, September 2026: phone video
  → persistent scene (VGGT-SLAM 2.0, Depth Anything V2 metric correction, SAM 3), 41 MCP tools (measurement, path
  planning, robot-data export, scene agents). "Numbers are only called metres after you calibrate with real distance."
  Video only; hosted or self-hosted GPU backend; reconstruction model non-commercial (the hosted service uses a
  commercial variant); self-host paths "young". **The closest project; loci differs by photos from any time, a local
  portable store, revisions and intervals, multi-cue scale, a scriptable library and a licence-clean default.**
- [vggt-mps](https://github.com/jmanhype/vggt-mps) (reconstruction export only), pointcloud-mcp (stale),
  splatmaker-mcp (splats, no queries), world-model-mcp (agent supplies coordinates). No MCP server for COLMAP or
  MapAnything found.

---

## 6. Production libraries (checked releases as of 23 September 2026)

| Role | Pick | Licence | Notes |
| --- | --- | --- | --- |
| Store | [LanceDB](https://pypi.org/project/lancedb/) 0.39 | Apache | One folder; versions with tags, checkout and restore; vector, full-text and hybrid search; lazy blob columns. Pre-1.0; one writer; untagged versions pruned by `optimize()` |
| SQL | [DuckDB](https://pypi.org/project/duckdb/) 1.5 with the `lance` extension | MIT | Avoid its experimental persistent vector index |
| Geometry | [Open3D](https://github.com/isl-org/Open3D/releases) 0.20 (`RaycastingScene`, KD-trees, voxels, oriented boxes; CPU wheel), SciPy (`cKDTree`, `RigidTransform`), [pytransform3d](https://pypi.org/project/pytransform3d/) | MIT / BSD | Open3D Linux wheels need glibc 2.35+ |
| Optimisation | [pycolmap](https://pypi.org/project/pycolmap/) 4.2 (bundle adjustment, incremental registration, priors); [GTSAM](https://github.com/borglab/gtsam) 4.3 (factor graphs, marginals) | BSD | GTSAM Windows wheels unverified |
| Human viewer | [Rerun](https://pypi.org/project/rerun-sdk/) 0.38 | MIT/Apache | Use `.rrd` as an export, not the store |
| Agent images | Open3D ray-cast rendering (headless, per-pixel entity IDs) | MIT | Windowed rendering needs a desktop on Windows and macOS |
| Novel views (optional) | [gsplat](https://github.com/nerfstudio-project/gsplat) | Apache | CUDA only |
| MCP | [`mcp`](https://github.com/modelcontextprotocol/python-sdk) 2.2 (spec 2026-07-28, stateless) | MIT | v2 breaks v1 code |
| CPU inference | [ONNX Runtime](https://pypi.org/project/onnxruntime/) 1.30 | MIT | For exported models |

Do not use: pyrender (last release 2021), sophuspy (stale), PyTorch3D (no current wheels), theseus/PyPose for core
optimisation, Ray (Windows beta), DuckDB's experimental vector index, `.rrd` or MCAP as the store of record,
non-commercial models in the default install.

Agent-facing practice: Claude Code warns at 10k tokens of MCP output and caps at 25k; images cost about
(width/28) × (height/28) tokens; keep the tool list in a fixed order; return IDs and verdicts, not arrays; large items by
resource link. A Codex client issue drops image content when `structuredContent` is also present (unverified for current
releases).

---

## 7. Gaps loci targets (summary)

1. Nothing persists, revises and versions a scene across sessions from photos taken at any time.
2. Nothing turns model confidences and bundle-adjustment covariances into calibrated intervals on answers.
3. Nothing fuses mixed scale cues with uncertainty, including anchors stated in words.
4. Association is greedy and irreversible; no agent-in-the-loop identity with provenance.
5. Answers rarely cite photos and pixels; "unobserved" and "absent" get conflated.
6. Code interfaces beat tool calls, yet no store is a library a coding agent imports.
7. Nothing tells a person where to take the next photo.
8. Change over time is handled only by ROS-bound research code.
9. Popular pipelines hide non-commercial or GPL components.

---

## 8. Data models for a store that outlives its producers

No maintained, embeddable Python store combines two time axes, provenance and 3D motion; loci builds its own on SQLite
and borrows these ideas.

| Model | What we borrow | Why not use it directly |
| --- | --- | --- |
| [XTDB v2](https://docs.xtdb.com/about/time-in-xtdb.html) | Every row has world time (`_valid_from/_to`) and system time (`_system_from/_to`); queries combine both "as of" | JVM; no spatial |
| [Datomic](https://docs.datomic.com/transactions/model.html) | Facts as entity-attribute-value-transaction; retraction is an appended fact; provenance on the transaction; an attribute's type never changes | JVM, one time axis |
| [Graphiti](https://github.com/getzep/graphiti) ([paper](https://arxiv.org/abs/2501.13956)) | Keep raw "episodes"; every fact links back; contradicted facts are invalidated, not overwritten; contradiction search only between the same entities | LLM in the write path; needs a graph database; [CVE-2026-32247](https://advisories.gitlab.com/pkg/pypi/graphiti-core/CVE-2026-32247/) Cypher injection reachable through MCP |
| [Wikidata ranks](https://www.wikidata.org/wiki/Help:Ranking) | Preferred, normal, deprecated statements; wrong ones kept | – |
| [W3C PROV-O](https://www.w3.org/TR/prov-o/), [OpenLineage](https://github.com/OpenLineage/OpenLineage) | Entity, activity, agent; small core plus namespaced extension records | Vocabularies, not stores |
| [OpenUSD](https://docs.nvidia.com/learn-openusd/latest/creating-composition-arcs/strength-ordering/index.html) ([usd-core](https://pypi.org/project/usd-core/) 26.8; [AOUSD Core Spec 1.0](https://aousd.org/blog/foundations-of-open-3d-development-introducing-aousd-core-specification-1-0/), Dec 2025) | One layer per producer; explicit strength ordering; non-destructive overrides; variants for competing reconstructions; time samples | No record time, queries or transactions: an export, not the record |
| [Rerun](https://rerun.io/docs/concepts/latest-at) | Entity paths, typed components, several timelines, static data, latest-at and range queries | 0.x; no provenance |
| [MCAP](https://mcap.dev/spec) | Two times per message (logged, published) | Raw logs only |
| [MobilityDB / MEOS](https://github.com/MobilityDB/MobilityDB) | Trajectories as instant, sequence or set of sequences with discrete, step or linear interpolation; speed; `tpose` | PyMEOS wheels are Linux-only; loci computes these in NumPy |
| [glTF extensions](https://github.com/KhronosGroup/glTF/blob/main/extensions/README.md), [Protobuf](https://protobuf.dev/programming-guides/proto3/) | Vendor → shared → core promotion; unknown fields survive round trips; names never reused | – |
| Mem0 (2026: add-only extraction), [Letta Code](https://www.letta.com/blog/context-repositories/) (memory as files in git) | Append-only works for LLM-written memory; offer a readable file view | No geometry |
| [TOKI](https://arxiv.org/abs/2606.06240), [TGMS](https://arxiv.org/abs/2607.10265) | Conflict rules as named, versioned operators; typed temporal operators as agent tools | Research code |
| Kùzu | – | [Archived Oct 2025](https://github.com/kuzudb/kuzu) (fork: LadybugDB) |

---

## 9. Models are improving: what that means for the store

- **Single-view skills improve fast.** Gemini Robotics-ER gauge reading went 23% (ER 1.5) → 86% (ER 1.6) → 93% with
  code execution ([DeepMind, Apr 2026](https://deepmind.google/blog/gemini-robotics-er-1-6/)). MMSI-Bench: GPT-4o 30.3 →
  GPT-5 41.9; Gemini-2.5-Pro 36.9 → Gemini-3-Pro 49.2; humans 97.2 ([board](https://github.com/InternRobotics/MMSI-Bench)).
  VSI-Bench: GPT-4o 34.0 at launch (Dec 2024) → GPT-5 55.0; humans 79.2 ([EASI](https://arxiv.org/abs/2508.13142),
  **checked**: GPT-5 "demonstrates unprecedented strength … yet still falls short of human performance significantly").
- **Cross-view and long-horizon skills do not.** OmniSpatial perspective 53.6 and MindCube 56.3 for the best models
  against humans at 92–95; models cannot pin objects to a world frame across views
  ([MultiView-Bench](https://arxiv.org/abs/2607.08970)); failures are locally plausible but globally inconsistent
  ([Spatial Competence Benchmark](https://arxiv.org/abs/2604.09594)); counting collapses from 42% to 0 when a room is
  revisited ([2511.16655](https://arxiv.org/abs/2511.16655)); at 120 minutes of video models run out of context
  ([Cambrian-S](https://cambrian-mllm.github.io/cambrian-s/)). These are identity, consistency and memory: the store's
  job.
- **Gap-filling aids fade as models improve.** [World2Mind](https://arxiv.org/abs/2603.09774) (**checked**): a
  structured scene tree boosts frontier models by 5–18%, and text-only models given it reason nearly as well as
  multimodal ones. Per its tables (research agent, **unverified by hand**): +17.7 for Claude-4.6-Opus, +7.3 for GPT-5.2,
  +5.8 for Gemini-3-Pro, and −4.2 on GPT-5.2's absolute distance. So aids must be measured per client model.
- **Frontier APIs still answer in 2D image coordinates** (points, boxes, trajectories;
  [Gemini Robotics-ER docs](https://ai.google.dev/gemini-api/docs/robotics-spatial)); models that read or write 3D as
  structured text exist ([SceneScript](https://ai.meta.com/blog/scenescript-3d-scene-reconstruction-reality-labs-research/),
  [SpatialLM](https://github.com/manycore-research/SpatialLM), [Chat-Scene](https://arxiv.org/abs/2312.08168) object ID
  tokens). The store should accept 2D claims with their camera and lift them in code, and expose text, rendered and raw
  views.

---

## 10. Islands, time and change

- **Islands and merging:** [maplab 2.0](https://arxiv.org/abs/2212.00654) gives each mission a base frame that starts
  unknown and is anchored by loop closures, changing only the base frame (the island model). ORB-SLAM3's
  [Atlas](https://arxiv.org/abs/2007.11898) merges on place recognition but cannot undo it (GPL).
  [COLMAP 4.2](https://github.com/colmap/colmap/releases/tag/4.2.0) reconstructs disconnected components as separate
  models and takes GPS priors with a set deviation. [Kimera-Multi](https://arxiv.org/abs/2106.14386) and
  [LAMP 2.0](https://arxiv.org/abs/2205.13135) reject bad merges with robust optimisation (LAMP: robust above 80% outlier
  loop closures). [VGGT-SLAM 2.0](https://github.com/MIT-SPARK/VGGT-SLAM): uncalibrated feed-forward submaps need SL(4)
  edges; GTSAM has SL(4) factors.
- **Weak absolute anchors:** satellite-image registration of disjoint reconstructions
  ([2608.29211](https://arxiv.org/abs/2608.29211), [SceneGround](https://arxiv.org/abs/2603.26584),
  [Meridian](https://arxiv.org/abs/2606.06312)); no code; canopy degrades them.
- **Place recognition:** [MegaLoc](https://github.com/gmberton/MegaLoc) (MIT), [AnyLoc](https://github.com/AnyLoc/AnyLoc)
  (BSD-3, better in forests and caves), [BoQ](https://github.com/amaralibey/Bag-of-Queries),
  [EigenPlaces](https://github.com/gmberton/EigenPlaces), [SAGE](https://github.com/chenshunpeng/SAGE) (MIT); SALAD and
  CliqueMining are GPL-3.0.
- **4D models** (all assume video or bursts): [Any4D](https://github.com/Any-4D/Any4D) (Apache, metric depth + scene
  flow, lists large-baseline gaps as a failure), [MegaSaM](https://github.com/mega-sam/mega-sam) (Apache, motion
  probability), [TAPIP3D](https://github.com/zbw001/TAPIP3D) (Apache, world-frame tracks),
  [Uni4D](https://github.com/Davidyao99/uni4d) (MIT); MonST3R, St4RTrack, SpatialTrackerV2, CUT3R are non-commercial.
- **Moving objects from sparse photos:** register on background pixels with movable classes masked; associate with
  multiple hypotheses scored by appearance, a motion gate (class maximum speed × Δt) and timestamp uncertainty.
  Supervised re-identification collapses outside its domain while CLIP-style features stay robust
  ([2601.20598](https://arxiv.org/abs/2601.20598)); vehicle re-ID fails on same-make lookalikes
  ([2606.01981](https://arxiv.org/abs/2606.01981)). EXIF time has one-second resolution; use `SubSecTimeOriginal` and
  `OffsetTimeOriginal`, and estimate device clock offsets.
- **Change and permanence:** [Khronos](https://github.com/MIT-SPARK/Khronos) (BSD-3): absence only when the place was in
  view and not occluded (ray casting); appearance time reconciled after loop closure; moving if displaced at least 1 m.
  [Persistence filter](https://github.com/david-m-rosen/Persistence-Filter) (GPL-3 code; small Bayesian update to
  reimplement); [Perpetua](https://arxiv.org/abs/2507.18808); [3DGS-CD](https://github.com/520xyxyzq/3DGS-CD) (Apache;
  needs a dense "before"); [PSG-4D](https://arxiv.org/abs/2405.10305), [DovSG](https://github.com/BJHYZJ/DovSG),
  [DAAAM](https://arxiv.org/abs/2512.00565).

---

## 11. Agents writing memory, and trusting sources

- **What works:** Graphiti keeps provenance and invalidates rather than overwrites (DMR 94.8 against MemGPT's 93.4);
  Anthropic's memory tool plus context editing: +39% and 84% fewer tokens in a 100-turn test
  ([blog](https://claude.com/blog/context-management)); sleep-time compute: about 5× less compute at question time and
  13–18% higher accuracy ([2504.13171](https://arxiv.org/abs/2504.13171)).
- **What fails:** [HaluMem](https://github.com/MemTensor/HaluMem): most memory systems capture under 60% of facts and
  apply under 50% of updates correctly, and errors start in extraction and updating. Anthropic's
  [Dreams](https://platform.claude.com/docs/en/managed-agents/dreams) docs note stores accumulate duplicates,
  contradictions and stale entries; Dreams writes a new store for review instead of editing. Letta's
  [sleep-time agents](https://docs.letta.com/guides/agents/architectures/sleeptime/) hold the editing tools, not the
  primary agent. [MINJA](https://arxiv.org/abs/2503.03704) poisons memory through ordinary queries.
- **Trusting many sources:** Dawid-Skene (per-source error models by EM), TruthFinder,
  [Knowledge Vault](https://www.cs.ubc.ca/~murphyk/papers/kv-kdd14.pdf) (1.6B triples, 271M at ≥ 0.9 calibrated
  probability), [Knowledge-Based Trust](https://arxiv.org/abs/1502.03519) (separates extraction errors from source
  errors), [evolving source reliability](https://pmc.ncbi.nlm.nih.gov/articles/PMC4688022/). Sources that copy each
  other spread errors ([Dong et al. 2009](http://www.vldb.org/pvldb/vol2/vldb09-pvldb47.pdf)); LLM judges have correlated
  errors that classic aggregation cannot remove ([2601.22336](https://arxiv.org/abs/2601.22336)).
- **Agent interfaces:** MCP 2026-07-28 resource subscriptions (`notifications/resources/updated`), URI templates,
  annotations; Claude Code channels for pushed events; concise response modes use about a third of the tokens, and
  readable names beat opaque IDs ([Anthropic](https://www.anthropic.com/engineering/writing-tools-for-agents)).

## 12. Agent interface and embodied memory (27 September 2026)

Gathered for [AGENT-INTERFACE.md](AGENT-INTERFACE.md), whose §12 lists every source with links; numbers there are as
reported in abstracts and code (arXiv was unreachable from the research environment), not re-checked by hand.

- **Show a small relevant slice.** A per-frame "what is visible" log was worth +9.6 points on OpenEQA against +1.7 for a
  static graph (GraphPad); an 18-object graph made a planner drop a step a 3-object subgraph kept (JITOMA).
- **Select, don't generate.** Set-of-Mark marks, shared IDs across images (+20.5% ScanQA, Coarse Correspondences),
  enums of valid IDs (GraphEQA), and selecting among candidates over pairwise comparison in LLM entity matching.
- **Keep pixels.** Scene-graph text alone barely beats blind on OpenEQA (36.5 vs 33.5; frames 55.3); retrieve-and-verify
  over captions helps (CapMem).
- **Names: candidates, then the LLM.** Graphiti retrieves candidates and lets the LLM pick one or none; embeddings alone
  retrieve open-vocabulary 3D objects at 1–11% mAP (OpenLex3D).
- **Judges are noisy.** LLM judges disagree with themselves across identical runs (α 0.27–0.79, Rating Roulette).
- **AXI** (read first-hand): ten principles for agent CLIs; its author's benchmarks favour compact output and combined
  operations on cost and turns, with code mode no more successful than MCP on GitHub.
- **Hosts.** Claude Code shows 2,048 characters of each MCP tool description and of server instructions (checked);
  neither Claude Code nor Codex turns a resource notification into a model turn (reported); both show only
  `structuredContent` when a result has it. Push through loops, session hooks or Claude Code channels.
- **Memory layers converge on append-only.** mem0 v3 moved to add-only writes resolved at read time; Graphiti
  invalidates rather than deletes; Letta consolidates in background agents.
- **No benchmark** found measures improvement and calibration as evidence accumulates.
