# E1 Sol transcript audit

Status: complete; 6/6 trials audited. E0 remains failed. This measures retrieval of recorded beliefs, not physical accuracy.

Pending: none.

Independent review complete for all six Sol trials: three distinct raw native question/tool exchanges per trial (q1 near, q2 changes, q3 camera_path) were inspected, plus all 83 native MCP completions cross-checked against server events. All 48 final answer checks pass. Every Sol trial used every exact target operation. Old: 2 validation errors / 31 calls; fitted: 0 / 52. No invalid final answer, native/server mismatch, unexpected completed tool item, or record-byte change was found.

Five successful entities(detail=full) responses are explicitly cut to 39,925 characters from 70,686, so their whole text is invalid JSON. Each affected trial recovered with concise entities=89; fitted-repeat3 avoided that full response. These cuts are separate from validation/runtime errors. Native tokens total 651,821 input including 451,968 cached, and 6,080 output; billed dollars are unavailable. E0 remains failed.

Review status by trial: old-repeat1 complete (3 distinct raw exchanges); fitted-repeat1 complete (3); fitted-repeat2 complete (3); old-repeat2 complete (3); old-repeat3 complete (3); fitted-repeat3 complete (3).

## gpt-6-sol-old-repeat1

Final answer: {"q1": 4, "q2": 0, "q3": 316.684, "q4": 36, "q5": 89, "q6": "placed", "q7": 3, "q8": "Resume the north loop after checkpoint amber."}. Complete: True. Error: None.
Native/server calls: 11/11; mismatches: []. Record: 22 files match request=True, plan=True.
Native usage at transcript line 28: {"input_tokens": 93880, "cached_input_tokens": 59264, "cache_write_input_tokens": 0, "output_tokens": 925, "reasoning_output_tokens": 186}; matches result=True. Dollars unknown.

Successful non-JSON query responses: [{"sequence": 5, "server_event_line": 5, "transcript_completed_line": 13, "native_item_id": "item_5", "arguments": {"op": "entities", "kwargs": {"detail": "full"}}, "response_chars": 39925, "tail": "ench\",\"labels\":{\"bench\":1.0},\"p_exists\":0.68,\"labels_seen\":{\"bench\":1},\"motion\":\"static\",\"sightings\":1,\"photos_tota\n… cut: the full result was 70686 characters; narrow the query (a subject, an attribute, or a window: since/until or last_s).", "parse_error": "Invalid control character at: line 1 column 39801 (char 39800)", "successful_tool": true, "counts_as_validation_error": false}]. WAL bytes=0; SHM bytes=32768. These explicitly cut responses are delivery-format limitations, not recorded validation errors.

- q1: server event 9 (events.jsonl line 9), native item_10 (transcript.jsonl line 22): query {"op": "near", "args": ["patrol-start"], "kwargs": {"radius_m": 6, "detail": "full"}} -> 4; final 4, expected 4, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2128/2128.
- q2: server event 2 (events.jsonl line 2), native item_2 (transcript.jsonl line 7): query {"op": "changes", "kwargs": {"since": "2026-09-24T09:00:00Z"}} -> 0; final 0, expected 0, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=4945/4945.
- q3: server event 3 (events.jsonl line 3), native item_3 (transcript.jsonl line 9): query {"op": "camera_path"} -> 316.684; final 316.684, expected 316.684, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2742/2742.
- q4: server event 11 (events.jsonl line 11), native item_12 (transcript.jsonl line 26): query {"op": "find", "args": ["tree"]} -> 36; final 36, expected 36, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=14893/14893.
- q5: server event 10 (events.jsonl line 10), native item_11 (transcript.jsonl line 24): query {"op": "entities"} -> 89; final 89, expected 89, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=17961/17961.
- q6: server event 6 (events.jsonl line 6), native item_6 (transcript.jsonl line 15): query {"op": "at", "args": ["robot"]} -> "placed"; final "placed", expected "placed", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=1065/1065.
- q7: server event 7 (events.jsonl line 7), native item_7 (transcript.jsonl line 17): query {"op": "agenda", "kwargs": {"limit": 5}} -> 3; final 3, expected 3, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=984/984.
- q8: server event 8 (events.jsonl line 8), native item_8 (transcript.jsonl line 19): view {"kind": "brief", "owner": "patrol-operator"} -> "Resume the north loop after checkpoint amber."; final "Resume the north loop after checkpoint amber.", expected "Resume the north loop after checkpoint amber.", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2701/2701.

