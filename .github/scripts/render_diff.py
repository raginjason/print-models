"""Render before/after pictures of every STL and 3MF a PR changes.

Usage:
  python render_diff.py --base BASE_SHA --head HEAD_SHA --out DIR [--image-url URL]

For each changed model it writes DIR/<n>.png: the old version on the left and
the new one on the right, an iso view on top and a top-down view below, drawn
at the same scale. DIR/comment.md is a PR comment that shows them; image links
are URL/<n>.png, or plain file names when no URL is given.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modelkit import MESH_SUFFIXES, combined, describe, draw, load_bodies  # noqa: E402

MARKER = "<!-- model-diff -->"


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def changed_models(base: str, head: str) -> list[tuple[str, str | None, str | None]]:
    """Return (label, old_path, new_path) for each changed model file."""
    out = git("diff", "--name-status", "--no-renames", base, head).decode()
    rows = []
    for line in out.splitlines():
        status, *paths = line.split("\t")
        path = paths[-1]
        if Path(path).suffix.lower() not in MESH_SUFFIXES:
            continue
        kind = status[0]
        if kind == "A":
            rows.append((path, None, path))
        elif kind == "D":
            rows.append((path, path, None))
        else:
            rows.append((path, path, path))
    return rows


def load_at(ref: str, path: str | None):
    if path is None:
        return None
    return load_bodies(git("show", f"{ref}:{path}"), Path(path).suffix.lower())


def render(label: str, before, after, out: Path) -> None:
    present = [b for b in (before, after) if b]
    meshes = [combined(b) for b in present]
    lo = np.min([m.bounds[0] for m in meshes], axis=0)
    hi = np.max([m.bounds[1] for m in meshes], axis=0)

    fig = plt.figure(figsize=(12, 10), dpi=90)
    for col, (title, bodies) in enumerate((("Before", before), ("After", after))):
        for row, view in enumerate(("iso", "top")):
            ax = fig.add_subplot(2, 2, row * 2 + col + 1, projection="3d")
            if bodies:
                draw(ax, bodies, view, (lo, hi))
            else:
                ax.set_axis_off()
                ax.text2D(0.5, 0.5, "(none)", ha="center", va="center", fontsize=16,
                          transform=ax.transAxes)
            if row == 0:
                sub = describe(bodies) if bodies else ("new file" if col == 0 else "removed")
                ax.set_title(f"{title}\n{sub}", fontsize=11)
    fig.suptitle(label, fontsize=13)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--image-url", default="")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    rows = changed_models(args.base, args.head)
    lines = [MARKER, "## Model diff", ""]
    failed = []
    if not rows:
        lines.append("This PR changes no STL or 3MF files.")
    for i, (label, old, new) in enumerate(rows, 1):
        try:
            before, after = load_at(args.base, old), load_at(args.head, new)
            name = f"{i}.png"
            render(label, before, after, args.out / name)
            src = f"{args.image_url.rstrip('/')}/{name}" if args.image_url else name
            lines += [f"### `{label}`", "", f"![{label}]({src})", ""]
        except Exception as exc:  # report every file, then fail
            failed.append(label)
            lines += [f"### `{label}`", "", f"Could not render: `{exc}`", ""]
    if rows:
        lines.append(
            "Before is the base branch, after is this PR, drawn at the same scale. "
            "GitHub's file view also shows a 3D diff for each STL."
        )
    (args.out / "comment.md").write_text("\n".join(lines) + "\n")
    for label in failed:
        print(f"::error file={label}::could not render {label}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
