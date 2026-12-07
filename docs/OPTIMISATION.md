# AF-003 — OPTIMISATION ENGINE

Implementation candidate v0.3.0. Local-only bounded search and explicit reviewed promotion, not automatic asset certification. The public Pages laboratory, AF-001 inspector and Blender worker, and AF-002 algorithms are unchanged.

## Local commands

Requirements: Bun, uv, Python 3.13, pinned requirements-af002.txt and installed Blender for new transformations. Assessment and promotion use the numerical engine but do not require Blender. The historical AF-001 optimise command still creates a pending-only candidate; it cannot bypass the AF-003 promotion contract.

Run from the checkout. Choose output directories and receipts outside the repository; every output path must be new.

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/optimisation.py sweep SOURCE.glb /tmp/foundry-sweep \
  --plan profiles/optimisation-default.json \
  --profile profiles/equivalence-default.json
```

Default plan: 30,000 / 2,048, 20,000 / 2,048 and 15,000 / 1,024 triangle/texture-dimension targets, two runs each (six transformations). For each trial the unchanged worker requests collapse decimation with 0.94 margin, triangulation and bounded texture resizing. The actual result must satisfy the trial targets and global budget. Blender is invoked with factory startup, disabled autoexec, argument vector, explicit error exit and 1–600 second per-process timeout. Use trusted installed tools and assets; Blender is not a hostile-input sandbox.

For the exact private source of AF-BENCH-001:

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/optimisation.py sweep \
  ~/Downloads/models/uxsani-model-2678.glb /tmp/revenant-sweep \
  --profile profiles/equivalence-revenant.json --revenant
```

The sweep benchmark flag requires the original source hash; trial outputs will have new identities. The benchmark profile and all resource limits are fixed before evaluation. A completed sweep with no eligible candidate exits 2 and retains its report; this is a legitimate outcome, not an instruction to weaken thresholds.

Existing candidates can be assessed without generating new geometry:

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/optimisation.py assess \
  ~/Downloads/models/uxsani-model-2678.glb \
  ~/Downloads/models/revenant-candidate.pending.glb \
  --profile profiles/equivalence-revenant.json --revenant \
  --receipt /tmp/revenant-af003-assessment.json
```

Assessment with --revenant requires both historical hashes. Assessment receipts are not sweep receipts and cannot directly authorize promotion.

## Budget and search policy

The versioned JSON plan requires exactly the budget fields below, one to four distinct targets, repeat 1 or 2, timeoutSeconds 1–600. Targets are positive integer triangle and texture dimension requests no greater than the global budget. All limits are measured on the admitted output, not estimated from the requested ratio. No new dependencies. The existing static/texture/aggregate view admission and AF-002 pair/work ceilings remain in force.

| Field | Default | Hard maximum |
| --- | ---: | ---: |
| triangles | 30000 | 30000 |
| vertices | 150000 | 1000000 |
| dimension | 2048 | 2048 |
| images | 4 | 4 |
| bytes | 8388608 | 8388608 |
| decodedBytes | 67108864 | 67108864 |
| textureBytes | 89478486 | 89478486 |
| materials | 128 | 128 |
| primitives | 128 | 128 |
| textures | 32 | 32 |
| bufferViewBytes | 50331648 | 50331648 |

Material and texture counts conservatively include declarations. Vertex and primitive counts follow instantiated AF-001 semantics. TextureBytes is an estimated mipmapped RGBA payload, not total memory or measured residency. Decoded and instantiated pixel caps remain independently enforced. The plan may tighten but not enlarge these ceilings. Candidate selection uses lexicographically minimum actual triangle count, then file bytes, then trial ID, **only among candidates satisfying all budget and numerical gates**. It is not a general quality ranking or global optimum. No heuristic can convert FAIL or mandatory NOT RUN to PASS.

A sweep creates a new private directory with pending/ (numerically eligible, unreviewed) and rejected/ (admitted but budget or comparison failure). Failed transformations/admission/comparison have failure rows, no retained partial output. Each trial uses a private snapshot of the same source bytes, cleaned after the trial. The sweep receipt is published last; a directory without a complete receipt is incomplete and cannot promote. Original files and prior runs are not overwritten. Per-target repetitions record actual candidate hashes as IDENTICAL, VARIATION or NOT RUN. Elapsed times are measured, so sweep receipts are not expected to be byte-identical. No claim of Blender determinism until native repeated runs execute.

## Promotion and review

For a sweep with a selected eligible candidate, inspect that actual candidate and original with declared camera, lighting and scale; review the intended use, including relevant seams, material assignments, collision, and changes in normals. Generate a template:

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/optimisation.py review-template /tmp/foundry-sweep /tmp/foundry-review.json
```

