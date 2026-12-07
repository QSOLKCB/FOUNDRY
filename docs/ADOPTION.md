# Downstream adoption — reference only

FOUNDRY is independent of BlackSector and FPSJS. Neither repository is
modified by AF-010. Consumer maintainers must qualify exact assets and
their own integration. A successful SDK render is presentation evidence,
not gameplay or redistribution approval.

## BlackSector

Preserve its existing entity/collision, material, animation and asset
approval contracts. Map a reviewed static prop to the existing
presentation slot, retaining the entity-owned parent transform and
collision envelope. Export the exact FOUNDRY promotion receipt and
selected GLB to a private handoff, check current BlackSector admission
and rights, and pin the SDK manifest independently. Compare actual
visuals in BlackSector's camera/lighting conditions; run its own
collision, hit-region, replay, resource and save/load acceptance.
No automatic asset replacement. Revenant is private, not a bundled
or approved asset.

## FPSJS

Use the renderer-neutral data adapter or a consumer-authored adapter
that registers every acquired resource for cleanup. Keep scene graph,
collision geometry, controller state, simulation tick, replay and
physics unchanged. A Three.js consumer may use the optional pinned
adapter; do not introduce Three into a native renderer solely for
FOUNDRY. Use the native metre frame, material references and advisory
bounds. For LOD, preserve entity identity, enforce the consumer budget
and dispose before replacing presentation. Run its own deterministic
replay and actual render/disposal checks with exact asset identities.

```js
import {openPackage, localResolver, dataAdapter} from "./sdk/runtime.js";
const session = await openPackage(manifestBytes, localResolver(resources), {
  expectedManifestSha256: trustedDigest
});
const handle = await session.load(0, dataAdapter);
// Consumer adapter or engine code owns conversion, collision and simulation.
await handle.dispose();
await session.close();
```

## Evidence boundary

The original SDK consumer at examples/sdk/index.html independently owns
a fixed-step position and collision bounds. AF-010 finish exercises
the actual promoted original grid through the *extracted* distribution,
checks rendered pixels, state/collision invariance and disposal.
This is runnable reference integration evidence, not executed
BlackSector/FPSJS integration. Actual downstream deployment remains
NOT RUN until their maintainers execute and approve their own gates.
