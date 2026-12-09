"""Channel 1 (SystemSecrets): 16:9 Mid-Length Mascot Explainer + Animated Diagrams."""

import math
from pathlib import Path
from typing import Dict, Any, List, Tuple

import cairo

from engine.captions import draw_kinetic_captions
from engine.draw import (
    clamp,
    draw_arrow,
    draw_card,
    draw_channel_watermark,
    draw_pill_badge,
    draw_studio_bg,
    draw_text,
    draw_wrapped_text,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    lerp,
    rounded_rect,
    set_hex,
)
from engine.mascot import draw_pip
from engine.pipeline import SceneSpec, ScheduledScene, render_video
from engine.thumbnail import render_thumbnail

W, H = 1920, 1080
ACCENT = "#22D3EE"
AMBER = "#F59E0B"
CORAL = "#FB7185"
MINT = "#34D399"


def _draw_store_floorplan(ctx: cairo.Context, ox: float, oy: float, sw: float, sh: float, highlight: str = "", path_p: float = 0.0, t: float = 0.0):
    """Draw a clean architectural supermarket blueprint with optional animated shopper trail."""
    draw_card(ctx, ox, oy, sw, sh, radius=22, fill_hex="#0F172A", border_hex="#334155", border_w=3.0)

    # Rooms / zones
    zones = [
        ("produce", ox + sw * 0.62, oy + sh * 0.68, sw * 0.33, sh * 0.26, "FRESH PRODUCE", "#14532D", MINT),
        ("bakery", ox + sw * 0.68, oy + sh * 0.06, sw * 0.27, sh * 0.22, "BAKERY", "#78350F", AMBER),
        ("milk", ox + sw * 0.05, oy + sh * 0.06, sw * 0.30, sh * 0.22, "MILK & DAIRY", "#164E63", ACCENT),
        ("checkout", ox + sw * 0.05, oy + sh * 0.72, sw * 0.44, sh * 0.22, "CHECKOUT GAUNTLET", "#4C0519", CORAL),
    ]
    for key, zx, zy, zw, zh, label, fill, stroke in zones:
        is_hi = highlight == key
        pulse = 0.5 + 0.5 * math.sin(t * 7.0) if is_hi else 0.0
        rounded_rect(ctx, zx, zy, zw, zh, 14)
        set_hex(ctx, fill, 0.85 if is_hi else 0.55)
        ctx.fill_preserve()
        set_hex(ctx, stroke, 1.0 if is_hi else 0.45)
        ctx.set_line_width(4.5 + pulse * 3.0 if is_hi else 2.0)
        ctx.stroke()
        draw_text(ctx, label, zx + zw / 2.0, zy + zh / 2.0 + 8, size=22, color_hex="#FFFFFF" if is_hi else "#CBD5E1", align="center")

    # Center aisles
    for i in range(5):
        ax = ox + sw * (0.10 + i * 0.115)
        ay = oy + sh * 0.35
        aw = sw * 0.075
        ah = sh * 0.29
        rounded_rect(ctx, ax, ay, aw, ah, 8)
        set_hex(ctx, "#1E293B", 0.95)
        ctx.fill_preserve()
        set_hex(ctx, "#475569", 0.8)
        ctx.set_line_width(2.0)
        ctx.stroke()
        draw_text(ctx, f"A{i+1}", ax + aw / 2.0, ay + ah / 2.0 + 7, size=18, color_hex="#94A3B8", align="center")

    # Entrance marker (bottom-right)
    ent_x = ox + sw * 0.78
    ent_y = oy + sh
    draw_pill_badge(ctx, "ENTRANCE", ent_x, ent_y - 4, bg_hex=MINT, fg_hex="#090D16", size=18, pad_x=14, pad_y=6, align="center")

    # Animated shopper path from entrance -> produce -> bakery -> back wall (MILK) -> through aisles -> checkout
    waypoints: List[Tuple[float, float]] = [
        (ox + sw * 0.78, oy + sh * 0.92),
        (ox + sw * 0.78, oy + sh * 0.76),
        (ox + sw * 0.86, oy + sh * 0.50),
        (ox + sw * 0.82, oy + sh * 0.24),
        (ox + sw * 0.55, oy + sh * 0.22),
        (ox + sw * 0.20, oy + sh * 0.18),  # Milk!
        (ox + sw * 0.20, oy + sh * 0.31),
        (ox + sw * 0.40, oy + sh * 0.31),
        (ox + sw * 0.40, oy + sh * 0.67),
        (ox + sw * 0.27, oy + sh * 0.82),  # Checkout
    ]

    if path_p > 0.01:
        total_segs = len(waypoints) - 1
        prog = clamp(path_p) * total_segs
        ctx.save()
        set_hex(ctx, AMBER, 0.95)
        ctx.set_line_width(7.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_dash([16, 10])
        ctx.move_to(*waypoints[0])
        cur_pt = waypoints[0]
        for si in range(total_segs):
            if prog >= si + 1:
                ctx.line_to(*waypoints[si + 1])
                cur_pt = waypoints[si + 1]
            elif prog > si:
                frac = prog - si
                nx = lerp(waypoints[si][0], waypoints[si + 1][0], frac)
                ny = lerp(waypoints[si][1], waypoints[si + 1][1], frac)
                ctx.line_to(nx, ny)
                cur_pt = (nx, ny)
                break
        ctx.stroke()
        ctx.restore()

        # Moving shopper dot
        ctx.arc(cur_pt[0], cur_pt[1], 14, 0, 2 * math.pi)
        set_hex(ctx, AMBER, 0.35)
        ctx.fill()
        ctx.arc(cur_pt[0], cur_pt[1], 8.5, 0, 2 * math.pi)
        set_hex(ctx, "#FFFFFF", 1.0)
        ctx.fill()


def _draw_shelf_cutaway(ctx: cairo.Context, ox: float, oy: float, sw: float, sh: float, p: float, t: float):
    draw_card(ctx, ox, oy, sw, sh, radius=22, fill_hex="#0F172A", border_hex="#334155", border_w=3.0)
    draw_text(ctx, "THE EYE-LEVEL SHELF MATRIX", ox + 40, oy + 52, size=28, color_hex=ACCENT)

    tiers = [
        ("TOP SHELF", "Niche / Gourmet Brands", "#334155", "#94A3B8", 0.25),
        ("ADULT EYE LEVEL  (5 ft)", "HIGH-MARGIN BIG BRANDS  —  $$$", "#0E7490", ACCENT, 1.0),
        ("KID EYE LEVEL  (3 ft)", "Sugary Cereal & Mascots", "#92400E", AMBER, 0.85),
        ("BOTTOM SHELF", "Cheapest Store / Generic Brands", "#1E293B", "#64748B", 0.35),
    ]
    row_h = (sh - 120) / 4.0
    for idx, (name, sub, bg, border, hi) in enumerate(tiers):
        appear = ease_out_cubic(clamp((p - idx * 0.14) / 0.35))
        if appear <= 0.01:
            continue
        ry = oy + 82 + idx * row_h
        rx = ox + 38 + (1.0 - appear) * 60
        rw = sw - 76
        rh = row_h - 16
        rounded_rect(ctx, rx, ry, rw, rh, 14)
        set_hex(ctx, bg, 0.9 * appear)
        ctx.fill_preserve()
        set_hex(ctx, border, appear)
        ctx.set_line_width(4.0 if idx in (1, 2) else 2.0)
        ctx.stroke()

        draw_text(ctx, name, rx + 26, ry + rh * 0.44, size=25, color_hex="#FFFFFF", alpha=appear)
        draw_text(ctx, sub, rx + 26, ry + rh * 0.78, size=20, color_hex="#E2E8F0" if idx in (1, 2) else "#94A3B8", bold=False, alpha=appear)

        # Mini product boxes on right side of shelf
        for bi in range(5):
            bx = rx + rw - 245 + bi * 42
            by = ry + 18
            bh = rh - 36
            rounded_rect(ctx, bx, by, 30, bh, 5)
            set_hex(ctx, border, (0.85 if idx in (1, 2) else 0.45) * appear)
            ctx.fill()


def _draw_cart_growth(ctx: cairo.Context, ox: float, oy: float, sw: float, sh: float, p: float):
    draw_card(ctx, ox, oy, sw, sh, radius=22, fill_hex="#0F172A", border_hex="#334155", border_w=3.0)
    draw_text(ctx, "SHOPPING CART VOLUME OVER TIME", ox + 40, oy + 52, size=28, color_hex=AMBER)

    bars = [
        ("1937", "First Cart", 0.34, "#64748B", "40 L"),
        ("1975", "Suburban Boom", 0.64, ACCENT, "115 L"),
        ("2026", "Modern Giant", 1.00, CORAL, "210 L+"),
    ]
    base_y = oy + sh - 85
    max_h = sh - 210
    col_w = (sw - 140) / 3.0
    for idx, (yr, desc, frac, col, vol) in enumerate(bars):
        ap = ease_out_back(clamp((p - idx * 0.2) / 0.45))
        bh = max_h * frac * max(0.0, ap)
        bx = ox + 70 + idx * col_w + 25
        bw = col_w - 50
        by = base_y - bh
        rounded_rect(ctx, bx, by, bw, max(6, bh), 14)
        set_hex(ctx, col, 0.92)
        ctx.fill()
        if ap > 0.3:
            draw_text(ctx, vol, bx + bw / 2.0, by - 16, size=34, color_hex="#FFFFFF", align="center")
        draw_text(ctx, yr, bx + bw / 2.0, base_y + 38, size=28, color_hex=col, align="center")
        draw_text(ctx, desc, bx + bw / 2.0, base_y + 66, size=19, color_hex="#94A3B8", bold=False, align="center")


def _draw_tempo_checkout(ctx: cairo.Context, ox: float, oy: float, sw: float, sh: float, p: float, t: float):
    draw_card(ctx, ox, oy, sw, sh, radius=22, fill_hex="#0F172A", border_hex="#334155", border_w=3.0)
    draw_text(ctx, "TRAP #5: SLOW MUSIC + CHECKOUT GAUNTLET", ox + 40, oy + 52, size=26, color_hex=CORAL)

    # Left half: Metronome / BPM gauge
    cx = ox + sw * 0.28
    cy = oy + sh * 0.56
    ctx.new_sub_path()
    ctx.arc(cx, cy, 130, math.pi, 2 * math.pi)
    set_hex(ctx, "#1E293B", 1.0)
    ctx.set_line_width(22)
    ctx.stroke()

    # Slow zone arc (60 BPM)
    ctx.new_sub_path()
    ctx.arc(cx, cy, 130, math.pi, math.pi * 1.38)
    set_hex(ctx, MINT, 0.95)
    ctx.set_line_width(22)
    ctx.stroke()

    # Swinging needle at slow ~60 BPM (1 Hz)
    angle = -math.pi * 0.78 + math.sin(t * math.pi * 1.1) * 0.22
    nx = cx + math.cos(angle) * 112
    ny = cy + math.sin(angle) * 112
    set_hex(ctx, "#FFFFFF", 1.0)
    ctx.set_line_width(6)
    ctx.move_to(cx, cy)
    ctx.line_to(nx, ny)
    ctx.stroke()
    ctx.arc(cx, cy, 12, 0, 2 * math.pi)
    set_hex(ctx, AMBER, 1.0)
    ctx.fill()

    draw_text(ctx, "60 BPM MUSIC", cx, cy + 52, size=28, color_hex=MINT, align="center")
    draw_text(ctx, "Slower walking = +29% sales", cx, cy + 86, size=21, color_hex="#CBD5E1", bold=False, align="center")

    # Right half: Impulse receipt breakdown
    rx = ox + sw * 0.55
    ry = oy + 105
    rw = sw * 0.40
    rh = sh - 150
    draw_card(ctx, rx, ry, rw, rh, radius=16, fill_hex="#1E293B", border_hex=CORAL, border_w=2.5, shadow=False)
    draw_text(ctx, "YOUR RECEIPT", rx + rw / 2.0, ry + 44, size=26, color_hex="#FFFFFF", align="center")
    items = [
        ("Milk (planned)", "$4.00", MINT),
        ("Bakery pastry", "$6.50", AMBER),
        ("Eye-level brand", "$14.90", AMBER),
        ("Giant cart filler", "$24.00", CORAL),
        ("Checkout snacks", "$9.00", CORAL),
    ]
    shown = int(clamp(p * 1.25) * len(items)) + 1
    total = 0.0
    vals = [4.0, 6.5, 14.9, 24.0, 9.0]
    for idx, (label, price, col) in enumerate(items[:shown]):
        iy = ry + 96 + idx * 52
        total += vals[idx]
        draw_text(ctx, label, rx + 24, iy, size=22, color_hex="#E2E8F0", bold=False)
        draw_text(ctx, price, rx + rw - 24, iy, size=24, color_hex=col, align="right")

    set_hex(ctx, "#475569", 0.9)
    ctx.set_line_width(2)
    ctx.move_to(rx + 24, ry + rh - 76)
    ctx.line_to(rx + rw - 24, ry + rh - 76)
    ctx.stroke()
    draw_text(ctx, "TOTAL", rx + 24, ry + rh - 30, size=28, color_hex="#FFFFFF")
    draw_text(ctx, f"${total:0.2f}", rx + rw - 24, ry + rh - 30, size=34, color_hex=CORAL, align="right")


SCENES: List[SceneSpec] = [
    SceneSpec(
        id="hook",
        narration="Have you ever walked into a supermarket just for a four-dollar carton of milk, and walked out spending sixty bucks? That was not an accident. Every inch of a grocery store is an engineered psychological maze.",
        pose="shocked",
        data={"mode": "floorplan", "highlight": "milk", "path_to": 0.42, "badge": "THE $60 MILK TRAP", "bill": (4.0, 12.0)},
        sfx=[("boom", 0.1, 0.35, None, 0.25), ("pop", 3.6, 0.18, None, 0.20)],
    ),
    SceneSpec(
        id="trap1",
        narration="Trap number one: the forced right-turn entrance. Most shoppers naturally look right when they enter. Stores drop colorful produce and warm bakery smells right at the door to trigger your appetite and slow your walking speed.",
        pose="point_left",
        data={"mode": "floorplan", "highlight": "produce", "path_to": 0.48, "badge": "TRAP 1: RIGHT-TURN FLOW", "bill": (12.0, 21.5)},
        sfx=[("whoosh", 0.05, 0.3, None, 0.18), ("pop", 4.5, 0.18, None, 0.2)],
    ),
    SceneSpec(
        id="trap2",
        narration="Trap number two: the milk anchor. Essentials like milk, eggs, and bread are placed as far from the entrance as physically possible. To reach the back wall, you have to march past dozens of high-margin impulse aisles.",
        pose="point_left",
        data={"mode": "floorplan", "highlight": "milk", "path_to": 1.0, "badge": "TRAP 2: THE BACK-WALL ANCHOR", "bill": (21.5, 34.0)},
        sfx=[("whoosh", 0.05, 0.3, None, 0.18), ("chime", 5.2, 0.3, [440, 554.37, 659.25], 0.18)],
    ),
    SceneSpec(
        id="trap3",
        narration="Trap number three: eye level is buy level. Big brands pay slotting fees to sit right at adult eye height, while sugary cereals sit at kid eye height. Want the real bargain? Always look at the very bottom shelf.",
        pose="thinking",
        data={"mode": "shelf", "badge": "TRAP 3: EYE-LEVEL PRICING", "bill": (34.0, 44.5)},
        sfx=[("pop", 0.1, 0.2, None, 0.22), ("tick", 2.8, 0.12, None, 0.2), ("tick", 5.4, 0.12, None, 0.2)],
    ),
    SceneSpec(
        id="trap4",
        narration="Trap number four: oversized shopping carts. Modern carts are more than twice the size of the originals from nineteen thirty-seven. A half-empty giant cart subtly tricks your brain into thinking you haven't bought enough.",
        pose="shocked",
        data={"mode": "cart", "badge": "TRAP 4: THE GIANT CART ILLUSION", "bill": (44.5, 52.0)},
        sfx=[("whoosh", 0.05, 0.28, None, 0.18), ("boom", 4.0, 0.35, None, 0.22)],
    ),
    SceneSpec(
        id="trap5",
        narration="And trap number five: slow-tempo background music around sixty beats per minute slows your stride, before funneling you into a narrow checkout gauntlet packed with candy while your willpower is exhausted.",
        pose="point_left",
        data={"mode": "checkout", "badge": "TRAP 5: TEMPO & CHECKOUT", "bill": (52.0, 58.4)},
        sfx=[("pop", 0.1, 0.2, None, 0.22), ("alert", 6.2, 0.3, None, 0.2)],
    ),
    SceneSpec(
        id="outro",
        narration="Next time you need milk, grab a hand basket, bring headphones, and walk straight to the back wall. Subscribe to SystemSecrets to see how everyday systems secretly shape your decisions.",
        pose="celebrate",
        pause_after=0.6,
        data={"mode": "floorplan", "highlight": "milk", "path_to": 1.0, "badge": "HOW TO BEAT THE MAZE", "bill": (58.4, 4.0)},
        sfx=[("chime", 0.15, 0.45, [523.25, 659.25, 783.99], 0.22)],
    ),
]


def build(out_dir: Path) -> Dict[str, Any]:
    out_mp4 = out_dir / "videos" / "ch1_system_secrets_supermarket_traps.mp4"
    out_thumb = out_dir / "thumbnails" / "ch1_system_secrets_thumb.png"

    def draw_frame(ctx: cairo.Context, t: float, sc: ScheduledScene, local_t: float, mouth: float):
        draw_studio_bg(ctx, W, H, "#0B1120", "#0F1B33", glow_hex=ACCENT, glow_pos=(0.38, 0.42), glow_alpha=0.14)
        draw_channel_watermark(ctx, W, H, "SYSTEMSECRETS", ACCENT, is_short=False)

        dur = max(0.5, sc.end - sc.start)
        p = clamp(local_t / dur)
        d = sc.spec.data

        # Top title & animated receipt meter
        draw_pill_badge(ctx, d["badge"], 310, 54, bg_hex=AMBER, fg_hex="#090D16", size=22, pad_x=18, pad_y=9)
        b0, b1 = d["bill"]
        cur_bill = lerp(b0, b1, ease_in_out_cubic(p))
        draw_card(ctx, W - 360, 26, 308, 66, radius=14, fill_hex="#1E293B", border_hex=CORAL if cur_bill > 20 else MINT, border_w=2.5, shadow=False)
        draw_text(ctx, "CART TOTAL", W - 336, 66, size=20, color_hex="#94A3B8")
        draw_text(ctx, f"${cur_bill:0.2f}", W - 76, 68, size=32, color_hex=CORAL if cur_bill > 20 else MINT, align="right")

        # Main visual stage on the left (1320 x 720)
        ox, oy, sw, sh = 56, 120, 1340, 725
        mode = d["mode"]
        if mode == "floorplan":
            path_start = 0.0 if sc.spec.id == "hook" else (0.42 if sc.spec.id == "trap1" else 0.48)
            if sc.spec.id == "outro":
                path_p = 1.0
            else:
                path_p = lerp(path_start, d["path_to"], ease_in_out_cubic(clamp(p * 1.15)))
            _draw_store_floorplan(ctx, ox, oy, sw, sh, highlight=d["highlight"], path_p=path_p, t=t)
        elif mode == "shelf":
            _draw_shelf_cutaway(ctx, ox, oy, sw, sh, p=p, t=t)
        elif mode == "cart":
            _draw_cart_growth(ctx, ox, oy, sw, sh, p=p)
        elif mode == "checkout":
            _draw_tempo_checkout(ctx, ox, oy, sw, sh, p=p, t=t)

        # Right side narrator stage with Pip + quick bullet takeaway card
        draw_card(ctx, 1434, 120, 430, 725, radius=22, fill_hex="#0F172A", fill_alpha=0.88, border_hex="#1E293B", border_w=2.5)
        draw_pip(
            ctx,
            cx=1648,
            cy=415,
            scale=1.65,
            t=t,
            pose=sc.spec.pose,
            mouth_open=mouth,
            accent_hex=ACCENT,
            prop="magnifier",
            look_x=-1.0,
        )
        draw_text(ctx, "PIP'S TAKEAWAY", 1648, 678, size=20, color_hex=ACCENT, align="center")
        notes = {
            "hook": "Stores turn a $4 milk run into a $60 trip.",
            "trap1": "Fresh colors + bakery scents slow you down.",
            "trap2": "Essentials at the back maximize aisle exposure.",
            "trap3": "Big brands pay for eye-level shelves.",
            "trap4": "2x larger carts make baskets look empty.",
            "trap5": "60 BPM music + candy gauntlet at checkout.",
            "outro": "Use a hand basket + headphones + go straight back.",
        }
        draw_wrapped_text(ctx, notes[sc.spec.id], 1648, 718, 360, size=24, color_hex="#E2E8F0", bold=False, align="center")

        # Kinetic captions across bottom
        if sc.clip:
            draw_kinetic_captions(ctx, sc.clip.words, t - sc.speech_start, W, H, accent_hex=AMBER, is_short=False, y_center=H * 0.925)

    meta = render_video(
        out_mp4=out_mp4,
        width=W,
        height=H,
        scenes=SCENES,
        draw_frame_fn=draw_frame,
        ambient_bed=True,
        ambient_root_hz=110.0,
        ambient_gain=0.036,
    )

    # Render custom 1280x720 thumbnail
    def draw_thumb_visual(ctx: cairo.Context):
        _draw_store_floorplan(ctx, 645, 76, 585, 568, highlight="milk", path_p=0.92, t=0.5)
        draw_arrow(ctx, 565, 225, 675, 165, color_hex=AMBER, width=10, head_len=28)

    render_thumbnail(
        out_png=out_thumb,
        headline_top="WHY MILK IS",
        headline_bottom="IN THE BACK",
        tag_text="5 HIDDEN TRAPS",
        accent_hex=AMBER,
        bg_top="#0B1120",
        bg_bot="#172554",
        mascot_pose="shocked",
        mascot_prop="magnifier",
        draw_visual_fn=draw_thumb_visual,
    )
    meta["thumbnail"] = str(out_thumb)
    return meta
