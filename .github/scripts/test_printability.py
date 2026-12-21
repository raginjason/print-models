"""Tests for printability.py on small made-up shapes.

Run from the repo root:  python -m unittest discover -s .github/scripts
"""

from __future__ import annotations

import math
import unittest

import numpy as np

from printability import check_body


def _cross2(u: np.ndarray, v: np.ndarray) -> float:
    return float(u[0] * v[1] - u[1] * v[0])


def _ear_clip(poly: np.ndarray) -> list[tuple[int, int, int]]:
    """Triangles for a simple counter-clockwise polygon."""
    idx = list(range(len(poly)))
    tris = []
    while len(idx) > 3:
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            pa, pb, pc = poly[a], poly[b], poly[c]
            if _cross2(pb - pa, pc - pb) <= 0:
                continue
            inside = False
            for j in idx:
                if j in (a, b, c):
                    continue
                p = poly[j]
                d1 = _cross2(pb - pa, p - pa)
                d2 = _cross2(pc - pb, p - pb)
                d3 = _cross2(pa - pc, p - pc)
                if d1 >= 0 and d2 >= 0 and d3 >= 0:
                    inside = True
                    break
            if not inside:
                tris.append((a, b, c))
                idx.pop(k)
                break
    tris.append(tuple(idx))
    return tris


def prism(profile: list[tuple[float, float]], depth: float) -> tuple[np.ndarray, np.ndarray]:
    """Closed solid: a counter-clockwise X-Z profile pushed `depth` along Y."""
    poly = np.array(profile, float)
    n = len(poly)
    front = np.c_[poly[:, 0], np.zeros(n), poly[:, 1]]
    back = front + [0, depth, 0]
    vertices = np.vstack([front, back])
    faces = []
    for a, b, c in _ear_clip(poly):
        faces.append((a, b, c))            # y = 0 side faces -Y
        faces.append((n + a, n + c, n + b))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j))
        faces.append((i, n + j, j))
    vertices, faces = np.array(vertices), np.array(faces)
    # Make normals point outward whichever way the profile turned.
    tri = vertices[faces]
    signed = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()
    if signed < 0:
        faces = faces[:, ::-1]
    return vertices, faces


def box(x: float, y: float, z: float) -> tuple[np.ndarray, np.ndarray]:
    return prism([(0, 0), (x, 0), (x, z), (0, z)], y)


def rules(findings, level=None):
    return {f.rule for f in findings if level is None or f.level == level}


class PrintabilityTest(unittest.TestCase):
    def test_plain_block_passes(self):
        self.assertEqual(check_body(*box(40, 30, 20)), [])

    def test_wall_under_one_line_fails(self):
        findings = check_body(*box(40, 0.3, 30))
        self.assertIn("Walls", rules(findings, "error"))

    def test_wall_under_two_lines_warns(self):
        findings = check_body(*box(40, 0.6, 30))
        self.assertIn("Walls", rules(findings, "warning"))
        self.assertNotIn("Walls", rules(findings, "error"))

    def test_two_line_wall_passes(self):
        findings = check_body(*box(40, 1.2, 30))
        self.assertNotIn("Walls", rules(findings))

    def test_sharp_wedge_is_not_a_thin_wall(self):
        # Two faces meeting at 45 degrees thin to nothing at the edge.
        findings = check_body(*prism([(0, 0), (20, 0), (0, 20)], 20))
        self.assertNotIn("Walls", rules(findings))

    def test_45_degree_slope_passes(self):
        # Leans out over the bed at exactly 45 degrees.
        findings = check_body(*prism([(0, 0), (10, 0), (30, 20), (0, 20)], 20))
        self.assertNotIn("Overhangs", rules(findings))

    def test_60_degree_overhang_warns(self):
        run = 20 * math.tan(math.radians(60))
        findings = check_body(*prism([(0, 0), (10, 0), (10 + run, 20), (0, 20)], 20))
        self.assertIn("Overhangs", rules(findings, "warning"))

    def test_long_flat_underside_warns_as_bridge(self):
        # A T: a 5 mm stem with a 50 mm wide top held 10 mm above the bed.
        t_shape = [(20, 0), (25, 0), (25, 10), (45, 10), (45, 15), (0, 15), (0, 10), (20, 10)]
        findings = check_body(*prism(t_shape, 20))
        self.assertIn("Bridges", rules(findings, "warning"))

    def test_short_bridge_passes(self):
        # Two posts 8 mm apart joined across the top.
        arch = [(0, 0), (5, 0), (5, 10), (13, 10), (13, 0), (18, 0), (18, 15), (0, 15)]
        findings = check_body(*prism(arch, 20))
        self.assertNotIn("Bridges", rules(findings))

    def test_standing_on_an_edge_warns(self):
        # A triangle prism balanced on its point.
        findings = check_body(*prism([(10, 0), (20, 10), (0, 10)], 20))
        self.assertIn("Orientation", rules(findings, "warning"))

    def test_tall_thin_footprint_warns(self):
        # Stands on a 2 x 30 mm strip under a 40 x 30 mm top.
        findings = check_body(*prism([(19, 0), (21, 0), (40, 19), (40, 20), (0, 20), (0, 19)], 30))
        self.assertIn("Orientation", rules(findings, "warning"))


if __name__ == "__main__":
    unittest.main()
