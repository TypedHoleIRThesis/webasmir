#!/usr/bin/env bash
# Print the view (or the lifted IR) of a stripped hand example.
# Usage: ./view.sh <name> [level] [function]        e.g. ./view.sh two_u32_fields O1 sub_40110e
#        MODE=ir ./view.sh <name> [level]           lifted IR before unification
#        MODE=premises ./view.sh <name> [level]     lifted IR with every premise
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
name="$1"; level="${2:-O0}"; fn="${3:-}"
bin="$here/$name.$level.stripped"
asmwebir="$here/../.venv/bin/asmwebir"
case "${MODE:-view}" in
  view)     "$asmwebir" view "$bin" $fn 2>/dev/null ;;
  ir)       "$asmwebir" ir "$bin" $fn 2>/dev/null ;;
  premises) "$asmwebir" ir "$bin" $fn --premises 2>/dev/null ;;
  *) echo "MODE must be view, ir or premises" >&2; exit 2 ;;
esac
