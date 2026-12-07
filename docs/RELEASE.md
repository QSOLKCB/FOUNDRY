# AF-010 — release candidate acceptance

The version is staged as 1.0.0 in package.json and SDK library
metadata. No tag or publication is made by these tools. Use the final
merged main commit intended for the immutable tag. A merge commit with
the same tree but different HEAD needs fresh exact-head evidence.

## 1. Fresh Trust and standalone archive

```bash
cd ~/FOUNDRY
git switch main && git pull --ff-only origin main
git rev-parse HEAD HEAD^{tree}
WORK="$(mktemp -d "$HOME/FOUNDRY-V1-XXXXXX")"
uv run --offline --no-project --python 3.13 \
  --with-requirements requirements-af002.txt --with playwright==1.56.0 \
  python scripts/trust.py run "$WORK/trust" --mode full --cycles 1000
uv run --offline --no-project python scripts/release.py build "$WORK/foundry-1.0.0.zip"
```

Record the exact trust receipt and archive SHA-256 printed by those
commands. The archive is an uncompressed deterministic ZIP: sorted
regular files, fixed timestamps/modes, explicit source policy, sealed
distribution.json and exact Git head/tree. Verify before extracting.
Only code, docs, licences, tests and original fixture generators are
included. No model binaries, private catalogue, job receipts, Git
metadata, historical docs/evidence payloads or dependency binaries.
Offline use requires previously provisioned local tooling. The source
checkout remains the location for Git-bound Trust/release operations.

```bash
ARCHIVE_PIN="$(sha256sum "$WORK/foundry-1.0.0.zip" | cut -d' ' -f1)"
uv run --offline --no-project python scripts/release.py verify "$WORK/foundry-1.0.0.zip" --sha256 "$ARCHIVE_PIN"
```

For an independent native detached-distribution smoke (no promotion):

```bash
uv run --offline --no-project --with playwright==1.56.0 \
  python scripts/smoke_distribution.py --evidence "$WORK/distribution-smoke"
```

This builds two archives from the same exact tree, compares the bytes,
extracts one, verifies vendor/provenance, generates and inspects an
original tetrahedron and renders its local SDK package through the
extracted browser application. It cannot substitute for step 3.

This pin is taken from your own trusted local build. A distributed
archive must be checked against an independently trusted digest.
To test extraction separately use release.py unpack ARCHIVE NEW-DIR
--sha256 PIN. No existing output is overwritten.

## 2. Prepare the original fixture lifecycle

```bash
uv run --offline --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/release.py prepare "$WORK/prepared"
```

The command generates the original AF-003 32x32 grid, inspects it,
runs the bounded Blender sweep at a predeclared 512-triangle target,
requires mandatory numerical PASS and actual reduction, and writes
an independent AF-004 measurement bundle. Record prepared.json's
receiptSha256. The selected candidate is in prepared/sweep/pending/.
Read prepared.json for the exact selected path and both asset hashes.

Serve the checkout locally (scripts/serve.py), open the comparison
laboratory at /foundry/compare.html and load source.glb, the selected
candidate and measurements.json. Inspect actual geometry, normals,
seams, material/lighting and relevant use. No automatic visual PASS.
Edit prepared/asset-review.json only after doing that review. Fill
reviewer, visual and intendedUse evidence/status and redistribution
evidence/status per docs/OPTIMISATION.md. Keep scope local-only for
this demonstration. Leave NOT RUN or FAIL if a gate is not satisfied;
finish will refuse promotion. Original fixtures do not bypass review.

## 3. Finish the demonstrated lifecycle

```bash
PREP_PIN="$(uv run --offline --no-project python -c 'import json,sys;print(json.load(open(sys.argv[1]))["receiptSha256"])' "$WORK/prepared/prepared.json")"
uv run --offline --no-project --python 3.13 \
  --with-requirements requirements-af002.txt --with playwright==1.56.0 \
  python scripts/release.py finish "$WORK/prepared" "$WORK/foundry-1.0.0.zip" "$WORK/completed" \
  --prepared-sha256 "$PREP_PIN" --archive-sha256 "$ARCHIVE_PIN"
```

This invokes AF-003 promotion, which recomputes all numerical and
budget checks. Then it verifies/extracts the archive, executes the
distributed vendor verifier and inspector, packages the actual
promoted bytes and receipt through the distributed SDK CLI, and opens
the distributed browser consumer with the exact manifest pin. It
requires real rendered pixels and draw counts, unchanged independent
consumer simulation/collision state, zero geometry/texture residency
after disposal and no errors/external requests. The lifecycle receipt
binds source, candidate, promotion, archive, manifest and browser
receipt digests. This is original-fixture local-only evidence; actual
downstream adoption and native GPU timing remain NOT RUN.

## 4. Maintainer release review

```bash
TRUST_PIN="$(uv run --offline --no-project python -c 'import json,sys;print(json.load(open(sys.argv[1]))["receiptSha256"])' "$WORK/trust/evidence.json")"
LIFE_PIN="$(uv run --offline --no-project python -c 'import json,sys;print(json.load(open(sys.argv[1]))["receiptSha256"])' "$WORK/completed/lifecycle.json")"
uv run --offline --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/release.py review-template "$WORK" \
  --trust-sha256 "$TRUST_PIN" --archive-sha256 "$ARCHIVE_PIN" \
  --prepared-sha256 "$PREP_PIN" --lifecycle-sha256 "$LIFE_PIN"
```

The dossier independently verifies the full exact-head 1000-cycle
Trust bundle, current source inventory, exact archive and retained
distributed code, prepared pair, promotion, SDK resources and browser
receipt. It starts every maintainer gate NOT RUN. Review the actual
results, documents/licences, rendered fixture, intended-use scope,
resource evidence, reproducibility, security boundaries and package.
Edit release-review.json only with actual observations. Require all
eight gates PASS, substantive evidence, maintainer identity and exact
decision APPROVE EXACT TAG AND RELEASE. If any required review cannot
be made, keep the release blocked. A local declaration is not a
cryptographic signature or third-party security/rights certification.

```bash
uv run --offline --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/release.py approve "$WORK" \
  --trust-sha256 "$TRUST_PIN" --archive-sha256 "$ARCHIVE_PIN" \
  --prepared-sha256 "$PREP_PIN" --lifecycle-sha256 "$LIFE_PIN"
```

The approval command re-verifies the dossier, binds the complete
review, and exclusively creates release-approval.json. It does not
tag, push, deploy or publish. The maintainer separately decides to
create the immutable v1.0.0 tag at the approved exact commit and
publish the release archive/checksum and public-safe release notes.
Do not upload private review notes or private asset evidence. If
anything changes after approval, rerun on the new exact identity.
