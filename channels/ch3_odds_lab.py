"""Channel 3 (OddsLab): 9:16 Vertical Short — Real Monte Carlo Martingale Simulation."""

import math
import random
from pathlib import Path
from typing import Dict, Any, List, Tuple

import cairo

from engine.captions import draw_kinetic_captions
from engine.draw import (
    clamp,
    draw_card,
    draw_channel_watermark,
    draw_pill_badge,
    draw_studio_bg,
    draw_text,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    lerp,
    rounded_rect,
    set_hex,
)
from engine.mascot import draw_pip
from engine.pipeline import SceneSpec, ScheduledScene, render_video

W, H = 1080, 1920
MINT = "#10B981"
RED = "#F43F5E"
GOLD = "#FBBF24"
GREEN_ZERO = "#22C55E"


def _run_martingale_sim(n_players: int = 1000, max_spins: int = 250, start_bank: int = 1000, base_bet: int = 10) -> Dict[str, Any]:
    """Run an actual seeded American-roulette (18/38) Martingale Monte Carlo simulation."""
    rng = random.Random(2026)
    p_win = 18.0 / 38.0
    sample_curves: List[List[int]] = []
    busted_count = 0
    final_banks: List[int] = []

    for i in range(n_players):
        bank = start_bank
        bet = base_bet
        curve = [bank]
        busted = False
        for _ in range(max_spins):
            if bank < bet:
                busted = True
                bank = 0
                curve.append(0)
                continue
            if rng.random() < p_win:
                bank += bet
                bet = base_bet
            else:
                bank -= bet
                bet *= 2
                if bank <= 0:
                    bank = 0
                    busted = True
            curve.append(bank)
        if busted:
            busted_count += 1
        final_banks.append(bank)
        if i < 28:
            sample_curves.append(curve)

    # Pick one dramatic hero curve that climbs nicely then cliff-dives to $0
    hero_curve = None
    for c in sample_curves:
        if max(c) >= 1350 and c[-1] == 0:
            hero_curve = c
            break
    if hero_curve is None:
        hero_curve = sample_curves[0]

    avg_final = sum(final_banks) / float(n_players)
    return {
        "n_players": n_players,
        "max_spins": max_spins,
        "busted_pct": round(100.0 * busted_count / n_players, 1),
        "survived_pct": round(100.0 * (n_players - busted_count) / n_players, 1),
        "avg_final": round(avg_final),
        "sample_curves": sample_curves,
        "hero_curve": hero_curve,
    }


SIM = _run_martingale_sim()


def _draw_roulette_wheel(ctx: cairo.Context, cx: float, cy: float, radius: float, t: float, highlight_zero: bool = False):
    slots = 38
    rot = t * 1.4
    for i in range(slots):
        a0 = rot + (i / slots) * 2 * math.pi
        a1 = rot + ((i + 1) / slots) * 2 * math.pi
        ctx.move_to(cx, cy)
        ctx.arc(cx, cy, radius, a0, a1)
        ctx.close_path()
        if i in (0, 19):
            set_hex(ctx, GREEN_ZERO, 1.0)
        elif i % 2 == 0:
            set_hex(ctx, "#DC2626", 0.92)
        else:
            set_hex(ctx, "#1E293B", 0.95)
        ctx.fill()
    # Center hub
    ctx.arc(cx, cy, radius * 0.56, 0, 2 * math.pi)
    set_hex(ctx, "#0B1614", 1.0)
    ctx.fill_preserve()
    set_hex(ctx, GOLD, 0.85)
    ctx.set_line_width(4.0)
    ctx.stroke()

    if highlight_zero:
        pulse = 0.5 + 0.5 * math.sin(t * 10.0)
        ctx.arc(cx, cy, radius + 12, 0, 2 * math.pi)
        set_hex(ctx, GREEN_ZERO, 0.45 + 0.4 * pulse)
        ctx.set_line_width(8.0)
        ctx.stroke()
        draw_text(ctx, "0 & 00", cx, cy - 4, size=48, color_hex=GREEN_ZERO, align="center")
        draw_text(ctx, "47.4% WIN", cx, cy + 44, size=28, color_hex="#F8FAFC", align="center")
    else:
        draw_text(ctx, "18 / 38", cx, cy + 12, size=44, color_hex=GOLD, align="center")


