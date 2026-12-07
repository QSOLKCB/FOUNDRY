# Benchmark register

## AF-BENCH-001 — REVENANT

Private-source benchmark, originating from BlackSector BS-007A. Owner-operated Blender 5.0.1 conversion and browser inspection reports identified the following assets. The numerical comparison is historical private investigation, not a reproducible standalone FOUNDRY test yet.

| Identity | SHA-256 |
| --- | --- |
| Source | `b574078b3f8aac4ef7ea25d1000b83ebcca504f137003415d0560e8901f7d8fc` |
| Pending candidate | `cdb2310ab900c395093390e48da2b8a22f63b71364541a2c52edcf24ea9274a6` |

| Metric | Source | Candidate |
| --- | ---: | ---: |
| GLB bytes | 12022508 | 3993072 |
| Triangles | 516184 | 28199 |
| Vertices | 267552 | 84563 |
| Texture dimensions | 4096 × 4096 | 2048 × 2048 |
| Texture format | JPEG | PNG |
| Estimated decoded RGBA8 | 64 MiB | 16 MiB |

Recorded triangle reduction 94.54%; file reduction 66.79%. Historical sampled surface distances approximately 0.130–0.131 mm mean in the two directions at 1.8 m normalized height; minimum tested silhouette IoU approximately 99.67%; surface area change approximately +0.1714%. These values are investigation observations, not preset acceptance thresholds. See ROADMAP.md for the authoritative benchmark scope.

The conversion receipt remains equivalence NOT RUN. No rendered visual acceptance, animation or redistribution clearance is claimed. Overall bounds preservation is not sufficient to qualify the existing BlackSector head/body hit regions. The original model's source is Uxsani; it was obtained from Pixabay. The specific redistribution rights and attribution for a public export remain unqualified. Neither GLB nor texture derivatives belong in this public repository by default.

## Reproduction plan

AF-002 accepts local source and candidate paths, verifies both digests before measurement and records a fresh receipt with algorithms, units, coordinate frame, seed, sample counts, thresholds and limitations. Do not fetch or regenerate a substitute benchmark silently. If either private file is absent, record NOT RUN. The public test suite must remain independent of this benchmark.

## Original public fixtures

AF-001 will import the original tetrahedron fixture and its mutation tests with provenance. AF-002 will add analytic fixtures (identical surfaces, translated/scaled triangles, missing geometry, degeneracy, UV changes and reversed normals). Expected results must be derived independently from the algorithm under test. Any new public model must be original or explicitly redistribution-cleared. Fixtures and numerical acceptance thresholds are not implemented by this docs PR.

## AF-002 reproduction

The actual numerical engine reproduced AF-BENCH-001 in the common source-height frame, twice with byte-identical sealed receipts. See [AF-002 status](AF-002-STATUS.md) and [full metadata-only receipt](evidence/AF-BENCH-001-af002.json). The original historical observation is preserved; new metrics use declared distinct sampling, fitting and colour conventions. Native Python numerical execution and Node test-adapter admission ran locally; native Bun remains NOT RUN. Eleven numeric checks PASS; authored-normal check NOT RUN, overall NOT RUN. No source or derived asset redistributed, no promotion.
