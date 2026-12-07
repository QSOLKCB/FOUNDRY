![FOUNDRY — QSOL-IMC: offline-first visual asset engineering](docs/images/foundry-banner.svg)

**An offline-first 3D asset inspection, optimisation, equivalence and qualification toolkit.**

FOUNDRY transforms high-detail source assets into bounded runtime candidates without sacrificing the evidence needed to judge their fidelity. It is an independent QSOL-IMC project originating in BlackSector's Asset Foundry laboratory.

> Optimise the asset. Preserve the geometry. Prove the result.

## Why FOUNDRY?

Polygon counts and file sizes are useful budgets, not measures of visual quality. FOUNDRY is designed to make the whole asset pipeline inspectable: immutable inputs, controlled transformations, measured preservation, explicit human review and portable outputs. It is not a game engine, a modelling-suite replacement or an automatic licensing authority.

**OPT optimises computation. FOUNDRY optimises visual assets. Both require evidence of preservation.**

## Development status

**Documentation foundation — pre-release.** The standalone runtime has not yet been extracted. AF-001 will port the corrected BlackSector implementation, retain its resource limits and provenance, remove game-specific assumptions and qualify native browser and CLI operation. All subsequent capabilities below are roadmap targets, not implemented features.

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

Native HTML, CSS and ES modules; a pinned local Three.js presentation adapter; Bun for JavaScript tooling; Python with uv for numerical work; optional local Blender. Prefer the standard library and simple bounded algorithms. Any additional numerical dependency must have a justified need, explicit version and reproducible evidence. No mandatory Node/npm, bundler, Docker, Kubernetes, cloud service, account, telemetry or CDN.

The toolkit is intended to serve [BlackSector](https://github.com/QSOLKCB/BlackSector), [Seclusion](https://github.com/QSOLKCB/Seclusion), [FPSJS](https://github.com/QSOLKCB/FPSJS), [VANILLAJS](https://github.com/QSOLKCB/VANILLAJS), [Circuit Overdrive](https://github.com/QSOLKCB/Circuit-Overdrive), [Vehicular Warfare](https://github.com/QSOLKCB/Vehicular-Warfare), [E8-Pinball](https://github.com/QSOLKCB/E8-Pinball) and other applications through portable contracts, with [OPT](https://github.com/QSOLKCB/OPT) as a potential optimisation research resource. No consumer integration is claimed today.

## Getting started

```sh
git clone https://github.com/QSOLKCB/FOUNDRY.git
cd FOUNDRY
```

This initial PR is documentation only. The runnable browser laboratory, CLI entry points, tests and verification commands will be introduced in AF-001. Do not mistake the planned workflow for an available release.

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
