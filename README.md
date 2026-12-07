![FOUNDRY — QSOL-IMC: offline-first visual asset engineering](docs/images/foundry-banner.svg)

**An offline-first 3D asset inspection, optimisation, equivalence and qualification toolkit.**

FOUNDRY transforms high-detail source assets into bounded runtime candidates without sacrificing the evidence needed to judge their fidelity. It is an independent QSOL-IMC project originating in BlackSector's Asset Foundry laboratory.

> Optimise the asset. Preserve the geometry. Prove the result.

## Why FOUNDRY?

Polygon counts and file sizes are useful budgets, not measures of visual quality. FOUNDRY is designed to make the whole asset pipeline inspectable: immutable inputs, controlled transformations, measured preservation, explicit human review and portable outputs. It is not a game engine, a modelling-suite replacement or an automatic licensing authority.

**OPT optimises computation. FOUNDRY optimises visual assets. Both require evidence of preservation.**

## Development status

**AF-010 — THE ASSET REVOLUTION, v1.0.0 release candidate (maintainer acceptance pending).** The corrected BlackSector implementation has been extracted and adapted to standalone FOUNDRY. Local preview, independent profiles, embedded GLB admission and Blender-backed pending conversion are implemented. Native acceptance and maintainer release review remain separate. AF-002 adds local numerical comparison; AF-003 adds bounded Blender candidate sweeps and explicit reviewed promotion. AF-004 adds a synchronized comparison laboratory with measured deviation samples, silhouette differences and local evidence exports. AF-005 adds a bounded skeletal subset, explicit rig authoring, sampled pose comparison and local animation playback. AF-006 adds bounded static LOD generation, original/adjacent preservation gates and measured distance transitions. AF-007 adds portable local packages, independent native runtime admission, ownership sessions and an optional Three.js adapter. AF-008 adds a private content-addressed catalogue, bounded resumable jobs and selected local exports. AF-009 adds targeted admission/file/worker hardening, exact-tree public packaging, a sealed verification bundle and performance/endurance workloads. AF-010 adds a deterministic standalone distribution, original-fixture release lifecycle and explicit exact-release review. See [status and evidence](docs/AF-010-STATUS.md).

| Capability | Planned milestone |
| --- | --- |
| Embedded GLB inspection, local preview and optional Blender conversion | AF-001 |
| Surface distances, silhouettes, normals, UV and texture fidelity | AF-002 |
| Budget-aware optimisation and explicit candidate promotion | AF-003 |
| Synchronized comparison and deviation overlays | AF-004 |
| Rigging, skinning and animation qualification | AF-005 |
| Qualified levels of detail | AF-006 |
| Portable manifests and runtime adapters | AF-007 |
| Local asset catalogue and bounded batch processing | AF-008 |
| Security, reproducibility and endurance evidence | AF-009 |
| Qualified standalone release and downstream examples | AF-010 |

## The asset lifecycle

```text
Immutable source + SHA-256
    -> structural admission / resource budgets
    -> local transformation -> pending candidate
    -> quantitative comparison
    -> visual and intended-use review
    -> technical qualification
    -> redistribution review
    -> approved export for a declared consumer
```

A local preview does not grant publication rights. A qualified mesh does not establish animation quality or authorize changes to a consumer's collision, physics or gameplay. Missing evidence remains missing; unsuccessful candidates stay separate from approved output.

## AF-BENCH-001 — REVENANT

The first private-source benchmark comes from the owner-operated BlackSector conversion using Blender 5.0.1.

| Property | Source | Pending candidate |
| --- | ---: | ---: |
| Triangles | 516,184 | 28,199 |
| GLB bytes | 12,022,508 | 3,993,072 |
| Texture | 4096 × 4096 | 2048 × 2048 |
| Estimated decoded RGBA8 | 64 MiB | 16 MiB |

The recorded conversion reduced triangle count by approximately 94.54% and file size by approximately 66.79%. Historical sampled comparison suggests excellent surface and silhouette preservation. These observations motivate the independent equivalence engine; they are not a qualified FOUNDRY result. Both binaries remain private, and rendered visual acceptance and redistribution permission remain pending. See [benchmark register](docs/BENCHMARKS.md).

