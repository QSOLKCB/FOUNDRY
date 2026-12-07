# AF-005 — THE ARMATURE

Versioned local rig admission, explicit authoring, independent CPU
linear-blend skinning and sampled pose comparison. All coordinates are native
glTF metres, right-handed Y-up. No normalization of either comparison input.
The preview alone uses a fixed rest-pose display transform.

## Supported subset

One identity mesh node, one triangle primitive, one skin with a connected
parent-first named joint hierarchy, separate mesh and skeleton roots. Rigid
joint translations and unit quaternions only. JSON node rotations must be
unit length within eight double-precision epsilons; Float32 rotation keys
allow only their rounding envelope (2^-24 plus that double tolerance).
Authoring validates unit quaternions before encoding. Invalid magnitude
is rejected, not repaired in the original or exported bytes. Optional
mesh-node, mesh, scene, skin and material names and asset metadata must
be strings when supplied; omitted fields remain valid. No scale, matrix transforms,
morphs, compressed/external resources or cameras. Up to 32 joints, four
influences per vertex, finite Float32 weights summing to one within 1e-5,
weights normalized within that admitted rounding tolerance during evaluation,
unsigned packed joint indices (including zero-weight slots), explicitly
supplied Float32 MAT4 inverse binds matching the inverse rigid rest transforms
within 1e-5; the last matrix row must be exactly affine. The evaluator
uses the actual admitted column-major Float32 coefficients for positions
and the linear part for authored normal directions (no bind translation
for normals), not reconstructed ideal inverses. Joint defaults apply
only to omitted transforms; explicit null is rejected. Packed accessors only, no sharing of accessors or unused
accessors; actual extrema checked when present. One opaque solid PBR
material; numeric factors default only when omitted, and explicit null
is rejected (including other optional skeletal fields). No textures,
transparency or UV fidelity claim. Optional unit
authored normals. A static geometry projection reuses the unchanged AF-001
admission rules and retains all buffer-view declarations. AF-001 to AF-004
still reject animated GLBs; AF-003 promotion is not applicable.

Limits: 16 MiB input and aggregate views, 50,000 vertices, 100,000 triangles,
8 clips, 64 total channels, 8,192 total keys, 60 seconds per clip, 33 comparison
frames, 2 million vertex-frames per comparison input. Every clip has
unique name and one LINEAR translation/rotation sampler per channel,
strictly increasing finite times from zero, all channels reaching the
same positive duration. The default comparison and browser pose evaluator retain the raw stored
Float32 rotation keys. Interpolation follows the pinned r180 quaternion
interpolant (raw endpoints and machine-epsilon fallback), then composes
actual affine joint linear maps down the hierarchy; a product of unit
quaternions cannot represent accumulated rounding-induced scale/shear.
Joint quaternion angles describe normalized orientation diagnostics only;
positions, normals and attachment offsets use the composed linear maps.
Stored mode matches r180 Float32 skin-weight normalization. A separate
explicit `samplePose(..., "ideal")` diagnostic uses stable chord/sinc
shortest-arc interpolation and double weights; it is not qualification
or browser playback evidence.

## Native authoring, local import/export and comparison

Use the original two-joint hinge fixture as an explicit authoring template;
edit joint names, parents, translations, rotations, positions, triangle
indices, four joint indices/weights per vertex, optional normals, material
factors and clip tracks in the JSON. No arbitrary-mesh auto-rigging.

```bash
cd ~/FOUNDRY
WORK="$(mktemp -d "$HOME/FOUNDRY-AF005-XXXXXX")"
bun scripts/armature.js template "$WORK/hinge.json"
bun scripts/armature.js author "$WORK/hinge.json" "$WORK/hinge.glb"
bun scripts/armature.js inspect "$WORK/hinge.glb"
bun scripts/armature.js roundtrip "$WORK/hinge.glb" "$WORK/hinge-copy.glb"
bun scripts/armature.js compare "$WORK/hinge.glb" "$WORK/hinge-copy.glb" "$WORK/compare.json"
```

Outputs are new files outside the checkout; originals remain unchanged.
Roundtrip repacks the admitted JSON and binary, then re-admits and compares.
Comparison reports bind source/candidate bytes, profile, implementation
digests, runtime and SHA-256 of the compact JS JSON receipt before its seal.
Algorithm identity `foundry.af005.cpu-rigid-lbs.v5` distinguishes corrected
stored-bind, angular and spherical interpolation evaluation, and the
precision-specific quaternion admission contract and stored affine pose
semantics, from earlier receipts. Recompute old
numerical evidence before relying on it. Exit 0 numerical PASS, 2 FAIL/NOT RUN, 1 processing error. This is not
authentication, promotion, or a general-purpose glTF exporter.

Optional Blender workflow: locally author a rigid armature and explicit
weights on your own mesh; use rest inverse binds and export a GLB with
animations. Inspect the result; many standard Blender exports (e.g. scaled
mesh nodes, textures, extra accessor sharing, non-LINEAR tracks) are outside
this first subset and will be rejected. No Blender automation or verified
Blender roundtrip claimed. The native authoring JSON is the supported,
deterministic rigging workflow. No automatic fitting of arbitrary meshes.

## Pose comparison profile

Exact ordered vertex/index correspondence is a precondition, not a
general surface correspondence proof; clips must match by name and duration,
joints by name and hierarchy. The caller is responsible for the declared
vertex correspondence. Compare rest vertices/joint positions, sampled
deformed vertices (maximum and RMS), root translation relative to first
pose, sampled joint position and angular disagreement, weighted authored-normal angular
disagreement when present, using stable angular metrics with exact zero
for identical inputs and sign-equivalent quaternions, loop-displacement agreement and exact supported
material factors. Absolute loop closure is measured for both assets and is
a mandatory check only when the profile requires it. Joint translation and
rotation closure are also measured independently, including unweighted joints. Sampling is not a
continuous-time bound. Both missing authored normals are NOT APPLICABLE;
one missing is NOT RUN. Texture, UV and arbitrary retopology unsupported.

Optional profile JSON (fourth compare argument):

```json
{
  "format": "foundry.rig-profile.v1",
  "frames": 17,
  "positionM": 0.001,
  "rootM": 0.001,
  "loopM": 0.001,
  "normalDeg": 1,
  "jointDeg": 1,
  "requireClosedLoop": true,
  "envelopes": [{"name":"body","min":[-2,-1,-1],"max":[2,3,1]}],
  "attachments": [{"name":"socket","joint":"hinge","offset":[0,1,0],"region":"consumer-arm"}]
}
```

Envelope containment and attachment coordinates are advisory per-pose
observations, not authoritative collision checks. Consumer region names are
explicit mappings only. No downstream physics modification.

## Browser

Serve locally with the existing loopback server and open
`/foundry/armature.html`. Select a local admitted rig or load the original
hinge fixture. Rest, clip selection, scrub, play/pause, loop, joint markers
and orbit controls use the same numerical CPU pose evaluator. GPU rendering
uses the existing pinned Three.js renderer with dynamic vertex buffers;
missing authored normals use flat shading of deformed faces, matching the
pinned glTF loader rather than averaging vertex normals.
there is no claim of native GPU skeletal skinning. One resident model,
bounded canvas area, approximately 15 Hz pose updates (not guaranteed
real-time), owned geometry and material disposal. Report CPU pose and
render-submission timing only. Native GPU execution cost is not measured.
No uploads. Export admitted GLB or pose JSON locally; keep private assets
and evidence out of the public checkout.

Visual, intended-use and redistribution gates remain independent and
NOT RUN; no animation promotion or arbitrary game-ready claim.
