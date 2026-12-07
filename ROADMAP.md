# FOUNDRY — Development Roadmap

**QSOL-IMC | Offline-first visual asset engineering**

> Optimise the asset. Preserve the geometry. Prove the result.

Repository: `QSOLKCB/FOUNDRY`  
Target: **v1.0.0 — THE ASSET REVOLUTION**  
Status: Proposed development plan; no milestone is considered complete until its acceptance criteria are satisfied.

## 1. Mission

FOUNDRY is an independent toolkit for inspecting, optimising, comparing, qualifying and preparing 3D assets for games and other real-time visual applications.

The project originates in BlackSector's BS-007A Asset Foundry, but must not depend on BlackSector or any particular game engine. Its purpose is to transform high-detail source assets into bounded, usable runtime candidates while preserving measurable geometric and visual properties, source provenance and explicit human judgement.

OPT optimises computation. FOUNDRY optimises visual assets. Both require evidence that the transformation preserves the properties that matter.

FOUNDRY will serve BlackSector, Seclusion, FPSJS, VANILLAJS-based applications, Circuit Overdrive, Vehicular Warfare, E8-Pinball and independent downstream projects through documented, portable contracts rather than project-specific assumptions.

## 2. Engineering principles

- **Offline first.** Local files, local execution and local browser tools. No mandatory accounts, cloud processing, telemetry or external runtime requests.
- **Preserve originals.** Source assets are immutable inputs. Transformations produce new candidates; existing outputs must never be silently overwritten.
- **Measure before claiming.** Report executed measurements, thresholds, uncertainty and limitations. A reduced polygon count is not evidence of visual equivalence.
- **Separate responsibilities.** FOUNDRY qualifies assets; consuming applications own gameplay, physics, collision semantics and presentation policy.
- **Bound resources.** Validate sizes, counts, references, transforms, decoded image dimensions, texture instances and processing budgets before expensive work. Fail explicitly rather than silently dropping content.
- **Track provenance.** Record source and derived SHA-256 identities, tool versions, transformation settings, licence evidence and review disposition.
- **Prefer simplicity.** Native HTML/CSS/ES modules, pinned Three.js, Bun for JavaScript tooling, Python with `uv` for numerical work, and optional local Blender. Prefer the standard library where practical; justify and pin additional numerical dependencies. No mandatory Node/npm, bundler, Docker or Kubernetes infrastructure.
- **Respect asset rights.** Free to download is not necessarily free to redistribute. No external model, texture, animation or derivative is published without appropriate permission and attribution. Local preview is not a redistribution licence.

## 3. Release sequence

| Milestone | Target version | Mission | Primary deliverable |
| --- | --- | --- | --- |
| AF-001 | v0.1.0 | FOUNDATION | Standalone extraction and qualification of the existing toolkit |
| AF-002 | v0.2.0 | EQUIVALENCE ENGINE | Quantitative comparison and hash-bound qualification receipts |
| AF-003 | v0.3.0 | OPTIMISATION ENGINE | Measured, budget-aware mesh and texture transformations |
| AF-004 | v0.4.0 | MODEL LABORATORY | Interactive comparison, overlays and deviation visualisation |
| AF-005 | v0.5.0 | THE ARMATURE | Rigging, skinning and animation qualification |
| AF-006 | v0.6.0 | LEVELS OF DETAIL | LOD generation, budgets and transition verification |
| AF-007 | v0.7.0 | ASSET SDK | Portable manifests and runtime loading adapters |
| AF-008 | v0.8.0 | ASSET WORKSHOP | Local libraries, batch processing and review workflows |
| AF-009 | v0.9.0 | TRUST | Security, reproducibility, performance and endurance |
| AF-010 | v1.0.0 | THE ASSET REVOLUTION | Qualified standalone release and downstream integration evidence |

Each milestone is a separately reviewable implementation increment. Versions are targets, not release claims. Do not automatically advance, merge, tag or publish a release without maintainer approval.

