"""JARVIS desktop entry point and explicit command-line controls."""

import sys, json, argparse
from pathlib import Path
from core.session import Session


def run():
    parser = argparse.ArgumentParser(description="JARVIS concept studio")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--brief", type=Path, help="Load a project JSON in metres")
    parser.add_argument("--command", help="Offline brief edit or compare")
    parser.add_argument(
        "--staad", nargs="*", type=int, help="Read active model. Optional NODE MEMBER CASE"
    )
    parser.add_argument("--analyze", action="store_true", help="Confirm a fresh staged STAAD run")
    parser.add_argument("--export", choices=["A", "B"], help="Review then confirm interactively")
    parser.add_argument("--costs", type=Path)
    args = parser.parse_args()
    if args.status:
        from controllers.status import status

        print(json.dumps(status(), indent=2))
        return
    if len(sys.argv) == 1:
        from PySide6.QtWidgets import QApplication
        from dashboard.window import Window

        app = QApplication(sys.argv)
        win = Window()
        area = app.primaryScreen().availableGeometry()
        win.resize(min(1320, area.width() - 30), min(860, area.height() - 54))
        win.show()
        return app.exec()
    session = Session()
    try:
        if args.analyze:
            from staad.controller import connect, analyze

            def authorize(path, digest):
                print(path, digest)
                return (
                    input(
                        "Confirm no unsaved edits and an engineer-reviewed deck. Type RUN ANALYSIS > "
                    )
                    == "RUN ANALYSIS"
                )

            print("STAAD return code", analyze(connect(), session.store, authorize))
            print("Check the full STAAD log. No safety conclusion.")
            return
        if args.staad is not None:
            from staad.controller import export

            print(export(session.store, args.staad or None))
            return
        if args.brief:
            session.replace(json.loads(args.brief.read_text(encoding="utf-8-sig")))
        if args.command:
            session.command(args.command)
        print(json.dumps(session.brief, indent=2))
        print(session.preview())
        if args.export:
            costs = json.loads(args.costs.read_text(encoding="utf-8-sig")) if args.costs else None

            def confirm(plan):
                for level in plan["levels"]:
                    print("Level", level["index"])
                    for r in level["rooms"]:
                        print(r["name"], round(r["w"], 2), "x", round(r["d"], 2), "m")
                return (
                    input(
                        "Concept only. Type APPROVE " + args.export + " to create a new package > "
                    )
                    == "APPROVE " + args.export
                )

            print(session.output("AB".index(args.export), confirm, costs))
    except Exception as e:
        session.store.record("error", message=str(e))
        print("JARVIS:", e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(run())
