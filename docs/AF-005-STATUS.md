# AF-005 — implementation candidate

Baseline 4040e66fc5af99368dd67443b62147a679e0b99a, tree
8dd23de9a503ce69a8d300bedfc9232f3556ce9d. AF-004 PR #5 merged.
No push workflow run was returned at baseline query time. Owner previously
reported 58 native regression tests and both corrected browser smokes;
private Revenant static comparison evidence is not animation qualification.

Implemented selected rigid skeleton GLB admission, explicit authoring JSON,
local inspect/roundtrip/compare, deterministic CPU skinning and sampled
pose metrics, advisory mapping/envelopes and an offline playback page.
Native Bun and browser acceptance gates added to existing CI. Static
admission, numerical and promotion paths, CSP and vendor files unchanged.

Outstanding: native Bun suite, native CLI, Chromium playback and disposal
on exact candidate head; Blender import/export qualification, native GPU
timings, private animated asset benchmark and owner reviews NOT RUN.
First subset does not support arbitrary Blender exports, textures, scaled
joints, morphs or different topology. No automatic rigging or animation
promotion. See [contract](ARMATURE.md).
