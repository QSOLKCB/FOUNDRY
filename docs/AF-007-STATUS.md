# AF-007 — implementation candidate

Baseline 90bef16860b1bb9758064393a701b77d33e63fe9, tree
fd38d4e8b7f17429b63b7db2bddef7c71f8e1db0, AF-006 PR #7 merged.
Owner-supplied native log at identical PR tree b4b96d4: 54/54 Bun tests
(535 assertions), 20 vendor/provenance files, two server tests and
six AF-006 Python numerical tests passed. Browser smoke reached the
tampered asset wait after actual transition assertions; timed out at
line 100. No completed browser receipt. Synthetic Blender 5.0.1
generation command returned without error in supplied transcript; receipt
not supplied. Revenant LOD generation returned numerical FAIL for both
reductions despite budget compliance (516184 / 28199 / 14099 triangles).
No qualified private family. AF-007 corrects the AF-006 smoke mutation
to preserve GLB structural validity and exercise digest rejection; no
AF-006 runtime or qualification change. Corrected smoke requires rerun.

Implemented versioned portable local manifests, byte/descriptor/receipt
identity preflight, explicit consumer budgets, local resolution,
single-resident ownership session, cancellation/failure cleanup,
renderer-neutral data adapter, optional pinned Three.js static and
AF-005 CPU rig adapter, runtime-only bundle and standalone consumer
integration example. New Bun tests, Python bundle test and native
Chromium smoke added. No additional dependencies or consumer changes.
Static SDK subset is narrower than laboratory admission, animated LOD
unsupported, no promotion or owner qualification. See SDK.md.

Initial isolated V8 run at fc7ef09: eight of nine SDK regression groups
passed; one expected SDK-specific rejection text when inherited GLB
admission correctly rejected malformed translation earlier. Assertion
corrected. Additional tests cover texture metadata, LOD receipt linkage
and cleanup failure. Native Bun, browser, full package CLI/bundle
and GPU execution require exact-head validation.

## Executed isolated verification

At 5034f14c7500a52c6b870f667480ac9b2fcd6220, all 12 committed SDK regression
groups passed (75 assertions) using isolated V8 with module, UTF-8,
SHA-256/WebCrypto and assertion adapters. The SHA-256 adapter passed the
known "abc" vector. SDK Three adapter, example and CLI source compiled
with module imports removed. Actual pinned r180 core, GLTFLoader and
BufferGeometryUtils executed via module/environment adapters: loaded
a translated tetrahedron with native bounds unchanged; loaded a
two-joint rig, set the midpoint pose, and observed exact Float32
vertex parity with AF-005 samplePose. Each adapter detached its root
and disposed its geometry/material exactly once after repeated disposal.
No WebGL or image decoding in this isolated execution. Native Bun,
Python bundle, package CLI and browser smoke remain to be run.