def _draw_doubling_ladder(ctx: cairo.Context, ox: float, oy: float, bw: float, bh: float, p: float):
    draw_card(ctx, ox, oy, bw, bh, radius=24, fill_hex="#0C1F1C", border_hex="#1E4A42", border_w=3.0)
    draw_text(ctx, "EXPONENTIAL BET DOUBLING", ox + bw / 2.0, oy + 54, size=28, color_hex=GOLD, align="center")

    bets = [10, 20, 40, 80, 160, 320, 640, 1280]
    shown = max(1, min(len(bets), int(p * (len(bets) + 1.2))))
    base_y = oy + bh - 82
    max_bar_h = bh - 200
    col_w = (bw - 72) / len(bets)

    for i in range(shown):
        val = bets[i]
        # Log-hybrid height so early bets are visible and final bar explodes
        h_frac = (math.log2(val / 5.0) / math.log2(1280 / 5.0)) ** 1.45
        ap = ease_out_back(clamp((p * (len(bets) + 1.0)) - i))
        bar_h = max(18, max_bar_h * h_frac * max(0.0, ap))
        bx = ox + 36 + i * col_w + 8
        cw = col_w - 16
        by = base_y - bar_h
        col = RED if val >= 320 else (GOLD if val >= 80 else MINT)
        rounded_rect(ctx, bx, by, cw, bar_h, 10)
        set_hex(ctx, col, 0.94)
        ctx.fill()
        draw_text(ctx, f"${val}", bx + cw / 2.0, by - 14, size=22, color_hex="#FFFFFF", align="center")
        draw_text(ctx, f"L{i+1}", bx + cw / 2.0, base_y + 34, size=22, color_hex="#94A3B8", align="center")

    if shown >= 7:
        draw_pill_badge(ctx, "BANKROLL LIMIT HIT: $1,000 → $0", ox + bw / 2.0, oy + 114, bg_hex=RED, fg_hex="#FFFFFF", size=24, pad_x=22, pad_y=10, align="center")


def _draw_equity_curves(ctx: cairo.Context, ox: float, oy: float, cw: float, ch: float, progress: float, multi: bool = False):
    draw_card(ctx, ox, oy, cw, ch, radius=24, fill_hex="#0C1F1C", border_hex="#1E4A42", border_w=3.0)
    title = "1,000 SIMULATED PLAYERS (250 SPINS)" if multi else "SINGLE PLAYER BANKROLL CURVE"
    draw_text(ctx, title, ox + cw / 2.0, oy + 52, size=26, color_hex=MINT if not multi else GOLD, align="center")

    gx, gy = ox + 84, oy + 96
    gw, gh = cw - 124, ch - 168
    max_y = 2200.0

    # Grid lines
    for y_val in (0, 500, 1000, 1500, 2000):
        yy = gy + gh * (1.0 - y_val / max_y)
        set_hex(ctx, "#334155", 0.55)
        ctx.set_line_width(1.5)
        ctx.move_to(gx, yy)
        ctx.line_to(gx + gw, yy)
        ctx.stroke()
        draw_text(ctx, f"${y_val}", gx - 12, yy + 7, size=20, color_hex="#94A3B8", align="right")

    # $1000 start dashed baseline
    y_start = gy + gh * (1.0 - 1000.0 / max_y)
    set_hex(ctx, GOLD, 0.45)
    ctx.set_line_width(2.0)
    ctx.set_dash([10, 8])
    ctx.move_to(gx, y_start)
    ctx.line_to(gx + gw, y_start)
    ctx.stroke()
    ctx.set_dash([])

    curves = SIM["sample_curves"] if multi else [SIM["hero_curve"]]
    max_steps = SIM["max_spins"]
    cur_step = max(2, int(clamp(progress) * max_steps))

    for ci, curve in enumerate(curves):
        is_hero = (not multi) or (ci == 0)
        busted = curve[min(cur_step, len(curve) - 1)] == 0
        col = RED if busted else MINT
        alpha = 0.96 if is_hero else 0.34
        lw = 5.5 if is_hero else 2.2
        set_hex(ctx, col, alpha)
        ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for s in range(min(cur_step, len(curve))):
            px = gx + (s / float(max_steps)) * gw
            py = gy + gh * (1.0 - min(max_y, curve[s]) / max_y)
            if s == 0:
                ctx.move_to(px, py)
            else:
                ctx.line_to(px, py)
        ctx.stroke()

    draw_text(ctx, f"SPIN {cur_step} / {max_steps}", gx + gw, gy + gh + 40, size=22, color_hex="#CBD5E1", align="right")