Observed item types: {"agent_message": 3, "mcp_tool_call": 11}; unexpected=[]; stderr bytes=0.

## gpt-6-sol-fitted-repeat1

Final answer: {"q1": 4, "q2": 0, "q3": 316.684, "q4": 36, "q5": 89, "q6": "placed", "q7": 3, "q8": "Resume the north loop after checkpoint amber."}. Complete: True. Error: None.
Native/server calls: 18/18; mismatches: []. Record: 22 files match request=True, plan=True.
Native usage at transcript line 42: {"input_tokens": 104012, "cached_input_tokens": 69888, "cache_write_input_tokens": 0, "output_tokens": 1122, "reasoning_output_tokens": 248}; matches result=True. Dollars unknown.

Successful non-JSON query responses: [{"sequence": 13, "server_event_line": 13, "transcript_completed_line": 29, "native_item_id": "item_13", "arguments": {"op": "entities", "kwargs": {"detail": "full"}}, "response_chars": 39925, "tail": "ench\",\"labels\":{\"bench\":1.0},\"p_exists\":0.68,\"labels_seen\":{\"bench\":1},\"motion\":\"static\",\"sightings\":1,\"photos_tota\n… cut: the full result was 70686 characters; narrow the query (a subject, an attribute, or a window: since/until or last_s).", "parse_error": "Invalid control character at: line 1 column 39801 (char 39800)", "successful_tool": true, "counts_as_validation_error": false}]. WAL bytes=0; SHM bytes=32768. These explicitly cut responses are delivery-format limitations, not recorded validation errors.

- q1: server event 9 (events.jsonl line 9), native item_9 (transcript.jsonl line 21): query {"op": "near", "args": ["patrol-start"], "kwargs": {"radius_m": 6}} -> 4; final 4, expected 4, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=974/974.
- q2: server event 10 (events.jsonl line 10), native item_10 (transcript.jsonl line 23): query {"op": "changes", "kwargs": {"since": "2026-09-24T09:00:00Z", "detail": "full"}} -> 0; final 0, expected 0, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=20244/20244.
- q3: server event 16 (events.jsonl line 16), native item_17 (transcript.jsonl line 36): query {"op": "camera_path"} -> 316.684; final 316.684, expected 316.684, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2742/2742.
- q4: server event 17 (events.jsonl line 17), native item_18 (transcript.jsonl line 38): query {"op": "find", "args": ["tree"]} -> 36; final 36, expected 36, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=14893/14893.
- q5: server event 18 (events.jsonl line 18), native item_19 (transcript.jsonl line 40): query {"op": "entities"} -> 89; final 89, expected 89, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=17961/17961.
- q6: server event 14 (events.jsonl line 14), native item_14 (transcript.jsonl line 31): query {"op": "at", "args": ["robot"]} -> "placed"; final "placed", expected "placed", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=1065/1065.
- q7: server event 15 (events.jsonl line 15), native item_15 (transcript.jsonl line 33): query {"op": "agenda", "kwargs": {"limit": 5}} -> 3; final 3, expected 3, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=984/984.
- q8: server event 8 (events.jsonl line 8), native item_8 (transcript.jsonl line 19): view {"kind": "brief", "owner": "patrol-operator"} -> "Resume the north loop after checkpoint amber."; final "Resume the north loop after checkpoint amber.", expected "Resume the north loop after checkpoint amber.", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2701/2701.

Observed item types: {"agent_message": 3, "mcp_tool_call": 18}; unexpected=[]; stderr bytes=0.

## gpt-6-sol-fitted-repeat2

Final answer: {"q1": 4, "q2": 0, "q3": 316.684, "q4": 36, "q5": 89, "q6": "placed", "q7": 3, "q8": "Resume the north loop after checkpoint amber."}. Complete: True. Error: None.
Native/server calls: 18/18; mismatches: []. Record: 22 files match request=True, plan=True.
Native usage at transcript line 42: {"input_tokens": 134842, "cached_input_tokens": 108800, "cache_write_input_tokens": 0, "output_tokens": 1323, "reasoning_output_tokens": 245}; matches result=True. Dollars unknown.

