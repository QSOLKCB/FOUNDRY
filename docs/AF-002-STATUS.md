# AF-002 — EQUIVALENCE ENGINE

Implementation candidate, not qualified release. Owner explicitly requested AF-002 after merging AF-001 PR #2 at bad2ce94f85d8b599aec3fc7322b271d5efc0e88, tree 5ecceaf125a8e99be908f23efa7bdd1702847066. Post-merge run 47882508357 concluded startup_failure. No foundation qualification fabricated.

## Executed evidence

Native Python 3.13.5, NumPy 2.3.5, Numba 0.65.1, llvmlite 0.47.0, Pillow 12.3.0: 14 unittest groups PASS (13 numerical/validation and one CLI integration group). Independent projection/segment oracle checked 120 points against 73 triangles, 8,760 pair distances. Fixtures cover identity/replay, area-weighted draws, translation, scale, topology change, missing geometry, reversed normals, degeneracy, UV fault, wrap modes, unsupported material, profile rejection and receipt/source identity/no overwrite/malformed input.

Bun unavailable; for local integration and private benchmark only, a temporary PATH test adapter invoked native Node 22.16.0 with the unchanged stdin bridge. No adapter committed; production uses Bun. The exact existing GLB inspector was recovered from GitHub, independently Git-blob verified e6de7afc80c2e308e5fb8e7b3442a79efcef678b, raw SHA-256 1bfaa23470ecda6e2437a41c2f19737c89340ab692d79645d8fe22b105861a3f. Actual inspector admitted both private inputs. Native Bun NOT RUN; no Blender or WebGL execution claimed in AF-002.

## AF-BENCH-001 actual reproduction

Both exact private input SHA-256 identities matched. New CLI executed twice with predetermined profile, common source-height frame, 100,000 samples per direction and 12 768-square views. Byte-identical canonical receipts; sealed digest c6549f55be5c34bbcfa50c4921c692ae6a3ac5c5108199b05dbabc2a0d1aedb8. The native execution directory was not a Git checkout; receipt Git refs null, algorithm-file hashes recorded and committed byte-for-byte. Wall time 10.89 s and 9.81 s; peak process RSS 782,508 KiB for both (not a portable guarantee). Exit 2 expected because authored-normal comparison NOT RUN.

| Measurement | Source to candidate | Candidate to source |
| --- | ---: | ---: |
| Mean distance (mm) | 0.109284 | 0.109934 |
| p95 (mm) | 0.291321 | 0.296725 |
| Maximum sampled (mm) | 1.347881 | 1.139544 |
| Geometric face normal p95 (degrees) | 11.40185 | 11.57770 |
| Mean absolute linear RGB surface error | 0.00029768 | 0.00030865 |

Minimum silhouette IoU 0.9982615574; texture-only PSNR 56.335 dB, encoded RGBA MAE 0.000494566. Area +0.194527%; degenerates 10 to 0; maximum common-frame bound/dimension change 0.208032 mm. Candidate height 1.800208 m, not independently forced to 1.8 m; unique pivot displacement zero. Advisory body coverage 100% both; upper-region coverage 92.016% source and 92.447% candidate. Not BlackSector hitbox certification.

11 numerical checks PASS; authored normals NOT RUN (source has none), overall numerical disposition NOT RUN. Visual, intended-use and redistribution review NOT RUN. Some local tails are substantial (156.6° maximum face-normal deviation, linear RGB maximum 0.251); the proposed p95/mean thresholds do not prove those local differences visually acceptable. No promotion. [Complete metadata-only receipt](evidence/AF-BENCH-001-af002.json).

The earlier exploratory investigation used independent fitting and different sample/raster/colour conventions. The common source-derived frame preserves actual residual scale and pivot differences; the new means, IoU and area change are not claimed as identical to the earlier investigation. No private model, image or screenshot was committed.

## Remaining gates

Native Bun CI, cross-platform qualification, visual/intended-use review and release/package approval outstanding. Multiple mesh pivots require correspondence; opaque single-effective-material appearance only. Unsupported mandatory properties NOT RUN. No changes to AF-001 runtime, vendor, donor manifests, BlackSector, roadmap, licence or publication policy. No release or deployment. See [numerical contract](EQUIVALENCE.md).
