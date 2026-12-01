# E2 Codex native transcript audit

Final audit of the fixed 12-trial population and four no-evidence shortcut controls. The reviewer made no paid calls and changed no source or raw experiment artifacts. Detailed exchange references are in [TRANSCRIPT-AUDIT.json](TRANSCRIPT-AUDIT.json); the redacted mechanical inventory is [transcript-inventory.json](transcript-inventory.json).

Eleven mapping trials completed. A-decent-repeat-2 timed out in its second mapping session at the fixed 900-second limit, with 14 of 20 photos acknowledged and 15 delivered. Its fresh questions were skipped and remain unknown, not zero. The interrupted session has no final native token-usage event. No retry was run.

The 35 native trial sessions and four control sessions have distinct thread IDs. Every reset mapping session and every conducted fresh-question session began with a brief. All 235 logged mapping raw-image blocks match the frozen input hashes; 234 photos were acknowledged. Executed trial tools were exclusively loci MCP, with no recorded shell, web or file-edit actions. This verifies observed execution, not that every other tool was absent from the advertised environment.

| Trial | ACKs | Mapping calls | Question proxy /12 | Raw photo reads in questions |
|---|---:|---:|---:|---:|
| A-cheap-repeat-1 | 20/20 | 52 | 5 | 5 |
| A-cheap-repeat-2 | 20/20 | 54 | 6 | 20 |
| A-decent-repeat-1 | 20/20 | 57 | 5 | 7 |
| A-decent-repeat-2 | 14/20 | 41 | unasked | unasked |
| B-cheap-repeat-1 | 20/20 | 36 | 4 | 20 |
| B-cheap-repeat-2 | 20/20 | 27 | 5 | 6 |
| B-decent-repeat-1 | 20/20 | 34 | 5 | 1 |
| B-decent-repeat-2 | 20/20 | 32 | 6 | 8 |
| C-cheap-repeat-1 | 20/20 | 34 | 5 | 2 |
| C-cheap-repeat-2 | 20/20 | 31 | 6 | 9 |
| C-decent-repeat-1 | 20/20 | 34 | 6 | 2 |
| C-decent-repeat-2 | 20/20 | 32 | 7 | 8 |

Raw-photo counts are view(photo, annotated=false) calls, including repeated reads. Five question sessions also requested an observation packet containing the raw image; annotated photos and review contact sheets are additional evidence views. Every conducted question session reread original visual evidence. Therefore these scores measure retained memory plus retained evidence, not the quality of derived memory alone. They are operational annotation scores; exact independent human answerability remains unestablished.

All four shortcut controls produced 12 explicit unknown answers, with no tool calls or images. Each scored 1/12 solely because the present-location question requires unknown. They show no evidence-free reconstruction; they are not a competent files baseline.

**Observed feedback and reference behavior**

- Combined writes were adopted in all B and C mapping trials: 20 accepted combined write calls per trial. None used the terse is/new/cell surface; all used ordinary claim drafts. See [interface-adoption.json](interface-adoption.json) for accepted-call counts and raw-box versus entity-handle references.
- B-decent-repeat-1 reused newly returned sofa and counter/island handles in subsequent combined writes. After reset it recovered an exact prior sofa-region history following an empty parent-photo query, then linked sofa/window/books to prior handles at .99/.95/.88. B-decent-repeat-2 likewise reused sofa/window/printer after extra entity/text reads. These demonstrate accepted references and feedback use, not independent identity truth.
- Pushing memory did not guarantee reuse. B-cheap-repeat-2 received prior sofa/window candidates at reset but created NEW sofa/window sightings without identity links. C-cheap-repeat-2 also created a new sofa/window at reset, then linked later current frames to those new handles.
- C-cheap-repeat-1 submitted a real deferred association: while acknowledging frame 7 it linked a frame-6 sofa box to a frame-4 box. It used raw regions, not the deferred candidate syntax. C-decent-repeat-1 linked one reset sofa box to two prior sofa entities and received a consolidated re-seen receipt.
- A-decent-repeat-2 retracted three earlier claims by exact ID after recognizing that a later view suggested a projecting lampshade rather than the previously described device. Each correction appended a retraction claim. This successful correction behavior remains recorded despite the later session timeout.
- C-cheap-repeat-1 questions made 20 empty parent-photo sighting queries after reading claims help. Querying the exact region then succeeded. Full claims and failed synonym searches also produced large truncated text responses in several trials, followed by repeated or narrowed reads. These are concrete retrieval detours.

**Documentation and evaluator limits**

The [frozen schema audit](SCHEMA-ADVERTISING-AUDIT.md) distinguishes an actual guide defect from guesses. claim promises guide value shapes, but the guide omits generated shapes and never names the required searched.labels key; repeated kinds failures followed guide reads. Unsupported claims limit/positional arguments are contradicted by accurate focused help. Exact entity/photo claims queries return only claims on that subject, which makes the generic sofa sighting example misleading for entity handles. No documentation was changed during this population.

Large review images sometimes appear in native completion events as nested, truncated base64 text. Version-matched Codex 0.156.0 source and an independent free stdio replay identify this as event-preview truncation: the original result is returned for model use and image conversion preserves InputImage blocks. The earlier suggestion of image-delivery loss is withdrawn. The paid HTTP payload was not captured, so the event log alone does not prove every final model payload.

Identity grading uses the frozen label-blind independent-best box-overlap proxy. A whole-room or floor region can match a furniture truth box. In the first trial, a broad floor box matched a table at IoU .145 and a whole-frame room box matched a table at .188; two counted false-join things were floor and counter regions. These are geometric matches, not semantic recognition or proof of wrong furniture identity. Actual matched examples are in [broad-region-matching-examples.json](broad-region-matching-examples.json) and [first-trial-cross-truth-join-examples.json](first-trial-cross-truth-join-examples.json).

The original E0 gate failed. This run is an explicitly authorized diagnostic. Strict original E2 acceptance must remain null because exact independent answerability and a competent files baseline are missing. The timeout, missing usage, unasked questions and unavailable paired comparison remain in the population.