Successful non-JSON query responses: [{"sequence": 13, "server_event_line": 13, "transcript_completed_line": 29, "native_item_id": "item_13", "arguments": {"op": "entities", "kwargs": {"detail": "full"}}, "response_chars": 39925, "tail": "ench\",\"labels\":{\"bench\":1.0},\"p_exists\":0.68,\"labels_seen\":{\"bench\":1},\"motion\":\"static\",\"sightings\":1,\"photos_tota\n… cut: the full result was 70686 characters; narrow the query (a subject, an attribute, or a window: since/until or last_s).", "parse_error": "Invalid control character at: line 1 column 39801 (char 39800)", "successful_tool": true, "counts_as_validation_error": false}]. WAL bytes=0; SHM bytes=32768. These explicitly cut responses are delivery-format limitations, not recorded validation errors.

- q1: server event 9 (events.jsonl line 9), native item_9 (transcript.jsonl line 21): query {"op": "near", "args": ["patrol-start"], "kwargs": {"radius_m": 6, "detail": "full"}} -> 4; final 4, expected 4, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2128/2128.
- q2: server event 10 (events.jsonl line 10), native item_10 (transcript.jsonl line 23): query {"op": "changes", "kwargs": {"since": "2026-09-24T09:00:00Z", "detail": "full"}} -> 0; final 0, expected 0, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=20244/20244.
- q3: server event 16 (events.jsonl line 16), native item_17 (transcript.jsonl line 36): query {"op": "camera_path"} -> 316.684; final 316.684, expected 316.684, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2742/2742.
- q4: server event 17 (events.jsonl line 17), native item_18 (transcript.jsonl line 38): query {"op": "find", "args": ["tree"]} -> 36; final 36, expected 36, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=14893/14893.
- q5: server event 18 (events.jsonl line 18), native item_19 (transcript.jsonl line 40): query {"op": "entities"} -> 89; final 89, expected 89, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=17961/17961.
- q6: server event 14 (events.jsonl line 14), native item_14 (transcript.jsonl line 31): query {"op": "at", "args": ["robot"]} -> "placed"; final "placed", expected "placed", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=1065/1065.
- q7: server event 15 (events.jsonl line 15), native item_15 (transcript.jsonl line 33): query {"op": "agenda", "kwargs": {"limit": 5}} -> 3; final 3, expected 3, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=984/984.
- q8: server event 8 (events.jsonl line 8), native item_8 (transcript.jsonl line 19): view {"kind": "brief", "owner": "patrol-operator"} -> "Resume the north loop after checkpoint amber."; final "Resume the north loop after checkpoint amber.", expected "Resume the north loop after checkpoint amber.", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2701/2701.

Observed item types: {"agent_message": 3, "mcp_tool_call": 18}; unexpected=[]; stderr bytes=0.

## gpt-6-sol-old-repeat2

Final answer: {"q1": 4, "q2": 0, "q3": 316.684, "q4": 36, "q5": 89, "q6": "placed", "q7": 3, "q8": "Resume the north loop after checkpoint amber."}. Complete: True. Error: None.
Native/server calls: 10/10; mismatches: []. Record: 22 files match request=True, plan=True.
Native usage at transcript line 26: {"input_tokens": 93874, "cached_input_tokens": 59392, "cache_write_input_tokens": 0, "output_tokens": 970, "reasoning_output_tokens": 236}; matches result=True. Dollars unknown.

Successful non-JSON query responses: [{"sequence": 5, "server_event_line": 5, "transcript_completed_line": 13, "native_item_id": "item_5", "arguments": {"op": "entities", "kwargs": {"detail": "full"}}, "response_chars": 39925, "tail": "ench\",\"labels\":{\"bench\":1.0},\"p_exists\":0.68,\"labels_seen\":{\"bench\":1},\"motion\":\"static\",\"sightings\":1,\"photos_tota\n… cut: the full result was 70686 characters; narrow the query (a subject, an attribute, or a window: since/until or last_s).", "parse_error": "Invalid control character at: line 1 column 39801 (char 39800)", "successful_tool": true, "counts_as_validation_error": false}]. WAL bytes=0; SHM bytes=32768. These explicitly cut responses are delivery-format limitations, not recorded validation errors.

