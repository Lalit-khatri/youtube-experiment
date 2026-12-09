"""Reusable 2D vector mascot ('Pip') shared across channels for brand equity."""

import math
import cairo

from .draw import hex_rgb, rounded_rect, set_hex


def draw_pip(
    ctx: cairo.Context,
    cx: float,
    cy: float,
    scale: float = 1.0,
    t: float = 0.0,
    pose: str = "neutral",  # neutral, point_left, point_right, point_up, shocked, thinking, smug, worried, celebrate
    mouth_open: float = 0.0,
    accent_hex: str = "#22D3EE",
    body_hex: str = "#E2E8F0",
    prop: str = "",  # "", "headphones", "magnifier", "chips", "helmet"
    look_x: float = 0.0,
    look_y: float = 0.0,
):
    """Draw Pip centered near (cx, cy) with smooth idle bob, blink, lip-sync, and poses."""
    ctx.save()
    bob = math.sin(t * 3.1) * 5.0 * scale
    tilt = math.sin(t * 1.7) * 0.03
    if pose == "shocked":
        bob += math.sin(t * 28.0) * 2.5 * scale
    elif pose == "celebrate":
        bob = -abs(math.sin(t * 7.5)) * 18.0 * scale

    ctx.translate(cx, cy + bob)
    ctx.rotate(tilt)
    ctx.scale(scale, scale)

    # Ground shadow
    ctx.save()
    ctx.translate(0, 128 - bob / max(scale, 0.01) * 0.6)
    ctx.scale(1.0, 0.28)
    ctx.arc(0, 0, 56, 0, 2 * math.pi)
    ctx.set_source_rgba(0, 0, 0, 0.32)
    ctx.fill()
    ctx.restore()

    # Torso (clean capsule with subtle accent stripe)
    rounded_rect(ctx, -40, 26, 80, 92, 34)
    pat = cairo.LinearGradient(-40, 26, 40, 118)
    r, g, b = hex_rgb(body_hex)
    pat.add_color_stop_rgb(0.0, min(1.0, r * 1.04), min(1.0, g * 1.04), min(1.0, b * 1.04))
    pat.add_color_stop_rgb(1.0, r * 0.78, g * 0.80, b * 0.86)
    ctx.set_source(pat)
    ctx.fill_preserve()
    set_hex(ctx, "#0F172A", 0.9)
    ctx.set_line_width(4.5)
    ctx.stroke()

    # Accent chest badge / tie-bar
    rounded_rect(ctx, -16, 48, 32, 12, 6)
    set_hex(ctx, accent_hex, 1.0)
    ctx.fill()

    # Head (expressive rounded circle)
    ctx.arc(0, -24, 54, 0, 2 * math.pi)
    hpat = cairo.RadialGradient(-16, -42, 6, 0, -24, 58)
    hpat.add_color_stop_rgb(0.0, 1.0, 1.0, 1.0)
    hpat.add_color_stop_rgb(1.0, r * 0.86, g * 0.88, b * 0.92)
    ctx.set_source(hpat)
    ctx.fill_preserve()
    set_hex(ctx, "#0F172A", 0.92)
    ctx.set_line_width(4.5)
    ctx.stroke()

    # Face visor panel (gives crisp studio contrast for eyes & mouth)
    rounded_rect(ctx, -40, -52, 80, 52, 22)
    set_hex(ctx, "#0F172A", 0.96)
    ctx.fill()

    # Blink every ~3.4s
    blink_cycle = t % 3.4
    is_blinking = 3.24 < blink_cycle < 3.36

    # Eyes
    ex_off = max(-4.0, min(4.0, look_x * 4.0))
    ey_off = max(-3.0, min(3.0, look_y * 3.0))
    for side in (-1, 1):
        ex = side * 17 + ex_off
        ey = -31 + ey_off
        if is_blinking and pose != "shocked":
            set_hex(ctx, accent_hex, 1.0)
            ctx.set_line_width(4.0)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(ex - 7, ey)
            ctx.line_to(ex + 7, ey)
            ctx.stroke()
        else:
            er = 9.5 if pose == "shocked" else 7.2
            ctx.arc(ex, ey, er, 0, 2 * math.pi)
            set_hex(ctx, accent_hex, 1.0)
            ctx.fill()
            # Bright specular dot
            ctx.arc(ex - 2.3, ey - 2.3, 2.5, 0, 2 * math.pi)
            set_hex(ctx, "#FFFFFF", 0.95)
            ctx.fill()

        # Eyebrows (expressive emotion!)
        set_hex(ctx, "#F8FAFC", 0.9)
        ctx.set_line_width(3.6)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        if pose == "worried":
            ctx.move_to(ex - 8, ey - 11 - side * 2.5)
            ctx.line_to(ex + 8, ey - 11 + side * 2.5)
        elif pose == "smug":
            y_shift = -15 if side == 1 else -11
            ctx.move_to(ex - 8, ey + y_shift)
            ctx.line_to(ex + 8, ey + y_shift - side * 2.5)
        elif pose == "shocked":
            ctx.move_to(ex - 8, ey - 16)
            ctx.line_to(ex + 8, ey - 16)
        elif pose == "thinking":
            y_shift = -15 if side == -1 else -11
            ctx.move_to(ex - 8, ey + y_shift)
            ctx.line_to(ex + 8, ey + y_shift + 2)
        else:
            ctx.move_to(ex - 7, ey - 13)
            ctx.line_to(ex + 7, ey - 13)
        ctx.stroke()

    # Mouth (audio-envelope driven lip-sync!)
    my = -11
    mo = max(0.0, min(1.0, mouth_open))
    if pose == "shocked":
        ctx.arc(0, my, 6.5 + mo * 4.0, 0, 2 * math.pi)
        set_hex(ctx, "#FB7185", 0.95)
        ctx.fill()
    elif mo > 0.14:
        # Talking mouth
        mw = 10.0 + mo * 7.0
        mh = 3.5 + mo * 8.0
        rounded_rect(ctx, -mw, my - mh / 2.0, mw * 2, mh, mh / 2.0)
        set_hex(ctx, "#F8FAFC", 0.95)
        ctx.fill()
    else:
        set_hex(ctx, "#F8FAFC", 0.95)
        ctx.set_line_width(3.5)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        if pose in ("worried",):
            ctx.move_to(-10, my + 3)
            ctx.curve_to(-4, my - 3, 4, my - 3, 10, my + 3)
        elif pose == "smug":
            ctx.move_to(-9, my + 1)
            ctx.curve_to(0, my + 4, 8, my + 1, 12, my - 4)
        else:
            ctx.move_to(-10, my - 1)
            ctx.curve_to(-4, my + 5, 4, my + 5, 10, my - 1)
        ctx.stroke()

    # Optional head props
    if prop == "headphones":
        set_hex(ctx, accent_hex, 1.0)
        ctx.set_line_width(7.5)
        ctx.arc(0, -24, 58, math.pi * 1.06, math.pi * 1.94)
        ctx.stroke()
        for side in (-1, 1):
            rounded_rect(ctx, side * 52 - 11, -44, 22, 42, 10)
            set_hex(ctx, "#1E293B", 1.0)
            ctx.fill_preserve()
            set_hex(ctx, accent_hex, 1.0)
            ctx.set_line_width(3.5)
            ctx.stroke()
    elif prop == "helmet":
        # Stylized Roman/tactical crest on top of head
        set_hex(ctx, "#EF4444", 0.95)
        ctx.arc(0, -76, 26, math.pi * 1.05, math.pi * 1.95)
        ctx.line_to(16, -72)
        ctx.line_to(-16, -72)
        ctx.close_path()
        ctx.fill()
        set_hex(ctx, "#F59E0B", 1.0)
        rounded_rect(ctx, -22, -77, 44, 9, 4)
        ctx.fill()

    # Floating expressive hands
    def draw_hand(hx, hy, radius=13):
        ctx.arc(hx, hy, radius, 0, 2 * math.pi)
        set_hex(ctx, body_hex, 1.0)
        ctx.fill_preserve()
        set_hex(ctx, "#0F172A", 0.9)
        ctx.set_line_width(3.8)
        ctx.stroke()

    wave = math.sin(t * 5.0) * 6.0
    if pose == "point_left":
        draw_hand(-74, 28 + wave * 0.4)
        draw_hand(54, 72 - wave * 0.3)
    elif pose == "point_right":
        draw_hand(-54, 72 - wave * 0.3)
        draw_hand(74, 28 + wave * 0.4)
    elif pose == "point_up":
        draw_hand(-54, 72)
        draw_hand(60, -18 + wave * 0.5)
    elif pose == "celebrate":
        draw_hand(-66, -14 + wave)
        draw_hand(66, -14 - wave)
    elif pose == "thinking":
        draw_hand(-52, 74)
        draw_hand(28, 12)
    elif pose == "shocked":
        draw_hand(-58, 6)
        draw_hand(58, 6)
    else:
        draw_hand(-56, 68 + wave * 0.4)
        draw_hand(56, 68 - wave * 0.4)

    # Hand props
    if prop == "magnifier":
        ctx.save()
        ctx.translate(74, 16 + wave * 0.4)
        set_hex(ctx, "#F59E0B", 1.0)
        ctx.set_line_width(6.0)
        ctx.move_to(-10, 14)
        ctx.line_to(-22, 30)
        ctx.stroke()
        ctx.arc(4, -2, 19, 0, 2 * math.pi)
        set_hex(ctx, "#38BDF8", 0.30)
        ctx.fill_preserve()
        set_hex(ctx, "#F59E0B", 1.0)
        ctx.set_line_width(5.0)
        ctx.stroke()
        ctx.restore()
    elif prop == "chips":
        for k, col in enumerate(["#F43F5E", "#10B981", "#FBBF24"]):
            rounded_rect(ctx, 52, 54 - k * 10, 28, 9, 4)
            set_hex(ctx, col, 1.0)
            ctx.fill_preserve()
            set_hex(ctx, "#0F172A", 0.85)
            ctx.set_line_width(2.0)
            ctx.stroke()

    ctx.restore()


def draw_mini_agent(ctx: cairo.Context, x: float, y: float, radius: float, color_hex: str, infected: bool = False):
    """Lightweight top-down Pip agent for 120-agent physics simulations."""
    ctx.arc(x, y, radius + 2.0, 0, 2 * math.pi)
    set_hex(ctx, color_hex, 0.22)
    ctx.fill()
    ctx.arc(x, y, radius, 0, 2 * math.pi)
    set_hex(ctx, color_hex, 0.96)
    ctx.fill_preserve()
    set_hex(ctx, "#090D16", 0.85)
    ctx.set_line_width(1.6)
    ctx.stroke()
    if infected:
        # Glowing red core
        ctx.arc(x, y, radius * 0.38, 0, 2 * math.pi)
        set_hex(ctx, "#FFE4E6", 0.95)
        ctx.fill()
