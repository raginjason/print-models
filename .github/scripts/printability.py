"""FDM printability checks for one body, as it sits on the print bed.

These follow the modeling rules in AGENTS.md ("FDM modeling rules"). Each
check takes a closed triangle mesh as numpy arrays (vertices N x 3, faces
M x 3, in millimetres, Z up, the bed at the body's lowest point) and returns
findings. It needs only numpy, so it runs the same in CI and in a bare shell.

- overhangs: downward faces steeper than 45 degrees from vertical that do not
  sit on the bed (they need support or will droop)
- bridges: flat undersides above the bed, with their rough span
- thickness: walls thinner than two lines (warning) or one line (error),
  measured by casting a ray inward from points spread over the surface
- bed contact: how much flat face the body has on the bed
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Both printers (Bambu Lab P3C, Creality K1 Max) use 0.4 mm nozzles, which lay
# lines about 0.45 mm wide.
MIN_WALL_WARN_MM = 0.8     # thinner than two lines: weak, may gap
MIN_WALL_FAIL_MM = 0.4     # thinner than one line: the slicer drops it
OVERHANG_MAX_DEG = 45.0    # steeper than this from vertical needs support
BRIDGE_FLAT_DEG = 80.0     # undersides flatter than this count as bridges
BRIDGE_MAX_MM = 10.0       # longer bridges sag
BED_TOL_MM = 0.05          # faces this close to the bottom are on the bed
MIN_CONTACT_FRACTION = 0.10  # bed contact under this share of the footprint
AREA_NOISE_MM2 = 5.0       # ignore findings smaller than this in total
THICKNESS_MM2_PER_SAMPLE = 4.0   # one wall-check point per this much surface
THICKNESS_MAX_SAMPLES = 60000
WALL_PARALLEL_COS = 0.94   # far side within 20 deg of parallel counts as a wall
MIN_THIN_SAMPLES = 3       # fewer thin points than this is a sharp edge, not a wall
THICKNESS_SEED = 15


@dataclass
class Finding:
    level: str    # "warning" or "error"
    rule: str     # name of the rule in AGENTS.md
    message: str


def merge_vertices(vertices: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Weld duplicate vertices (STL stores each triangle separately)."""
    keys = np.round(vertices / 1e-5).astype(np.int64)
    _, first, inverse = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    return vertices[first], inverse.reshape(-1)[faces]


def face_geometry(vertices: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    tri = vertices[faces]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    double_area = np.linalg.norm(cross, axis=1)
    normals = np.divide(cross, double_area[:, None], out=np.zeros_like(cross),
                        where=double_area[:, None] > 0)
    return tri, normals, double_area / 2


def _components(faces: np.ndarray, selected: np.ndarray) -> list[np.ndarray]:
    """Groups of selected faces that share an edge."""
    idx = np.flatnonzero(selected)
    if idx.size == 0:
        return []
    parent = np.arange(idx.size)

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    sub = faces[idx]
    edges = np.sort(np.concatenate([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]]), axis=1)
    owner = np.tile(np.arange(idx.size), 3)
    order = np.lexsort((edges[:, 1], edges[:, 0]))
    edges, owner = edges[order], owner[order]
    same = np.all(edges[1:] == edges[:-1], axis=1)
    for a, b in zip(owner[:-1][same], owner[1:][same]):
        ra, rb = find(int(a)), find(int(b))
        if ra != rb:
            parent[ra] = rb
    roots = np.array([find(i) for i in range(idx.size)])
    return [idx[roots == r] for r in np.unique(roots)]


