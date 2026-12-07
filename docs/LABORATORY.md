# AF-004 — Model Laboratory

The comparison page is linked from the public landing page and served at
`/foundry/compare.html`. The original single-model inspector remains at
`/foundry/`. Both are offline-capable with the existing local server and
pinned Three.js closure. No network service, new renderer or Blender dependency.

## Local workflow

1. Select exact original and candidate static GLBs, then load the pair. The
   source and candidate are inspected and hashed before decoding. A common
   uniform display transform fits the union of both raw bounds without
   erasing differences in scale or translation. Shared camera, lighting,
   exposure and viewport aspect are used for both panes.
2. Select the asset budget and display material, base-colour texture (unlit,
   gray for missing texture), wireframe, rendered face normals, bounds and
   pivots. These are diagnostic views, not independent numerical checks.
   With no numerical bundle, axes show the asset origin. With a bundle they
   show measured mesh-node pivots (distant axes outside the display limit
   are omitted).
3. Generate an AF-004 measurement bundle locally using the same AF-002 CLI:

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/equivalence.py ORIGINAL.glb CANDIDATE.glb \
  --profile profiles/equivalence-default.json \
  --laboratory --receipt /tmp/foundry-comparison-measurements.json
```

Exit 2 means numerical FAIL or NOT RUN, not a failure to produce a bundle.
Exit 1 indicates a processing error. Use a new JSON path outside the
checkout. Without the flag the existing plain receipt behavior remains
unchanged. The browser does not run the numerical engine.
4. Import the bundle with the pair loaded. It must match both exact SHA-256
   values, byte lengths and triangle counts. The browser displays the
   numerical checks and thresholds, profile and receipt identities. A
   measured point is mapped from the AF-002 common frame back to raw glTF
   coordinates and then to the shared display frame. Red indicates distances above the sampled maximum threshold; otherwise amber indicates distances above the P95 threshold; otherwise green. The point cloud is not an
   interpolated surface field or a certified global error bound.
5. Select a measured silhouette view. Its pixel masks are the actual AF-002
   orthographic raster outputs: white intersection, blue source-only,
   orange candidate-only. This view is independent of the perspective
   preview camera and uses the measured yaw/elevation and resolution.
6. Save a labelled PNG, then export the JSON report without changing the
   controls. The report contains the PNG SHA-256, size, exact view and
   receipt/pair identities. Changing the selection, camera, display mode,
   budget, residency or receipt invalidates the current screenshot record.
   In sequential mode each screenshot contains only one resident model;
   switch and capture the other at the same pose. The measured silhouette
   remains available independently of residency.

## Measurement format and limits

`foundry.laboratory-measurements.v1` contains a UTF-8 Python canonical JSON
payload string and its SHA-256. The payload contains the unsealed canonical
AF-002 receipt text and its seal, canonical profile text, two arrays of actual sample positions and
distances, and two row-major little-bit-order base64 masks per measured
view. Raster row zero is the bottom. The browser verifies the payload, receipt and profile seals and
cross-checks sample count, distance mean/maximum, silhouette union,
intersection and IoU. It also bounds shapes, sample and pixel counts,
coordinates and file size. Maximum: 48 MiB bundle, 100,000 samples per
direction, 12 views, 1024² pixels per view. No claim of authenticity is made
for a locally supplied, resealable bundle; only the actual CLI execution
is independent numerical evidence. No browser action can approve an asset.

Combined simultaneous residency is conservatively limited to one AF-001
preview cap for bytes, buffer view copies, triangles, vertices, nodes,
primitives, images, decoded pixels and texture-instance pixels. If both
individually admitted models exceed any combined limit, or the user forces
sequential mode, one model is disposed before the other is decoded.
Individually over-budget models remain rejected; sequential mode is not a
bypass. Canvas drawing area is bounded to approximately 2 Mi pixels and
uses one graphics context. These are admission estimates, not measured
hardware memory guarantees. GPU failure stops rendering; reload to recover.
Screenshot and numerical evidence can reveal private asset appearance or
geometry: do not commit or publish without explicit permission.

Visual, intended-use and redistribution dispositions are always NOT RUN
in laboratory reports. Maintainer review remains independent and must be
recorded using the AF-003 reviewed promotion contract. No private fixture,
consumer behavior, renderer pin or automatic promotion has been changed.
