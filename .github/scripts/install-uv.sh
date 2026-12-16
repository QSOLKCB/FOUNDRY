#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
test "$RUNNER_OS/$RUNNER_ARCH" = Linux/X64
test "$(bun --version)" = 1.2.14
tools="$(mktemp -d "$RUNNER_TEMP/foundry-tools.XXXXXXXX")"
cd "$tools"
curl --fail --silent --show-error --location --retry 3 --max-time 90 \
  --output uv.tar.gz https://github.com/astral-sh/uv/releases/download/0.8.22/uv-x86_64-unknown-linux-gnu.tar.gz
echo '741ff1f5742c5a4a25d2f829e8395355e43f7a5ae2ebc6368e9ae2df0efb69cf  uv.tar.gz' | sha256sum --check -
tar -xzf uv.tar.gz --strip-components=1 uv-x86_64-unknown-linux-gnu/uv
"$tools/uv" --version | grep -E '^uv 0[.]8[.]22( |$)'
echo "$tools" >> "$GITHUB_PATH"
