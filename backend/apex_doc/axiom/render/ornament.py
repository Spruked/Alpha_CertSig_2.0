"""Procedural ornament for Classic certificates: borders, seals, laurels.

Everything is vector geometry drawn with ReportLab, so it prints sharply at
any size and renders identically every time.
"""

from __future__ import annotations

import math
from typing import Callable, List, Sequence, Tuple

from reportlab.lib.colors import Color
from reportlab.pdfgen.canvas import Canvas

Point = Tuple[float, float]


# ----------------------------------------------------------------- geometry

def _rounded_rect_points(x0, y0, x1, y1, n=14, steps=1600) -> List[Point]:
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a, b = (x1 - x0) / 2, (y1 - y0) / 2
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        ct, st = math.cos(t), math.sin(t)
        pts.append((cx + math.copysign(abs(ct) ** (2 / n), ct) * a, cy + math.copysign(abs(st) ** (2 / n), st) * b))
    return pts


def _offset_wave(pts: List[Point], amp: float, waves: int, phase: float) -> List[Point]:
    out = []
    count = len(pts)
    for i, (x, y) in enumerate(pts):
        px, py = pts[i - 1]
        nx_, ny_ = pts[(i + 1) % count]
        tx, ty = nx_ - px, ny_ - py
        length = math.hypot(tx, ty) or 1
        nxv, nyv = -ty / length, tx / length
        off = amp * math.sin(2 * math.pi * waves * i / count + phase)
        out.append((x + nxv * off, y + nyv * off))
    return out


def _polyline(c: Canvas, pts: Sequence[Point], close=True):
    path = c.beginPath()
    path.moveTo(*pts[0])
    for p in pts[1:]:
        path.lineTo(*p)
    if close:
        path.close()
    c.drawPath(path, stroke=1, fill=0)


def _rect(c: Canvas, x0, y0, x1, y1, width: float):
    c.setLineWidth(width)
    c.rect(x0, y0, x1 - x0, y1 - y0, stroke=1, fill=0)


