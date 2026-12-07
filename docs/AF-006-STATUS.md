# AF-006 — implementation candidate

Baseline fe12a5ed9b87df734a6f9b5a0f3ed3f2fdf881bd, tree
21ce2942cd8978ede7757fff89dd1a37e9fecb17; AF-005 PR #6 merged.
Pages run 47916296653 succeeded; verification 47916299534 startup_failure.
Owner-supplied native AF-005 logs identify earlier v2 head
93b826f0841bae1eb311097971c73efb8851398a: 41/41 Bun tests,
257 assertions, 20 vendor/provenance files verified, Chromium 141.0.7390.37
with six zero-residency disposal cycles, no errors/external requests.
This is historical native evidence, not exact merged v5 qualification.

Implemented static generation using the existing bounded Blender worker,
fresh original/adjacent AF-002 checks, strict monotone budgets, local
integrity-checked manifest, distance hysteresis and frame dwell, one
resident model with LOD0 fallback, measured fixed-camera transition
readback and local report. Added Python regression groups using actual
AF-002 comparisons and a test-double transformation worker, Bun policy
tests and native Chromium smoke with original synthetic indexed grids.

Native Bun, Python numerical/CLI and Chromium tests are pending exact-head
execution in the authoring environment; Blender generation and native GPU
timings NOT RUN. No private asset benchmark or owner visual review.
Static preview candidate only, no animated LODs or family promotion.
See [contract](LOD.md).

Additional acceptance gates cover adjacent-only failure, the real Blender
family generation path, browser manifest/asset rejection and injected
read-failure fallback. These are added tests, not executed native results.

## Executed isolated checks

At 7b5d80c4a46dd861f7a023f1e70735f61d264c1c, all five committed LOD policy
regression groups passed (113 assertions) in isolated V8 with module,
UTF-8, SHA-256 and assertion adapters. The SHA-256 adapter was checked
against the known SHA-256 of "abc". The LOD UI compiled with module imports
removed. This is not native Bun, Python/AF-002, Chromium or Blender
execution. Local container has Node 22.16.0 but no Bun or Blender, and
GitHub DNS resolution failed. The following commit retains the tested
policy and test bodies unchanged, binds exported camera settings to the
actual last render, and retains the synthetic smoke family for review.
