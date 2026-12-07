# Architecture — independent visual asset engineering

Status: AF-001 implementation candidate. Static admission, profiles, local preview, pending conversion and resource ownership have been ported; equivalence, promotion and later capabilities remain planned. See [status](AF-001-STATUS.md).

## Boundaries

| Layer | Responsibility |
| --- | --- |
| Admission | Static GLB header, JSON/BIN, bounded buffers, accessors, mesh and texture accounting; deterministic error reasons |
| Provenance | Immutable source and candidate digests, source origin, tool/config identity, review evidence |
| Transformation | Supported local Blender CLI and later measured algorithms; staged outputs and receipts, no implicit promotion |
| Equivalence | Engine-independent geometry and texture comparison in a declared frame; AF-002 |
| Laboratory | Local Three.js presentation, explicit resource ownership, actual selected file identity |
| Qualification | Profile-specific decisions, independent evidence and explicit maintainer review |
| Consumer | Downstream loading and render policy; consumer owns gameplay, collision and physics |

Data flows from immutable source through structural admission, transformation, numerical comparison, review and export. Presentation never changes source geometry or approval state. CLI and laboratory share admission rules; larger offline source inspection is explicitly distinct from browser decode admission.

## Proposed layout

```text
foundry/      Native browser laboratory and shared admission modules
scripts/      Local CLI, optional Blender worker, smoke and verification tools
tests/        Original fixtures, regressions, independent numerical oracles
vendor/       Exact local dependency closure, hashes and notices
docs/         Architecture, missions, contracts and public-safe receipts
```

Retain the narrow donor layout during AF-001 unless a concrete portability issue requires change. Later SDK modules must remain importable without laboratory, Blender or editor dependencies. Use relative local imports and a local import map; no runtime CDN.

## Coordinate and resource contracts

GLB/glTF 2.0 is the initial subset; unsupported formats, animation, skinning and compression are explicit rejections until separately qualified. Source transforms, orientation, units, pivot and reference frame must be documented. Preview fitting is a presentation transform and must not erase measured differences between source and candidate. The laboratory records original bounds and uniform displayed scale/translation; longest-axis or height fitting and optional independent advisory envelope are configurable. Custom budget profiles are bounded by the conservative inherited ceilings.

Initial inherited browser caps are 16 Mi decoded image pixels and separately 16 Mi conservatively counted texture-instance pixels, plus device texture dimensions and bounded file, geometry and hierarchy counts. Offline metadata inspection may describe larger sources under its separate cap without decoding. These are initial estimates, not measured memory guarantees. Reassess profile limits when both models are displayed simultaneously. Pin-specific parser ownership hooks require regression testing on every dependency update. Failures must not appear as successfully loaded incomplete models.

## Equivalence boundary

AF-002 defines deterministic samples, common coordinate frames, triangle-distance oracle, silhouettes, UV/material handling and receipt schemas. AF-003 makes transformations subject to those profiles. AF-004 visualises measurements with synchronized controls; it must not use a separate unverified comparison method. AF-005 through AF-008 extend contracts only at their own qualification gates. See [qualification policy](QUALIFICATION.md).

## Offline and publication boundary

Keep private files outside the repository. The local loopback server uses an explicit file allowlist, rejects private paths and symlinks, and does not expose directory listings. Browser file selection must not upload assets. Public release packaging is an explicit allowlist, not a recursive copy of a working directory; exclude ignored local data, evidence not approved for release and unfinished candidates. Downstream projects consume qualified, versioned manifests, not live mutable Foundry state.

## AF-002 numerical backend

The local CLI passes immutable bytes to the existing AF-001 inspector on stdin, verifies SHA-256 and decodes only admitted static data with NumPy. Numba/llvmlite accelerate deterministic BVH nearest-triangle and orthographic raster kernels; Pillow handles bounded base-colour decoding. The renderer is not imported by numerical code. Versioned profile and sealed receipt record common frame, work, per-check outcomes and actual implementation identities. See [equivalence contract](EQUIVALENCE.md). Unsupported mandatory data does not pass. No promotion or consumer ownership change.

## AF-003 controlled search

The Python orchestration layer invokes the existing Blender worker on isolated snapshots, re-admits actual outputs, applies extended budgets and calls AF-002 without a new numerical algorithm. It ranks eligible outputs by actual triangle count, bytes and trial ID. Local receipts record repeated trial hashes; reviewed promotion validates the exact source/candidate/profile and recomputes the entire comparison. No renderer or Pages deployment change, and no automatic public export. See [optimisation](OPTIMISATION.md).

## AF-004 Model Laboratory

The comparison page uses one pinned renderer, two panes with one camera and common raw-union display transform, bounded aggregate admission or one-resident switching, and AF-002 observations exported directly from the numerical query and raster. Local bundle integrity and exact selected identity are checked before overlays; no browser-generated numerical qualification or approval. See [laboratory contract](LABORATORY.md).

## AF-005 The Armature

An independent versioned skeletal admission path projects the exact geometry into unchanged static admission, validates a bounded rigid hierarchy, inverse binds, influences and clips, then uses a renderer-independent CPU pose evaluator for comparison and browser playback. Explicit native authoring and local GLB roundtrip; one resident model, no animation promotion or consumer authority change. See [contract](ARMATURE.md).

## AF-006 Levels of Detail

Static families use fresh AF-002 comparisons of every level against the immutable original and adjacent level. AF-003 budgets and worker remain unchanged. Local manifests bind identities and measured metrics; deterministic distance hysteresis selects one resident model with a source-centred frame and fixed-camera rendered RGB transition evidence. No shared texture ownership or collision authority. See [contract](LOD.md).

## AF-007 Asset SDK

Versioned portable package manifests bind exact resource digests, native descriptors and receipt references. Core admission and single-resident ownership sessions have no renderer, editor or network dependency. The optional pinned Three adapter decodes verified static assets and reuses stored-affine AF-005 CPU skinning. Consumer collision and simulation are independent; package integrity is not qualification or publication approval. See [SDK contract](SDK.md).

## AF-008 Asset Workshop

A private append-only content-addressed object store and sealed job/item records provide deterministic catalogue views without a mutable database. One lock and one bounded worker at a time; immutable captured inputs, resumable pending items, explicit historical promotion references and local selected exports. No catalogue server routes or public export. See [contract](WORKSHOP.md).

## AF-009 Trust

Bounded stored-transform and attribute admission, descriptor-based public serving and local reads, capped worker output, deterministic exact-tree public package, SHA-256 source/evidence inventories and measured opt-in endurance. All evidence remains scoped; no native GPU timing or release approval inferred. See [contract](TRUST.md).

## AF-010 Standalone release

Deterministic exact-tree ZIP distribution with explicit code/documentation inventory, retained original fixture lifecycle through the existing promotion gate, and actual distributed SDK consumer acceptance. Full Trust and owner review bind exact archive and asset identities. No release publication by tools. See [release contract](RELEASE.md).
