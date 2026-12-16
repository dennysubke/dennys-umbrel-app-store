"""Check the store table and app manifests. Only gallery captions end in a period."""

from pathlib import Path
import re
import sys

import yaml


root = Path(__file__).resolve().parents[2]
rows = {}
errors = []
for number, line in enumerate((root / "README.md").read_text(encoding="utf-8").splitlines(), 1):
    if not re.match(r"^\|\s*\d+\s*\|", line):
        continue
    # The logo URL identifies the app even if its display name or upstream link changes.
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    match = re.search(r"/(denny-[^/]+)/logo\.", cells[1]) if len(cells) >= 4 else None
    if not match:
        errors.append(f"README.md line {number} has no recognizable app ID in the logo URL")
        continue
    app = match[1]
    if app in rows:
        errors.append(f"README.md lists {app} more than once")
    rows[app] = cells[3]

manifests = sorted(root.glob("denny-*/umbrel-app.yml"))
if not manifests:
    sys.exit("No app manifests found")

for path in manifests:
    app = path.parent.name
    tagline = yaml.safe_load(path.read_text(encoding="utf-8")).get("tagline")
    if not isinstance(tagline, str) or not re.fullmatch(r"An? \S.*", tagline):
        errors.append(f"{app} needs a tagline starting with 'A ' or 'An '")
    elif tagline != tagline.rstrip() or tagline.endswith("."):
        errors.append(f"{app} has a trailing space or period in its tagline")
    if app not in rows:
        errors.append(f"README.md is missing {app}")
    elif rows.pop(app) != tagline:
        errors.append(f"{app} has different taglines in README.md and umbrel-app.yml")

for app in rows:
    errors.append(f"README.md lists {app} without a manifest")
if errors:
    sys.exit("\n".join(errors))
print(f"Verified matching taglines for {len(manifests)} apps")
