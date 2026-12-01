# Isolated schema-guide repair

This is the one bounded repair following `e2-codex-live-v1/SCHEMA-ADVERTISING-AUDIT.md`. It is **not applied** to the active worktree. All 175 active Python source files still match `active-source-before.json`; the offered source files also match the independent audit's hashes. No paid calls or raw experiment edits occurred.

## Delivered change

- The existing live vocabulary guide now includes `vocabulary.shape(spec)` for all 30 core attributes. This reuses the same validator-owned shape renderer as the generated Markdown reference. Optional keys retain `?` notation. Existing attribute row prefixes remain compatible.
- The `loci.searched` prose names the canonical `labels` field.
- Claims help states exact canonical-subject matching and that photo/entity filters do not expand to regions. Its two examples show an attribute-only sighting query and an explicit photo-region subject. Query signatures, schemas and filtering behavior are unchanged.
- The copied `docs/reference.md` is regenerated. Four focused regression tests are included in `tests/test_schema_guide.py`.

`repair.patch` contains only three source metadata edits, the generated reference update, and the new test module. `manifest.json` records base/candidate hashes and the exact patch hash. `candidate/` is an isolated runnable source/test/docs copy.

The minimal choice is metadata repair using the existing shape renderer. It follows the future-proof rule by retaining one shape owner, and the simple rule by fulfilling an existing advertised guide contract without adding an attribute-help API, pagination or entity-region expansion. No new query semantics or acceptance thresholds are introduced.

## Measured size and truncation limits

| Actual returned text | Before | Delivered | Increase |
|---|---:|---:|---:|
| Full MCP guide, characters | 25,997 | 27,180 | 1,183 (4.55%) |
| Full MCP guide, UTF-8 bytes | 26,015 | 27,202 | 1,187 |
| Focused claims guide, characters | 2,415 | 2,664 | 249 |

Guide/resources match exactly and retain the final agenda row. These are measured characters/bytes, **not token estimates**. Full guide length grows; this repair does not claim to solve arbitrary host truncation or prove model improvement. All offered tool descriptions are unchanged: add 183, claim 483, retract 73, view 1,205, query 1,719 characters; server instructions remain 1,949. The existing 2,048-character discovery checks pass. Focused help is returned tool content, not the offered description.

Measurements and exact text are preserved in `before/`, `after/` (initial candidate formatting), and `delivered/`. The delivered variant preserves the existing attribute-row prefix verified by repository tests.

## Validation and retained failures

- Initial copied-suite collection failed because the isolated test copy omitted `tests/scenes.py`; that helper was then copied. Evidence: `checks.xml`.
- Next run: 129 passed, two new-test failures because the tests passed a list to variadic `Place.add`. Corrected to `place.add(photos[0])`; this was a test setup error, not a product change. Evidence: `checks-complete.xml`.
- Initial Ruff found an unnecessary `noqa` in the measurement helper; removed.
- Delivered: **131 passed in 13.52 seconds**, including actual MCP client reads, searched validation, exact region/name/entity/photo behavior, existing discovery/schema checks, claims, answers, views, and generated-reference checks. Evidence: `checks-delivered.xml`.
- Ruff passed for all three copied source files, the new tests, and the two artifact helpers.
- `git apply --check e2e/results/interface/schema-guide-repair/repair.patch` passed against the untouched active worktree. No application occurred.

Re-run the isolated checks from the worktree root:

```powershell
.venv/Scripts/python.exe -B e2e/results/interface/schema-guide-repair/check.py
```

Measure the candidate again using a new output directory:

```powershell
.venv/Scripts/python.exe -B e2e/results/interface/schema-guide-repair/measure.py --source e2e/results/interface/schema-guide-repair/candidate/src --output e2e/results/interface/schema-guide-repair/measurement-next
```

## Application, only after E2 finishes

Root should first complete the frozen E2 verification and preserve final artifacts, then apply from the active worktree root:

```powershell
git apply --check e2e/results/interface/schema-guide-repair/repair.patch
git apply e2e/results/interface/schema-guide-repair/repair.patch
.venv/Scripts/python.exe -B -m pytest tests/test_schema_guide.py tests/test_interface_host.py tests/test_claims.py tests/test_answers.py tests/test_views_and_queries.py tests/test_docs.py -q -n 0
```

Root owns FINDINGS/TESTING updates and broader final checks. The measured size increase and retained failed checks should accompany the repair log; no causal model-performance improvement is claimed.
