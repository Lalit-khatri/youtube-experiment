"""Programmatic 1280x720 YouTube thumbnail generator using Cairo + Mascot."""

from pathlib import Path
from typing import Callable

import cairo

from .draw import draw_pill_badge, draw_studio_bg, draw_text, rounded_rect, set_hex
from .mascot import draw_pip


def render_thumbnail(
    out_png: Path,
    headline_top: str,
    headline_bottom: str,
    tag_text: str,
    accent_hex: str,
    bg_top: str,
    bg_bot: str,
    mascot_pose: str,
    mascot_prop: str,
    draw_visual_fn: Callable[[cairo.Context], None],
):
    w, h = 1280, 720
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)

    draw_studio_bg(ctx, w, h, bg_top, bg_bot, glow_hex=accent_hex, glow_pos=(0.68, 0.48), glow_alpha=0.22)
    draw_visual_fn(ctx)

    # Left dark gradient scrim for razor-sharp headline readability
    scrim = cairo.LinearGradient(0, 0, w * 0.62, 0)
    scrim.add_color_stop_rgba(0.0, 0.03, 0.05, 0.10, 0.92)
    scrim.add_color_stop_rgba(0.75, 0.03, 0.05, 0.10, 0.65)
    scrim.add_color_stop_rgba(1.0, 0.03, 0.05, 0.10, 0.0)
    ctx.set_source(scrim)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    draw_pill_badge(ctx, tag_text, 56, 86, bg_hex=accent_hex, fg_hex="#090D16", size=26, pad_x=20, pad_y=10)
    draw_text(ctx, headline_top, 56, 226, size=70, color_hex="#FFFFFF", bold=True, shadow=True)
    draw_text(ctx, headline_bottom, 56, 314, size=70, color_hex=accent_hex, bold=True, shadow=True)

    # Expressive mascot reaction in bottom-left
    draw_pip(
        ctx,
        cx=210,
        cy=560,
        scale=1.25,
        t=0.4,
        pose=mascot_pose,
        mouth_open=0.65 if mascot_pose == "shocked" else 0.1,
        accent_hex=accent_hex,
        prop=mascot_prop,
        look_x=1.0,
    )

    # Crisp accent border frame
    rounded_rect(ctx, 10, 10, w - 20, h - 20, 16)
    set_hex(ctx, accent_hex, 0.45)
    ctx.set_line_width(4)
    ctx.stroke()

    out_png.parent.mkdir(parents=True, exist_ok=True)
    surf.write_to_png(str(out_png))
    return out_png