def overhang_findings(vertices: np.ndarray, faces: np.ndarray) -> list[Finding]:
    tri, normals, area = face_geometry(vertices, faces)
    z_bed = vertices[:, 2].min()
    on_bed = tri[:, :, 2].max(axis=1) <= z_bed + BED_TOL_MM
    # Angle of the face from vertical: 0 for a wall, 90 for a flat underside.
    from_vertical = np.degrees(np.arcsin(np.clip(-normals[:, 2], -1, 1)))
    steep = (from_vertical > OVERHANG_MAX_DEG + 0.5) & (from_vertical < BRIDGE_FLAT_DEG) & ~on_bed
    flat = (from_vertical >= BRIDGE_FLAT_DEG) & ~on_bed
    findings = []
    steep_area = area[steep].sum()
    if steep_area > AREA_NOISE_MM2:
        worst = from_vertical[steep].max()
        lowest = tri[steep][:, :, 2].min() - z_bed
        findings.append(Finding(
            "warning", "Overhangs",
            f"{steep_area:.0f} mm2 of underside is steeper than {OVERHANG_MAX_DEG:g} deg from "
            f"vertical (up to {worst:.0f} deg, lowest {lowest:.1f} mm above the bed); "
            "it needs support or a chamfer"))
    long_bridges = []
    for group in _components(faces, flat):
        if area[group].sum() <= AREA_NOISE_MM2:
            continue
        pts = tri[group].reshape(-1, 3)
        span = float(np.min(pts[:, :2].max(axis=0) - pts[:, :2].min(axis=0)))
        if span > BRIDGE_MAX_MM:
            long_bridges.append((span, float(pts[:, 2].min() - z_bed)))
    if long_bridges:
        long_bridges.sort(reverse=True)
        where = ", ".join(f"{s:.0f} mm at {h:.1f} mm up" for s, h in long_bridges[:3])
        more = f" and {len(long_bridges) - 3} more" if len(long_bridges) > 3 else ""
        findings.append(Finding(
            "warning", "Bridges",
            f"{len(long_bridges)} flat underside(s) span more than {BRIDGE_MAX_MM:g} mm "
            f"({where}{more}); bridges that long sag, and one held on one side only needs support"))
    return findings


