# Original independent review of the final recommendations

27 September 2026. Fresh reviewer, task-only context, read-only inspection. Reviewed candidate SHA-256:
`2025B4F8A8044E46FF46318ABB528E31A59DB773796E57DBACDA1155E95F8F55`.

The original judgment follows; it applies to that candidate, before the coordinator's revision.

---

Overall judgment: the recommendations are sound. No high- or medium-severity findings.

1. **[P3, high confidence] Qualify the scene-oracle description for the cheap-camera floor.**
   [FINAL-RECOMMENDATIONS.md:29](https://github.com/DanMcInerney/loci/blob/27095bce39f95b77d2abf0ac36ca3623681d8621/FINAL-RECOMMENDATIONS.md#L29) says the scene oracle “uses exact simulator positions.” Its cheap-camera case deliberately withholds both camera poses and object positions: [mission_scene_oracle.py:50](https://github.com/DanMcInerney/loci/blob/27095bce39f95b77d2abf0ac36ca3623681d8621/src/loci/eval/mission_scene_oracle.py#L50) and [mission_scene_oracle.py:66](https://github.com/DanMcInerney/loci/blob/27095bce39f95b77d2abf0ac36ca3623681d8621/src/loci/eval/mission_scene_oracle.py#L66).
   **Consequence:** readers could incorrectly conclude that the raw-camera floor receives metric truth.
   **Smallest correction:** say it uses evaluator-derived observations, with exact metric positions in the metric cases and explicit actor identities except for lookalikes.

I enumerated the concerns and made a second pass for shared causes; this is an isolated qualification, not a broader problem with the document’s conclusions.

The inspected evidence supports the main recommendations:

- Saved artifacts confirm 28 runs, 186 physical checks, 60 mechanism checks, 138 scene checks, zero model calls, and separate 15/15 and 31/31 runtime results.
- The runner and oracles substantiate the distinction between scripted checks and actual agent utility.
- `sample()` versus `_deliver()` supports the identified retention gap.
- Session-fencing tests support the stated authority boundary.
- The live grader substantiates the missing report receiver and retry-injection limits.
- The proposed ownership boundaries, persistent baseline, context resets, uncertainty measures and restraint around perception-driven core features fit the repository’s stated vision.

Coverage limits: read-only review of the recommendation, design documents, relevant runner/oracle/grader code, integration tests and selected saved artifacts. I did not rerun tests, execute models, independently reproduce geometry, or audit every resolver and historical artifact. This judgment does not certify implementation correctness or real-world performance.

No files were changed. Reviewed document SHA-256: `2025B4F8A8044E46FF46318ABB528E31A59DB773796E57DBACDA1155E95F8F55`.

---

Coordinator's delivery note: one revision pass qualified the metric-versus-floor oracle inputs and clarified that
the reported identity score is not an empirically calibrated real-world probability. No code or test changed;
there was no second review. Documentation links were checked, and all 327 Python/TOML files match the prior
delivered-test source manifest.
