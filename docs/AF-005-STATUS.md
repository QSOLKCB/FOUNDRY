# AF-005 — implementation candidate

Baseline 4040e66fc5af99368dd67443b62147a679e0b99a, tree
8dd23de9a503ce69a8d300bedfc9232f3556ce9d. AF-004 PR #5 merged.
No push workflow run was returned at baseline query time. Owner previously
reported 58 native regression tests and both corrected browser smokes;
private Revenant static comparison evidence is not animation qualification.

Implemented selected rigid skeleton GLB admission, explicit authoring JSON,
local inspect/roundtrip/compare, deterministic CPU skinning and sampled
pose metrics, advisory mapping/envelopes and an offline playback page.
Native Bun and browser acceptance gates added to existing CI. Static
admission, numerical and promotion paths, CSP and vendor files unchanged.

Outstanding: native Bun suite, native CLI, Chromium playback and disposal
on exact candidate head; Blender import/export qualification, native GPU
timings, private animated asset benchmark and owner reviews NOT RUN.
First subset does not support arbitrary Blender exports, textures, scaled
joints, morphs or different topology. No automatic rigging or animation
promotion. See [contract](ARMATURE.md).

Isolated V8 execution of five committed regression groups at
a220b63fa802ce7ed04bdeb6d8da8eb7a1a06f38 passed 54 assertions using only UTF-8
and assertion adapters; armature browser and CLI source syntax compiled
with module imports removed. This is not native Bun/Chromium execution.
The subsequent corrective commit adds admitted rounding normalization,
independent joint loop closure and an exclusive-publication regression.

## Owner-operated native validation

Owner terminal output identifies commit 1624d1c4dfe74b8adb23a4b482ad7805450a5c27, tree
979238a073ee5355883303975dd369cae1a249d0, Bun 1.4.5. Native Bun: 37/37 tests
(230 assertions); server security: 2/2; five vendor and fifteen
extracted/adapted files verified. Native CLI template, author, inspect,
roundtrip and comparison completed. Source and roundtrip are byte-identical
(2684 bytes, SHA-256
e6453cb72ba19fea8a000505ab6f7de9bdfb06cd14a51ebf628768e8f981ca0f).
Numerical disposition PASS, ten applicable checks passed and three
absolute-closure checks NOT APPLICABLE under the default profile; receipt
770e6e6618fc1ea15ee989a6823618e755f001c39c0586277445e52ea2a486df.

Native Chromium smoke completed CLI setup, exclusive publication check,
selected rig identity and rendered triangle count, then stopped at line
67 because Playwright's range-input fill rejects ".5". Corrected to "0.5"
without changing application code, thresholds or CSP. The complete
browser acceptance and disposal sequence requires rerun.

Owner interactive browser export of the original synthetic hinge GLB
and pose JSON was independently inspected: uploaded GLB SHA-256 matches
the above source and report, and the reported root translation, hinge
rotation and posed bounds at 0.1403000000007451 s match the analytic
fixture to floating-point precision. This is additional sampled pose
evidence, not complete browser smoke, native GPU or visual approval.
No uploaded assets or reports committed.

These are observations on the initial PR head, not native execution of
the corrective commit.

## Review correction

At 2f91b61ba26cc7bbc4185b8c6710de7c824a1fde, isolated reproduction confirmed the
reported false PASS for a stored Float32 inverse-bind X scale of
1.0000089406967163: expected displacement 0.0022351741790771484 m,
reported 0 m. A zero joint-angle threshold also falsely failed identical
rotations (0.0000024148365394514667 degrees); explicit null root rotation
was admitted. Corrected stored affine bind evaluation, omitted-only joint
defaults, stable quaternion and normal angular distance, and faceted
preview of normal-less geometry. Numerical algorithm identity advances
to v2; earlier receipt evidence is historical. Added targeted regressions
and a native browser two-face wedge at rest and in motion. No thresholds,
static admission, vendor files or security policy weakened.

## Second review correction

At 93b826f0841bae1eb311097971c73efb8851398a, isolated V8 reproduction confirmed
explicit null base-colour, metallic and roughness factors were silently
defaulted in admission/authoring and compared PASS against explicit
defaults. Also reproduced equivalent key subdivision reporting
0.0014376313227473353 m deformation (FAIL against 0.001 m).
Use omitted-only PBR defaults and validate authored factors before
encoding; close the same null-default loophole for optional children,
primitive mode, offsets and interpolation. Use shortest-arc spherical
interpolation with chord-derived angle and stable sinc weights,
including near-identity rotations. Algorithm identity advances to v3.
Added regression fixtures for both findings, analytic planar rotation
and near-identity/sign-equivalent motion. Native validation pending.

## Third review correction

At dfaf3592482e99127819e5d0c13b25d44fcc6db1, isolated V8 reproduction confirmed that
a JSON root quaternion with norm 1.000009 was admitted and compared PASS
with only 1.1368683772161603e-12 m reported deformation, despite retaining
the scaled quaternion in the exported JSON. Numeric mesh-node, mesh, scene,
skin and material names were also admitted and compared PASS.
Tightened JSON quaternion admission to eight double-precision epsilons,
separately allowing only the Float32 key rounding envelope. Authoring
validates unit rotations before encoding. Explicit non-string optional
names and asset metadata now reject; valid strings and omitted fields
roundtrip unchanged. Algorithm identity advances to v4. Added targeted
large-coordinate, Float32 and optional-name regressions. Native validation
pending; no static admission, security policy or dependency changes.

## Stored animation key review correction

The v4 admission tolerance is retained, but admitted Float32 rotation
coefficients are no longer replaced with normalized keys in the default
pose path. The default comparison and browser use r180-compatible stored
interpolation, affine hierarchy composition and Float32-normalized skin
weights. The normalized spherical evaluator remains an explicit ideal
diagnostic, not a qualification gate. New regression covers the reported
32-joint chain with independent planar complex multiplication. Native
browser smoke includes actual pinned GLTFLoader, AnimationMixer and
getVertexPosition parity at five sample times. Algorithm identity v5.
Earlier numerical receipts must be recomputed. Native acceptance pending.

Executed against candidate 6a4f1311df017a1b78d7b769232118529a86c9b7 in isolated V8:
18/18 AF-005 test groups, 250 assertions, using module, UTF-8 and assertion
adapters. Actual pinned r180 core, BufferGeometryUtils and GLTFLoader
sources were loaded with module and environment adapters (no WebGL).
The exact browser-smoke oracle body ran GLTFLoader.parseAsync,
AnimationMixer and getVertexPosition at 0, 0.25, 0.5, 0.75 and 1 s.
Maximum evaluator/loader positional discrepancy for that fixture: 0 m;
both reported endpoint source/candidate discrepancy
0.0072504281503589976 m, numerical FAIL at the unchanged 0.001 m
threshold. This is actual CPU loader/mixer execution, not a native
Chromium render, nor proof for all assets. Final commit changes only
the status document and readability of the separate analytic smoke
assertion; numerical sources and oracle body unchanged.
