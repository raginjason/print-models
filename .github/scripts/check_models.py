"""Checks every project folder and model file in the repo.

Run from the repo root:  python .github/scripts/check_models.py

- Every top-level project folder has a README.md, a print/ folder with at
  least one STL or 3MF, and a link from the top README.
- Every STL and 3MF loads, every body in it is closed (watertight) with
  consistent normals and a positive volume, and the file fits the print bed.
- Every part in a project's print/ folder passes the FDM printability checks
  in printability.py (the rules in AGENTS.md): walls under one 0.4 mm line
  fail; thin walls, steep overhangs, long bridges and a small or missing flat
  face on the bed are warnings. When print/ has a 3MF, its plate layout is
  checked, since that is how the parts are sliced; otherwise each STL is.
- Every STEP file has a complete STEP header and end marker.
- Every JSON file parses and every Python file compiles.
- No file is over 50 MB (GitHub warns at 50 MB and refuses 100 MB).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modelkit import combined, describe, load_bodies, mesh_files  # noqa: E402
from printability import check_body  # noqa: E402

# Largest bed we print on: Creality K1 Max, 300 x 300 x 300 mm.
BED_MM = (300.0, 300.0, 300.0)
MAX_FILE_MB = 50
SKIP_DIRS = {".git", ".github", ".claude", ".devcontainer", ".venv", "venv", "node_modules"}
# Top-level folders that hold repo tooling, not a model project. Their files
# still get the file checks below; they just aren't checked as projects.
NOT_PROJECTS = {"scripts"}

errors: list[str] = []
warned: list[str] = []


def fail(path: Path | str, message: str) -> None:
    errors.append(f"{path}: {message}")
    print(f"::error file={path}::{message}")


def warn(path: Path | str, message: str) -> None:
    warned.append(f"{path}: {message}")
    print(f"::warning file={path}::{message}")


def checks_printability(root: Path, path: Path) -> bool:
    """True for the files that stand for how a project's parts are printed."""
    parts = path.relative_to(root).parts
    if len(parts) < 3 or parts[1] != "print":
        return False
    if path.suffix.lower() == ".3mf":
        return True
    return not any(p.suffix.lower() == ".3mf" for p in path.parent.iterdir())


def repo_files(root: Path) -> list[Path]:
    return sorted(
        p for p in root.rglob("*")
        if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS)
    )


def check_projects(root: Path) -> None:
    top_readme = root / "README.md"
    index = top_readme.read_text() if top_readme.exists() else ""
    if not top_readme.exists():
        fail("README.md", "missing top-level README")
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        if folder.name in SKIP_DIRS or folder.name in NOT_PROJECTS or folder.name.startswith("."):
            continue
        rel = folder.relative_to(root)
        if not (folder / "README.md").exists():
            fail(rel, "project folder has no README.md")
        models = mesh_files(folder / "print") if (folder / "print").is_dir() else []
        if not models:
            fail(rel, "project folder has no STL or 3MF in print/")
        if f"]({folder.name}/)" not in index and f"]({folder.name})" not in index:
            fail("README.md", f"does not link the {folder.name} folder")


def check_mesh(root: Path, path: Path) -> None:
    rel = path.relative_to(root)
    try:
        bodies = load_bodies(path.read_bytes(), path.suffix.lower())
    except Exception as exc:
        fail(rel, f"could not load: {exc}")
        return
    if not bodies or all(len(b.mesh.faces) == 0 for b in bodies):
        fail(rel, "has no geometry")
        return
    closed = True
    for body in bodies:
        mesh, name = body.mesh, body.name
        where = f"body {name}" if len(bodies) > 1 else "mesh"
        if not mesh.is_watertight:
            fail(rel, f"{where} is not closed (has open edges)")
        elif not mesh.is_winding_consistent:
            fail(rel, f"{where} has flipped faces")
        elif mesh.volume <= 0:
            fail(rel, f"{where} has inside-out normals (volume {mesh.volume:.0f} mm3)")
        else:
            continue
        closed = False
    if closed and checks_printability(root, path):
        for body in bodies:
            where = f"body {body.name}: " if len(bodies) > 1 else ""
            for finding in check_body(body.mesh.vertices, body.mesh.faces):
                report = fail if finding.level == "error" else warn
                report(rel, f"{where}{finding.rule}: {finding.message} (AGENTS.md, FDM modeling rules)")
    extents = sorted(combined(bodies).extents, reverse=True)
    bed = sorted(BED_MM, reverse=True)
    if any(e > b + 0.01 for e, b in zip(extents, bed)):
        fail(rel, f"is larger than the {' x '.join(f'{b:g}' for b in BED_MM)} mm bed")
    print(f"ok  {rel}: {describe(bodies)}")


def check_step(root: Path, path: Path) -> None:
    rel = path.relative_to(root)
    with path.open("rb") as f:
        head = f.read(64)
        f.seek(max(0, path.stat().st_size - 256))
        tail = f.read()
    if not head.lstrip().startswith(b"ISO-10303-21;"):
        fail(rel, "is not a STEP file (no ISO-10303-21 header)")
    elif b"END-ISO-10303-21;" not in tail:
        fail(rel, "STEP file is cut off (no END-ISO-10303-21 marker)")
    else:
        print(f"ok  {rel}")


def main() -> int:
    root = Path.cwd()
    check_projects(root)
    for path in repo_files(root):
        rel = path.relative_to(root)
        suffix = path.suffix.lower()
        if path.stat().st_size > MAX_FILE_MB * 1024 * 1024:
            fail(rel, f"is over {MAX_FILE_MB} MB")
        if suffix in {".stl", ".3mf"}:
            check_mesh(root, path)
        elif suffix in {".step", ".stp"}:
            check_step(root, path)
        elif suffix == ".json":
            try:
                json.loads(path.read_text())
            except ValueError as exc:
                fail(rel, f"is not valid JSON: {exc}")
        elif suffix == ".py":
            try:
                compile(path.read_bytes(), str(rel), "exec")
            except SyntaxError as exc:
                fail(rel, f"does not compile: line {exc.lineno}: {exc.msg}")
    if warned:
        print(f"\n{len(warned)} printability warning(s); say in the PR why each is fine or fix it")
    if errors:
        print(f"\n{len(errors)} problem(s) found")
        return 1
    print("\nAll checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