## Technology and portability

Native HTML, CSS and ES modules; a pinned local Three.js presentation adapter; Bun for JavaScript tooling; Python with uv for numerical work; Blender is the supported local CLI optimisation backend (required for optimisation only). Prefer the standard library and simple bounded algorithms. Any additional numerical dependency must have a justified need, explicit version and reproducible evidence. No mandatory Node/npm, bundler, Docker, Kubernetes, cloud service, account, telemetry or CDN.

The toolkit is intended to serve [BlackSector](https://github.com/QSOLKCB/BlackSector), [Seclusion](https://github.com/QSOLKCB/Seclusion), [FPSJS](https://github.com/QSOLKCB/FPSJS), [VANILLAJS](https://github.com/QSOLKCB/VANILLAJS), [Circuit Overdrive](https://github.com/QSOLKCB/Circuit-Overdrive), [Vehicular Warfare](https://github.com/QSOLKCB/Vehicular-Warfare), [E8-Pinball](https://github.com/QSOLKCB/E8-Pinball) and other applications through portable contracts, with [OPT](https://github.com/QSOLKCB/OPT) as a potential optimisation research resource. No consumer integration is claimed today.

## Start here

- [Quick start](docs/QUICKSTART.md) — offline preview and local engineering.
- [CLI and schema reference](docs/REFERENCE.md) — stable v1.0 interfaces and compatibility.
- [Migration guide](docs/MIGRATION.md) — historical evidence and package compatibility.
- [Downstream adoption](docs/ADOPTION.md) — BlackSector and FPSJS integration boundaries.
- [Release process](docs/RELEASE.md) — exact-tree distribution and maintainer approval.
- [v1.0.0 release notes](RELEASE-NOTES.md) — candidate scope.

## Getting started

```sh
git clone https://github.com/QSOLKCB/FOUNDRY.git
cd FOUNDRY
```

Install Bun and uv locally. Blender must be installed for the optimise command; the browser and inspect command do not need Blender.

```sh
bun --version
uv run --no-project python scripts/verify_vendor.py
uv run --no-project python scripts/serve.py --port 8000
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) and select Model Laboratory. Load the original synthetic fixture or a trusted local static GLB. Select a budget, optionally configure a custom budget, choose longest-axis or height fitting and optionally set an advisory X/Y/Z envelope; Apply profile updates the display. Export the SHA-256 inspection report. Stop the loopback server with Ctrl-C. It serves only the allowlisted application files, not your checkout or private data.

```sh
bun scripts/asset_foundry.js inspect ~/Downloads/models/uxsani-model-2678.glb detailed
blender --version
bun scripts/asset_foundry.js optimise \
    ~/Downloads/models/uxsani-model-2678.glb \
    ~/Downloads/models/revenant-candidate.glb detailed
```

Use your own local file path or generate the original fixture from the quick start. The private benchmark is optional. Optimisation emits a new `.pending.glb` and matching JSON receipt, never the final output. Originals and candidates should remain outside the public checkout. A custom budget JSON file can replace the preset argument (for example `{"triangles":12000,"dimension":1024,"images":2,"bytes":4194304}`). See [usage and qualification](docs/USAGE.md). No third-party asset is bundled. Numerical comparison is available in AF-002. AF-003 provides explicit reviewed promotion; no automatic approval.

## Equivalence Engine (AF-002)

Compare two exact local GLB identities with a declared common frame, deterministic surface samples, BVH nearest-triangle distances, silhouette IoU, material/UV colour fidelity and advisory regions:

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/equivalence.py SOURCE.glb CANDIDATE.glb \
  --receipt /tmp/foundry-equivalence.json
```

Bun provides the shared inspector; Python runs the pinned numerical backend. Blender is not required for comparison. Use the explicit Revenant profile and --revenant to reproduce the benchmark with the exact private binaries. Read [numerical contract](docs/EQUIVALENCE.md) and [AF-002 evidence](docs/AF-002-STATUS.md). Numerical checks do not constitute visual acceptance or redistribution approval.

## Optimisation Engine (AF-003)

```sh
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/optimisation.py sweep SOURCE.glb /tmp/foundry-sweep
```

The default plan evaluates three Blender targets twice each and selects only candidates satisfying every budget and mandatory numerical preservation check. Eligible does not mean approved. Use the assessment and review-template commands, and explicit promotion only after actual maintainer review. All new output paths are outside the checkout. See [optimisation contract](docs/OPTIMISATION.md) and [AF-003 status](docs/AF-003-STATUS.md).

Public browser laboratory: [FOUNDRY](https://qsolkcb.github.io/FOUNDRY/foundry/). Blender transformations and numerical comparisons remain local CLI capabilities.

## Model Laboratory (AF-004)

Open [the comparison laboratory](https://qsolkcb.github.io/FOUNDRY/foundry/compare.html) after deployment, or serve locally and open `/foundry/compare.html`. The original inspector remains available. Load two local GLBs; generate an AF-002 measurement bundle with `--laboratory --receipt /tmp/foundry-measurements.json`, then import it for exact-pair deviation samples and silhouettes. See [laboratory contract](docs/LABORATORY.md) and [AF-004 status](docs/AF-004-STATUS.md). Human visual review remains separate.

## The Armature (AF-005)

Open `/foundry/armature.html` locally or via Pages after deployment. Load the original hinge fixture, scrub and play its clip, inspect joint hierarchy and export local pose evidence. The native CLI supports explicit rig authoring, admission, roundtrip and sampled comparison; see [Armature contract](docs/ARMATURE.md). Animated assets remain excluded from static promotion.

## Levels of Detail (AF-006)

Generate or assess static local LOD families with `scripts/lod.py`, then load the manifest and all GLBs at `/foundry/lod.html`. Shared native coordinates, hysteretic selection, single residency and fixed-camera transition evidence. See [LOD contract](docs/LOD.md). No animated LOD or automatic family promotion.

## Asset SDK (AF-007)

Build a private package with `scripts/sdk_package.js`, then load its manifest and explicitly selected local resources using `sdk/runtime.js`. The optional `sdk/three.js` adapter supports the documented static and rigged subsets. Export the runtime-only closure with `scripts/sdk_bundle.py`; see [SDK contract](docs/SDK.md) and [consumer example](examples/sdk/index.html). No Blender, Bun, Python, laboratory or additional game engine is needed at runtime. No package grants approval or collision authority.

## Asset Workshop (AF-008)

Use `uv run --no-project python scripts/catalogue.py --help` to create a private catalogue outside the checkout, inspect assets, run bounded comparison/optimisation jobs, search provenance and export selected local entries. See [Workshop contract](docs/WORKSHOP.md). No catalogue contents are exposed by the public server, and no public export is enabled.

## Trust (AF-009)

Use `scripts/trust.py` for exact-tree public packaging, source inventories, quick and full verification bundles. The manual endurance workflow and local 1,000-cycle workloads preserve failure evidence and distinguish CPU, headless renderer and native GPU timing. See [Trust contract](docs/TRUST.md). This is not release approval.

## Development documents

| Document | Purpose |
| --- | --- |
| [ROADMAP.md](ROADMAP.md) | Authoritative milestone sequence and acceptance criteria |
| [AGENTS.md](AGENTS.md) | Operating contract for human and agent contributors |
| [Architecture](docs/ARCHITECTURE.md) | Data flow, resource ownership and consumer boundaries |
| [Donor inventory](docs/DONORS.md) | Exact extraction baseline and dependency provenance |
| [Qualification](docs/QUALIFICATION.md) | Receipt, comparison, review and promotion policy |
| [Benchmarks](docs/BENCHMARKS.md) | Original fixtures and private Revenant benchmark |
| [AF-001 mission](docs/missions/AF-001.md) | Controlled standalone extraction |
| [Contributing](CONTRIBUTING.md) | Review, validation and contribution workflow |
| [Security](SECURITY.md) | Local data safety and vulnerability reporting |

## Licence

FOUNDRY's original code and documentation are licensed under [Apache-2.0](LICENSE). Imported components retain their applicable licences and notices. External assets, textures, screenshots and derivatives are not automatically covered by the software licence. Do not add restricted asset binaries to this public repository.

---

**Preserve what matters, remove what does not, and measure the difference.**
