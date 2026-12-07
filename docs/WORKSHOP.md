# AF-008 — ASSET WORKSHOP

Local asset catalogue and bounded batch processing. Linux/POSIX CLI,
standard-library Python, Bun for existing admission. Numerical tasks
use the existing AF-002 requirements and AF-003 worker. Blender is
required only for new optimisation. No additional dependency, service,
account, network access or browser storage. The catalogue is never
served by the laboratory or Pages.

## Create a catalogue and inspect a collection

```bash
cd ~/FOUNDRY
WORK="$(mktemp -d "$HOME/FOUNDRY-WORKSHOP-XXXXXX")"
CATALOGUE="$WORK/catalogue"
uv run --no-project python scripts/catalogue.py init "$CATALOGUE"
uv run --no-project python scripts/catalogue.py profile "$WORK/project.json"
uv run --no-project python scripts/catalogue.py batch-template "$WORK/batch.json" \
  "$HOME/Downloads/models/uxsani-model-2678.glb" \
  "$HOME/Downloads/models/revenant-candidate.pending.glb" \
  --category enemy
uv run --no-project python scripts/catalogue.py create "$CATALOGUE" revenant \
  "$WORK/batch.json" --profile "$WORK/project.json"
uv run --no-project python scripts/catalogue.py run "$CATALOGUE" revenant
uv run --no-project python scripts/catalogue.py search "$CATALOGUE"
uv run --no-project python scripts/catalogue.py audit "$CATALOGUE"
```

The catalogue root must be outside the checkout. Each new job name is a
lower-case slug. A job captures immutable bytes from the explicit input
paths, not recursive directory discovery. Duplicate content is stored
once, while each task retains its separate provenance association.
Even malformed input bytes are retained privately if capture succeeds;
they do not become catalogue entries unless admitted. Failed capture
is a terminal item failure, not a reason to discard other tasks.
No input file is modified, moved or deleted.

## Project and batch schemas

`foundry.catalogue-project.v1` embeds the existing AF-003
optimisation plan and AF-002 equivalence profile, plus an item timeout
from 1 to 1800 seconds. The default requests one target (30,000 triangles,
2048 texture dimension), one repeat and 120-second Blender timeout,
with a 300-second overall item timeout. Edit the project before creating
the job. Existing numerical validators apply to comparison/optimisation
jobs. Inspection-only jobs do not require numerical dependencies; the
unused equivalence profile is not executed. Limits can be tightened.
A job pins the exact project and implementation source hashes;
changed relevant implementation requires a new job.

`foundry.catalogue-batch.v1` example (paths are explicit local files):

```json
{
  "format": "foundry.catalogue-batch.v1",
  "items": [
    {
      "operation": "inspect",
      "kind": "static",
      "source": "/home/owner/models/example.glb",
      "category": "prop",
      "origin": "owner-created model",
      "author": null,
      "licence": null,
      "licenceStatus": "UNKNOWN"
    }
  ]
}
```

Each task has the exact fields above. Categories: prop, machinery,
enemy, elite, landmark, other. Licence status is owner-declared UNKNOWN,
DECLARED or RESTRICTED; DECLARED requires licence text, not rights approval.
Source origin, author and licence are preserved per association.
Operations:

- inspect: static source admission or explicit kind rigged (AF-005 subset).
- compare: static source plus candidate path. Fresh AF-003 assessment,
  including AF-002 numerical checks and project budget. Both assets
  re-admitted; candidate role derived only if all applicable gates pass,
  otherwise rejected.
- optimise: static source, AF-003 bounded sweep. Re-admit and hash
  every retained pending/rejected trial, not only the selected trial.
- register-promotion: static source plus candidate and promotionReceipt
  paths. Import the existing AF-003 promotion record after verifying
  its seal, exact source/candidate identities, nested comparison and
  recorded review statuses. This is historical evidence, not a new
  promotion, fresh qualification or authentication of the reviewer.
  Use AF-003's original reviewed promote operation to actually promote.

For comparison or optimisation, use the same create command and run:

```bash
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/catalogue.py create "$CATALOGUE" comparison "$WORK/compare.json" \
  --profile "$WORK/project.json"
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/catalogue.py run "$CATALOGUE" comparison
```

The CLI is sequential. One external worker process group at a time,
numerical thread caps, per-process and inherited work budgets.
Workers use temporary snapshots, never writable catalogue objects.
The overall item timeout applies to each worker invocation (including
the numerical subprocess); admission of retained trial outputs is
separate and individually bounded. Four sweep trials maximum per item.
A timeout or Ctrl-C kills the active worker process group. Ctrl-C
does not create a successful result for an unfinished item.

