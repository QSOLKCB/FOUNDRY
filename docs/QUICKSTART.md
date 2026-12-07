# FOUNDRY v1.0.0 — quick start

Use a reviewed release archive or the exact source checkout. On Linux
x86_64, install Bun, Python/uv and optionally Blender. Browser preview
requires WebGL2 and Web Crypto on localhost. The unpacked distribution
contains code, original fixture generators, notices and reference
documentation, not a Python wheelhouse or Blender/browser binaries.
Provision the pinned numerical dependencies once before offline work.

## Preview without Blender

From the checkout or verified extracted archive:

```bash
uv run --offline --no-project python scripts/verify_vendor.py
uv run --offline --no-project python scripts/serve.py --port 8000
```

Open http://127.0.0.1:8000/. Use the single-model inspector, comparison
laboratory, Armature, LOD laboratory or SDK consumer. The original
tetrahedron and hinge are built in; private selected files remain local.

## Original asset inspection and conversion

```bash
WORK="$(mktemp -d "$HOME/FOUNDRY-LOCAL-XXXXXX")"
bun scripts/write_fixture.js "$WORK/original.glb"
bun scripts/asset_foundry.js inspect "$WORK/original.glb" standard
bun scripts/asset_foundry.js optimise "$WORK/original.glb" "$WORK/reduced.glb" compact
```

The last command requires Blender and produces pending output only.
A budget PASS is not a numerical preservation or visual PASS. For a
known original grid and the complete review/promotion workflow use
the two-stage procedure in [RELEASE.md](RELEASE.md). Use private output
directories outside the checkout or extracted distribution.

## SDK and catalogue

```bash
bun scripts/sdk_package.js static "$WORK/original.glb" "$WORK/package" original
uv run --offline --no-project python scripts/sdk_bundle.py "$WORK/sdk-core"
uv run --offline --no-project python scripts/catalogue.py init "$WORK/catalogue"
uv run --offline --no-project python scripts/catalogue.py batch-template "$WORK/batch.json" "$WORK/original.glb"
uv run --offline --no-project python scripts/catalogue.py create "$WORK/catalogue" original "$WORK/batch.json"
uv run --offline --no-project python scripts/catalogue.py run "$WORK/catalogue" original
uv run --offline --no-project python scripts/catalogue.py audit "$WORK/catalogue"
```

Use the printed package manifest digest and explicitly select the
manifest and all resources in the SDK consumer. The SDK never takes
control of collision, simulation or gameplay. Catalogue exports remain
local-only. See [REFERENCE.md](REFERENCE.md).

## Numerical setup

Use Python 3.13 and the exact requirements-af002.txt versions. If the
environment is not cached, provision once with your approval:

```bash
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt --with playwright==1.56.0 python -m playwright install chromium
```

Then use uv run --offline with the same dependency options. Offline
execution does not imply dependencies are bundled. No account, CDN,
Node/npm, Docker or cloud runtime is required. The full exact-tree
Trust and release approval tools run in the source checkout with Git;
normal inspection, preview, numerical work, SDK and catalogue run from
the verified extracted archive without Git.
