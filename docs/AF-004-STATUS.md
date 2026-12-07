# AF-004 — implementation status

Baseline main: 0ac93c5c2d8f6efa062a8994110e380a47a25d4a; tree:
b0b6e29143223482c4509d95c270abd2c43bda24. AF-003 PR #4 merged. Baseline
Pages run 47899307833 succeeded; verification run 47899310827 startup_failure.

Implemented: separate synchronized comparison page, common raw union
display transform, conservative dual-residency admission and sequential
fallback, diagnostic modes/bounds/pivots, AF-002 exact sample/mask export,
local integrity and pair checking, labelled screenshots and machine-readable
reports. The single-model inspector and existing promotion mechanism remain
unchanged. Added deterministic helper and numerical-observation regressions
and native Chromium smoke for actual selected identities, known bad geometry,
measurement mismatch, screenshot hash and repeated disposal.

Acceptance status at publication of the implementation candidate:

| Gate | Disposition |
| --- | --- |
| Native Bun unit suite | NOT RUN — native Bun unavailable in authoring environment |
| Numerical observation regression and CLI | NOT RUN in authoring environment |
| Native Chromium selected pair/render/overlays/export | NOT RUN in authoring environment |
| Native repeated load/replace/dispose | NOT RUN in authoring environment |
| Private Revenant comparison | NOT RUN — private binaries unavailable |
| Native GPU/device memory and performance | NOT RUN |
| Maintainer visual/intended-use/rights | NOT RUN — owner disposition required |

The GitHub connector permits exact repository reads and writes but the
local container cannot resolve github.com. Isolated V8 compilation of the five browser JS modules at commit
1101198513241bcac86ff1158a522bef0b05e951 and three helper test groups
(18 assertions, minimal assertion/UTF-8 adapters) passed. This is not native
Bun, Chromium, or numerical qualification. No native execution or CI PASS
is asserted. Use the exact PR head for qualification. No release or
deployment is requested; Pages packaging continues to use the static
allowlist. See [laboratory contract](LABORATORY.md).

## Owner-operated validation of initial PR head

Owner terminal output identifies commit 4e42403e42794ace59d1176da00be136fc17e39b, tree
a1b015bb703cb01e17218755f36808f953f2b0be, Bun 1.4.5. Native Bun: 31/31
(172 assertions); server security: 2/2; AF-002: 15/15; AF-003: 10/10.
Vendor verification: five vendor and fifteen extracted/adapted files.

The AF-004 browser smoke reached the wrong-pair test after passing its
earlier numerical, rendering, silhouette, screenshot and tampered-bundle
assertions. Playwright failed on a bare expression in wait_for_function
at line 144 because CSP forbids eval. Corrected both remaining bare
predicates in AF-004 and six in the inherited AF-001 smoke; CSP unchanged.
Full browser acceptance and disposal cycles require a rerun. Playwright
1.56.0's installer rejected Ubuntu 26.04, but the browser smoke launched
using an existing browser installation. Browser version not captured.

Owner-supplied local comparison report also confirms automatic sequential
fallback on the exact private benchmark pair: combined decoded and
texture-instance pixels exceeded their shared caps. No numerical bundle
was loaded in that report; numerical and visual review remain NOT RUN.
No private report, screenshot or model committed.

These are owner-operated observations of the initial head, not execution
of the corrective commit. Native regression and browser reruns required.
