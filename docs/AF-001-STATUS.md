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