def _draw_results_summary(ctx: cairo.Context, ox: float, oy: float, cw: float, ch: float, p: float):
    draw_card(ctx, ox, oy, cw, ch, radius=24, fill_hex="#0C1F1C", border_hex=RED, border_w=3.5)
    draw_text(ctx, "1,000-PLAYER SIMULATION VERDICT", ox + cw / 2.0, oy + 62, size=28, color_hex=GOLD, align="center")

    bp = SIM["busted_pct"]
    sp = SIM["survived_pct"]
    anim = ease_out_cubic(p)

    # Big red bust bar
    draw_text(ctx, f"WENT BANKRUPT ($0):  {bp * anim:.1f}%", ox + 52, oy + 148, size=32, color_hex=RED)
    rounded_rect(ctx, ox + 52, oy + 170, cw - 104, 62, 16)
    set_hex(ctx, "#1E293B", 1.0)
    ctx.fill()
    rounded_rect(ctx, ox + 52, oy + 170, max(24, (cw - 104) * (bp / 100.0) * anim), 62, 16)
    set_hex(ctx, RED, 0.95)
    ctx.fill()

    # Survivor bar
    draw_text(ctx, f"SURVIVED 250 SPINS:  {sp * anim:.1f}%", ox + 52, oy + 296, size=32, color_hex=MINT)
    rounded_rect(ctx, ox + 52, oy + 318, cw - 104, 62, 16)
    set_hex(ctx, "#1E293B", 1.0)
    ctx.fill()
    rounded_rect(ctx, ox + 52, oy + 318, max(24, (cw - 104) * (sp / 100.0) * anim), 62, 16)
    set_hex(ctx, MINT, 0.95)
    ctx.fill()

    # Expected value callout
    draw_card(ctx, ox + 52, oy + 422, cw - 104, 150, radius=18, fill_hex="#132A26", border_hex=GOLD, border_w=2.5, shadow=False)
    draw_text(ctx, "AVERAGE ENDING BANKROLL (STARTED $1,000)", ox + cw / 2.0, oy + 472, size=22, color_hex="#CBD5E1", align="center")
    draw_text(ctx, f"${int(lerp(1000, SIM['avg_final'], anim)):,}", ox + cw / 2.0, oy + 544, size=62, color_hex=GOLD, align="center")


SCENES: List[SceneSpec] = [
    SceneSpec(
        id="hook",
        narration="What if I told you there's a roulette trick that wins almost every single session, until it silently wipes out your entire bankroll? It's called the Martingale strategy.",
        pose="smug",
        data={"mode": "wheel", "highlight_zero": False, "badge": "THE MARTINGALE TRAP"},
        sfx=[("pop", 0.1, 0.2, None, 0.22)],
    ),
    SceneSpec(
        id="rule",
        narration="The rule sounds unbeatable: bet ten dollars on red. Every time you lose, double your bet—twenty, forty, eighty, one sixty—so a single win recovers every loss plus ten dollars profit.",
        pose="point_up",
        data={"mode": "ladder", "badge": "DOUBLE AFTER EVERY LOSS"},
        sfx=[("tick", 1.2, 0.1, None, 0.22), ("tick", 2.8, 0.1, None, 0.22), ("tick", 4.1, 0.1, None, 0.22), ("boom", 6.2, 0.35, None, 0.25)],
    ),
    SceneSpec(
        id="illusion",
        narration="Watch what happens in a real simulation. At first, your profit climbs like a staircase—ten dollars up, ten dollars up—making you feel like you hacked the casino.",
        pose="smug",
        data={"mode": "single_climb", "badge": "THE STAIRCASE ILLUSION"},
        sfx=[("chime", 1.8, 0.25, [523.25, 659.25], 0.18), ("chime", 3.6, 0.25, [587.33, 739.99], 0.18)],
    ),
    SceneSpec(
        id="cliff",
        narration="Then one cold streak hits. Because of the green zero and double zero, your odds are only forty-seven point four percent. Just seven losses in a row demand a twelve-hundred-eighty dollar bet, and your balance drops straight to zero.",
        pose="shocked",
        data={"mode": "single_crash", "badge": "7 LOSSES = TOTAL WIPEOUT"},
        sfx=[("alert", 0.2, 0.3, None, 0.25), ("boom", 5.8, 0.45, None, 0.32)],
    ),
    SceneSpec(
        id="monte_carlo",
        narration=f"Across one thousand simulated players starting with one thousand dollars, {int(round(SIM['busted_pct']))} percent went completely broke within two hundred fifty spins. You never beat the house edge—you just trade small losses for one catastrophic crash. Follow OddsLab for more math traps.",
        pose="worried",
        pause_after=0.5,
        data={"mode": "verdict", "badge": "1,000-PLAYER MONTE CARLO"},
        sfx=[("whoosh", 0.05, 0.25, None, 0.18), ("boom", 2.5, 0.38, None, 0.26)],
    ),
]


