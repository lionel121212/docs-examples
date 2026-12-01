"""Append a lesson to the blender skill's journal (references/lessons.md).

Usage:
    python3 add_lesson.py --project NAME --domain DOMAIN \\
        --symptom "what you saw" --cause "why it happened" --fix "what fixed it" \\
        --evidence "how you know (numbers, a test, a render)" \\
        [--status candidate|promoted|project] [--promoted-to "SKILL.md mistakes table"]

    python3 add_lesson.py --list            # show all entries, newest last
    python3 add_lesson.py --candidates      # show entries still waiting for promotion

Plain Python 3, no Blender needed. Every field is required except --status (default
candidate) and --promoted-to (required when status is promoted).
"""
import argparse
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JOURNAL = os.path.join(HERE, "..", "references", "lessons.md")
DOMAINS = ["general", "vehicles", "products", "architecture", "organic", "animation",
           "environments", "effects", "materials", "lighting", "rendering", "gui", "api"]


def entries():
    text = open(JOURNAL, encoding="utf-8").read()
    return re.findall(r"^### (.+?)\n(.*?)(?=^### |\Z)", text, flags=re.S | re.M)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--project")
    ap.add_argument("--domain", choices=DOMAINS)
    ap.add_argument("--symptom")
    ap.add_argument("--cause")
    ap.add_argument("--fix")
    ap.add_argument("--evidence")
    ap.add_argument("--status", default="candidate", choices=["candidate", "promoted", "project"])
    ap.add_argument("--promoted-to", dest="promoted_to")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--candidates", action="store_true")
    a = ap.parse_args()

    if a.list or a.candidates:
        found = entries()
        for title, body in found:
            if a.candidates and "status: candidate" not in body:
                continue
            print("###", title)
            print(body.strip(), "\n")
        if not found:
            print("(no entries yet)")
        return

    missing = [k for k in ("project", "domain", "symptom", "cause", "fix", "evidence")
               if not getattr(a, k)]
    if missing:
        sys.exit(f"add_lesson: missing --{', --'.join(missing)}")
    if a.status == "promoted" and not a.promoted_to:
        sys.exit("add_lesson: --status promoted needs --promoted-to (where it now lives)")

    date = datetime.date.today().isoformat()
    lines = [
        f"\n### {date} | {a.project} | {a.domain} | {a.symptom[:70]}",
        f"- symptom: {a.symptom}",
        f"- cause: {a.cause}",
        f"- fix: {a.fix}",
        f"- evidence: {a.evidence}",
        f"- status: {a.status}" + (f" (promoted to: {a.promoted_to})" if a.promoted_to else ""),
        "",
    ]
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"add_lesson: recorded in {os.path.relpath(JOURNAL)}")


if __name__ == "__main__":
    main()