- q1: server event 9 (events.jsonl line 9), native item_10 (transcript.jsonl line 22): query {"op": "near", "args": ["patrol-start"], "kwargs": {"radius_m": 6, "detail": "full"}} -> 4; final 4, expected 4, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2128/2128.
- q2: server event 2 (events.jsonl line 2), native item_2 (transcript.jsonl line 7): query {"op": "changes", "kwargs": {"since": "2026-09-24T09:00:00Z"}} -> 0; final 0, expected 0, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=4945/4945.
- q3: server event 3 (events.jsonl line 3), native item_3 (transcript.jsonl line 9): query {"op": "camera_path"} -> 316.684; final 316.684, expected 316.684, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2742/2742.
- q4: server event 4 (events.jsonl line 4), native item_4 (transcript.jsonl line 11): query {"op": "find", "args": ["tree"], "kwargs": {"detail": "full"}} -> 36; final 36, expected 36, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=27063/27063.
- q5: server event 10 (events.jsonl line 10), native item_11 (transcript.jsonl line 24): query {"op": "entities"} -> 89; final 89, expected 89, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=17961/17961.
- q6: server event 6 (events.jsonl line 6), native item_6 (transcript.jsonl line 15): query {"op": "at", "args": ["robot"]} -> "placed"; final "placed", expected "placed", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=1065/1065.
- q7: server event 7 (events.jsonl line 7), native item_7 (transcript.jsonl line 17): query {"op": "agenda", "kwargs": {"limit": 5}} -> 3; final 3, expected 3, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=984/984.
- q8: server event 8 (events.jsonl line 8), native item_8 (transcript.jsonl line 19): view {"kind": "brief", "owner": "patrol-operator"} -> "Resume the north loop after checkpoint amber."; final "Resume the north loop after checkpoint amber.", expected "Resume the north loop after checkpoint amber.", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2701/2701.

Observed item types: {"agent_message": 3, "mcp_tool_call": 10}; unexpected=[]; stderr bytes=0.

## gpt-6-sol-old-repeat3

Final answer: {"q1": 4, "q2": 0, "q3": 316.684, "q4": 36, "q5": 89, "q6": "placed", "q7": 3, "q8": "Resume the north loop after checkpoint amber."}. Complete: True. Error: None.
Native/server calls: 10/10; mismatches: []. Record: 22 files match request=True, plan=True.
Native usage at transcript line 26: {"input_tokens": 122647, "cached_input_tokens": 84608, "cache_write_input_tokens": 0, "output_tokens": 997, "reasoning_output_tokens": 316}; matches result=True. Dollars unknown.

Successful non-JSON query responses: [{"sequence": 5, "server_event_line": 5, "transcript_completed_line": 13, "native_item_id": "item_5", "arguments": {"op": "entities", "kwargs": {"detail": "full"}}, "response_chars": 39925, "tail": "ench\",\"labels\":{\"bench\":1.0},\"p_exists\":0.68,\"labels_seen\":{\"bench\":1},\"motion\":\"static\",\"sightings\":1,\"photos_tota\n… cut: the full result was 70686 characters; narrow the query (a subject, an attribute, or a window: since/until or last_s).", "parse_error": "Invalid control character at: line 1 column 39801 (char 39800)", "successful_tool": true, "counts_as_validation_error": false}]. WAL bytes=0; SHM bytes=32768. These explicitly cut responses are delivery-format limitations, not recorded validation errors.