## 4. Milestone specifications

### AF-001 — FOUNDATION

**Target: v0.1.0**

Extract the corrected BlackSector Asset Foundry into this repository without an unnecessary rewrite.

**Scope**

- Establish the branded README and SVG banner, `AGENTS.md`, architecture, contributor instructions and donor inventory.
- Identify the exact merged BlackSector source commit and tree containing BS-007A (PR #9); preserve attribution, relevant historical receipts and file-level extraction provenance.
- Port the static embedded GLB inspector, local model viewer, resource ownership and cleanup, SHA-256 inspection exports, optional Blender CLI, pending-candidate quarantine and existing regression tests.
- Retain the qualified Three.js r180 loader closure and applicable MIT notices initially. Verify copied bytes and record all adaptations.
- Replace BlackSector-specific branding, asset categories where appropriate and fixed humanoid dimensions with configurable profiles and envelopes.
- Establish original synthetic fixtures and a metadata-only benchmark register. Private model binaries and their derivatives remain outside the public repository.
- Make the browser laboratory and CLI independently usable without a BlackSector checkout.

**Acceptance**

- Exact donor provenance, dependency hashes and applicable licences verified.
- Existing admission, decode failure, texture amplification, resource disposal, malformed geometry and asynchronous UI regressions preserved and passing in native Bun.
- Native browser smoke verifies file identity, actual rendered output, failure recovery, repeated previews, export and no external requests.
- CLI inspection and local Blender transformation tested with a recorded environment; no silent promotion of unreviewed output.
- BlackSector remains unchanged until a qualified replacement is explicitly adopted.

### AF-002 — EQUIVALENCE ENGINE

**Target: v0.2.0**

Make quantitative asset comparison a reproducible, engine-independent capability.

**Scope**

- Admit a bounded static mesh subset and explicitly document coordinate systems, transforms, units, normalisation and sampling rules. Compare in a declared common frame; do not conceal scale or pivot errors by independently normalising every input.
- Implement deterministic area-weighted surface sampling and bidirectional nearest-triangle distances. Report mean, median, RMS, percentile and maximum sampled deviations.
- Measure bounding-box dimensions, pivot displacement, surface area, degeneracy and geometric face-normal deviation; distinguish authored vertex-normal preservation from geometric normals.
- Rasterise matched orthographic silhouettes over a declared set of views and resolutions; report intersection-over-union (IoU).
- Compare texture images and UV-mapped colour samples with documented colour spaces, interpolation and alpha treatment. Distinguish texture-only agreement from surface-mapped agreement and rendered shading.
- Provide configurable geometric envelope coverage and region-specific checks. These are advisory asset measurements, not automatic physics or hitbox qualification.
- Export a versioned equivalence receipt binding both asset hashes, measurement algorithm, sample seed/count, profile, thresholds, individual results, environment and disposition.

**Acceptance**

- Analytic and synthetic fixtures cover identical meshes, known translations and scaling, changed topology, missing geometry, UV changes and reversed normals.
- Fault injection demonstrates that meaningful degradations are detected and that a single aggregate metric cannot hide a failed property.
- Identical inputs and pinned settings produce repeatable results within a declared numerical contract. Cross-platform tolerances are explicit; do not claim bitwise portability without evidence.
- Accelerated nearest-surface queries agree with an independent brute-force oracle on bounded fixtures. Use OPT only after measuring correctness and performance.
- Reproduce AF-BENCH-001 from locally supplied, hash-verified binaries; document differences from the historical investigation.
- Keep sampled statistics distinct from certified geometric bounds. Unsupported or missing measurements cannot count as PASS.

### AF-003 — OPTIMISATION ENGINE

**Target: v0.3.0**

Turn asset optimisation into a controlled search over candidate transformations.

**Scope**

- Configurable triangle, vertex, texture, decoded memory, material, primitive and file-size budgets.
- Optional Blender decimation and resizing backend with pinned settings and recorded version; inspect the actual output rather than trusting requested reduction ratios.
- Support bounded candidate sweeps and comparison of budget compliance against preservation metrics. Prefer simple candidate selection before introducing specialised algorithms.
- Preserve material assignments, UV seams, transforms, pivots and relevant surface attributes or explicitly report their changes.
- Bind optimisation receipts to exact input/output identities, settings, elapsed time, environment and equivalence results.
- Keep unsuccessful and unreviewed candidates separate from qualified output; provide an explicit promotion workflow.

**Acceptance**

- Demonstrate multiple bounded reductions on original fixtures and the private benchmark.
- Candidates violating mandatory preservation or resource limits are rejected even if their file sizes are small.
- Verify source integrity, no-overwrite behaviour, subprocess failure handling, timeout, partial-output cleanup and safe receipt publication.
- Compare repeated runs under the same pinned toolchain; report determinism or observed variation honestly.
- Human visual approval and applicable redistribution rights remain separate from numeric budget compliance.

### AF-004 — MODEL LABORATORY

**Target: v0.4.0**

Make the measurements visible and useful to artists, maintainers and downstream integrators.

**Scope**

- Side-by-side original/candidate preview with synchronised camera, lighting, exposure and display scale.
- Wireframe, material, texture, normal, bounding-volume and pivot overlays.
- Surface-deviation heatmaps and silhouette-difference views generated from the measured data.
- Display budgets, selected profile, measured failures and receipt identities directly alongside the models.
- Export labelled comparison screenshots and machine-readable evidence. Keep private assets and evidence local by default.
- Manage the combined resource cost of both models; allow sequential or reduced-resolution comparison when simultaneous preview exceeds the device budget.

**Acceptance**

- Browser tests confirm real selected assets, rendered frames, synchronised controls, correct overlay alignment and report/screenshot identities.
- Verify repeated load, compare, replace and dispose cycles without unbounded resource growth.
- Demonstrate that a known bad candidate produces visible and numerical disagreement.
- Record maintainer visual disposition independently from automated metric results.

### AF-005 — THE ARMATURE

**Target: v0.5.0**

Extend the static admission contract to selected skeletal assets and animations.

**Scope**

- Versioned skeleton, hierarchy, joint, inverse-bind matrix, skin-weight and animation clip validation.
- Local rigging/import/export workflows; use optional Blender where justified rather than promising automatic rigging for arbitrary meshes.
- Validate finite transforms, joint references, bounded influences, weight sums and clip timing.
- Compare rest pose, sampled animated deformation, root motion, loop closure and material preservation.
- Support configurable animation envelopes and attachment points. Provide an explicit mapping to a consuming application's collision regions without changing its authoritative physics.

**Acceptance**

- Original rigged fixtures demonstrate valid skinning and reject malformed weights, cyclic hierarchies, invalid joints and nonfinite animation data.
- Sample known motions and verify animation round trips and repeatable pose comparison.
- Native browser playback and disposal pass with bounded CPU/GPU costs.
- Static asset behaviour remains compatible. No claim of universal rigging, animation equivalence or game-ready character quality.

### AF-006 — LEVELS OF DETAIL

**Target: v0.6.0**

Generate qualified asset families rather than isolated reduced meshes.

**Scope**

- Create configurable LOD chains with monotonically bounded resource budgets and explicit source identity.
- Measure each LOD against the original and adjacent levels, including surface error, silhouettes and UV/material preservation.
- Define screen-space or distance-based selection profiles with hysteresis and configurable error tolerances.
- Support static meshes first; animated LODs require separate skinning and deformation qualification.
- Record resource residency, shared texture policy and fallback selection; do not conflate an LOD switch with authoritative collision changes.

**Acceptance**

- Test LOD ordering, deterministic selection, invalid manifest rejection and bounded switching behaviour.
- Native rendering comparisons cover transition boundaries and representative camera distances.
- Record measured transition differences, triangle/draw counts, frame distributions and resource usage; visual acceptance remains explicit.

### AF-007 — ASSET SDK

**Target: v0.7.0**

Expose portable, versioned asset contracts for external consumers.

**Scope**

- Define documented manifest schemas covering identity, provenance, bounds, units, pivot, material/texture references, optional rig/clip metadata, LODs and qualification receipts.
- Provide reusable native ES-module admission and loading interfaces with explicit resource ownership, local resolution and disposal.
- Separate generic asset data from Three.js-specific presentation adapters.
- Define integration seams for FPSJS and VANILLAJS-based applications; maintain a single authoritative collision and simulation owner in each consumer.
- Provide original examples and an offline integration guide. Consumers choose their own envelopes, budgets and gameplay semantics.

**Acceptance**

- Validate version compatibility, malformed manifest rejection, missing resources, digest mismatch and loader failure cleanup.
- Demonstrate standalone use and at least one small downstream integration without importing Foundry's editor or optimisation toolchain into gameplay runtime.
- Confirm the consumer needs no Blender installation, network service or additional game engine to load admitted assets.

### AF-008 — ASSET WORKSHOP

**Target: v0.8.0**

Scale the workflow to collections of assets without weakening individual qualification.

**Scope**

- Local catalogue and search by source, category, budget, licence status and review disposition.
- Batch inspection, optimisation and comparison with bounded concurrency, cancellation and per-item receipts.
- Content-addressed deduplication and explicit ownership of source, derived, rejected and promoted assets.
- Repeatable project profiles and export manifests for selected assets.
- Recovery from interrupted jobs, corrupt metadata, duplicate identities and incomplete receipts. Never remove the only source copy automatically.

**Acceptance**

- Exercise mixed valid/invalid batches, duplicate assets, cancellation, restart and partial failure.
- Ensure that one failed asset does not become a successful library entry or invalidate unrelated completed work.
- Confirm catalogue and export identities, deterministic ordering and bounded resource usage.
- Verify that no unreviewed or restricted asset is silently included in a public export.

### AF-009 — TRUST

**Target: v0.9.0**

Consolidate the security, evidence and reproducibility contracts before release.

**Scope**

- Adversarial format and resource-budget tests, including malformed headers, references, image data, texture amplification, transform hierarchies, unsupported extensions and interrupted decoding.
- Review local file handling, subprocess arguments, path traversal, symlinks, publication races and failure cleanup.
- Verify dependency pins, notices and provenance. Produce a SHA-256 package manifest and reproducible evidence bundle.
- Add performance observatory workloads for inspection, nearest-surface comparison, preview, optimisation and batch processing; distinguish CPU, native GPU and headless/software results.
- Measure bounded endurance runs, including repeated preview/failure/disposal and batch recovery. Target 1,000 cycles where practical; document actual counts, workload and resource limits.
- Establish a supported environment matrix and document known limitations.

**Acceptance**

- All applicable security and regression gates pass. No known unresolved blocking defects.
- Exact-head and exact-package evidence, pinned dependencies, source provenance and release manifest are complete.
- Performance claims have measured baselines, methodology and workload descriptions. No unmeasured speedup claims.
- Reproduce core benchmarks offline on supported environments; failures remain visible and cannot be relabelled as success.

### AF-010 — THE ASSET REVOLUTION

**Target: v1.0.0**

Release FOUNDRY as an independent, qualified QSOL-IMC toolkit.

**Scope**

- Stabilise the CLI, laboratory, SDK, schemas and documented compatibility policy.
- Complete quick-start, reference documentation, examples, migration guide and release notes.
- Provide an offline-capable package with original or redistribution-cleared fixtures only.
- Demonstrate the complete inspect → optimise → compare → review → promote → consume workflow with exact-hash evidence.
- Prepare downstream adoption guidance for BlackSector and at least one other consumer, subject to their own approval gates.

**Acceptance**

- Maintainer executes the principal workflows against the exact release candidate and records disposition.
- Technical, visual, provenance, reproducibility and resource gates pass for their declared scope.
- All required documentation, licences, receipts and package hashes verified.
- Maintainer approves the immutable `v1.0.0` tag and release. No automatic release publication.

## 5. Benchmark register

### AF-BENCH-001 — REVENANT

The first real-world benchmark originates from BlackSector's Asset Foundry experiment using the Uxsani static model and its Blender 5.0.1 reduced candidate. It is a private-source benchmark: the numerical evidence may be preserved, but neither model is admitted for public redistribution by this roadmap.

| Metric | Original | Reduced candidate |
| --- | ---: | ---: |
| Triangles | 516,184 | 28,199 |
| Vertices | 267,552 | 84,563 |
| GLB bytes | 12,022,508 | 3,993,072 |
| Texture dimensions | 4096 × 4096 | 2048 × 2048 |
| Estimated decoded RGBA8 image memory | 64 MiB | 16 MiB |
| Normalised height | 1.8 m | 1.8 m |

- Source SHA-256: `b574078b3f8aac4ef7ea25d1000b83ebcca504f137003415d0560e8901f7d8fc`
- Candidate SHA-256: `cdb2310ab900c395093390e48da2b8a22f63b71364541a2c52edcf24ea9274a6`

Historical observations from the private comparison: approximately 94.54% triangle reduction, 66.79% file-size reduction, mean bidirectional sampled surface distances of approximately 0.130–0.131 mm at 1.8 m scale, minimum tested silhouette IoU approximately 99.67%, and approximately +0.1714% surface-area change. The upper mesh region exceeded BlackSector's existing head collider on both versions. These observations motivate AF-002; they are not independently reproduced FOUNDRY qualification evidence or universal admission thresholds.

The original optimisation receipt states `equivalence: NOT RUN`. AF-002 must reproduce the measurements using a documented implementation, establish profile-specific thresholds, and record a fresh receipt. Human rendered visual acceptance, animation and redistribution clearance remain outstanding. A private benchmark's absence must be reported explicitly; public CI relies on original synthetic fixtures rather than requiring access to restricted binaries.

## 6. Qualification contract

A candidate progresses through separate decisions:

```text
SOURCE REGISTERED
       |
       v
STRUCTURAL ADMISSION --> REJECTED
       |
       v
OPTIMISED / PENDING
       |
       v
NUMERICAL EQUIVALENCE --> REVISE / REJECTED
       |
       v
VISUAL + INTENDED-USE REVIEW --> REVISE / REJECTED
       |
       v
TECHNICALLY QUALIFIED
       |
       v
REDISTRIBUTION REVIEW --> LOCAL-ONLY if permission is absent
       |
       v
APPROVED FOR THE DECLARED EXPORT / CONSUMER
```

Technical qualification is profile-specific. It does not grant a licence, certify a model for every use or replace downstream gameplay acceptance. A local-only technically qualified asset must not be included in public distribution without the appropriate rights.

Receipts must identify the exact source and candidate hashes, schema and algorithm versions, configuration, measured values, thresholds, test environment, review evidence and final disposition. Use `PASS`, `FAIL`, `NOT RUN` and `NOT APPLICABLE` explicitly for individual checks. Mandatory checks cannot be skipped, averaged away or satisfied by missing evidence. Changing the asset bytes or relevant qualification profile invalidates the affected receipt.

## 7. Scope boundaries

FOUNDRY is not a game engine, physics engine, general-purpose modelling suite, cloud asset store or automatic licence authority. It will not replace Blender or author an entire game. Additional file formats, compression codecs, native acceleration and other engine adapters require explicit use cases, dependency qualification and their own evidence gates.

Future research can include mesh simplification algorithms, texture atlases, material baking, compression, animation retargeting and advanced appearance metrics. These are not implied commitments for v1.0.0 beyond the scoped milestones above.

---

**FOUNDRY — preserve what matters, remove what does not, and measure the difference.**
