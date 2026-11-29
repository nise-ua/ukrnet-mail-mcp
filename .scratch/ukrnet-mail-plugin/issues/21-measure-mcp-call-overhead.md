# 21 — Measure MCP call overhead

**Status:** resolved

**Blocked by:** None

Through the connected MCP, initial timings were 1.6–2.1s for warm in-memory draft calls and 2.2–4.6s for validation-only calls. These are end-to-end observations and do not attribute the delay to a specific layer.

- [x] Compare direct handler, local stdio and connected MCP timings on the same input. Report cold and warm samples separately and isolate the source of avoidable delay.

## Comments

- 2026-11-28: Connected draft retest passed. Create took 3.217s. List, inspect, update, delete and post-delete inspect took 1.659–2.043s. The test draft was deleted and inspecting it returned the expected error.
- 2026-11-28: Added `scripts/measure_mcp_overhead.py`. Seven warm samples on the same local draft input measured in-process medians of 0.005ms inspect/0.006ms update and local stdio medians of 0.778ms inspect/0.783ms update; stdio startup was 230.041ms and the first create call was 3.676ms. Compared with the connected measurements above, seconds of overhead are in the host/connected transport and scheduling path, not the server handler or local stdio transport.

