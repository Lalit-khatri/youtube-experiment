"""Channel 2 (AtlasOrigins): 9:16 Vertical Short — Animated Overhead Battle Map."""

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
    ease_in_out_cubic,
    ease_out_cubic,
    lerp,
    rounded_rect,
    set_hex,
)
from engine.mascot import draw_pip
from engine.pipeline import SceneSpec, ScheduledScene, render_video

W, H = 1080, 1920
ROME_RED = "#EF4444"
CARTH_GOLD = "#F59E0B"
AFRICA_AMBER = "#FBBF24"
RIVER_BLUE = "#38BDF8"


def _draw_unit_block(ctx: cairo.Context, cx: float, cy: float, bw: float, bh: float, angle: float, fill: str, border: str, label: str = ""):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(angle)
    # Shadow
    rounded_rect(ctx, -bw / 2.0 + 4, -bh / 2.0 + 6, bw, bh, 8)
    ctx.set_source_rgba(0, 0, 0, 0.42)
    ctx.fill()
    # Unit body
    rounded_rect(ctx, -bw / 2.0, -bh / 2.0, bw, bh, 8)
    set_hex(ctx, fill, 0.95)
    ctx.fill_preserve()
    set_hex(ctx, border, 1.0)
    ctx.set_line_width(3.0)
    ctx.stroke()
    # Military NATO-style cross diagonal accent
    set_hex(ctx, "#090D16", 0.25)
    ctx.set_line_width(2.0)
    ctx.move_to(-bw / 2.0 + 6, -bh / 2.0 + 6)
    ctx.line_to(bw / 2.0 - 6, bh / 2.0 - 6)
    ctx.move_to(bw / 2.0 - 6, -bh / 2.0 + 6)
    ctx.line_to(-bw / 2.0 + 6, bh / 2.0 - 6)
    ctx.stroke()
    if label:
        draw_text(ctx, label, 0, 7, size=18, color_hex="#FFFFFF", align="center", shadow=True)
    ctx.restore()


