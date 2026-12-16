# AF-007 — ASSET SDK

Version 1.0.0 release candidate; the asset-package.v1 wire format and legacy sdkMajor 0 discriminator remain unchanged. Portable local-only packages and
native ES-module loading interfaces. This is not an asset certification,
rights-review, or public release mechanism.

## Runtime and authoring boundary

The core closure is sdk/manifest.js, sdk/runtime.js, foundry/glb.js and
foundry/rig-format.js. It requires native ES modules, ArrayBuffer,
TextEncoder/TextDecoder, Blob (for file resolution), and Web Crypto
SHA-256 in a secure context (localhost works). No renderer, fetch,
account, network service, Python, Bun, Blender, editor or optimiser at
runtime. An application may supply its own trusted adapter/resolver.
The optional Three.js adapter adds only the pinned r180 closure,
resource ownership helper and AF-005 pose evaluator. Supply the bare
specifier import map for Three.js from the same local copy.

## Local package creation

Choose a new output directory outside the checkout. The CLI is Bun
authoring tooling only. It never modifies the original or promotes assets.

```bash
bun scripts/sdk_package.js static SOURCE.glb /tmp/static-package my-prop
bun scripts/sdk_package.js rigged RIG.glb /tmp/rig-package my-rig
bun scripts/sdk_package.js lod /tmp/foundry-lod /tmp/lod-package my-lod
```

Optional argument pairs attach existing local receipts, e.g.
`equivalence comparison.json` or `promotion promotion.json`.
Supported roles: equivalence (AF-002), promotion (AF-003),
lod-assessment (AF-006, automatically included by the lod command), and
rig-comparison (AF-005 CLI). A receipt must describe the exact candidate
or family source identity. AF-006 import verifies the existing manifest,
the exact selected level bytes/metrics, assessment identity and pair
receipt identities. It does not rerun AF-002 or authenticate an earlier
receipt. No new approval or publication scope is inferred.

The package has manifest.json, level-0.glb and optional level-1.glb to
level-4.glb plus receipt-N.json files. The manifest is written last and
the CLI prints its exact SHA-256. Incomplete directories lacking the
manifest cannot load. Record that digest through a trusted local
consumer configuration, not merely a digest supplied alongside unknown
bytes. The builder is deterministic for identical inputs.

## Versioned package schema

Exact fields only. Canonical UTF-8 JSON with recursively sorted keys,
compact separators and ECMAScript JSON.stringify scalar encoding, no
trailing newline; exact v1 format and sdkMajor 0 required. The consumer
pins SHA-256 of the complete canonical manifest. Every resource has
relative fixed basename, kind, byte length and SHA-256. No URI,
traversal, external buffer/image or automatic path resolution. Maximum
20 resources, 1 MiB manifest, 2 MiB per receipt, 128 MiB package bytes;
individual GLB/rig and device limits inherited from existing admission.

| Field | Contract |
| --- | --- |
| format / sdkMajor | foundry.asset-package.v1 / 0 |
| assetId / sourceSha256 | stable local identifier / exact level-0 bytes |
| units / axes | metres / glTF right-handed Y-up |
| provenance | origin, author, licence, rightsStatus NOT REVIEWED |
| resources | ordered exact path/kind/bytes/sha256 records |
| levels | ordered level index/path, native descriptor, distance/error metadata |
| selection | null for single asset; AF-006 error ceiling and minimum frame dwell for static family |
| receipts | exact receipt path/role/format/subjectSha256 records |
| disposition | local-preview-only, never approved |

The descriptor includes kind, eight consumer metrics (bytes, triangles,
vertices, primitives, nodes, bufferViewBytes, pixels, texturePixels),
native referenced-vertex min/max, pivot, opaque PBR factors and base
colour texture index, embedded texture references with image digest,
dimensions, MIME and sampler index; optional named joint hierarchy and
clip durations/channel counts. Static bounds include mesh translation;
rig bounds are undeformed bind-space referenced vertices, not animated
envelopes or collision regions. Every descriptor is independently
recomputed from the exact admitted resource at session opening and
again before adapter loading. Metadata is not trusted merely because
it was included in a correctly hashed manifest.

SDK static v1 intentionally supports one scene and one mesh node
(identity or translation only), triangle primitives, POSITION, optional
Float32 NORMAL and TEXCOORD_0, opaque base-colour PBR, embedded
PNG/JPEG/WebP images and supported sampler values. No extensions,
morphs, multiple mesh nodes, rotation/scale/matrix transforms, external
assets or non-base-colour texture maps. The broader laboratory subset
is not automatically the SDK subset. Images are structurally inspected
before decode; successful actual image decode is a separate adapter
gate. Rigged v1 is the existing AF-005 rigid subset; animated LOD is
not supported. Static families carry original/adjacent sampled errors
and ordered distance bands, require AF-006 assessment references and
cannot confer qualification from those references.

## Native ES-module use

```js
import {openPackage, localResolver, dataAdapter} from "./sdk/runtime.js";
import {DEFAULT_BUDGET} from "./sdk/manifest.js";

// The application provides explicitly selected local resources.
const resolver = localResolver(selectedFiles.map(f => [f.name, f]));
const session = await openPackage(await manifestFile.arrayBuffer(), resolver, {
  expectedManifestSha256: trustedManifestDigest,
  budget: {...DEFAULT_BUDGET, triangles: 15000}
});
try {
  const handle = await session.load(0, dataAdapter);
  console.log(handle.descriptor, handle.value.bytes);
  await handle.dispose();
} finally {
  await session.close();
}
```

