# AF-002 — EQUIVALENCE ENGINE

Status: v0.2.0 implementation candidate. Numerical comparison is not visual acceptance, collision certification, permission to redistribute, or asset promotion.

## Local use

Bun runs the shared AF-001 GLB inspector; Python 3.13 runs the numerical backend. Blender is not needed for comparison. Install exact numerical dependencies with uv (initial dependency setup may require a download); processing is local thereafter.

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/equivalence.py SOURCE.glb CANDIDATE.glb \
  --receipt /tmp/equivalence.json
```

For AF-BENCH-001 add `--profile profiles/equivalence-revenant.json --revenant`. The benchmark flag requires both exact hashes and rejects substituted inputs. Use a new JSON receipt path on a filesystem supporting hard links. Receipt publication stages and flushes the complete bytes then links without replacement. No GLB is written. Exit 0 = applicable numerical checks PASS; exit 2 = completed comparison with FAIL or NOT RUN (receipt retained); exit 1 = admission/processing error. Keep private data and receipts outside the public checkout.

## Admission and resource bounds

Read bounded regular files once and pass the identical immutable bytes on stdin to the AF-001 source-only inspector; verify SHA-256 and byte length before decoding. Source-only inspection does not establish preview or runtime admission. All inherited caps remain, including aggregate bufferView and reserved-index checks. Python has no public CLI admission bypass. Static embedded triangle GLB subset, one scene, no external resources, compression, skins, animation or morphs. Combined pair limit 1,000,000 instantiated triangles; each file <=48 MiB. At most 100,000 samples per direction, 12 views at up to 1024 square, 16 advisory boxes. Each query direction has 100 million work units (nodes plus triangle tests); raster work capped at 100 million candidate pixels per model/view. Fail explicitly if limits or numerical conditioning prevent completion. These are bounded workloads, not a certified total RAM or GPU residency limit. Maintain local dependencies and process trusted assets.

## Geometry contract

- glTF right-handed Y-up, metres; apply parent-to-child affine matrices or TRS. Reject mixed matrix/TRS, non-affine matrices, invalid rotations, excessive/nonfinite positions. Report bounds of referenced triangle vertices (not unused accessor vertices) and mesh-node origins.
- Native common frame is identity. Source-height frame computes scale and centre/floor offset **from source only**; both receive exactly the same transform. No independent normalisation, ICP or alignment. Preserve residual size and pivot errors. For one mesh-node origin in each input, compare displacement; multiple origins require correspondence and are NOT RUN.
- Use binary64 area and oriented geometric normals. Exclude triangles of area <=1e-15 m² from surface samples, BVH and raster; report both counts, candidate fraction and source-relative area change. Entirely degenerate surfaces reject. No manifold/watertightness claim.
- PCG64 seeded with profile seed and seed+1; sample faces proportional to positive area and use uniform square-root barycentric draws. Stable median-split AABB BVH, leaf size eight, widest centroid axis; branch and bound with closest-point Voronoi regions. Equal computed distances break by original face index. Report mean, median, RMS, linear p95/p99 and maximum sampled deviations in both directions. Not a certified Hausdorff bound; numeric conditioning may affect ties.
- Geometric face-normal angles and authored normals are separate. Authored normals transform by inverse transpose, then interpolate barycentrically; asymmetric or incomplete authored data is NOT RUN, both absent is NOT APPLICABLE. Do not fabricate source normals or infer a renderer-specific front-face policy.
- Each orthographic camera uses a shared enclosing square with a two-pixel margin. Pixel-centre two-sided triangle occupancy, intersection and union counts, IoU. No depth, material or shading. Empty union yields NOT RUN; minimum IoU across all views is the gate.

## Appearance contract

Initial subset: one effective opaque standard PBR material per asset with optional base-colour texture and finite TEXCOORD_0. Additional material channels, vertex colours, material/texture extensions, transformed UVs and nonopaque alpha are unsupported; affected checks are NOT RUN. Compare normalized material parameters and sampler settings exactly. Decode one base-colour image per model, PNG/JPEG/WebP, at most 4096², verify header/decoded dimensions, reject animation. Pillow converts to encoded RGBA8 without ICC conversion and resizes both to the componentwise smaller width/height using BILINEAR (including Pillow's RGBA handling); MAE/PSNR compare encoded RGBA channels using bounded row chunks. Identical images have null PSNR with identical=true, not nonfinite JSON. Both untextured is NOT APPLICABLE; one textured is NOT RUN.

Surface colour is separate: interpolate TEXCOORD_0 at sample and corresponding nearest point, glTF top-origin UV, texel-centred bilinear interpolation of sRGB-decoded linear RGB, repeat/mirror/clamp per tap, multiply linear base-colour factor. OPAQUE alpha is ignored in this surface metric, but encoded alpha is included in texture-only metrics. Canonical interpolation uses bilinear regardless of renderer min/mag selection; sampler changes are separately checked. No BRDF, mipmap, lighting, texture compression or rendered appearance equivalence claim.

## Profile and evidence

The strict JSON profile contains format, common frame, seed, sample count, resolution, view list, every threshold and optional envelopes. Default profile and Revenant profile use proposed engineering tolerances, not universal admission limits. Thresholds were chosen before running the benchmark and not tuned afterward. Each advisory box defines min/max and inclusive yRegion in common coordinates. Coverage is sampled fraction in that height region inside the box; empty region is NOT RUN. Advisory coverage does not authorize physics or collision.

Independent checks: bounds, pivot, area, degeneracy, worst directional surface p95 and maximum, geometric/authored normal p95, minimum silhouette IoU, exact material match, texture MAE and worst directional mean surface-colour error. Full tails are recorded, including tails without thresholds. Any FAIL yields FAIL, otherwise any NOT RUN yields NOT RUN. Explicitly justified NOT APPLICABLE does not count as missing mandatory evidence. No aggregate score can erase a failed check. Separate visual, intended-use and redistribution review fields remain NOT RUN. Unsupported appearance or unresolved pivot correspondence prevents full numerical PASS. No promotion.

Receipt format foundry.equivalence.v1 contains both SHA-256 identities, bytes/counts, actual admission runtime and view totals, complete profile and digest, algorithm identity and source-file hashes, environment, observed Git head/tree if available, common frame, bounds/origins, area and degeneracy, directional metrics, raster counts, texture and advisory coverage, individual checks and dispositions. Git refs are observations, not proof of a clean worktree; executed source hashes are authoritative. Canonical encoding: Python JSON v1, UTF-8 sorted keys compact separators ensure_ascii=False allow_nan=False. Not RFC 8785. receiptSha256 hashes the canonical record with that field omitted, without trailing newline; integrity digest, not authenticated signature.

Deterministic same-environment replay uses pinned versions, PCG64, stable ordering, binary64 and no fastmath. Independent oracle test tolerance 1e-10 m absolute/relative for bounded fixtures and barycentric reconstruction 1e-12 m. Proposed cross-platform comparison tolerances: 1e-9 m absolute/relative, 1e-6 degrees for angles; report raster boundary-pixel differences explicitly. Cross-platform qualification remains NOT RUN. Review threshold-boundary variation rather than rounding it away.

## Dependencies and verification

NumPy for bounded arrays and sampling; Numba/llvmlite for CPU BVH/raster kernels without a separate native build toolchain; Pillow for image decode and resize. Exact versions in requirements-af002.txt. These are local numerical CLI dependencies only. No SciPy, Rtree, trimesh, mandatory Node/npm, GPU framework or cloud service. Numba may create local JIT caches. No OPT import before an independent measured correctness/performance comparison. AF-001 browser, vendor and Blender sources remain unchanged.

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python -m unittest discover -s tests/af002 -p 'test_*.py' -v
```

Public tests use original analytic/synthetic fixtures and an independent projection/segment distance oracle. Native CLI test requires installed Bun; no private benchmark required by CI. See [status](AF-002-STATUS.md) and [benchmark receipt](evidence/AF-BENCH-001-af002.json).

## AF-009 algorithm revision

`foundry.af002.bvh.v2` retains the numerical query algorithm and thresholds but changes static transform admission/evaluation: only Float32-rounding-sized quaternion magnitude error is allowed and stored coefficients are used directly, rather than normalized away. Earlier v1 receipts are historical; regenerate numerical evidence and AF-004 measurement bundles. No automatic carry-forward of qualification.