The template binds source/candidate hashes, sweep and equivalence seals and profile hash. Every review starts NOT RUN. Only the actual maintainer may fill reviewer, visual.status, visual.evidence, intendedUse.status, intendedUse.evidence, and redistribution fields after review. Evidence must identify observations and intended use, not merely assert approval. Local-only promotion requires visual and intended-use PASS and a documented rights status/evidence; redistribution scope additionally requires rights PASS, author, source, licence and permissionEvidence. A self-declared reviewer is a local trust record, not an authenticated signature or legal determination. Do not commit private review records.

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/optimisation.py promote SOURCE.glb /tmp/foundry-sweep \
  /tmp/foundry-review.json /tmp/foundry-reviewed
```

Promotion recomputes the current implementation hashes, validates plan/profile and selected trial, verifies the source and selected asset bytes, checks the seal, re-admits and **reruns the entire numerical comparison and budget checks**. The fresh metrics and sealed equivalence must match the sweep; changed runtime/algorithm/profile or numeric results require a new sweep and review. No approval flag can override these checks. It exclusively creates a new private directory containing asset.glb and promotion.json; no upload, replacement, downstream integration or deletion of source/pending evidence. A promotion is complete only when both files and the matching sealed receipt exist. No public publication is performed, even with redistribution scope. Exit 0 is successful operation, exit 2 a completed sweep/assessment with no eligibility, exit 1 an error.

## Preservation and evidence

AF-002 common-frame geometry, normal, UV-mapped base colour, material/sampler, silhouette, area and pivot checks are applied without changes. Changes to attribute semantic layout, primitive material assignment indices, and node transform/mesh/children structure are separately reported as digest comparisons. These are not exact UV seam or material correspondence proofs; those limitations must be considered in visual and intended-use review. AF-002 appearance subset and multi-pivot limitation apply. In particular, Revenant's added authored normals still block numerical PASS. No unmeasured property is silently declared preserved.

Receipt formats foundry.optimisation-sweep.v1, foundry.optimisation-assessment.v1 and foundry.promotion.v1 use the AF-002 canonical Python JSON encoding (not RFC 8785), with receiptSha256 over the canonical record excluding that field. They bind exact source/candidate bytes, profiles, actual counts, transformation settings, installed Blender version and executable/worker hashes, algorithm file hashes, environment, observed Git identity where available, full nested equivalence checks and per-trial elapsed times. SHA-256 is integrity evidence, not authentication. Promotion reruns actual measurements rather than trusting a caller-resealed PASS. No private GLB or texture is placed in the repository.

## Verification

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python -m unittest discover -s tests/af003 -v

uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/smoke_optimisation.py --receipt /tmp/af003-native-smoke.json
```

The first suite uses original synthetic reductions and injected worker outputs to test selection, fault rejection and promotion, plus actual subprocess timeout/failure paths. It is not Blender fidelity evidence. The second uses installed Blender on a generated 512-triangle indexed grid with authored normals, targets 192 and 96 twice each, requires actual admitted reductions, records byte variation and fails if no eligible numerical result. See [status](AF-003-STATUS.md).
