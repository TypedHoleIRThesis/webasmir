#!/usr/bin/env bash
# Build the hand examples with the same image and flags as webasmir/tools/build_fixtures.sh.
# Each <name>.c gives <name>.<level>.{dbg,elf,stripped}.
# Usage: ./build.sh [levels...]                      (default: O0 O1)
#        SRC="two_u32_fields tiny" ./build.sh O1     (default SRC: the cast examples)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
image=type-recovery-bench:ubuntu22.04
levels="${*:-O0 O1}"
src="${SRC:-two_field_cast two_field_cast_noinline two_u32_fields}"
docker run --rm --platform linux/amd64 -v "$here:/work" -w /work -e LEVELS="$levels" -e SRC="$src" "$image" bash -c '
  set -e
  for s in $SRC; do
    for o in $LEVELS; do
      gcc -$o -g -fno-pie -no-pie -fno-stack-protector -fcf-protection=none -o $s.$o.dbg $s.c
      cp $s.$o.dbg $s.$o.elf && strip --strip-debug $s.$o.elf
      cp $s.$o.dbg $s.$o.stripped && strip --strip-all $s.$o.stripped
    done
  done'
ls -la "$here"
