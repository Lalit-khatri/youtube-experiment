"""Channel 4 (ChordSense): 9:16 Vertical Short — Live Synthesized Chords + Physics Visualizer."""

import math
from pathlib import Path
from typing import Dict, Any, List, Set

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
    lerp,
    rounded_rect,
    set_hex,
)
from engine.mascot import draw_pip
from engine.pipeline import SceneSpec, ScheduledScene, render_video

W, H = 1080, 1920
MAJOR_GOLD = "#FBBF24"
MINOR_INDIGO = "#818CF8"
CYAN = "#38BDF8"

C_MAJ = [261.63, 329.63, 392.00]  # C4, E4, G4
C_MIN = [261.63, 311.13, 392.00]  # C4, Eb4, G4


def _draw_piano(ctx: cairo.Context, ox: float, oy: float, pw: float, ph: float, active_notes: Set[str], active_col: str, show_shift: bool = False, shift_p: float = 0.0):
    draw_card(ctx, ox, oy, pw, ph, radius=24, fill_hex="#13102B", border_hex="#312E81", border_w=3.0)
    white_notes = ["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5"]
    pad = 28
    kw = (pw - pad * 2) / len(white_notes)
    kh = ph - pad * 2

    # White keys
    e_center_x = 0.0
    for i, note in enumerate(white_notes):
        kx = ox + pad + i * kw + 3
        ky = oy + pad
        is_on = note in active_notes
        rounded_rect(ctx, kx, ky, kw - 6, kh, 12)
        set_hex(ctx, active_col if is_on else "#F1F5F9", 1.0 if is_on else 0.94)
        ctx.fill_preserve()
        set_hex(ctx, "#0F172A", 0.85)
        ctx.set_line_width(3.0)
        ctx.stroke()
        draw_text(ctx, note[0], kx + (kw - 6) / 2.0, ky + kh - 24, size=30, color_hex="#090D16" if is_on else "#334155", align="center")
        if note == "E4":
            e_center_x = kx + (kw - 6) / 2.0

    # Black keys
    black_positions = [(0, "C#4"), (1, "Eb4"), (3, "F#4"), (4, "Ab4"), (5, "Bb4")]
    eb_center_x = 0.0
    for wi, note in black_positions:
        bw = kw * 0.62
        bh = kh * 0.60
        bx = ox + pad + (wi + 1) * kw - bw / 2.0
        by = oy + pad
        is_on = note in active_notes
        rounded_rect(ctx, bx, by, bw, bh, 10)
        set_hex(ctx, active_col if is_on else "#0F172A", 1.0)
        ctx.fill_preserve()
        set_hex(ctx, "#FFFFFF" if is_on else "#334155", 0.9)
        ctx.set_line_width(3.0)
        ctx.stroke()
        if is_on:
            draw_text(ctx, "Eb", bx + bw / 2.0, by + bh - 20, size=24, color_hex="#090D16", align="center")
        if note == "Eb4":
            eb_center_x = bx + bw / 2.0

    # Animated semitone shift arrow E4 -> Eb4
    if show_shift and shift_p > 0.02:
        draw_arrow(
            ctx,
            e_center_x,
            oy + pad + kh * 0.72,
            eb_center_x,
            oy + pad + kh * 0.44,
            color_hex="#FB7185",
            width=9,
            head_len=26,
            progress=shift_p,
        )
        draw_pill_badge(ctx, "-1 SEMITONE", (e_center_x + eb_center_x) / 2.0, oy + pad - 2, bg_hex="#FB7185", fg_hex="#FFFFFF", size=24, pad_x=18, pad_y=8, align="center")