def _draw_battlefield(ctx: cairo.Context, ox: float, oy: float, mw: float, mh: float, phase: float, t: float):
    """
    phase in [0.0 .. 4.0]:
      0.0-1.0: Setup (86k Roman red block vs Hannibal's convex gold arc)
      1.0-2.0: Roman center pushes hard; Hannibal's thin center bows backward into concave U-pocket
      2.0-3.0: Heavy African flanks pivot inward + cavalry sweeps behind Romans
      3.0-4.0: Full double envelopment closed; red pocket shrinks
    """
    draw_card(ctx, ox, oy, mw, mh, radius=28, fill_hex="#1C1712", border_hex="#786348", border_w=3.5)

    # Subtle topographic contour arcs
    ctx.save()
    rounded_rect(ctx, ox, oy, mw, mh, 28)
    ctx.clip()

    set_hex(ctx, "#D6C5A9", 0.06)
    ctx.set_line_width(2.0)
    for k in range(1, 6):
        ctx.arc(ox + mw * 0.92, oy + mh * 0.15, k * 140, 0, 2 * math.pi)
        ctx.stroke()

    # Aufidus River flowing along the left flank
    ctx.move_to(ox + 75, oy - 10)
    ctx.curve_to(ox + 125, oy + mh * 0.30, ox + 35, oy + mh * 0.65, ox + 95, oy + mh + 10)
    set_hex(ctx, RIVER_BLUE, 0.35)
    ctx.set_line_width(54)
    ctx.stroke()
    ctx.move_to(ox + 75, oy - 10)
    ctx.curve_to(ox + 125, oy + mh * 0.30, ox + 35, oy + mh * 0.65, ox + 95, oy + mh + 10)
    set_hex(ctx, RIVER_BLUE, 0.72)
    ctx.set_line_width(26)
    ctx.stroke()
    ctx.save()
    ctx.translate(ox + 58, oy + mh * 0.52)
    ctx.rotate(-math.pi / 2)
    draw_text(ctx, "AUFIDUS RIVER", 0, 0, size=20, color_hex="#BAE6FD", align="center")
    ctx.restore()

    # Phase interpolation variables
    p_push = ease_in_out_cubic(clamp(phase - 1.0))
    p_clamp = ease_in_out_cubic(clamp(phase - 2.0))
    p_crush = ease_in_out_cubic(clamp(phase - 3.0))

    cx = ox + mw * 0.54
    cy = oy + mh * 0.50

    # 1. ROMAN INFANTRY MASS (starts bottom, surges upward into the trap, then gets compressed)
    rome_y = lerp(oy + mh * 0.72, cy + 12, p_push)
    rome_w = lerp(380, 285, p_clamp) * lerp(1.0, 0.72, p_crush)
    rome_h = lerp(175, 220, p_push) * lerp(1.0, 0.75, p_crush)

    # Draw 3x2 grid of Roman legion blocks
    cols, rows = 3, 2
    gap = 12
    bw = (rome_w - gap * (cols - 1)) / cols
    bh = (rome_h - gap * (rows - 1)) / rows
    for r in range(rows):
        for c in range(cols):
            bx = cx - rome_w / 2.0 + bw / 2.0 + c * (bw + gap)
            by = rome_y - rome_h / 2.0 + bh / 2.0 + r * (bh + gap)
            _draw_unit_block(ctx, bx, by, bw, bh, 0.0, ROME_RED, "#FCA5A5", "LEG" if p_crush < 0.7 else "")

    # 2. HANNIBAL'S CENTER LINE (5 flexible segments: convex bow -> concave U-trap!)
    for idx in range(5):
        u = (idx - 2) / 2.0  # -1.0 .. +1.0
        # Convex bow initially (+55 at center), flips to concave pocket (-125 at center) as Romans push!
        bow_init = (1.0 - u * u) * 78.0
        bow_trap = -(1.0 - u * u) * 145.0
        y_off = lerp(bow_init, bow_trap, p_push)
        ux = cx + u * lerp(195, 160, p_clamp)
        uy = oy + mh * 0.36 + y_off - p_push * 35
        ang = lerp(-u * 0.36, u * 0.52, p_push)
        _draw_unit_block(ctx, ux, uy, 82, 34, ang, CARTH_GOLD, "#FEF08A")

    # 3. HEAVY AFRICAN INFANTRY FLANKS (hold position, then wheel inward to clamp the Roman sides!)
    for side in (-1, 1):
        fx = cx + side * lerp(265, 198, p_clamp)
        fy = lerp(oy + mh * 0.34, cy + 16, p_push * 0.65 + p_clamp * 0.35)
        fang = side * lerp(0.15, math.pi * 0.48, p_clamp)
        _draw_unit_block(ctx, fx, fy, 118, 46, fang, "#D97706", "#FDE68A", "FLANK")
        if 0.05 < p_clamp < 0.98:
            draw_arrow(
                ctx,
                fx + side * 20,
                fy,
                cx + side * 125,
                cy + 20,
                color_hex=AFRICA_AMBER,
                width=7,
                head_len=24,
                progress=p_clamp,
            )

    # 4. CARTHAGINIAN CAVALRY (sweeps around the rear to slam the back door!)
    if phase >= 1.5:
        cav_p = ease_in_out_cubic(clamp((phase - 1.6) / 1.3))
        # Path from right flank around bottom behind Roman block
        cav_x = lerp(ox + mw * 0.88, cx, cav_p)
        cav_y = lerp(oy + mh * 0.56, rome_y + rome_h / 2.0 + 52, cav_p)
        _draw_unit_block(ctx, cav_x - 58, cav_y, 108, 38, 0.0, "#B45309", "#FEF08A", "CAV")
        _draw_unit_block(ctx, cav_x + 58, cav_y, 108, 38, 0.0, "#B45309", "#FEF08A", "CAV")
        if cav_p < 0.95:
            draw_arrow(ctx, ox + mw * 0.86, oy + mh * 0.58, cx + 65, rome_y + rome_h / 2.0 + 52, color_hex="#FDE047", width=6, head_len=22, progress=cav_p)

    # Push arrows during Phase 1->2
    if 0.8 < phase < 2.2:
        ap = clamp((phase - 0.8) / 0.8)
        draw_arrow(ctx, cx, oy + mh * 0.82, cx, cy + 95, color_hex="#FCA5A5", width=8, head_len=24, alpha=0.85, progress=ap)

    # Encirclement ring glow in Phase 3->4
    if p_crush > 0.05:
        pulse = 0.6 + 0.4 * math.sin(t * 8.0)
        ctx.arc(cx, cy + 12, lerp(235, 190, p_crush), 0, 2 * math.pi)
        set_hex(ctx, CARTH_GOLD, 0.45 * p_crush * pulse)
        ctx.set_line_width(8)
        ctx.set_dash([18, 12])
        ctx.stroke()
        ctx.set_dash([])

    ctx.restore()


