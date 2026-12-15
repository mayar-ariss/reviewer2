#!/usr/bin/env python3
"""Repository checks run by CI: manifests, eval files, rule paths, the index and the compact rules."""
import json, pathlib, re, subprocess, sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
errors = []

for path in (ROOT / ".claude-plugin").glob("*.json"):
    try:
        json.loads(path.read_text())
    except ValueError as e:
        errors.append(f"{path.name}: invalid JSON ({e})")

for case in sorted(p for p in (ROOT / "evals").iterdir() if p.is_dir()):
    for name in ("case.yaml", "prompt.md"):
        if not (case / name).exists():
            errors.append(f"{case.name}: missing {name}")
    yaml.safe_load((case / "case.yaml").read_text())
    for grader in sorted((case / "graders").glob("*.md")):
        meta = yaml.safe_load(grader.read_text().split("---")[1])
        if meta.get("type") == "regex":
            re.compile(meta["pattern"])

# Every rules file that SKILL.md, AGENTS.md or the README names must exist.
for doc in ("SKILL.md", "AGENTS.md", "README.md"):
    for ref in sorted(set(re.findall(r"rules/[a-z-]+\.md", (ROOT / doc).read_text()))):
        if not (ROOT / ref).exists():
            errors.append(f"{doc} names {ref}, which does not exist")

# rules/index.md must match what build_index.py generates from the rule headings.
index = ROOT / "rules/index.md"
before = index.read_text()
subprocess.run([sys.executable, str(ROOT / "scripts/build_index.py")], cwd=ROOT, check=True)
after = index.read_text()
if after != before:
    index.write_text(before)
    errors.append("rules/index.md is out of date: run python3 scripts/build_index.py")

agents = (ROOT / "AGENTS.md").read_text()
cursor = (ROOT / ".cursor/rules/reviewer2.mdc").read_text().split("---\n", 2)[2].lstrip("\n")
if agents != cursor:
    errors.append(".cursor/rules/reviewer2.mdc has drifted from AGENTS.md")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print("all checks passed")
