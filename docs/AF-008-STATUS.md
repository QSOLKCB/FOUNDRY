# AF-008 — implementation candidate

Baseline 97904bc1319f8ac5e7062df02e2b68a6de8531bd, tree
00eca1c105d61e1851eb1c13f96531375a9fd4c5; AF-007 PR #8 merged.
Pages 47925391827 succeeded; verification 47925394773 startup_failure.
Owner native AF-007 acceptance on this exact tree: 66/66 Bun tests,
610 assertions, three Python tests, 20 provenance files verified,
Chromium 141 static and rigged consumer, six zero-residency disposal
cycles, no errors or external requests. Runtime bundle inventories:
core seal 391eb755ba45c1f25d51fba2d5c7e63f99ca4fb7b7ade815bd8c38e1742dc6d5;
Three seal 3512d90bd2d783ab08eca1b1c9c73c7f83c62cff794c2a0b1c088d3f924e6a72.
Owner private Revenant SDK package creation succeeded (manifest
9f0d2f5c62643442e07054c557ebe89abe299192d3965e50955e4a0e8ab4f0de).
No textured Revenant runtime render, actual downstream integration or
visual/rights approval established.

AF-008 implements a private content-addressed store, immutable captured
inputs, project profiles, bounded sequential inspection and AF-003
comparison/optimisation workers, per-item sealed records, restart,
corruption diagnosis, deterministic provenance search, historical promotion
record import and selected local-only export. No public server exposure.
No automatic deletion, public export or qualification. New standard-library
filesystem/orchestration tests, native Bun/AF-002 comparison test and
native Blender catalogue smoke. See WORKSHOP.md.

Native exact-head acceptance pending; local container cannot resolve
GitHub and has no Bun/Blender. Existing gates are retained. The test
suite includes injected worker results and must not be treated as actual
numerical or native Blender fidelity evidence.

## Native storage and process checks

Exact store.py and worker.py blobs were reconstructed in the local
container and verified with git hash-object against the repository:
b85ebf54f59990b5e7cb374d0c14ac2c1f17de81 and
dcea47c1c1951673dff53e092b6b01f57108f877. A native Python harness
passed 22 assertions: deduplication, exact bytes, sorted jobs, exclusive
publication, lock exclusion, seal and duplicate-key/nonfinite rejection,
corrupt object rejection, symlink/FIFO/size rejection, subprocess stdin
and timeout, including killing a descendant that otherwise wrote a
marker after timeout. These two modules are unchanged. This is not the
full committed catalogue suite or actual numerical/Blender execution.
Additional source review adds per-trial identity, mandatory comparison
receipt gate checks, filename search and per-item status.

Exact scripts/catalogue_inspect.js and inherited GLB/rig/demo sources
at a9c2c971a9391a9ddaf45968e69a585e03cd4bd1 also passed 22 isolated V8 assertions across
six cases: static and skeletal fixtures, opposite-kind rejection,
malformed bytes and invalid kind. Stdin, Buffer, UTF-8 and SHA-256 were
adapted; SHA-256 adapter checked against the known abc vector. Native
Bun is not available here. The subsequent change binds fresh numerical
receipts to the exact job plan/profile and verifies complete sweep
trial order and selection. Native catalogue orchestration, AF-002
and Blender tests remain outstanding.
