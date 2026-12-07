# Qualification and evidence contract

This document supplements ROADMAP.md; schema implementations and numerical thresholds are deferred to their designated milestones. No asset or package is approved by the existence of this document.

## Independent checks

| Check | Evidence required |
| --- | --- |
| Identity and structure | Actual source/candidate SHA-256, bounded parse and supported subset |
| Budget | Actual geometry, file, primitive, material, texture and residency accounting against versioned profile |
| Numerical equivalence | Common reference frame, algorithm version, deterministic seed/sample count, explicit metric thresholds and individual outcomes |
| Visual fidelity | Maintainer's inspection at declared camera/lighting/scale; report exact source/candidate hashes, observations and disposition |
| Intended-use suitability | Declared use and envelope, material/animation requirements, downstream-specific acceptance where relevant |
| Redistribution | Rights and attribution evidence for exact asset and proposed export; author/source, terms and reviewer |
| Release | Exact commit/tree, toolchain, package digest, applicable gates and maintainer approval |

For each check use PASS, FAIL, NOT RUN or NOT APPLICABLE, with an explanation. NOT APPLICABLE is justified by the selected profile, never an escape from required measurements. A mandatory failure or missing test blocks the applicable technical qualification. Rights are separate: a technically qualified model may remain local-only.

## Lifecycle and promotion

1. Register an immutable input by SHA-256.
2. Admit structure; identify limitations and resource requirements.
3. Generate a new pending candidate and receipt; verify source unchanged and actual output budgets. Never overwrite a prior candidate.
4. Measure preservation with thresholds declared before evaluation.
5. Record explicit owner visual and intended-use disposition for both hashes and relevant profile.
6. Review redistribution rights independently.
7. Promote only for the declared use and rights scope, through a reviewed operation which revalidates all identities and evidence. Preserve the original and the candidate receipt.

AF-003 provides an explicit local promotion workflow, documented in [OPTIMISATION.md](OPTIMISATION.md). Optimised outputs remain pending or rejected until the complete numerical and reviewed promotion contract is satisfied. Do not manually relabel an unreviewed candidate as qualified. Qualification receipts bind the exact bytes, profile/schema/algorithm versions, evidence and reviewer. Changes invalidate affected decisions; old receipts remain historical records rather than transferable approvals.

## Numerical correctness

Use analytic fixtures, known transformations, missing surfaces, reversed normals, UV defects and degeneracy. Compare accelerated methods to an independent brute-force oracle. Area-weighted sampling, bidirectional nearest-triangle distances, percentile reporting and silhouette IoU require declared resolution, sample counts, seed, units, transforms and uncertainty. Sampled maxima are not guaranteed Hausdorff bounds. Independently normalizing both meshes can conceal errors: evaluate the declared common transform and separately report preview fitting. Texture-only metrics do not prove rendered shading agreement.

## Receipt requirements

Versioned machine-readable records should include source and candidate digest/byte length, origin and rights status, tool/dependency versions, transformation options, comparison profile and thresholds, measured values and per-check status, environment, exact tested commit/tree and package where relevant, reviewer and disposition. Canonical serialization for hashing must be documented and tested before implementation; avoid self-referential package manifests. Redact private paths and user details from public receipts. Record historical observations separately from freshly executed measurements.

## Evidence taxonomy

Native browser, native CLI, synthetic fixtures, independent numerical experiments, isolated source harnesses and user-operated tests provide different evidence. Report each with scope and limitations. A missing private benchmark is NOT RUN, not a skipped success. Do not turn budget compliance into visual PASS. Do not treat headless GPU evidence as native hardware performance.
