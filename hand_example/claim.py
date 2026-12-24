"""Apply claims to a stripped hand example and print the results and the views.

Usage (from webasmir/):
    .venv/bin/python hand_example/claim.py two_u32_fields.O1 \
        "declare struct Pair { 0: key: u64; 8: lo: u32; 12: hi: u32 } size 16" "?T1 = Pair"

Check the hole number of the struct pointer with ./view.sh first: it depends on the binary.
"""

import contextlib
import io
import sys
from pathlib import Path

from asmwebir.session import Session


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        sys.exit(__doc__)
    binary = Path(__file__).parent / f"{argv[1]}.stripped"
    with contextlib.redirect_stderr(io.StringIO()):  # the lifter dumps premises on stderr
        s = Session(str(binary))
        for c in argv[2:]:
            print(">", c)
            print(s.claim(c, "hand example"))
        print()
        for f in s.ks.prog.functions:
            print(s.view(f))


if __name__ == "__main__":
    main(sys.argv)
