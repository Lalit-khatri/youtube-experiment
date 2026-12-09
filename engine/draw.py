"""Cairo 2D vector drawing helpers, palettes, easing, typography, and charts."""

import math
from typing import List, Sequence, Tuple

import cairo


def hex_rgb(h: str) -> Tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def set_hex(ctx: cairo.Context, h: str, alpha: float = 1.0):
    r, g, b = hex_rgb(h)
    ctx.set_source_rgba(r, g, b, alpha)


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def ease_out_back(t: float) -> float:
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


_BG_CACHE = {}


def draw_studio_bg(
    ctx: cairo.Context,
    w: int,
    h: int,
    top_hex: str,
    bot_hex: str,
    grid_hex: str = "#FFFFFF",
    grid_alpha: float = 0.04,
    grid_step: int = 48,
    glow_hex: str = "#22D3EE",
    glow_pos: Tuple[float, float] = (0.5, 0.35),
    glow_alpha: float = 0.12,
):
    key = (w, h, top_hex, bot_hex, grid_hex, grid_alpha, grid_step, glow_hex, glow_pos, glow_alpha)
    surf = _BG_CACHE.get(key)
    if surf is None:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        bctx = cairo.Context(surf)
        pat = cairo.LinearGradient(0, 0, 0, h)
        r1, g1, b1 = hex_rgb(top_hex)
        r2, g2, b2 = hex_rgb(bot_hex)
        pat.add_color_stop_rgb(0.0, r1, g1, b1)
        pat.add_color_stop_rgb(1.0, r2, g2, b2)
        bctx.set_source(pat)
        bctx.rectangle(0, 0, w, h)
        bctx.fill()

        gx, gy = w * glow_pos[0], h * glow_pos[1]
        rg = cairo.RadialGradient(gx, gy, 10, gx, gy, max(w, h) * 0.6)
        gr, gg, gb = hex_rgb(glow_hex)
        rg.add_color_stop_rgba(0.0, gr, gg, gb, glow_alpha)
        rg.add_color_stop_rgba(1.0, gr, gg, gb, 0.0)
        bctx.set_source(rg)
        bctx.rectangle(0, 0, w, h)
        bctx.fill()

        if grid_alpha > 0:
            set_hex(bctx, grid_hex, grid_alpha)
            for x in range(grid_step // 2, w, grid_step):
                for y in range(grid_step // 2, h, grid_step):
                    bctx.arc(x, y, 1.5, 0, 2 * math.pi)
                    bctx.fill()
        _BG_CACHE[key] = surf

    ctx.set_source_surface(surf, 0, 0)
    ctx.paint()


def rounded_rect(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float):
    r = min(r, w / 2.0, h / 2.0)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_card(
    ctx: cairo.Context,
    x: float,
    y: float,
    w: float,
    h: float,
    radius: float = 20,
    fill_hex: str = "#162033",
    fill_alpha: float = 0.92,
    border_hex: str = "#334155",
    border_alpha: float = 0.8,
    border_w: float = 2.0,
    shadow: bool = True,
):
    if shadow:
        ctx.save()
        rounded_rect(ctx, x + 4, y + 8, w, h, radius)
        ctx.set_source_rgba(0, 0, 0, 0.35)
        ctx.fill()
        ctx.restore()
    rounded_rect(ctx, x, y, w, h, radius)
    set_hex(ctx, fill_hex, fill_alpha)
    ctx.fill_preserve()
    if border_w > 0:
        set_hex(ctx, border_hex, border_alpha)
        ctx.set_line_width(border_w)
        ctx.stroke()
    else:
        ctx.new_path()


def draw_text(
    ctx: cairo.Context,
    text: str,
    x: float,
    y: float,
    size: float = 36,
    color_hex: str = "#F8FAFC",
    alpha: float = 1.0,
    bold: bool = True,
    align: str = "left",
    family: str = "DejaVu Sans",
    shadow: bool = False,
):
    ctx.save()
    weight = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    ext = ctx.text_extents(text)
    if align == "center":
        tx = x - ext.width / 2.0 - ext.x_bearing
    elif align == "right":
        tx = x - ext.width - ext.x_bearing
    else:
        tx = x
    ty = y
    if shadow:
        ctx.set_source_rgba(0, 0, 0, 0.55 * alpha)
        ctx.move_to(tx + 2, ty + 3)
        ctx.show_text(text)
    set_hex(ctx, color_hex, alpha)
    ctx.move_to(tx, ty)
    ctx.show_text(text)
    ctx.restore()
    return ext.width, ext.height


def draw_wrapped_text(
    ctx: cairo.Context,
    text: str,
    x: float,
    y: float,
    max_width: float,
    size: float = 34,
    line_height: float = 1.28,
    color_hex: str = "#F8FAFC",
    alpha: float = 1.0,
    bold: bool = True,
    align: str = "left",
    family: str = "DejaVu Sans",
    shadow: bool = False,
) -> float:
    ctx.save()
    weight = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        test = f"{cur} {w}".strip()
        if ctx.text_extents(test).width <= max_width or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    ctx.restore()

    cy = y
    for line in lines:
        draw_text(ctx, line, x, cy, size=size, color_hex=color_hex, alpha=alpha, bold=bold, align=align, family=family, shadow=shadow)
        cy += size * line_height
    return cy


def draw_pill_badge(
    ctx: cairo.Context,
    text: str,
    x: float,
    y: float,
    bg_hex: str = "#22D3EE",
    fg_hex: str = "#0B1020",
    size: float = 24,
    pad_x: float = 20,
    pad_y: float = 10,
    align: str = "left",
    alpha: float = 1.0,
):
    ctx.save()
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ext = ctx.text_extents(text)
    pw = ext.width + pad_x * 2
    ph = size + pad_y * 2
    bx = x - pw / 2.0 if align == "center" else (x - pw if align == "right" else x)
    by = y - ph / 2.0
    rounded_rect(ctx, bx, by, pw, ph, ph / 2.0)
    set_hex(ctx, bg_hex, alpha)
    ctx.fill()
    set_hex(ctx, fg_hex, alpha)
    ctx.move_to(bx + pad_x - ext.x_bearing, by + ph / 2.0 + ext.height / 2.0 - 1)
    ctx.show_text(text)
    ctx.restore()
    return pw, ph


def draw_arrow(
    ctx: cairo.Context,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color_hex: str = "#F59E0B",
    width: float = 6.0,
    head_len: float = 22.0,
    alpha: float = 1.0,
    progress: float = 1.0,
):
    p = clamp(progress)
    if p <= 0.01:
        return
    ex = lerp(x1, x2, p)
    ey = lerp(y1, y2, p)
    ang = math.atan2(y2 - y1, x2 - x1)
    ctx.save()
    set_hex(ctx, color_hex, alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x1, y1)
    ctx.line_to(ex, ey)
    ctx.stroke()

    if p > 0.25:
        hs = head_len * min(1.0, (p - 0.25) / 0.25)
        ctx.move_to(ex, ey)
        ctx.line_to(ex - hs * math.cos(ang - 0.45), ey - hs * math.sin(ang - 0.45))
        ctx.line_to(ex - hs * math.cos(ang + 0.45), ey - hs * math.sin(ang + 0.45))
        ctx.close_path()
        ctx.fill()
    ctx.restore()


def draw_channel_watermark(ctx: cairo.Context, w: int, h: int, name: str, accent_hex: str, is_short: bool = False):
    if is_short:
        draw_pill_badge(ctx, name, 44, 72, bg_hex="#0F172A", fg_hex=accent_hex, size=24, pad_x=18, pad_y=9, align="left", alpha=0.88)
    else:
        draw_pill_badge(ctx, name, 52, 54, bg_hex="#0F172A", fg_hex=accent_hex, size=22, pad_x=18, pad_y=9, align="left", alpha=0.88)
