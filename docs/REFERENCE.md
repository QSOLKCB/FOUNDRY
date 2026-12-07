# v1.0.0 interface reference

The stable scope is the documented bounded subsets and explicit versioned
contracts. Compatibility is not arbitrary glTF support. Security
corrections may reject formerly admitted invalid inputs; changing a
numerical algorithm or qualification profile invalidates affected
evidence. Unknown schema versions are not implicitly upgraded.

| Interface | Contract |
| --- | --- |
| asset_foundry.js inspect / optimise | [USAGE.md](USAGE.md), bounded static admission, pending-only conversion |
| equivalence.py | [EQUIVALENCE.md](EQUIVALENCE.md), foundry.equivalence.v1, algorithm foundry.af002.bvh.v2 |
| optimisation.py | [OPTIMISATION.md](OPTIMISATION.md), sweep, assess, review-template, promote |
| Comparison laboratory | [LABORATORY.md](LABORATORY.md), local measurement bundle v1, AF-002 algorithm v2 |
| armature.js | [ARMATURE.md](ARMATURE.md), admitted rigid skeletal subset, pose algorithm v5 |
| lod.py | [LOD.md](LOD.md), static LOD plan/family/assessment v1 |
| sdk_package.js, sdk/runtime.js, sdk/three.js | [SDK.md](SDK.md), asset-package.v1 and legacy sdkMajor 0 wire discriminator |
| catalogue.py | [WORKSHOP.md](WORKSHOP.md), local catalogue/batch/job/item v1 |
| trust.py | [TRUST.md](TRUST.md), exact-tree trust evidence v1 |
| release.py | [RELEASE.md](RELEASE.md), distribution, lifecycle, review and approval v1 |

The SDK library version is 1.0.0, but its v1 wire format and existing
sdkMajor: 0 discriminator are deliberately retained. This is not an
automatic approval or migration of an older asset package. The core
SDK is renderer-independent; the optional Three r180 adapter uses
native coordinates and explicit cleanup. Runtime bundle includes
applicable notices.

For CLI command syntax use --help on Python commands; positional Bun
commands document usage when invoked without required arguments. Most
CLI failures exit 1; numerical or batch rejection exits 2 where
documented; interruption exits 130 where supported. Reports are
machine-readable JSON, stdout for concise results, stderr for errors.
Output paths must be new; preserve originals and review records.
Publication requires independent owner approval.

Supported platform scope is described in [TRUST.md](TRUST.md). Linux
POSIX file/process semantics and Python 3.13 pinned numerical environment
are the tested target. Native GPU timing, Windows/macOS, broader scene
graphs, arbitrary rigging and animated LODs are outside the v1 contract.
