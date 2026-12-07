# AF-009 — TRUST

v0.9.0 implementation candidate. This milestone consolidates security,
reproducibility, performance evidence and endurance. It does not authorize
AF-010, asset promotion, public model export, tag or release.

## Security changes and threat boundary

Static GLB: reject explicit null optional fields rather than replacing
them with defaults; invalid descriptive names; malformed PBR factors;
normalized FLOAT and index accessors; sparse declarations; malformed
static-only collections; non-affine/mixed matrix and TRS; non-unit
rotation beyond the Float32 rounding envelope; over-limit accumulated
world transforms; invalid known attribute formats and nonfinite
referenced FLOAT attributes. Unique non-position FLOAT accessor scans
are capped at the existing aggregate buffer-view byte ceiling divided
by four. Existing header, index, resource, image and texture
amplification gates remain. Images still require actual successful
decode; header admission is not full image validation.

AF-002 revision v2 uses stored quaternion coefficients in the static
matrix evaluator rather than ideal normalization. Recompute v1
receipts, and regenerate AF-004 measurement bundles; the laboratory
admits v2 bundles. No changes to numerical thresholds or AF-005's
stored-affine skeletal evaluator. AF-003's implementation hash gate
already prevents stale sweep promotion.

Legacy Bun asset CLI: descriptor-based regular-file bounded reads,
O_NOFOLLOW and nonblocking open, detect size/time mutation, private
output outside checkout. Python AF-002 bounded reads likewise reject
final symlinks and changed file identity. The loopback HTTP server uses
no-follow directory descriptors to open an allowlisted regular file
rather than checking a path and reopening it later. Public allowlist
includes the root Apache licence. Catalogue worker stdout is capped
during execution, and over-limit/timeout/cancel kills its process group.
AF-008's implementation pin means pre-existing pending jobs may need
a new job under the current contract; original snapshots and historical
terminal records remain local and searchable.

Limits: trusted local filesystem and ordinary user privileges; these
are not a general OS sandbox, full glTF conformance validation, formal
proof of all renderer paths, or a guarantee against hostile
Blender/browser/codec vulnerabilities. File checks are not a defence
against a privileged concurrent writer or hardlinks to private data.
Process groups and cooperative cleanup cover our expected worker
hierarchy, not arbitrary descendants that deliberately escape it.
Native GPU timing, comprehensive external security review and all
platform claims remain distinct gates. Use original synthetic fixtures
for public evidence; keep private models, receipts and screenshots out
of the checkout and CI.

## Exact-tree public package

```bash
cd ~/FOUNDRY
WORK="$(mktemp -d "$HOME/FOUNDRY-TRUST-XXXXXX")"
uv run --no-project python scripts/trust.py package "$WORK/public"
uv run --no-project python scripts/trust.py source-inventory "$WORK/source-inventory.json"
```

The package builder requires a clean tracked worktree, regular Git blob
entries, and exact public bytes against the selected HEAD tree. It uses
the same explicit allowlist as the server. Pages now uses the same
builder and its only in-checkout output exception is the new _site
directory. Output has canonical manifest.json (path to size/SHA-256
mapping), .nojekyll, code/assets already on the public allowlist and
notices. No private GLBs, catalogue, job objects, .git, evidence bundles
or private files copied. Repeat builds of the same tree have identical
payloads and manifest bytes; timestamps/permissions are not part of
the digest. Source inventory records all tracked source bytes, sizes,
Git blob SHA-1, mode and SHA-256 plus HEAD/tree, checks working bytes
against committed blobs, and is separately sealed. It is an inventory,
not an archive of all tracked files.

```bash
PIN="$(sha256sum "$WORK/public/manifest.json" | cut -d' ' -f1)"
uv run --no-project python scripts/trust.py verify-package "$WORK/public" --sha256 "$PIN"
```

In a separate consumer environment use a trusted independently
recorded digest, not a digest supplied alongside unknown files.
Verification rejects extra files, unexpected directories, symlinks,
missing or changed payload and noncanonical manifests. Public
code packaging is not a grant of asset redistribution rights.

## Verification and observatory

Quick mode: existing vendor/provenance checks, standard-library
Python regression suite, Bun regression suite and deterministic
paired static/rig inspection. Full mode adds AF-002/003/006/008
numerical/native suites, nearest-surface, catalogue restart,
preview endurance, all existing browser acceptance smokes and native
Blender CLI/sweep/LOD/catalogue smokes. Each gate has an explicit
timeout and 16 MiB captured log cap. Complete results require
successful exits and valid applicable result receipts. Failed gates
remain FAIL and subsequent independent gates run. Ctrl-C leaves
incomplete evidence without a final success receipt. The evidence
manifest binds exact head/tree, package, environment, measured timings,
gate records, every emitted file hash and size. Verify against the
receipt SHA-256 printed by the runner. No editable success switch.

