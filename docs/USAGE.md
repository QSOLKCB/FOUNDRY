# AF-001 — standalone usage

## Requirements
Bun for CLI and tests, Python with uv for the local loopback server and verification, WebGL2 browser with ImageBitmap for textured previews. Pinned Three.js r180 is included. Blender is the supported optimisation backend, not required for inspection or preview. Install Blender through your local package manager and record its actual version. The owner previously used Blender 5.0.1 in BlackSector; independent FOUNDRY native Blender execution remains a separate gate.

## Profiles
Generic presets compact (2000 triangles / 512px / 2 images), standard (15000 / 1024 / 4), detailed (30000 / 2048 / 4), each at most 8 MiB file. Legacy category names prop, machinery, enemy, elite and landmark are still accepted. A custom profile specifies exactly triangles, dimension, images and bytes, integer values no greater than 30000, 2048, 4 and 8388608 respectively; images may be zero, other fields positive. It cannot raise the browser's independent resource caps or the source inspection cap.

The browser's default preview fits the longest axis to 2 displayed metres; select height mode if appropriate. The target is configurable from 0.01 to 10, with a displayed extent limit of 100. Envelope width/height/depth are optional and configurable. Inspection exports source bounds and the separate uniform preview scale and translation. Envelope checks are advisory in the displayed frame, not equivalence or collision checks. A source is not rewritten when fitting changes.

## Local execution

```sh
uv run --no-project python scripts/verify_vendor.py
uv run --no-project python scripts/serve.py
```

Use the loopback address printed by the server. Ctrl-C stops it. No private directory is served. Browser file input is local; avoid serving the repository via a recursive generic web server. No uploads or external requests.

```sh
bun scripts/asset_foundry.js inspect /path/to/source.glb standard
bun scripts/asset_foundry.js optimise /path/to/source.glb /path/to/new-output.glb detailed
```

CLI inspection uses the larger offline source limits without decoding textures. Both preview and offline inspection enforce a 48 MiB aggregate bufferView byte limit, counting overlapping and unused declarations separately. Inspection records the sum as `bufferViewBytes`; this is a copied-payload bound, not a total memory measurement. Packed index accessors must not contain the maximum unsigned component value (reserved primitive restart). Budget and preview issues are reported independently. A JSON budget filename can be supplied in place of the preset. The optimiser imports a validated private staging copy, decimates and resizes using Blender, verifies source identity and actual output budgets, and creates only a pending GLB and JSON receipt with equivalence NOT RUN. No automatic promotion or publication. The recorded backend version is not a claim of cross-version deterministic output. Keep original, staged candidate and receipt outside public packaging. No Draco decoder is needed.

## Qualification commands

```sh
bun --version
uv --version
uv run --no-project python scripts/verify_vendor.py
uv run --no-project python -m unittest discover -s tests -p 'test_*.py'
bun test ./tests
uv run --no-project --with playwright==1.56.0 python -m playwright install chromium
uv run --no-project --with playwright==1.56.0 python scripts/smoke_foundry.py --evidence /tmp/foundry-browser
uv run --no-project python scripts/smoke_cli.py --evidence /tmp/foundry-cli
```

Browser installation is an explicit development download; runtime assets remain local. An already installed Chromium can be selected with `--chromium /path/to/chromium`. Optional `--asset /path/to/private.glb` runs private preview checks; do not publish its screenshots or metadata without permission. Native browser evidence includes original fixture renders and the actual selected source identity, error recovery, profile changes and textured fixture. Native Blender smoke uses an original fixture, not an equivalence test. Public CI runs separate source, browser and Blender jobs, with no release or deployment workflow. A failing or unavailable native check is not a PASS.

AF-002 will measure preservation; AF-003 will establish reviewed promotion. Until then no final asset admission.