def build(out_dir: Path) -> Dict[str, Any]:
    out_mp4 = out_dir / "videos" / "ch3_odds_lab_martingale_short.mp4"

    def draw_frame(ctx: cairo.Context, t: float, sc: ScheduledScene, local_t: float, mouth: float):
        draw_studio_bg(ctx, W, H, "#061311", "#0C2420", grid_hex=MINT, grid_alpha=0.045, glow_hex=MINT, glow_pos=(0.5, 0.38), glow_alpha=0.14)
        draw_channel_watermark(ctx, W, H, "ODDSLAB", MINT, is_short=True)

        dur = max(0.5, sc.end - sc.start)
        p = clamp(local_t / dur)
        d = sc.spec.data
        mode = d["mode"]

        draw_pill_badge(ctx, d["badge"], W / 2.0, 168, bg_hex=GOLD, fg_hex="#090D16", size=30, pad_x=28, pad_y=12, align="center")

        # Pip mascot positioned cleanly in upper-right corner
        draw_pip(
            ctx,
            cx=942,
            cy=114,
            scale=0.68,
            t=t,
            pose=sc.spec.pose,
            mouth_open=mouth,
            accent_hex=MINT,
            prop="chips",
            look_x=-0.9,
            look_y=0.5,
        )

        # Center visual stage (976 x 1060)
        if mode == "wheel":
            draw_card(ctx, 52, 240, 976, 1080, radius=28, fill_hex="#0B1E1B", border_hex="#1E4A42", border_w=3.0)
            _draw_roulette_wheel(ctx, W / 2.0, 650, 290, t, highlight_zero=(p > 0.55))
            draw_text(ctx, "START BANKROLL: $1,000   •   BASE BET: $10", W / 2.0, 1075, size=28, color_hex="#E2E8F0", align="center")
            draw_text(ctx, "AMERICAN ROULETTE (18 RED / 18 BLACK / 2 GREEN)", W / 2.0, 1132, size=24, color_hex=GOLD, align="center")
        elif mode == "ladder":
            _draw_doubling_ladder(ctx, 52, 260, 976, 1020, p=p)
        elif mode == "single_climb":
            # Animate up to just before crash
            _draw_equity_curves(ctx, 52, 260, 976, 1020, progress=lerp(0.05, 0.42, ease_in_out_cubic(p)), multi=False)
        elif mode == "single_crash":
            _draw_equity_curves(ctx, 52, 260, 976, 1020, progress=lerp(0.42, 1.0, ease_in_out_cubic(p)), multi=False)
        elif mode == "verdict":
            if p < 0.42:
                _draw_equity_curves(ctx, 52, 260, 976, 1020, progress=lerp(0.1, 1.0, clamp(p / 0.42)), multi=True)
            else:
                _draw_results_summary(ctx, 52, 340, 976, 660, p=clamp((p - 0.42) / 0.45))

        if sc.clip:
            draw_kinetic_captions(ctx, sc.clip.words, t - sc.speech_start, W, H, accent_hex=GOLD, is_short=True, y_center=1565)

    return render_video(
        out_mp4=out_mp4,
        width=W,
        height=H,
        scenes=SCENES,
        draw_frame_fn=draw_frame,
        ambient_bed=True,
        ambient_root_hz=98.0,
        ambient_gain=0.036,
    )
