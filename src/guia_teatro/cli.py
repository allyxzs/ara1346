"""CLI of ARA 1346 Theatre Guide (Guia de Teatro).

  bin/ara1346 demo [--json] [--lang en|pt|es]
  bin/ara1346 guide exemplo/roteiro.json [--json] [--lang en|pt|es]
  bin/ara1346 grafico [file.svg]
  bin/ara1346 serve
  bin/ara1346 --version
"""
import argparse
import json
import sys

from . import __version__
from .core import GuideError, chart_svg, demo, guide_input, report
from .server import serve


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("--version", "version"):
        print(f"ara1346 {__version__}")
        return 0
    ap = argparse.ArgumentParser(prog="ara1346", description="ARA 1346 Theatre Guide — local theatre itineraries.")
    ap.add_argument("cmd", nargs="?", default="demo",
                    choices=["demo", "guide", "grafico", "serve"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--lang", default="en", choices=["en", "pt", "es"])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "demo":
            result = demo()
            print(json.dumps(result, ensure_ascii=False, indent=2) if a.json
                  else report(result, a.lang), end="" if not a.json else "\n")
        elif a.cmd == "guide":
            if not a.arg:
                print("usage: ara1346 guide exemplo/roteiro.json", file=sys.stderr)
                return 2
            with open(a.arg, encoding="utf-8") as fh:
                result = guide_input(json.load(fh))
            print(json.dumps(result, ensure_ascii=False, indent=2) if a.json
                  else report(result, a.lang), end="" if not a.json else "\n")
        elif a.cmd == "grafico":
            if a.arg:
                with open(a.arg, "w", encoding="utf-8") as fh:
                    fh.write(chart_svg())
                print("wrote", a.arg)
            else:
                sys.stdout.write(chart_svg())
        elif a.cmd == "serve":
            serve()
    except (GuideError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