def _draw_oscilloscope(ctx: cairo.Context, ox: float, oy: float, sw: float, sh: float, freqs: List[float], color_hex: str, label: str, ratio_txt: str, t: float, active: bool = True):
    draw_card(ctx, ox, oy, sw, sh, radius=24, fill_hex="#0F0D24", border_hex=color_hex if active else "#312E81", border_w=3.5 if active else 2.0)
    draw_text(ctx, label, ox + 32, oy + 48, size=26, color_hex=color_hex)
    draw_text(ctx, ratio_txt, ox + sw - 32, oy + 48, size=28, color_hex="#F8FAFC", align="right")

    # Center axis
    mid_y = oy + sh * 0.58
    set_hex(ctx, "#475569", 0.4)
    ctx.set_line_width(1.5)
    ctx.move_to(ox + 28, mid_y)
    ctx.line_to(ox + sw - 28, mid_y)
    ctx.stroke()

    # Draw actual summed physics waveform of the 3 frequencies!
    pts = 220
    amp = sh * 0.29 * (1.0 if active else 0.35)
    # Slow visual frequency scale so human eye clearly sees harmonic locking vs beating
    base = freqs[0]
    ratios = [f / base for f in freqs]

    # Soft glow pass + crisp foreground wave
    for lw, alpha in ((11.0, 0.22), (4.5, 0.96)):
        set_hex(ctx, color_hex, alpha)
        ctx.set_line_width(lw)
        for i in range(pts):
            u = i / float(pts - 1)
            px = ox + 28 + u * (sw - 56)
            theta = u * 2.0 * math.pi * 6.0 - t * 4.5
            y_sum = sum(math.sin(r * theta) for r in ratios) / len(ratios)
            py = mid_y - y_sum * amp
            if i == 0:
                ctx.move_to(px, py)
            else:
                ctx.line_to(px, py)
        ctx.stroke()


SCENES: List[SceneSpec] = [
    SceneSpec(
        id="hook",
        narration="Why does moving a single piano key by one tiny step instantly turn a happy song sad? Put on headphones and listen closely.",
        pose="point_up",
        pause_after=0.25,
        data={"mode": "major_preview", "badge": "THE 1-KEY EMOTION HACK"},
        sfx=[("chime", 0.1, 0.35, C_MAJ, 0.22)],
    ),
    SceneSpec(
        id="major_demo",
        narration="First, hear a bright C Major chord: C, E, and G.",
        pose="celebrate",
        pause_after=2.1,  # 2.1s musical hold window so viewers hear the pure chord!
        data={"mode": "major_hold", "badge": "C MAJOR  (BRIGHT & STABLE)"},
        sfx=[("chord", 3.25, 2.0, C_MAJ, 0.48)],
    ),
    SceneSpec(
        id="minor_demo",
        narration="Now drop just the middle note down one semitone, from E to E-flat.",
        pose="shocked",
        pause_after=2.1,
        data={"mode": "minor_shift", "badge": "C MINOR  (E → Eb)"},
        sfx=[("chord", 4.35, 2.0, C_MIN, 0.48)],
    ),
    SceneSpec(
        id="physics",
        narration="Here is the hidden physics. A major chord locks into a clean four-to-five-to-six frequency ratio, so the sound waves align smoothly. Dropping that middle note creates a ten-to-twelve-to-fifteen ratio, adding subtle microscopic friction your brain feels as tension and longing.",
        pose="thinking",
        pause_after=0.35,
        data={"mode": "compare", "badge": "WAVE PHYSICS: 4:5:6 vs 10:12:15"},
        sfx=[("chord", 2.2, 1.5, C_MAJ, 0.24), ("chord", 8.8, 1.5, C_MIN, 0.24)],
    ),
    SceneSpec(
        id="ab_loop",
        narration="Listen back-to-back: major, then minor, then major, then minor. Follow ChordSense to hear the math hidden inside every song.",
        pose="celebrate",
        pause_after=0.5,
        data={"mode": "ab", "badge": "A / B INSTANT CONTRAST"},
        sfx=[
            ("chord", 1.35, 0.95, C_MAJ, 0.45),
            ("chord", 2.40, 0.95, C_MIN, 0.45),
            ("chord", 3.45, 0.95, C_MAJ, 0.45),
            ("chord", 4.50, 1.05, C_MIN, 0.45),
        ],
    ),
]


