#!/usr/bin/env bash
# Usage: bash replay-opensandbox.sh /path/to/OpenSandbox
# Requires Git, uv, tar and Python 3.12. Leaves the input checkout unchanged.
set -euo pipefail
repo=$(git -C "${1:?Pass an OpenSandbox checkout with both merges and their parents}" rev-parse --show-toplevel)
here=$(cd "$(dirname "$0")" && pwd)
out=$(mktemp -d)
echo "Sources and logs: $out"
for pr in 3726 3730; do
  if [[ $pr == 3726 ]]; then
    merge=10daf76c68c7655af08bbac5f97d3817604a364d
    suite=tests/test_snapshot_service.py
    cases='write_is_locked or repeat_runtime_delete'
  else
    merge=32b7f878f360f64f4e334bcc6eb4a788810067c6
    suite=tests/test_module_imports.py
    cases='repositories.snapshots'
  fi
  for version in before merged; do
    ref=$merge
    if [[ $version == before ]]; then ref="$merge^1"; fi
    dest="$out/$pr-$version"
    mkdir "$dest"
    git -C "$repo" archive "$ref" server | tar -x -C "$dest"
    cd "$dest/server"
    git -C "$repo" show "$merge:server/$suite" > "$suite"
    uv sync --all-groups --frozen --python 3.12
    status=0
    .venv/bin/python -m pytest -o addopts='' -q "$suite" -k "$cases" --tb=short > ../pytest.log 2>&1 || status=$?
    echo "$pr $version"
    tail -n 4 ../pytest.log
    if [[ $version == before ]]; then
      [[ $status == 1 ]] && grep -q '3 failed' ../pytest.log || exit 1
    else
      [[ $status == 0 ]] && grep -q '3 passed' ../pytest.log || exit 1
    fi
    if [[ $pr == 3726 ]]; then
      cp "$here/snapshot_trace.py" tests/test_snapshot_trace.py
      .venv/bin/python -m pytest -o addopts='' -q -s tests/test_snapshot_trace.py > ../trace.log 2>&1
      grep -E '^(scan=|control=)' ../trace.log
    fi
  done
done
.venv/bin/python -m pytest -o addopts='' -q tests/test_module_imports.py tests/test_snapshot_service.py --tb=short
