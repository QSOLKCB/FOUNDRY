# AF-006 — LEVELS OF DETAIL

Static local asset families. LOD0 is an immutable copy of the original,
not an already reduced candidate. Every subsequent level is generated
directly from the same source via the existing AF-003 Blender worker, or
supplied explicitly for fresh assessment. All reduced levels must satisfy
their declared eleven resource limits and strict triangle reduction;
all eleven measured metrics must be nonincreasing relative to the
previous level. A failed level blocks the entire manifest. The original
may exceed the reduced runtime budget, but each individual level must
satisfy the existing static preview admission contract.

## Commands

```bash
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/lod.py generate SOURCE.glb /tmp/foundry-lod \
  --plan profiles/lod-default.json --profile profiles/equivalence-default.json

uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/lod.py assess SOURCE.glb /tmp/foundry-lod-existing \
  --candidate REDUCED1.glb --candidate REDUCED2.glb \
  --plan profiles/lod-default.json --profile profiles/equivalence-default.json
```

Use a new output directory outside the checkout. Blender only required for
generate. The default two targets are 30,000 and 15,000 triangles, with
2048 and 1024 texture dimensions. Configure one to four reduced levels,
each with an AF-003 budget, disjoint hysteresis bands, timeout and one
family-wide sampled surface-error ceiling. Budget triangles must decrease,
other budget limits may remain equal or decrease. Set the profile before
measurement. A source smaller than a target may need a custom plan; a
Blender output can fail budgets even when its requested ratio is lower.
No automatic retries or threshold relaxation.

All original-to-level and immediately adjacent pair comparisons use AF-002
in the same native glTF metre frame. Source-height normalization is rejected
rather than silently fitting adjacent levels independently. Checks include
bidirectional surface distances, bounds, silhouettes, authored normals,
material factors, texture and UV-mapped base-colour fidelity, and recorded
attribute/material/node layout changes. Sampled distances are not global
bounds; UV seam and full appearance correspondence remain unqualified.
Both original and adjacent sampled maxima must be within the plan's error
ceiling. Missing mandatory evidence blocks the manifest.

Output: assessment.json sealed by AF-003 canonical Python JSON, exact
level identities and metrics, pair receipts, selected plan/profile hashes,
implementation and tool identities. Local preview manifest.json is emitted
last only when every gate passes. The manifest wraps canonical payload
text and its SHA-256, references the sealed assessment and pair receipts;
level paths are fixed level-N.glb. Rejected outputs remain local as
rejected-N.glb. Exit 0 numerical/budget eligible family, 2 blocked family,
1 processing error. No family publication or automatic technical/visual
qualification; the browser checks integrity and actual bytes, not
authenticity of a locally resealed manifest or independent numerical proof.

## Browser and selection contract

Serve locally and open `/foundry/lod.html`. Select manifest.json and all
level-N.glb files together, then click Load selected family. Each file is
independently re-admitted, hashed and matched to all declared resource
metrics before any decode. The native source bounds establish a single
fixed display transform; camera distance is measured in native metres
from that source centre, not normalized independently per level.

Normal distance-driven transitions move at most one adjacent level after
the configured minimum successful rendered-frame dwell. At distance >=
the next level's enterM, select it; at distance <= the current level's
exitM, return to the finer level. Inside the band, remain resident.
The optional interactive sampled-error ceiling can only tighten the
manifest ceiling, and checks both original and adjacent measured maxima.
If a tightened ceiling invalidates a resident prefix, return directly to
LOD0 rather than passing through a forbidden intermediate.

One resident asset; dispose old GPU resources before decoding new bytes.
Textures are independent embedded resources, never implicitly shared
or deduplicated. A failed switch attempts LOD0 and locks automatic switching
until a new family load; if fallback fails, clear the preview. No level
changes any collision volume, physics, hit region or downstream game.

Each completed switch reads the actual rendered RGB frame before and after
at the same camera distance, yaw, elevation, lighting, scale and framebuffer
size. Report RGB MAE and changed pixel fraction, actual triangle and draw
counts, resident geometry/texture counts, CPU submission and successful-frame
interval distributions (last 256 frames, including switch delays) and
transition time (last 64 transitions). Readback and
canvas sizes are bounded; the timings do not measure native GPU execution
or actual VRAM. Headless results are scoped to the test renderer. Visual,
intended-use and redistribution review remain NOT RUN.

Static LOD only; animated families require separate skinning and deformation
qualification. No change to AF-003 promotion, AF-005 pose evaluation, vendor
pin or existing static inspector.

## Verification

```bash
bun test ./tests
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python -m unittest discover -s tests/af006 -v
EVIDENCE="$(mktemp -d "$HOME/FOUNDRY-AF006-XXXXXX")"
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  --with playwright==1.56.0 python scripts/smoke_lod.py --evidence "$EVIDENCE"
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/smoke_lod_generation.py --receipt "$EVIDENCE/blender-generation.json"
```

The browser smoke retains its original synthetic family in
`$EVIDENCE/family` for interactive local review, with 512/128/32 triangles.
The independent Blender generation gate requires an actually eligible
family and retains the assessment even if the native transformation fails
a preservation or resource gate. Do not relax gates to obtain a PASS.