## Storage, identities and recovery

Private root contains catalogue.json, lock, objects/ (SHA-256 file names)
and jobs/JOB/job.json plus item-NNN.json. Canonical Python JSON (sorted
keys, compact UTF-8, finite scalars, not RFC 8785), SHA-256 receipt over
the body excluding receiptSha256. Objects are exact immutable bytes;
exclusive publication fsyncs before linking. The job is published last
after capturing inputs; each item record is published only after
evidence and object identity validation. No automatic garbage collection,
overwrite, source deletion or retry of a terminal item.

```bash
uv run --no-project python scripts/catalogue.py run "$CATALOGUE" revenant --max-items 1
# Ctrl-C or the item cap leaves uncommitted items pending.
uv run --no-project python scripts/catalogue.py status "$CATALOGUE" revenant
uv run --no-project python scripts/catalogue.py run "$CATALOGUE" revenant
uv run --no-project python scripts/catalogue.py audit "$CATALOGUE"
```

Resume uses the captured bytes, not original paths. A completed item is
verified and skipped; corrupt terminal records remain untouched and
are counted CORRUPT. Other pending items can proceed. If a job manifest
itself is corrupt or absent, restore it from a trusted backup or create
a new job; never fabricate missing metadata. Audit reports incomplete
jobs, pending items, corrupt references, unexpected/staging files and
unreferenced bytes, without deleting anything. Preserve the entire
catalogue directory in backups. A hard process kill can leave
unreferenced objects or stage files; audit identifies these. The local
filesystem is trusted; seals detect changes, not malicious resealing or
authenticated review. No automatic recovery from hostile filesystem
replacement, hardware failure or lost source copies.

Bounds: 64 tasks/job, 128 jobs, 4096 objects, 8 GiB retained object
payload, 512 MiB captured input per job, 48 MiB per GLB, 4 MiB per
record/receipt, 32 KiB profile. Retained storage and process concurrency
are bounded, not a general OS sandbox or a guarantee on Blender's
temporary disk/RAM usage. Do not use hostile assets with Blender.

## Search and export

```bash
uv run --no-project python scripts/catalogue.py search "$CATALOGUE" \
  --query revenant --category enemy --budget PASS
uv run --no-project python scripts/catalogue.py search "$CATALOGUE" \
  --role rejected --licence RESTRICTED
uv run --no-project python scripts/catalogue.py export "$CATALOGUE" \
  "$WORK/selected" revenant:000:00 revenant:001:00
```

Search by source filename, provenance text, identity, category, licence status, role,
review status and actual project budget result. Entries are sorted by
job name, input index and entry ordinal; default limit 100, maximum
1000; report includes matched count, truncation and corrupt-item issues.
Review status is NOT REVIEWED or RECORDED PROMOTION (HISTORICAL).
Every generated trial carries its own trial ID and receipt link. The
status command reports pending, completed, rejected, failed or corrupt
items with local diagnostic messages and entry IDs.
A rejected derivative is visibly rejected, never a qualified candidate.
A malformed asset or failed worker produces a FAILED item without entries.

Export accepts exact association IDs (not merely content hashes),
re-verifies object/receipt links and writes unique selected payloads,
inspection/operation receipts and original job/item records, with a
sealed manifest. Source identity remains a reference if its source entry
is not selected. Export order is deterministic regardless of selection
order; up to 64 associations / 512 MiB. Incomplete exports lacking a
complete manifest are not valid. Only local-only export is supported;
public scope is rejected before creating output even for historically
promoted records. No automatic redistribution, SDK approval, collision
or consumer changes. Private exports may contain private provenance;
do not upload them or the catalogue to a public repository.

Exit 0 successful operation; 2 completed run with pending, rejected,
failed or corrupt items, or audit/search with reported issues; 1 invalid
operation or metadata; 130 Ctrl-C. No status grants asset qualification.

## Verification

```bash
uv run --no-project python -m unittest discover -s tests -p 'test_catalogue.py' -v
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python -m unittest discover -s tests/af008 -v
EVIDENCE="$HOME/FOUNDRY-AF008-native-$(date +%Y%m%d-%H%M%S)"
uv run --no-project --python 3.13 --with-requirements requirements-af002.txt \
  python scripts/smoke_catalogue.py --evidence "$EVIDENCE"
```

The standard-library suite exercises real filesystem/receipt operations
with injected inspection/numerical worker responses; it is not numerical
or Blender fidelity evidence. The native suite uses original grids and
actual AF-002/003 comparison. The native smoke uses actual Blender and
retains the private catalogue and selected export. The browser is not
needed for this CLI milestone.