The default consumer budget is 8 MiB, 30,000 triangles, 150,000 vertices,
4 Mi decoded and texture-instance pixels plus inherited primitive/node/
buffer-view caps. Consumers may lower or raise these within the hard
preview ceilings. Every resource must pass package preflight; selected
level must also fit the consumer budget before adapter invocation.
Only one active or in-flight handle per session. Dispose before loading
another level; no implicit texture sharing. The consumer chooses LOD
and fallback (using the manifest metadata or its own reviewed policy);
SDK load accepts an explicit level index, not an automatic distance
controller. The application owns aggregate budget across multiple sessions.

An adapter implements async load({bytes, descriptor, manifest, index,
ownership, signal, maxTextureSize}). Register every acquired resource
immediately using ownership.defer(cleanup). Return a presentation value.
All registered cleanup callbacks run in reverse order on failure,
cancellation, disposal and close, including late results. Cleanup
failure closes the session rather than allowing another resident
allocation. Disposal and close are idempotent. AbortSignal is
cooperative: a trusted adapter/resolver must settle its outstanding
work; SDK cannot interrupt arbitrary application code. A handle is
invalid after disposal. Consumers must not retain or reuse released
presentation or byte references.

## Three.js adapter

```html
<script type="importmap">
{"imports":{"three":"./vendor/three/build/three.module.min.js"}}
</script>
```

```js
import {threeAdapter} from "./sdk/three.js";
const handle = await session.load(0, threeAdapter());
scene.add(handle.value.root); // native coordinates, no preview fitting
// Rigged assets only: handle.value.setPose("hinge-loop", 0.5);
await handle.dispose(); // detaches root and releases owned GPU/bitmap resources
```

Static uses the pinned loader and existing embedded-image ownership
hooks. Rigged uses the existing stored-affine CPU evaluator and dynamic
geometry, including flat shading when authored normals are absent.
No new renderer, GPU skinning claim or native GPU performance claim.

## FPSJS and VANILLAJS integration seams

The consumer remains the simulation and collision authority. Keep
collision/hit regions, transforms, entity IDs and physics state in the
existing engine; use the SDK descriptor only for advisory presentation
and inventory. Attach the returned native root beneath an entity-owned
presentation transform. For a renderer other than Three, supply an
adapter that creates engine-native resources and registers their disposal.
Do not change collision, physics or save/replay state on level replacement.
The original examples/sdk/consumer.js owns fixed-step movement and
collision independent of the package. Its native browser example changes
static/rigged presentation while preserving tick and collision state.
This is an integration reference, not an import or modification of
actual FPSJS/VANILLAJS repositories.

## Portable runtime bundle and offline example

```bash
uv run --no-project python scripts/sdk_bundle.py /tmp/foundry-sdk-core
uv run --no-project python scripts/sdk_bundle.py /tmp/foundry-sdk-three --three
uv run --no-project python scripts/serve.py --port 8000
```

The bundle script copies the explicit runtime closure including sdk/palette.js
and notices, plus an inventory of exact byte hashes and a sealed
inventory payload. No private assets or lab scripts. Serve those files
from the consuming application's own local static host, preserving
relative paths. The example is at /examples/sdk/index.html; it uses
only local modules and original synthetic fixtures, and accepts an
explicitly selected local package/pin. Runtime loading does not need
the bundle or package creation tools.

## Verification and limitations

```bash
bun test ./tests
uv run --no-project python -m unittest discover -s tests -p 'test_*.py' -v
EVIDENCE="$(mktemp -d "$HOME/FOUNDRY-AF007-XXXXXX")"
uv run --no-project --with playwright==1.56.0 \
  python scripts/smoke_sdk.py --evidence "$EVIDENCE"
```

Integrity is not authentication; the pin must come from a trusted
consumer decision. Receipts are not freshly recomputed qualification
and the current package format deliberately stays local-preview-only.
No promotion, rights grants, private asset publication, downstream
repository changes or claims of universal glTF compatibility.

## Local editor palette

For an editor such as Gmakyr, select exactly one local asset package. Obtain its manifest digest independently from the builder or an existing trusted record.

```js
import {inspectPaletteItem} from './sdk/palette.js';
const item = await inspectPaletteItem(await manifestFile.arrayBuffer(),
  resources.map(file => [file.name, file]), expectedManifestSha256);
console.log(item.assetId, item.size, item.levels, item.provenance);
```

The SDK verifies the pin, all referenced bytes, native descriptors and receipt identities and checks default budgets before returning an immutable summary. Centre and full dimensions in metres describe the level-zero bounds in the source frame (bind pose for a rig). Planar assets can have zero thickness. Each detail level reports triangles, bytes and transition distances. These are advisory measurements. The consumer owns placement and collision. No resource bytes, URLs or authority to redistribute are returned. Display provenance as untrusted text and keep it private.

The directory Kavex/GameDev-Resources at f7c89aae1128fe1ab5f5acaec4c1ab76ee87c7c3 highlights the need to check each item's licence. No listing, code or asset was imported. Prices and directory labels establish no rights. Existing SDK packages remain local-preview-only with rights NOT REVIEWED.