SCENES: List[SceneSpec] = [
    SceneSpec(
        id="hook",
        narration="In two sixteen BC, Hannibal was outnumbered nearly two to one by eighty-six thousand Roman soldiers. What he drew in the dirt that morning is still taught in every military academy today.",
        pose="point_up",
        data={"phase_range": (0.0, 0.95), "title": "CANNAE • 216 BCE", "rome": (86000, 86000), "carth": (50000, 50000)},
        sfx=[("boom", 0.08, 0.4, None, 0.28)],
    ),
    SceneSpec(
        id="setup",
        narration="Instead of building a thick center, Hannibal bowed his weakest troops forward like a crescent, hiding his heaviest African infantry behind both edges.",
        pose="thinking",
        data={"phase_range": (0.95, 1.15), "title": "PHASE 1: THE BAIT", "rome": (86000, 86000), "carth": (50000, 49500)},
        sfx=[("whoosh", 0.05, 0.3, None, 0.18)],
    ),
    SceneSpec(
        id="pocket",
        narration="The massive Roman column smashed forward, thinking they were winning. On command, Hannibal's center bent slowly backward, turning the crescent inside out into a giant U-shaped pocket.",
        pose="shocked",
        data={"phase_range": (1.15, 2.05), "title": "PHASE 2: THE POCKET", "rome": (86000, 81000), "carth": (49500, 47000)},
        sfx=[("boom", 0.2, 0.35, None, 0.25), ("whoosh", 3.5, 0.35, None, 0.20)],
    ),
    SceneSpec(
        id="clamp",
        narration="Then the trap snapped shut. His heavy African flanks wheeled ninety degrees inward, while his cavalry swept behind the Romans to slam the back door.",
        pose="point_left",
        data={"phase_range": (2.05, 3.05), "title": "PHASE 3: DOUBLE ENVELOPMENT", "rome": (81000, 52000), "carth": (47000, 45000)},
        sfx=[("alert", 0.15, 0.3, None, 0.24), ("boom", 2.8, 0.4, None, 0.28)],
    ),
    SceneSpec(
        id="aftermath",
        narration="Packed too tightly to even swing their swords, over fifty thousand Romans fell in a single afternoon. Follow AtlasOrigins for history's wildest tactical maps.",
        pose="worried",
        pause_after=0.5,
        data={"phase_range": (3.05, 4.0), "title": "RESULT: COMPLETE ENCIRCLEMENT", "rome": (52000, 26000), "carth": (45000, 44000)},
        sfx=[("boom", 0.1, 0.5, None, 0.28)],
    ),
]


def build(out_dir: Path) -> Dict[str, Any]:
    out_mp4 = out_dir / "videos" / "ch2_atlas_origins_cannae_short.mp4"

    def draw_frame(ctx: cairo.Context, t: float, sc: ScheduledScene, local_t: float, mouth: float):
        draw_studio_bg(ctx, W, H, "#16110D", "#231A12", grid_hex="#F59E0B", grid_alpha=0.04, glow_hex=CARTH_GOLD, glow_pos=(0.5, 0.45), glow_alpha=0.14)
        draw_channel_watermark(ctx, W, H, "ATLASORIGINS", CARTH_GOLD, is_short=True)

        dur = max(0.5, sc.end - sc.start)
        p = clamp(local_t / dur)
        d = sc.spec.data
        phase = lerp(d["phase_range"][0], d["phase_range"][1], ease_in_out_cubic(p))

        # Top headline banner
        draw_pill_badge(ctx, d["title"], W / 2.0, 164, bg_hex=CARTH_GOLD, fg_hex="#16110D", size=30, pad_x=28, pad_y=12, align="center")

        # Live army strength scoreboard
        rome_n = int(lerp(d["rome"][0], d["rome"][1], p))
        carth_n = int(lerp(d["carth"][0], d["carth"][1], p))
        draw_card(ctx, 52, 224, 468, 118, radius=18, fill_hex="#231214", border_hex=ROME_RED, border_w=3.0)
        draw_text(ctx, "ROME", 84, 264, size=24, color_hex="#FCA5A5")
        draw_text(ctx, f"{rome_n:,}", 84, 318, size=48, color_hex="#FFFFFF")

        draw_card(ctx, 560, 224, 468, 118, radius=18, fill_hex="#241B0E", border_hex=CARTH_GOLD, border_w=3.0)
        draw_text(ctx, "CARTHAGE (HANNIBAL)", 592, 264, size=24, color_hex="#FDE68A")
        draw_text(ctx, f"{carth_n:,}", 592, 318, size=48, color_hex="#FFFFFF")

        # Main animated battlefield map
        _draw_battlefield(ctx, 52, 372, 976, 980, phase=phase, t=t)

        # Mascot Pip narrator badge tucked cleanly in top-right corner of screen
        draw_pip(
            ctx,
            cx=942,
            cy=114,
            scale=0.68,
            t=t,
            pose=sc.spec.pose,
            mouth_open=mouth,
            accent_hex=CARTH_GOLD,
            prop="helmet",
            look_x=-1.0,
            look_y=0.6,
        )

        # Bottom legend strip above captions
        draw_text(ctx, "■ ROMAN LEGIONS       ■ HANNIBAL'S LINE       ■ HEAVY FLANKS & CAVALRY", W / 2.0, 1406, size=22, color_hex="#D6C5A9", align="center")

        if sc.clip:
            draw_kinetic_captions(ctx, sc.clip.words, t - sc.speech_start, W, H, accent_hex=CARTH_GOLD, is_short=True, y_center=1565)

    return render_video(
        out_mp4=out_mp4,
        width=W,
        height=H,
        scenes=SCENES,
        draw_frame_fn=draw_frame,
        ambient_bed=True,
        ambient_root_hz=82.4,
        ambient_gain=0.04,
    )
