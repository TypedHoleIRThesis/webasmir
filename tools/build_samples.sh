#!/usr/bin/env bash
# Build the 20 type-recovery sample programs (tests/fixtures/samples) at O0-O2,
# with the same pinned GCC and the same strip ladder as tools/build_fixtures.sh:
#   <name>.dbg       -g, symbols + DWARF (ground truth)
#   <name>.elf       - symbols, no DWARF
#   <name>.stripped  - strip --strip-all, the test target
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
samples="$here/tests/fixtures/samples"
dockerfile="$here/../llm-decompile-test/benchmark/Dockerfile"
image=type-recovery-bench:ubuntu22.04
docker image inspect "$image" >/dev/null 2>&1 || \
  docker build --platform linux/amd64 -t "$image" -f "$dockerfile" "$(dirname "$dockerfile")"
docker run --rm --platform linux/amd64 -v "$samples:/work" "$image" bash -c '
  set -e
  cd /work
  for o in O0 O1 O2; do
    mkdir -p bin/$o
    for src in [0-9][0-9]_*.c; do
      name=${src%.c}
      gcc -$o -g -fno-pie -no-pie -fno-stack-protector -fcf-protection=none -o bin/$o/$name.dbg "$src"
      cp bin/$o/$name.dbg bin/$o/$name.elf && strip --strip-debug bin/$o/$name.elf
      cp bin/$o/$name.dbg bin/$o/$name.stripped && strip --strip-all bin/$o/$name.stripped
    done
  done
  gcc --version | head -1 > /work/toolchain.txt'
ls -l "$samples/bin"/*/*.stripped | wc -l
