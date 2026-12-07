# Security and local data handling

FOUNDRY is intended for offline local processing. The AF-001 candidate implements a bounded local GLB admission layer which limits malformed references, resource amplification, unsupported extensions and dangerous file handling; it is not a complete file-format validator or a security sandbox for arbitrary hostile content. Use trusted local assets and a maintained browser/Blender installation. Keep automatic script execution disabled when invoking Blender, avoid untrusted plugins and run processing with ordinary user privileges.

Keep original and derived private assets outside the repository and served directory. Use the provided loopback-only server, which serves an explicit allowlist and refuses symlinks/private paths. Do not serve or publish a repository recursively without reviewing its output allowlist. No external requests, automatic uploads or hidden telemetry are permitted by the runtime contract. Ignore rules are a convenience, not a data-loss-prevention boundary.

## Reporting a vulnerability

For sensitive findings, use GitHub's private vulnerability reporting if enabled for this repository, or contact the maintainer privately to arrange disclosure. Do not post exploitable inputs, restricted models, credentials or personal paths in public issues. Ordinary non-sensitive defects may be reported through the repository issue tracker.

Provide the exact affected commit or release, environment, bounded minimal reproduction, expected versus actual result, observed impact and any proposed remediation. Prefer a synthetic fixture rather than a private model. Report suspected resource exhaustion, failed cleanup, path traversal, unsafe subprocess invocation, missing approval enforcement or unintended network requests. Do not claim an affected version is safe merely because it passed unrelated tests.

Supported version and vulnerability handling commitments will be established before the first qualified release.

## AF-009 trust candidate

See [Trust contract](docs/TRUST.md) for adversarial regressions, exact-tree package and evidence verification, supported environments and limitations. The loopback server opens allowlisted regular files through no-follow directory descriptors; catalogue worker stdout is bounded during execution. These controls are not a hostile-filesystem, OS or Blender sandbox. Trust receipts are integrity records, not authenticated attestations or release approval. Full native acceptance and maintainer security review remain required.