def build(out_dir: Path) -> Dict[str, Any]:
    out_mp4 = out_dir / "videos" / "ch4_chord_sense_major_vs_minor_short.mp4"

    def draw_frame(ctx: cairo.Context, t: float, sc: ScheduledScene, local_t: float, mouth: float):
        d = sc.spec.data
        mode = d["mode"]

        # Determine active chord state for frame-accurate visuals
        is_minor = False
        if mode == "minor_shift":
            is_minor = local_t > 2.2
        elif mode == "compare":
            is_minor = local_t > 7.8
        elif mode == "ab":
            is_minor = (2.35 <= local_t < 3.40) or (local_t >= 4.45)

        active_col = MINOR_INDIGO if is_minor else MAJOR_GOLD
        active_freqs = C_MIN if is_minor else C_MAJ
        active_notes = {"C4", "Eb4", "G4"} if is_minor else {"C4", "E4", "G4"}

        bg_top = "#0E0B22" if is_minor else "#141024"
        bg_bot = "#1B153E" if is_minor else "#23192D"
        draw_studio_bg(ctx, W, H, bg_top, bg_bot, grid_hex=active_col, grid_alpha=0.05, glow_hex=active_col, glow_pos=(0.5, 0.44), glow_alpha=0.18)
        draw_channel_watermark(ctx, W, H, "CHORDSENSE", CYAN, is_short=True)

        draw_pill_badge(ctx, d["badge"], W / 2.0, 168, bg_hex=active_col, fg_hex="#090D16", size=30, pad_x=28, pad_y=12, align="center")

        # Pip wearing glowing headphones!
        draw_pip(
            ctx,
            cx=942,
            cy=114,
            scale=0.68,
            t=t,
            pose=sc.spec.pose,
            mouth_open=mouth,
            accent_hex=active_col,
            prop="headphones",
            look_x=-0.8,
            look_y=0.5,
        )

        # Piano keyboard in upper-middle stage
        shift_p = ease_in_out_cubic(clamp((local_t - 1.5) / 1.4)) if mode == "minor_shift" else 0.0
        _draw_piano(
            ctx,
            52,
            245,
            976,
            375,
            active_notes=active_notes,
            active_col=active_col,
            show_shift=(mode == "minor_shift"),
            shift_p=shift_p,
        )

        # Oscilloscope(s) below piano
        if mode == "compare":
            _draw_oscilloscope(ctx, 52, 658, 976, 305, C_MAJ, MAJOR_GOLD, "C MAJOR  (CONSTRUCTIVE LOCK)", "RATIO  4 : 5 : 6", t, active=not is_minor)
            _draw_oscilloscope(ctx, 52, 995, 976, 305, C_MIN, MINOR_INDIGO, "C MINOR  (BEATING TENSION)", "RATIO  10 : 12 : 15", t, active=is_minor)
        else:
            lbl = "C MINOR WAVEFORM  (C - Eb - G)" if is_minor else "C MAJOR WAVEFORM  (C - E - G)"
            rat = "10 : 12 : 15" if is_minor else "4 : 5 : 6"
            _draw_oscilloscope(ctx, 52, 670, 976, 460, active_freqs, active_col, lbl, rat, t, active=True)

            # Live frequency pill readouts
            for idx, (n_lbl, hz) in enumerate(zip(["ROOT (C4)", "THIRD (Eb4)" if is_minor else "THIRD (E4)", "FIFTH (G4)"], active_freqs)):
                bx = 52 + idx * 336
                draw_card(ctx, bx, 1170, 304, 130, radius=18, fill_hex="#13102B", border_hex=active_col if idx == 1 else "#312E81", border_w=3.0 if idx == 1 else 2.0)
                draw_text(ctx, n_lbl, bx + 152, 1218, size=22, color_hex="#CBD5E1", align="center")
                draw_text(ctx, f"{hz:.1f} Hz", bx + 152, 1272, size=36, color_hex=active_col if idx == 1 else "#FFFFFF", align="center")

        if sc.clip:
            draw_kinetic_captions(ctx, sc.clip.words, t - sc.speech_start, W, H, accent_hex=active_col, is_short=True, y_center=1565)

    # IMPORTANT: ambient_bed=False so pure musical chords ring cleanly with zero clash!
    return render_video(
        out_mp4=out_mp4,
        width=W,
        height=H,
        scenes=SCENES,
        draw_frame_fn=draw_frame,
        ambient_bed=False,
    )
