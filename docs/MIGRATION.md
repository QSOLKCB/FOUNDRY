# Migration to FOUNDRY v1.0.0

1. Preserve existing local asset and catalogue directories, source
   hashes, profiles, receipts and the original tool revision. Do not
   overwrite them during migration.
2. AF-002 algorithm v2 supersedes v1; recompute static numerical
   comparisons, measurement bundles, sweeps, LODs and affected promotion
   evidence under the current implementation. AF-005 v5 remains the
   stored-affine skeletal evaluator.
3. SDK v1 packages keep the wire version and legacy sdkMajor 0. Their
   exact pinned manifests may be reopened only if current byte admission,
   descriptors and budgets agree. Rebuild if a descriptor changes;
   do not rewrite the original manifest or claim transferred approval.
4. Catalogue terminal records remain historical evidence. Pending work
   is implementation-pinned; if relevant code differs, create a new
   job rather than bypassing the pin. Never delete originals to migrate.
5. The distribution manifest records the exact commit/tree and archive
   bytes. A different merge commit requires a new exact-head dossier,
   even with identical tree. Historical Trust receipts cannot approve
   a changed release candidate.
6. Public package is the allowlisted static application; the standalone
   ZIP additionally contains local CLI/SDK source, reference docs,
   tests and fixture generators. Historical benchmark receipt files
   under docs/evidence are retained in the source repository, not
   distributed in the ZIP. Their documentation links are historical
   references; no private model binary is included.

No automatic tag or downstream modification is part of migration.
