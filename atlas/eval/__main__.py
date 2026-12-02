"""python -m atlas.eval build-w2 | build-w4 | manifest | verify | priority-sheet   (no network, $0)"""

from __future__ import annotations

import json
import sys

from atlas.eval import suites


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if cmd == "build-w2":
        out = suites.build_w2()
    elif cmd == "build-w4":
        out = suites.build_w4()
    elif cmd == "manifest":
        out = suites.write_manifest()
    elif cmd == "verify":
        probs = suites.verify()
        out = probs or "OK"
        if probs:
            print(json.dumps(out, indent=1))
            raise SystemExit(1)
    elif cmd == "priority-sheet":
        out = str(suites.priority_sheet())
    else:
        raise SystemExit(__doc__)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
