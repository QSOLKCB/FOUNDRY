# AF-001 — FOUNDATION (v0.1.0 implementation candidate)

Baseline `92a86ccc0121cc1352df4025ff387e14421a544e`, tree `ebea14615dd4666f25ca6527099341f792db3c33`. PR #1 merged; owner requested standalone extraction and explicitly approved Blender as CLI optimisation dependency.

## Delivered

- Exact corrected BlackSector BS-007A source/test closure extracted from merge commit `e7cbe95f30edcfaf5371fddd782eb003487b1575`, tree `7285373ad7152d0d369239eb24ac0096f970c9dc`. Fifteen source/test files verified by Git blob identity before adaptation. Five original pinned Three.js r180 files (including MIT notice) checked against upstream tree entries, raw digests, byte lengths and destination blob identities. Two extraction manifests record exact source/destination hashes and adaptations; original public donor receipt retained separately.
- Standalone landing page and laboratory, generic presets plus bounded custom budgets, configurable longest-axis/height preview fitting, optional advisory envelope, actual source bounds and preview transform in versioned inspection records. Legacy category names retained; benchmark identity lookup never overrides user profile. Private source files remain local.
- Standalone CLI with named or JSON budgets, supported Blender backend and immutable validated staging copy. Result stays `.pending.glb` and receipt with equivalence NOT RUN; no promotion. Same conservative source/preview admission and texture budgets. No game code, private asset, cloud runtime, new decoder, Node/npm installation or bundler introduced.
- Explicitly allowlisted loopback server, dependency/provenance verification, native CLI and browser smoke scripts, public synthetic fixture, original donor regressions and standalone profile/CLI/server tests. Pinned GitHub Actions setup, separate source, browser and Blender jobs. No deployment or publication workflow.

## Executed evidence

| Check | Result and scope |
| --- | --- |
| Exact donor extraction | 15 source/test files and 5 vendor files verified via Git blob identities; raw SHA-256 source/destination records and vendor hashes computed in connector V8 |
| Inherited source tests | 14/14 passed in isolated V8 with assertion/API shims |
| Standalone profile/fit tests | 3/3 passed in same harness using actual pinned Three.js r180 CPU objects |
| CPU GLTFLoader seam | 2/2 probes passed (untextured and textured original fixture; expected 4 triangles and map assignment, one mocked bitmap decoded/disposed once); actual pinned loader/core, transformed ES modules and browser API shims |
| Native Bun, Python server tests, native CLI process tests | NOT RUN in agent environment; committed workflow and local commands |
| Packaged Chromium/WebGL | NOT RUN in agent environment; committed smoke with original textured file, exact render identity, profile and delayed-read tests |
| Real Blender CLI | NOT RUN on standalone head; owner-operated prior BlackSector Blender 5.0.1 receipt is historical only |
| Private Revenant benchmark | NOT RUN on standalone head; AF-002 numerical reproduction deferred |
| Release/package qualification | NOT RUN, no maintainer release acceptance |

Source harness tested code at `3d93ed2dc631c4866f3f70d82395d0564191151d`. The CPU GLTFLoader probe used `3414d26f9307d2cf80d311d5235e648aec6e0ea9`. Initial CPU probe hit missing console in the harness and was rerun with a console shim; final two probes passed. No native browser rendering or GPU performance claims. Direct Git transport failed DNS; the connector supplied exact source. Bun and Blender executables were unavailable in the local execution environment. The full native workflow is authored for exact-head execution, not reported as passed.

## Qualification

See [USAGE.md](USAGE.md) for local commands. The implementation is ready for code review, but AF-001 acceptance is not closed until native checks and maintainer review are complete. The workflow uses public original fixtures only; record actual tool versions and exact head, and keep failures visible. No release, tag, downstream changes or AF-002 implementation is implied.

## Review corrections

Both Codex P2 findings addressed at the common inspector boundary. POSITION extrema are accumulated during the existing bounded scan; declared min/max must be finite numeric VEC3 bounds matching Float32 data. Index bufferViews must not declare byteStride (including equal-width strides). Interleaved vertex attributes remain supported. Regression tests cover both source-only and preview admission, packed unsigned index types, and valid nonzero-offset interleaved POSITION. At the pre-fix head `f318ad9d53bbd3674cc7222364d635288c023d0e`, both new defect groups failed as expected; against the corrected inspector blob `81801fbbcba15c7180f274d7a38111ec4774488b`, all 11 inspector groups passed in isolated V8 with assertion and text encoding shims. This is not native Bun or GPU execution. Independently checked the declared extrema and index layouts of 11 locally available private GLBs with NumPy: all 219 mesh primitives matched their Float32 bounds, none had strided indices. No model bytes published; this check is not full admission or equivalence. Destination provenance refreshed.

### Second review follow-up

Three P2 corrections: sum all declared bufferView lengths (including overlaps and unused views) before accessor parsing with a 48 MiB hard cap in both admission modes; explicitly reject the fixed primitive-restart sentinel for all three unsigned index types; copy multi-user Blender mesh data before applying the decimation modifier. Added four inspector regression groups: exact cap and one-byte overflow, 64-view amplification, in-range Uint8/Uint16 sentinels and adjacent legal indices, Uint32 sentinel and out-of-range distinction. Before/after isolated V8 source tests: four new groups fail at `c901a18cce4cb2a3f92ec5fde5f83e22987d6ad3`, all 15 inspector groups pass against the corrected source. Assertion and text encoding shims; no native Bun or GPU claims. The native Blender CLI smoke now includes an original 256-instantiated-triangle shared-mesh fixture with a 160 triangle target, requires both instances to survive, checks exact hashes and pending-only output. Blender is unavailable in the agent environment: native shared-mesh regression NOT RUN. Updated both affected destination provenance records; no asset or publication gate relaxed. The cap bounds the copied bufferView payloads, not all runtime allocations.

The corrected Blender worker was also executed in native Python 3.13.5 with a mocked bpy interface modelling mesh user counts and modifier rejection for multi-user data. Worker SHA-256 was independently verified as `1525a805235521013ac830ec3f7bd67fe314b47425ff2ef582ec7dece8029cda`. Both shared reduction and no-reduction cases passed: both modifier calls see single-user data, and shared data remains shared when no reduction is requested. This is a control-flow test, not native Blender/import/export or actual decimation evidence.