```bash
uv run --no-project python scripts/trust.py run "$WORK/quick" --mode quick --cycles 20
# Provision pinned dependencies and Chromium once; then use offline execution.
uv run --offline --no-project --python 3.13 \
  --with-requirements requirements-af002.txt --with playwright==1.56.0 \
  python scripts/trust.py run "$WORK/full" --mode full --cycles 1000
```

Use a new directory outside the checkout for each run. No private inputs
or network calls are needed by the workloads. Full mode requires cached
dependencies, Bun, installed Blender and Playwright Chromium. On first
setup, the existing pinned uv dependency and browser installation
commands may fetch public packages. No runtime asset network requests.

| Workload | Methodology |
| --- | --- |
| Inspection | Original tetrahedron and hinge, one warmup then paired admission + report serialization; one invalid header rejection each cycle; exact replay; memory before/after |
| Nearest-surface | 512 separated analytic planar triangles, 2,048 seeded interior queries, exact distance/face/barycentric oracle; separate BVH build and first query, 1–30 warm repeats in full mode |
| Preview | Actual pinned Three renderer, 320x240 framebuffer, original 2x2 textured tetrahedron, valid render with readback, then header-valid truncated image decode failure, dispose and verify zero resident geometry/textures each cycle |
| Optimisation | Existing original-grid native Blender sweep; 2 targets, 2 repeats, per-trial elapsed time, actual counts, tool/binary identity and repeatability disposition; overall gate wall time includes startup and comparison |
| Batch | Native Bun static inspection, one item per resume invocation, 64 items/job maximum, every tenth input malformed, exact failure/completion counts, no orphan/invalid objects and original unchanged |

Report distributions (min, median, p95, max) and actual counts.
CPU/wall-clock, browser load, and synchronized draw/readback intervals
are different measurements. First nearest query can include JIT/cache
loading. RSS is process peak or memory snapshots, not a leak proof.
Browser records the actual reported renderer string and headed/headless
mode. Even a hardware renderer string is not a GPU timer measurement;
native GPU timing remains NOT RUN. No speedup claim, no comparison of
unlike environments. Reproducible workloads and identities do not mean
byte-identical timing logs across machines.

```bash
# After the runner prints the receiptSha256, pass that exact digest:
uv run --no-project python scripts/trust.py verify-evidence "$WORK/full" --sha256 DIGEST
```

Quick mode is not full qualification. Full mode can use 1–1,000 cycles
for inspection, preview and batch; choose 1,000 for the endurance target.
The manual workflow .github/workflows/endurance.yml requests full mode
at 1,000 cycles, pins action revisions and dependencies, retains local
synthetic evidence, and is not triggered by normal PR verification.
No default 1,000-cycle workload on routine CI. Evidence inventory is
bounded at 512 MiB, 4,096 files; a budget violation is an incomplete
run, not success. A failed full receipt is still verifiable and exits 2.
Release approval and native GPU timing stay NOT RUN even after all
applicable automated checks pass.

## Supported environment matrix (candidate)

| Environment | Scope |
| --- | --- |
| Ubuntu 24.04 x86_64 CI | Declared target; Bun 1.2.14, uv 0.8.22, Python 3.13 numerical environment, pinned Playwright 1.56.0 Chromium, distro Blender version recorded; exact AF-009 native run pending |
| Ubuntu 26.04.1 x86_64 owner | AF-008 native acceptance supplied with Bun 1.4.5 and Blender generation; AF-009 exact-head run pending |
| Core CLI | Linux/POSIX descriptor and process-group semantics, Python standard library, Bun for JS; no Windows/macOS compatibility claim |
| Numerical | Python 3.13, numpy 2.3.5, numba 0.65.1, llvmlite 0.47.0, Pillow 12.3.0; full runner checks installed versions |
| Runtime SDK | Existing native ES modules and Web Crypto secure context; optional pinned Three r180, not a new browser/platform certification |

Blender package version and actual binary digest are recorded by AF-003;
OS-installed Blender and Python patch versions are not universal
binary pins. Playwright transitive dependencies and OS libraries are
not fully hash-locked across environments. Vendor exact SHA-256,
Git blob IDs, notices and adapted donor hashes are checked by the
existing verifier. Workflow policy is a narrow source lint, not an
external vulnerability or supply-chain scanner. Final release and
maintainer visual/intended-use/rights/security acceptance are AF-010
decisions; do not treat a local trust PASS as universal safety.
