"""Emite SVG con formas vectoriales simples, sin importar SVG externo."""

from __future__ import annotations

from xml.sax.saxutils import quoteattr

from sketchspec.models import (
    CanvasSpec,
    CircleProfile,
    PolygonProfile,
    Profile,
    RectProfile,
)



def _fmt(value: float) -> str:
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _path_d(points: list[tuple[float, float]], closed: bool) -> str:
    head, *rest = points
    parts = [f"M {_fmt(head[0])},{_fmt(head[1])}"]
    parts += [f"L {_fmt(x)},{_fmt(y)}" for x, y in rest]
    if closed:
        parts.append("Z")
    return " ".join(parts)


def _element(profile: Profile) -> str:
    common = f'id={quoteattr(profile.id)} data-role="{profile.role}"'
    if isinstance(profile, CircleProfile):
        return (f'<circle {common} cx="{_fmt(profile.cx)}" '
                f'cy="{_fmt(profile.cy)}" r="{_fmt(profile.r)}"/>')
    if isinstance(profile, RectProfile):
        return (f'<rect {common} x="{_fmt(profile.x)}" y="{_fmt(profile.y)}" '
                f'width="{_fmt(profile.width)}" height="{_fmt(profile.height)}"/>')
    # SVG fills implicitly close open paths even without the Z command.
    fill = '' if profile.closed else ' fill="none"'
    return f'<path {common}{fill} d="{_path_d(profile.points, profile.closed)}"/>'


def build_svg(profiles: list[Profile], canvas: CanvasSpec) -> str:
    """Construye un SVG limpio con capas separadas para contornos y agujeros."""
    w, h = canvas.width, canvas.height
    stroke = max(round(max(w, h) * 0.004, 3), 0.1)
    outers = [p for p in profiles if p.role == "outer"]
    holes = [p for p in profiles if p.role == "hole"]

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        ('<svg xmlns="http://www.w3.org/2000/svg" version="1.1" '
         f'width="{_fmt(w)}mm" height="{_fmt(h)}mm" '
         f'viewBox="0 0 {_fmt(w)} {_fmt(h)}">'),
        (f'  <g id="outer" fill="#d0d0d0" fill-rule="evenodd" '
         f'stroke="#1a1a1a" stroke-width="{_fmt(stroke)}">'),
        *(f"    {_element(p)}" for p in outers),
        "  </g>",
        f'  <g id="holes" fill="#ffffff" stroke="#1a1a1a" stroke-width="{_fmt(stroke)}">',
        *(f"    {_element(p)}" for p in holes),
        "  </g>",
        "</svg>",
    ]
    return "\n".join(lines) + "\n"

