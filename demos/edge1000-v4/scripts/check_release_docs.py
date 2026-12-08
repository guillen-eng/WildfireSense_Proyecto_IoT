"""Read-only static check; does not execute examples or validate scientific truth."""
import ast
import re
from pathlib import Path
from urllib.parse import unquote

root = Path(__file__).resolve().parents[3]
errors = []
links = 0
for path in root.rglob("*.md"):
    if ".git" in path.parts:
        continue
    for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8-sig")):
        if target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        target = unquote(target.split("#", 1)[0])
        if target:
            links += 1
            if not (path.parent / target).exists():
                errors.append(f"{path.relative_to(root)}: {target}")
sources = 0
for path in (root / "demos/edge1000-v4").rglob("*.py"):
    if ".venv" in path.parts:
        continue
    try:
        ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        sources += 1
    except (SyntaxError, UnicodeError) as exc:
        errors.append(str(exc))
print(f"Checked {links} relative Markdown links and {sources} Python sources")
if errors:
    raise SystemExit("\n".join(errors))
