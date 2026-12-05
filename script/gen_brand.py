"""Generate the brand assets (icon/logo, SVG and PNG) for NADAM Switzerland.

Design: an alpine shield in Swiss red (#D52B1E) carrying the white Swiss cross,
with a dark slate (#2B3A42) radiation trefoil at its centre and measurement
waves radiating from both sides.

Run: python script/gen_brand.py  (requires cairosvg)
"""

from __future__ import annotations

from math import cos, radians, sin
from pathlib import Path

import cairosvg

RED = "#D52B1E"
SLATE = "#2B3A42"
WHITE = "#FFFFFF"

BRAND = Path(__file__).resolve().parent.parent / "custom_components" / "nadam_ch" / "brand"


def _point(cx: float, cy: float, r: float, angle: float) -> str:
    return f"{cx + r * cos(radians(angle)):.2f},{cy + r * sin(radians(angle)):.2f}"


def trefoil(cx: float, cy: float, r_inner: float, r_outer: float, r_hub: float) -> str:
    """Return SVG elements of a radiation trefoil (one blade pointing down)."""
    blades = []
    for centre in (90, 210, 330):
        a1, a2 = centre - 30, centre + 30
        blades.append(
            f'<path d="M{_point(cx, cy, r_inner, a1)} '
            f"L{_point(cx, cy, r_outer, a1)} "
            f"A{r_outer},{r_outer} 0 0 1 {_point(cx, cy, r_outer, a2)} "
            f"L{_point(cx, cy, r_inner, a2)} "
            f'A{r_inner},{r_inner} 0 0 0 {_point(cx, cy, r_inner, a1)} Z" fill="{SLATE}"/>'
        )
    hub = f'<circle cx="{cx}" cy="{cy}" r="{r_hub}" fill="{SLATE}"/>'
    return "".join(blades) + hub


def waves(cx: float, cy: float) -> str:
    """Return measurement waves left and right of the shield."""
    out = []
    for i, radius in enumerate((104, 118)):
        width = 9 - i * 2
        opacity = 1.0 - i * 0.35
        for side in (0, 180):
            a1, a2 = side - 28, side + 28
            out.append(
                f'<path d="M{_point(cx, cy, radius, a1)} '
                f'A{radius},{radius} 0 0 1 {_point(cx, cy, radius, a2)}" fill="none" '
                f'stroke="{SLATE}" stroke-width="{width}" stroke-linecap="round" '
                f'opacity="{opacity:.2f}"/>'
            )
    return "".join(out)


def icon_body() -> str:
    """Return the icon artwork on a 256x256 canvas (transparent background)."""
    cx, cy = 128.0, 124.0
    # Alpine shield: flat top with rounded corners, curved sides meeting in a point.
    shield = "M58,40 Q58,30 68,30 L188,30 Q198,30 198,40 L198,118 Q198,186 128,228 Q58,186 58,118 Z"
    arm, half = 24.0, 66.0  # cross arm width and half length
    cross = (
        f'<rect x="{cx - arm / 2}" y="{cy - half / 2 - 12}" width="{arm}" height="{half + 24}" '
        f'rx="2" fill="{WHITE}"/>'
        f'<rect x="{cx - half / 2 - 12}" y="{cy - arm / 2}" width="{half + 24}" height="{arm}" '
        f'rx="2" fill="{WHITE}"/>'
    )
    hub_ring = f'<circle cx="{cx}" cy="{cy}" r="27" fill="{WHITE}"/>'
    return (
        waves(cx, cy) + f'<path d="{shield}" fill="{RED}" stroke="{SLATE}" stroke-width="5" '
        'stroke-linejoin="round"/>' + cross + hub_ring + trefoil(cx, cy, 8.5, 23, 5.5)
    )


def icon_svg() -> str:
    """Return the square icon SVG."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" '
        'viewBox="0 0 256 256" role="img" aria-label="NADAM Switzerland">'
        f"<title>NADAM Switzerland</title>{icon_body()}</svg>\n"
    )


def logo_svg() -> str:
    """Return the landscape logo SVG (icon + wordmark)."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="768" height="256" '
        'viewBox="0 0 768 256" role="img" aria-label="NADAM Switzerland">'
        f"<title>NADAM Switzerland</title><g>{icon_body()}</g>"
        f'<text x="262" y="138" font-family="DejaVu Sans, Arial, sans-serif" '
        f'font-weight="bold" font-size="104" fill="{SLATE}" letter-spacing="4">NADAM</text>'
        f'<rect x="266" y="160" width="60" height="8" fill="{RED}"/>'
        f'<text x="340" y="172" font-family="DejaVu Sans, Arial, sans-serif" '
        f'font-size="34" fill="{SLATE}">Switzerland · nSv/h</text></svg>\n'
    )


def main() -> None:
    """Write SVG and PNG assets."""
    BRAND.mkdir(parents=True, exist_ok=True)
    icon = icon_svg()
    logo = logo_svg()
    (BRAND / "icon.svg").write_text(icon, encoding="utf-8")
    (BRAND / "logo.svg").write_text(logo, encoding="utf-8")
    for name, svg, width, height in (
        ("icon.png", icon, 256, 256),
        ("icon@2x.png", icon, 512, 512),
        ("logo.png", logo, 768, 256),
        ("logo@2x.png", logo, 1536, 512),
    ):
        cairosvg.svg2png(
            bytestring=svg.encode("utf-8"),
            write_to=str(BRAND / name),
            output_width=width,
            output_height=height,
        )


if __name__ == "__main__":
    main()
