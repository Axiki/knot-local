"""Desktop and CLI entry point."""
import argparse
import json
import sys
from .history import History

def main(argv=None):
    p = argparse.ArgumentParser(prog="knot-local", description="Local voice and text history")
    p.add_argument("--db", help="Alternate database file (for isolated testing)")
    cmd = p.add_subparsers(dest="command")
    a = cmd.add_parser("add", help="Save text")
    a.add_argument("text", nargs="?", help="Omit to read stdin (avoids shell argument exposure)")
    a.add_argument("--kind", choices=["note","clipboard"], default="note")
    s = cmd.add_parser("search")
    s.add_argument("query", nargs="?", default="")
    s.add_argument("--kind", choices=["voice","clipboard","note"])
    e = cmd.add_parser("edit")
    e.add_argument("id", type=int)
    e.add_argument("text", nargs="?")
    d = cmd.add_parser("delete")
    d.add_argument("id", type=int)
    x = cmd.add_parser("export")
    x.add_argument("file")
    t = cmd.add_parser("transcribe", help="Transcribe a local recording")
    t.add_argument("file")
    t.add_argument("--model", required=True, help="Explicit local model folder")
    t.add_argument("--language", choices=["ar","fr","en"], default=None)
    args = p.parse_args(argv)
    if args.command is None:
        from .gui import run
        run(args.db)
        return 0
    # Give pipes and redirected files a portable Unicode encoding, but keep
    # interactive terminals' native encoding and behavior.
    for stream in (sys.stdin, sys.stdout):
        if not stream.isatty() and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    h = History(args.db)
    try:
        if args.command == "add":
            print(h.add(args.kind, args.text if args.text is not None else sys.stdin.read()))
        elif args.command == "search":
            print(json.dumps(h.search(args.query, args.kind), ensure_ascii=False, indent=2))
        elif args.command == "edit":
            h.edit(args.id, args.text if args.text is not None else sys.stdin.read())
        elif args.command == "delete":
            h.delete(args.id)
        elif args.command == "export":
            h.export(args.file)
        elif args.command == "transcribe":
            from .voice import transcribe
            raw = transcribe(args.file, args.model, args.language)
            print(h.add("voice", raw))
    except (ValueError, RuntimeError, OSError, KeyError) as exc:
        print("Error:", exc, file=sys.stderr)
        return 1
    finally:
        h.close()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