def _along_edges(x0, y0, x1, y1, spacing) -> List[Tuple[float, float, float]]:
    """Evenly spaced points along a rectangle's edges, with the edge angle."""
    out = []
    for (ax, ay, bx, by) in ((x0, y1, x1, y1), (x1, y1, x1, y0), (x1, y0, x0, y0), (x0, y0, x0, y1)):
        length = math.hypot(bx - ax, by - ay)
        count = max(1, int(length // spacing))
        step = length / count
        angle = math.atan2(by - ay, bx - ax)
        for i in range(count):
            d = (i + 0.5) * step
            out.append((ax + math.cos(angle) * d, ay + math.sin(angle) * d, angle))
    return out


# ------------------------------------------------------------------ borders

def border_guilloche(c, box, ink: Color, accent: Color):
    x0, y0, x1, y1 = box
    base = _rounded_rect_points(x0 + 9, y0 + 9, x1 - 9, y1 - 9)
    perimeter = 2 * ((x1 - x0) + (y1 - y0))
    waves = int(perimeter / 15)
    c.setStrokeColor(accent)
    c.setLineWidth(0.4)
    for k in range(7):
        _polyline(c, _offset_wave(base, 5.5, waves, k * math.pi / 7))
    c.setStrokeColor(ink)
    _rect(c, x0, y0, x1, y1, 1.2)
    _rect(c, x0 + 18, y0 + 18, x1 - 18, y1 - 18, 0.6)


def border_double_rule(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(ink)
    _rect(c, x0, y0, x1, y1, 3.2)
    c.setStrokeColor(accent)
    _rect(c, x0 + 7, y0 + 7, x1 - 7, y1 - 7, 0.8)
    c.setFillColor(accent)
    for x, y in ((x0 + 7, y0 + 7), (x1 - 7, y0 + 7), (x0 + 7, y1 - 7), (x1 - 7, y1 - 7)):
        c.saveState()
        c.translate(x, y)
        c.rotate(45)
        c.rect(-4, -4, 8, 8, stroke=0, fill=1)
        c.restoreState()


def border_deco(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(accent)
    _rect(c, x0, y0, x1, y1, 1.0)
    _rect(c, x0 + 6, y0 + 6, x1 - 6, y1 - 6, 2.4)
    for (cx, cy, sx, sy) in ((x0 + 6, y1 - 6, 1, -1), (x1 - 6, y1 - 6, -1, -1), (x0 + 6, y0 + 6, 1, 1), (x1 - 6, y0 + 6, -1, 1)):
        c.saveState()
        c.translate(cx, cy)
        c.scale(sx, sy)
        c.setLineWidth(1.1)
        for step in (14, 24, 34):
            c.line(step, 0, step, step)
            c.line(0, step, step, step)
        c.setLineWidth(0.6)
        for i in range(6):
            a = math.radians(8 + i * 14.8)
            c.line(0, 0, 62 * math.cos(a), 62 * math.sin(a))
        c.restoreState()
    mx = (x0 + x1) / 2
    c.setLineWidth(1.0)
    for y, s in ((y1 - 6, -1), (y0 + 6, 1)):
        for w in (10, 18, 26):
            c.line(mx - w, y, mx, y + s * w * 0.55)
            c.line(mx + w, y, mx, y + s * w * 0.55)


def _leaf(c, x, y, angle, length, width, fill: Color):
    c.saveState()
    c.translate(x, y)
    c.rotate(math.degrees(angle))
    c.setFillColor(fill)
    path = c.beginPath()
    path.moveTo(0, 0)
    path.curveTo(length * 0.3, width, length * 0.7, width, length, 0)
    path.curveTo(length * 0.7, -width, length * 0.3, -width, 0, 0)
    c.drawPath(path, stroke=0, fill=1)
    c.restoreState()


def laurel_branch(c, origin: Point, sweep: float, radius: float, color: Color, mirror=False, leaves=11):
    """A curved laurel sprig along a circular arc starting at origin."""
    ox, oy = origin
    direction = -1 if mirror else 1
    c.setStrokeColor(color)
    c.setLineWidth(1.1)
    path = c.beginPath()
    pts = []
    for i in range(41):
        t = sweep * i / 40
        pts.append((ox + direction * (radius - radius * math.cos(t)), oy + radius * math.sin(t)))
    path.moveTo(*pts[0])
    for p in pts[1:]:
        path.lineTo(*p)
    c.drawPath(path, stroke=1, fill=0)
    for i in range(1, leaves + 1):
        t = sweep * i / (leaves + 1)
        x = ox + direction * (radius - radius * math.cos(t))
        y = oy + radius * math.sin(t)
        tangent = math.atan2(math.cos(t), direction * math.sin(t))
        size = 15 * (1 - 0.35 * i / leaves)
        _leaf(c, x, y, tangent + direction * 0.75, size, size * 0.32, color)
        _leaf(c, x, y, tangent - direction * 0.75 + (math.pi if False else 0), size, size * 0.32, color)


def border_laurel(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(ink)
    _rect(c, x0, y0, x1, y1, 1.4)
    c.setStrokeColor(accent)
    _rect(c, x0 + 6, y0 + 6, x1 - 6, y1 - 6, 0.6)
    for (cx, cy, rot) in ((x0 + 6, y1 - 6, -45), (x1 - 6, y1 - 6, -135), (x1 - 6, y0 + 6, 135), (x0 + 6, y0 + 6, 45)):
        c.saveState()
        c.translate(cx, cy)
        c.rotate(rot)
        for side in (-1, 1):
            for i in range(4):
                _leaf(c, 8 + i * 9, 0, side * 0.6, 12 - i, 3.6, accent)
        c.restoreState()


def _scroll(c, size: float):
    """One corner flourish in local coordinates (corner at origin)."""
    path = c.beginPath()
    path.moveTo(0, size)
    path.curveTo(0, size * 0.35, size * 0.35, 0, size, 0)
    c.drawPath(path, stroke=1, fill=0)
    for r0, start in ((size * 0.34, 0), (size * 0.22, 0)):
        pts = []
        for i in range(60):
            a = start + 4.2 * math.pi * i / 59
            r = r0 * (1 - i / 75)
            pts.append((size * 0.36 + r * math.cos(a), size * 0.36 + r * math.sin(a)))
        _polyline(c, pts, close=False)
    path = c.beginPath()
    path.moveTo(size, 0)
    path.curveTo(size * 1.25, size * 0.1, size * 1.5, -size * 0.05, size * 1.85, 0)
    path.moveTo(0, size)
    path.curveTo(size * 0.1, size * 1.25, -size * 0.05, size * 1.5, 0, size * 1.85)
    c.drawPath(path, stroke=1, fill=0)


def border_filigree(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(ink)
    _rect(c, x0 + 14, y0 + 14, x1 - 14, y1 - 14, 0.8)
    c.setStrokeColor(accent)
    c.setLineWidth(1.1)
    for (cx, cy, sx, sy) in ((x0 + 4, y1 - 4, 1, -1), (x1 - 4, y1 - 4, -1, -1), (x0 + 4, y0 + 4, 1, 1), (x1 - 4, y0 + 4, -1, 1)):
        c.saveState()
        c.translate(cx, cy)
        c.scale(sx, sy)
        _scroll(c, 46)
        c.restoreState()


def border_greek_key(c, box, ink, accent):
    x0, y0, x1, y1 = box
    band = 16
    c.setStrokeColor(ink)
    _rect(c, x0, y0, x1, y1, 1.2)
    _rect(c, x0 + band, y0 + band, x1 - band, y1 - band, 1.2)
    c.setStrokeColor(accent)
    c.setLineWidth(1.3)
    unit = band
    def key(px, py, angle):
        c.saveState()
        c.translate(px, py)
        c.rotate(math.degrees(angle))
        u = unit * 0.8
        path = c.beginPath()
        pts = [(-u / 2, -u * 0.3), (-u / 2, u * 0.3), (u * 0.3, u * 0.3), (u * 0.3, -u * 0.12), (-u * 0.1, -u * 0.12), (-u * 0.1, u * 0.1)]
        path.moveTo(*pts[0])
        for p in pts[1:]:
            path.lineTo(*p)
        c.drawPath(path, stroke=1, fill=0)
        c.restoreState()
    for px, py, angle in _along_edges(x0 + band / 2, y0 + band / 2, x1 - band / 2, y1 - band / 2, unit):
        key(px, py, angle)


def border_minimal(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(ink)
    _rect(c, x0 + 10, y0 + 10, x1 - 10, y1 - 10, 0.5)
    c.setStrokeColor(accent)
    c.setLineWidth(2.2)
    for (cx, cy, sx, sy) in ((x0, y1, 1, -1), (x1, y1, -1, -1), (x0, y0, 1, 1), (x1, y0, -1, 1)):
        c.line(cx, cy, cx + sx * 40, cy)
        c.line(cx, cy, cx, cy + sy * 40)


def border_dots(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(ink)
    _rect(c, x0 + 16, y0 + 16, x1 - 16, y1 - 16, 0.6)
    c.setFillColor(accent)
    for px, py, _ in _along_edges(x0 + 4, y0 + 4, x1 - 4, y1 - 4, 9):
        c.circle(px, py, 1.6, stroke=0, fill=1)
    c.setFillColor(ink)
    for px, py, _ in _along_edges(x0 + 10, y0 + 10, x1 - 10, y1 - 10, 18):
        c.circle(px, py, 0.9, stroke=0, fill=1)


def border_rope(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(ink)
    _rect(c, x0, y0, x1, y1, 0.9)
    _rect(c, x0 + 12, y0 + 12, x1 - 12, y1 - 12, 0.9)
    c.setStrokeColor(accent)
    c.setLineWidth(1.6)
    for px, py, angle in _along_edges(x0 + 6, y0 + 6, x1 - 6, y1 - 6, 5):
        c.saveState()
        c.translate(px, py)
        c.rotate(math.degrees(angle) + 55)
        path = c.beginPath()
        path.moveTo(-4.4, 0)
        path.curveTo(-1.5, 1.6, 1.5, 1.6, 4.4, 0)
        c.drawPath(path, stroke=1, fill=0)
        c.restoreState()


def border_scallop(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(accent)
    c.setLineWidth(0.9)
    for px, py, angle in _along_edges(x0 + 8, y0 + 8, x1 - 8, y1 - 8, 16):
        c.saveState()
        c.translate(px, py)
        c.rotate(math.degrees(angle))
        path = c.beginPath()
        path.arc(-8, -8, 8, 8, startAng=180, extent=-180)
        c.drawPath(path, stroke=1, fill=0)
        c.restoreState()
    c.setStrokeColor(ink)
    _rect(c, x0 + 20, y0 + 20, x1 - 20, y1 - 20, 0.6)


def _star(c, x, y, r, fill):
    c.setFillColor(fill)
    path = c.beginPath()
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        px, py = x + rr * math.cos(a), y + rr * math.sin(a)
        if i == 0:
            path.moveTo(px, py)
        else:
            path.lineTo(px, py)
    path.close()
    c.drawPath(path, stroke=0, fill=1)


def border_stars(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(ink)
    _rect(c, x0, y0, x1, y1, 2.4)
    _rect(c, x0 + 22, y0 + 22, x1 - 22, y1 - 22, 0.8)
    for px, py, _ in _along_edges(x0 + 11, y0 + 11, x1 - 11, y1 - 11, 30):
        _star(c, px, py, 5.2, accent)


def border_stripes(c, box, ink, accent):
    x0, y0, x1, y1 = box
    c.setStrokeColor(ink)
    _rect(c, x0, y0, x1, y1, 1.2)
    band = 18
    for top in (True, False):
        yb = y1 - band if top else y0
        c.saveState()
        p = c.beginPath()
        p.rect(x0, yb, x1 - x0, band)
        c.clipPath(p, stroke=0, fill=0)
        c.setFillColor(accent)
        x = x0 - band
        while x < x1 + band:
            path = c.beginPath()
            path.moveTo(x, yb)
            path.lineTo(x + 7, yb)
            path.lineTo(x + 7 + band, yb + band)
            path.lineTo(x + band, yb + band)
            path.close()
            c.drawPath(path, stroke=0, fill=1)
            x += 16
        c.restoreState()
    c.setStrokeColor(ink)
    _rect(c, x0, y0 + band, x1, y1 - band, 0.8)


BORDERS: dict[str, Callable] = {
    "guilloche": border_guilloche,
    "double_rule": border_double_rule,
    "deco": border_deco,
    "laurel": border_laurel,
    "filigree": border_filigree,
    "greek_key": border_greek_key,
    "minimal": border_minimal,
    "dots": border_dots,
    "rope": border_rope,
    "scallop": border_scallop,
    "stars": border_stars,
    "stripes": border_stripes,
}


# -------------------------------------------------------------------- seals

def _text_on_circle(c, text: str, cx, cy, radius, font, size, color):
    c.setFillColor(color)
    c.setFont(font, size)
    total = sum(c.stringWidth(ch, font, size) for ch in text) + size * 0.15 * len(text)
    arc = total / radius
    angle = math.pi / 2 + arc / 2
    for ch in text:
        w = c.stringWidth(ch, font, size)
        step = (w + size * 0.15) / radius
        a = angle - step / 2
        c.saveState()
        c.translate(cx + radius * math.cos(a), cy + radius * math.sin(a))
        c.rotate(math.degrees(a) - 90)
        c.drawCentredString(0, 0, ch)
        c.restoreState()
        angle -= step


def seal(c, style: str, cx, cy, r, accent: Color, ink: Color, paper: Color, text: str, font: str, center: str):
    if style == "none":
        return
    if style == "ribbon":
        c.setFillColor(ink)
        for side in (-1, 1):
            path = c.beginPath()
            path.moveTo(cx + side * r * 0.25, cy - r * 0.3)
            path.lineTo(cx + side * r * 0.85, cy - r * 1.55)
            path.lineTo(cx + side * r * 0.55, cy - r * 1.38)
            path.lineTo(cx + side * r * 0.42, cy - r * 1.7)
            path.lineTo(cx - side * r * 0.1, cy - r * 0.4)
            path.close()
            c.drawPath(path, stroke=0, fill=1)
    # serrated foil edge
    c.setFillColor(accent)
    teeth = 48
    path = c.beginPath()
    for i in range(teeth * 2):
        a = 2 * math.pi * i / (teeth * 2)
        rr = r if i % 2 == 0 else r * 0.93
        px, py = cx + rr * math.cos(a), cy + rr * math.sin(a)
        if i == 0:
            path.moveTo(px, py)
        else:
            path.lineTo(px, py)
    path.close()
    c.drawPath(path, stroke=0, fill=1)
    # guilloché rosette inside
    c.setStrokeColor(paper)
    c.setLineWidth(0.35)
    for k in range(10):
        pts = []
        for i in range(361):
            t = 2 * math.pi * i / 360
            rr = r * 0.52 + r * 0.1 * math.sin(12 * t + k * math.pi / 5)
            pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
        _polyline(c, pts)
    c.setLineWidth(0.8)
    c.circle(cx, cy, r * 0.82, stroke=1, fill=0)
    c.circle(cx, cy, r * 0.68, stroke=1, fill=0)
    if text:
        _text_on_circle(c, text.upper(), cx, cy, r * 0.71, font, r * 0.11, paper)
    c.setFillColor(paper)
    if center == "star":
        _star(c, cx, cy, r * 0.22, paper)
    elif center:
        size = r * 0.36
        c.setFont(font, size)
        c.drawCentredString(cx, cy - size * 0.35, center[:3])