def _sample_surface(tri: np.ndarray, area: np.ndarray, count: int,
                    rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Points spread over the surface by area, and the face each lies on."""
    prob = area / area.sum()
    which = rng.choice(len(tri), size=count, p=prob)
    r1, r2 = rng.random(count), rng.random(count)
    flip = r1 + r2 > 1
    r1[flip], r2[flip] = 1 - r1[flip], 1 - r2[flip]
    t = tri[which]
    points = t[:, 0] + r1[:, None] * (t[:, 1] - t[:, 0]) + r2[:, None] * (t[:, 2] - t[:, 0])
    return points, which


class _Grid:
    """Triangles bucketed by the cubes their bounding boxes touch."""

    def __init__(self, tri: np.ndarray, cell: float):
        self.tri, self.cell = tri, cell
        self.origin = tri.reshape(-1, 3).min(axis=0)
        lo = np.floor((tri.min(axis=1) - self.origin) / cell).astype(np.int64)
        hi = np.floor((tri.max(axis=1) - self.origin) / cell).astype(np.int64)
        self.cells: dict[tuple[int, int, int], list[int]] = {}
        for i, (a, b) in enumerate(zip(lo, hi)):
            for x in range(a[0], b[0] + 1):
                for y in range(a[1], b[1] + 1):
                    for z in range(a[2], b[2] + 1):
                        self.cells.setdefault((x, y, z), []).append(i)

    def near(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        lo = np.floor((np.minimum(a, b) - self.origin) / self.cell).astype(np.int64)
        hi = np.floor((np.maximum(a, b) - self.origin) / self.cell).astype(np.int64)
        found: list[int] = []
        for x in range(lo[0], hi[0] + 1):
            for y in range(lo[1], hi[1] + 1):
                for z in range(lo[2], hi[2] + 1):
                    found.extend(self.cells.get((x, y, z), ()))
        return np.unique(np.array(found, dtype=np.int64))


def _first_hit(origin: np.ndarray, direction: np.ndarray, grid: _Grid,
               reach: float, skip: int) -> tuple[float, int]:
    """Distance to the nearest triangle along a ray, and which one (inf, -1 if none)."""
    cand = grid.near(origin, origin + direction * reach)
    cand = cand[cand != skip]
    if cand.size == 0:
        return np.inf, -1
    t = grid.tri[cand]
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    p = np.cross(direction, e2)
    det = np.einsum("ij,ij->i", e1, p)
    ok = np.abs(det) > 1e-12
    inv = np.zeros_like(det)
    inv[ok] = 1.0 / det[ok]
    s = origin - t[:, 0]
    u = np.einsum("ij,ij->i", s, p) * inv
    q = np.cross(s, e1)
    v = (q @ direction) * inv
    dist = np.einsum("ij,ij->i", e2, q) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (dist > 1e-6) & (dist <= reach)
    if not hit.any():
        return np.inf, -1
    best = np.argmin(np.where(hit, dist, np.inf))
    return float(dist[best]), int(cand[best])


def thickness_findings(vertices: np.ndarray, faces: np.ndarray) -> list[Finding]:
    tri, normals, area = face_geometry(vertices, faces)
    keep = area > 0
    tri, normals, area = tri[keep], normals[keep], area[keep]
    rng = np.random.default_rng(THICKNESS_SEED)
    count = int(min(THICKNESS_MAX_SAMPLES, max(500, area.sum() / THICKNESS_MM2_PER_SAMPLE)))
    points, which = _sample_surface(tri, area, count, rng)
    reach = MIN_WALL_WARN_MM * 1.5
    grid = _Grid(tri, cell=4 * reach)
    thick = np.full(count, np.inf)
    for i in range(count):
        n = normals[which[i]]
        dist, other = _first_hit(points[i] - n * 1e-4, -n, grid, reach, int(which[i]))
        # Only a face that runs nearly parallel on the far side makes a wall. A
        # sharp edge between two faces at an angle thins to nothing at its tip
        # but is not a thin wall, so it doesn't count.
        if other >= 0 and normals[other] @ n < -WALL_PARALLEL_COS:
            thick[i] = dist
    per_sample = area.sum() / count
    findings = []
    for level, limit, what in (
        ("error", MIN_WALL_FAIL_MM, "one line, so the slicer leaves it out"),
        ("warning", MIN_WALL_WARN_MM, "two lines, so it prints weak or with gaps"),
    ):
        thin = thick < limit
        if level == "warning":
            thin &= thick >= MIN_WALL_FAIL_MM
        thin_area = thin.sum() * per_sample
        if thin.sum() >= MIN_THIN_SAMPLES and thin_area > AREA_NOISE_MM2:
            where = points[thin]
            z = where[:, 2] - vertices[:, 2].min()
            findings.append(Finding(
                level, "Walls",
                f"about {thin_area:.0f} mm2 of surface is on walls thinner than {limit:g} mm "
                f"(thinnest {thick[thin].min():.2f} mm, {z.min():.1f} to {z.max():.1f} mm up); "
                f"that is under {what}"))
    return findings


def bed_contact_findings(vertices: np.ndarray, faces: np.ndarray) -> list[Finding]:
    tri, normals, area = face_geometry(vertices, faces)
    z_bed = vertices[:, 2].min()
    on_bed = (tri[:, :, 2].max(axis=1) <= z_bed + BED_TOL_MM) & (normals[:, 2] < -0.99)
    contact = area[on_bed].sum()
    span = vertices[:, :2].max(axis=0) - vertices[:, :2].min(axis=0)
    footprint = float(span[0] * span[1])
    if contact <= AREA_NOISE_MM2:
        return [Finding("warning", "Orientation",
                        "has no flat face on the bed; lay it on a flat face, or add one")]
    if footprint > 0 and contact / footprint < MIN_CONTACT_FRACTION:
        return [Finding("warning", "Orientation",
                        f"only {contact:.0f} mm2 touches the bed, {contact / footprint:.0%} of its "
                        f"{span[0]:.0f} x {span[1]:.0f} mm footprint; it may tip or come loose, "
                        "so lay it on a bigger face or add a brim")]
    return []


def check_body(vertices: np.ndarray, faces: np.ndarray) -> list[Finding]:
    vertices, faces = merge_vertices(np.asarray(vertices, float), np.asarray(faces, np.int64))
    return (bed_contact_findings(vertices, faces)
            + overhang_findings(vertices, faces)
            + thickness_findings(vertices, faces))