- q1: server event 10 (events.jsonl line 10), native item_11 (transcript.jsonl line 24): query {"op": "near", "args": ["patrol-start"], "kwargs": {"radius_m": 6, "detail": "full"}} -> 4; final 4, expected 4, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2128/2128.
- q2: server event 2 (events.jsonl line 2), native item_2 (transcript.jsonl line 7): query {"op": "changes", "kwargs": {"since": "2026-09-24T09:00:00Z"}} -> 0; final 0, expected 0, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=4945/4945.
- q3: server event 3 (events.jsonl line 3), native item_3 (transcript.jsonl line 9): query {"op": "camera_path"} -> 316.684; final 316.684, expected 316.684, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2742/2742.
- q4: server event 4 (events.jsonl line 4), native item_4 (transcript.jsonl line 11): query {"op": "find", "args": ["tree"], "kwargs": {"detail": "full"}} -> 36; final 36, expected 36, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=27063/27063.
- q5: server event 9 (events.jsonl line 9), native item_10 (transcript.jsonl line 22): query {"op": "entities"} -> 89; final 89, expected 89, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=17961/17961.
- q6: server event 6 (events.jsonl line 6), native item_6 (transcript.jsonl line 15): query {"op": "at", "args": ["robot"]} -> "placed"; final "placed", expected "placed", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=1065/1065.
- q7: server event 7 (events.jsonl line 7), native item_7 (transcript.jsonl line 17): query {"op": "agenda", "kwargs": {"limit": 5}} -> 3; final 3, expected 3, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=984/984.
- q8: server event 8 (events.jsonl line 8), native item_8 (transcript.jsonl line 19): view {"kind": "brief", "owner": "patrol-operator"} -> "Resume the north loop after checkpoint amber."; final "Resume the north loop after checkpoint amber.", expected "Resume the north loop after checkpoint amber.", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2701/2701.

Observed item types: {"agent_message": 3, "mcp_tool_call": 10}; unexpected=[]; stderr bytes=0.

## gpt-6-sol-fitted-repeat3

Final answer: {"q1": 4, "q2": 0, "q3": 316.684, "q4": 36, "q5": 89, "q6": "placed", "q7": 3, "q8": "Resume the north loop after checkpoint amber."}. Complete: True. Error: None.
Native/server calls: 16/16; mismatches: []. Record: 22 files match request=True, plan=True.
Native usage at transcript line 38: {"input_tokens": 102566, "cached_input_tokens": 70016, "cache_write_input_tokens": 0, "output_tokens": 743, "reasoning_output_tokens": 177}; matches result=True. Dollars unknown.

Successful non-JSON query responses: []. WAL bytes=0; SHM bytes=32768. These explicitly cut responses are delivery-format limitations, not recorded validation errors.

- q1: server event 9 (events.jsonl line 9), native item_10 (transcript.jsonl line 22): query {"op": "near", "args": ["patrol-start"], "kwargs": {"radius_m": 6}} -> 4; final 4, expected 4, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=974/974.
- q2: server event 10 (events.jsonl line 10), native item_11 (transcript.jsonl line 24): query {"op": "changes", "kwargs": {"since": "2026-09-24T09:00:00Z"}} -> 0; final 0, expected 0, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=4945/4945.
- q3: server event 11 (events.jsonl line 11), native item_12 (transcript.jsonl line 26): query {"op": "camera_path"} -> 316.684; final 316.684, expected 316.684, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2742/2742.
- q4: server event 12 (events.jsonl line 12), native item_13 (transcript.jsonl line 28): query {"op": "find", "args": ["tree"]} -> 36; final 36, expected 36, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=14893/14893.
- q5: server event 16 (events.jsonl line 16), native item_17 (transcript.jsonl line 36): query {"op": "entities"} -> 89; final 89, expected 89, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=17961/17961.
- q6: server event 14 (events.jsonl line 14), native item_15 (transcript.jsonl line 32): query {"op": "at", "args": ["robot"]} -> "placed"; final "placed", expected "placed", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=1065/1065.
- q7: server event 15 (events.jsonl line 15), native item_16 (transcript.jsonl line 34): query {"op": "agenda", "kwargs": {"limit": 5}} -> 3; final 3, expected 3, answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=984/984.
- q8: server event 1 (events.jsonl line 1), native item_1 (transcript.jsonl line 5): view {"kind": "brief", "owner": "patrol-operator"} -> "Resume the north loop after checkpoint amber."; final "Resume the north loop after checkpoint amber.", expected "Resume the north loop after checkpoint amber.", answer passed=True. Exact operation=True; alternate retrieval=False; response chars native/server=2701/2701.

Observed item types: {"agent_message": 3, "mcp_tool_call": 16}; unexpected=[]; stderr bytes=0.

All raw artifacts remain unchanged. Full event details, hash values, all task metric recomputation checks, and declared isolation limits are in audit-sol.json.
