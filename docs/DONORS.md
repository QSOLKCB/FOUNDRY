# Donor inventory — AF-001 extraction

## Exact extraction baseline

| Property | Verified repository metadata |
| --- | --- |
| Repository | [QSOLKCB/BlackSector](https://github.com/QSOLKCB/BlackSector) |
| Merged implementation | [BS-007A, PR #9](https://github.com/QSOLKCB/BlackSector/pull/9) |
| Review head | `596d6c03a31e52f0816d4a1139391202a8777de6` |
| Merge commit | `e7cbe95f30edcfaf5371fddd782eb003487b1575` |
| Merge tree | `7285373ad7152d0d369239eb24ac0096f970c9dc` |

The merge tree matches the corrected review tree. These are remotely observed Git identities, not a local checkout receipt. The following candidate inventory was read from that exact tree (not truncated). AF-001 must verify bytes, applicable licence/notice and dependency closure before extracting anything; record destination path, source and destination SHA-256 and adaptations. Historical receipts must remain attributed and not be promoted to standalone qualification.

| Source path | Git blob SHA-1 |
| --- | --- |
| `foundry/app.js` | `846d40115f95f60beabc9d53b014f00539d0f8c3` |
| `foundry/catalog.js` | `5e3735be22d87596cf96b6a135eb2cc0165e3c33` |
| `foundry/demo.js` | `4d9b68f9b903b37849600aca38662a6c6b421ec7` |
| `foundry/glb.js` | `13b8cd0535e7c5d394143d399634ca9194f3b8e2` |
| `foundry/index.html` | `c274ec0624be6ed769f21c6283af87d8752edd9f` |
| `foundry/model-bounds.js` | `05e1b6ca2cbd42a3a6b387f4d1320de35cbb6faf` |
| `foundry/model.js` | `2ea03ce75bd9ddca04b34631306c9450aa315835` |
| `foundry/preview-resources.js` | `42e4b64f1a1c2baebe72677035ffd848a31b29bb` |
| `foundry/style.css` | `42af25a0f2c506965acdc8a42414465281f498f6` |
| `scripts/asset_foundry.js` | `8a0077e957a800c3ab57b5cc8d0e6069958c0acf` |
| `scripts/foundry_blender.py` | `0e6077217f70489e1d38c156308aead717599ee0` |
| `scripts/smoke_foundry.py` | `4a99f7a26128b35424a28d86b8f2540bca79c08a` |
| `tests/foundry-bounds.test.js` | `eb0857f707c6a6125cb4c903133d1a1bb508ece0` |
| `tests/foundry-resources.test.js` | `bff10aac954f39afe4e9ea9127c4a733f1aee615` |
| `tests/foundry.test.js` | `5a96c68e9dbc071f302149791fcb13ac3070c83a` |
| `docs/BS-007A-STATUS.md` | `38b3faa9a499d9eac46b1391891d8932de294b3f` |
| `docs/evidence/BS-007A-source-check.json` | `32989c3991b167385a9604cd7e018fc3d8b4d4f5` |
| `docs/missions/BS-007A.md` | `4a44cc4545539809c9c26f9105d9ec9020ea9bd4` |
| `vendor/lock.json` | `2b1d489e02f95d62a933131f8802efb87bf9a54b` |

The existing donor lock includes unrelated game dependencies; extract only the needed Three.js closure, not the entire donor lock. The donor catalogue is metadata-only; review privacy and scope before adapting it. No private model binaries are copied.

## Three.js dependency candidate

Upstream: [mrdoob/three.js](https://github.com/mrdoob/three.js), r180, commit `0af9729d0c143a86a1d725d6e2c3ad83301f3f34`, tree `3142d44c747f730863ebb156255a423e95b44c35`. MIT. The file identities and raw SHA-256 below were read from the BlackSector vendor lock and Git blob IDs matched the merged donor tree. AF-001 must verify the actual upstream and copied bytes; no independent raw hash recomputation was performed for this docs PR.

| Upstream path (under vendor/three in donor) | Bytes | Git blob SHA-1 | Recorded raw SHA-256 |
| --- | ---: | --- | --- |
| `build/three.module.min.js` | 338908 | `20d3c112761a519c7780a5ccc9f72a40937fa83b` | `e2b5ee6bccd38fd6d8a2428546b83c5f2426d84b152ef82be8055556e3b40eb6` |
| `build/three.core.min.js` | 381124 | `70c40977daa0f6e1e312c6b58e9bfe49cb5a87a4` | `61ba0df005b05991361d040d8ff670e1aadfd0ce7aeebd1fdb0725957a8957de` |
| `LICENSE` | 1081 | `cf781430404b0ae0ba7d8dea3457a3515dd7c9b9` | `bfe119ea4fd413f5f7ca3fcd63adb0c4a073ed39daa2fe7d3e6b769e21272601` |
| `examples/jsm/loaders/GLTFLoader.js` | 114739 | `38f8c14fb500631f01d39cd54c202eefddcf0987` | `67ac5551fdafa6e349bd80c8f8e5e39c136d6b2fb1ad647db9abb21dc86f9e4a` |
| `examples/jsm/utils/BufferGeometryUtils.js` | 35539 | `c84dc7b2bbc99849373e17a6efae609e326f9536` | `fda7e946b8e0b5ab39b779206589e7a1079a22eb24efb89d7223e03fdfb1f751` |

Keep original MIT notices and the pinned loader closure. The parser ownership adapter depends on specific r180 internals; requalification is required for upgrades. No additional renderer or decoder is selected.

## Additional candidates

OPT: independent numerical optimisation research and validated acceleration candidates; no import or dependency selected. Blender: optional locally installed CLI, owner reported Blender 5.0.1 conversion for Revenant; not a mandatory runtime dependency. Bun and Python/uv: preferred development tools; exact versions established by AF-001 execution. No external model licence is approved by this inventory.

## Evidence disposition

The BlackSector review follow-up reported 14/14 targeted source-harness tests, actual uploaded asset preflight and isolated Chromium bitmap decoding/cleanup. These were scoped donor observations, not native Bun/full GLTFLoader/WebGL qualification. The owner's later Revenant conversion is historical evidence recorded in [benchmarks](BENCHMARKS.md). Preserve the distinction between executed, inferred, historical and NOT RUN. No source imports, runtime tests or release qualification are part of PR #1.

## AF-001 extracted identities

The standalone candidate first copied the five Three.js files and fifteen corrected source/test files byte-for-byte at `20a332f5ce74ac7ef16cb29ffb4666b2440a2db6` and `5547f98bed5f0ee5eac2c5a364e7de39482ec3b6`. Upstream tree entries, original and destination Git blob IDs, and raw SHA-256 for all five vendor files were checked. The standalone [laboratory extraction receipt](provenance/af-001-laboratory.json) and [tools/test extraction receipt](provenance/af-001-tools-tests.json) record exact source and destination byte hashes and adaptations; `scripts/verify_vendor.py` checks their destination identities and the local vendor lock. The original public [donor evidence](evidence/donor-BS-007A-source-check.json) is retained as historical evidence only. Blender is the owner-approved supported local CLI optimisation backend. No private assets or game engine modules were imported.
