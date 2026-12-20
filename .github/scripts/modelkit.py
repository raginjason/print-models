"""Shared helpers for the model checks and renders in CI.

Loads STL and 3MF files with trimesh and draws them with matplotlib, so CI
needs no GPU or display.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh

MESH_SUFFIXES = {".stl", ".3mf"}
PLA_DENSITY_G_CM3 = 1.24


@dataclass
class Body:
    name: str
    mesh: trimesh.Trimesh


def load_bodies(data: bytes, suffix: str) -> list[Body]:
    """Return every body in an STL or 3MF, with the file's placement applied."""
    loaded = trimesh.load(io.BytesIO(data), file_type=suffix.lstrip("."), force=None)
    if isinstance(loaded, trimesh.Scene):
        bodies = []
        for node in loaded.graph.nodes_geometry:
            transform, geom_name = loaded.graph[node]
            mesh = loaded.geometry[geom_name].copy()
            mesh.apply_transform(transform)
            bodies.append(Body(str(node), mesh))
        return bodies
    return [Body("body", loaded)]


def combined(bodies: list[Body]) -> trimesh.Trimesh:
    return trimesh.util.concatenate([b.mesh for b in bodies])


def describe(bodies: list[Body]) -> str:
    mesh = combined(bodies)
    x, y, z = mesh.extents
    volume = sum(abs(b.mesh.volume) for b in bodies if b.mesh.is_watertight)
    grams = volume / 1000 * PLA_DENSITY_G_CM3
    parts = f"{len(bodies)} bodies, " if len(bodies) > 1 else ""
    return f"{parts}{x:.1f} x {y:.1f} x {z:.1f} mm, ~{grams:.0f} g PLA solid"


def _shaded(mesh: trimesh.Trimesh, light: np.ndarray, color: np.ndarray) -> np.ndarray:
    normals = mesh.face_normals
    intensity = 0.35 + 0.65 * np.clip(normals @ light, 0, 1)
    return np.clip(color[None, :] * intensity[:, None], 0, 1)


def draw(ax, bodies: list[Body], view: str, limits: tuple[np.ndarray, np.ndarray]) -> None:
    """Draw bodies on a 3D axis. view is 'iso' or 'top'."""
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    palette = [
        np.array(c)
        for c in [(0.93, 0.45, 0.2), (0.25, 0.55, 0.85), (0.35, 0.7, 0.4), (0.75, 0.45, 0.8),
                  (0.85, 0.75, 0.3), (0.45, 0.75, 0.8), (0.8, 0.4, 0.45)]
    ]
    light = np.array([0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    for i, body in enumerate(bodies):
        mesh = body.mesh
        coll = Poly3DCollection(mesh.triangles, linewidths=0)
        coll.set_facecolor(_shaded(mesh, light, palette[i % len(palette)]))
        ax.add_collection3d(coll)
    lo, hi = limits
    span = np.maximum(hi - lo, max(hi - lo) * 0.02)
    pad = span * 0.02
    ax.set_xlim(lo[0] - pad[0], hi[0] + pad[0])
    ax.set_ylim(lo[1] - pad[1], hi[1] + pad[1])
    ax.set_zlim(lo[2] - pad[2], hi[2] + pad[2])
    if view == "top":
        ax.view_init(elev=90, azim=-90)
        ax.set_proj_type("ortho")
        ax.set_box_aspect(tuple(span), zoom=1.35)
    else:
        ax.view_init(elev=25, azim=-55)
        ax.set_box_aspect(tuple(span), zoom=1.0)
    ax.set_axis_off()


def mesh_files(root: Path) -> list[Path]:
    return sorted(
        p for p in root.rglob("*")
        if p.suffix.lower() in MESH_SUFFIXES and ".git" not in p.parts and p.is_file()
    )
