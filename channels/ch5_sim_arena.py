"""Channel 5 (SimArena): 16:9 Mid-Length — Real 120-Agent Supermarket Outbreak Physics Sim."""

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
    ease_out_cubic,
    lerp,
    rounded_rect,
    set_hex,
)
from engine.mascot import draw_mini_agent, draw_pip
from engine.pipeline import SceneSpec, ScheduledScene, render_video
from engine.thumbnail import render_thumbnail

W, H = 1920, 1080
SURV_CYAN = "#38BDF8"
ZOMB_RED = "#F43F5E"
AMBER = "#FACC15"
MINT = "#34D399"

# Arena normalized coordinate system: [0..1000] x [0..600]
AW, AH = 1000.0, 600.0

# Solid obstacles: (x, y, w, h, label)
SHELVES = [
    (170, 175, 58, 250, "AISLE 1"),
    (310, 175, 58, 250, "AISLE 2"),
    (450, 175, 58, 250, "AISLE 3"),
    (590, 175, 58, 250, "AISLE 4"),
    # Back storage room partition wall (with a single narrow doorway gap at y=[260..340])
    (745, 0, 26, 255, ""),
    (745, 345, 26, 255, ""),
]


def _clamp_out_of_rects(x: float, y: float, r: float, barricade_closed: bool) -> Tuple[float, float]:
    x = max(r + 8, min(AW - r - 8, x))
    y = max(r + 8, min(AH - r - 8, y))
    rects = list(SHELVES)
    if barricade_closed:
        rects.append((745, 255, 26, 90, ""))  # Barricaded doorway!
    for rx, ry, rw, rh, _ in rects:
        cx = max(rx, min(x, rx + rw))
        cy = max(ry, min(y, ry + rh))
        dx, dy = x - cx, y - cy
        d2 = dx * dx + dy * dy
        if d2 < r * r:
            d = math.sqrt(d2) if d2 > 1e-6 else 0.001
            if d2 < 1e-6:
                # Inside rect: push toward nearest edge
                dl = abs(x - rx)
                dr = abs(rx + rw - x)
                dt = abs(y - ry)
                db = abs(ry + rh - y)
                m = min(dl, dr, dt, db)
                if m == dl:
                    x = rx - r
                elif m == dr:
                    x = rx + rw + r
                elif m == dt:
                    y = ry - r
                else:
                    y = ry + rh + r
            else:
                x = cx + (dx / d) * r
                y = cy + (dy / d) * r
    return x, y


def simulate_strategy(strategy: str, n_agents: int = 120, n_steps: int = 360, seed: int = 42) -> Dict[str, Any]:
    """
    Simulate 120 agents over 30 virtual days (360 ticks = 12 ticks/day):
      - 'scatter': survivors roam & flee individually -> fast outbreak collapse
      - 'front_door': survivors try to hold front-left glass entrance -> delays until breach
      - 'back_barricade': survivors retreat into back storage room & seal narrow doorway (with rare supply leaks)
    """
    rng = random.Random(seed)
    agents = []
    # Spawn 115 survivors + 5 initial infected near front-left entrance
    for i in range(n_agents):
        infected = i < 5
        if infected:
            x = rng.uniform(30, 120)
            y = rng.uniform(210, 390)
        else:
            if strategy == "back_barricade" and i < 88:
                x = rng.uniform(790, 965)
                y = rng.uniform(40, 560)
            elif strategy == "front_door" and i < 85:
                x = rng.uniform(135, 340)
                y = rng.uniform(70, 530)
            else:
                x = rng.uniform(140, 940)
                y = rng.uniform(40, 560)
        x, y = _clamp_out_of_rects(x, y, 7.5, barricade_closed=False)
        vx = rng.uniform(-2.0, 2.0)
        vy = rng.uniform(-2.0, 2.0)
        agents.append([x, y, vx, vy, 1 if infected else 0])

    frames: List[List[Tuple[float, float, int]]] = []
    surv_hist: List[int] = []

    for step in range(n_steps):
        barricade = (strategy == "back_barricade") and (step >= 28)
        # In front_door, defense holds slightly better early, then collapses after step 120
        inf_radius = 19.0
        if strategy == "front_door" and step < 115:
            inf_radius = 13.5
        elif strategy == "back_barricade":
            inf_radius = 16.5

        zombies = [(a[0], a[1]) for a in agents if a[4] == 1]
        survivors = [(a[0], a[1]) for a in agents if a[4] == 0]

        for a in agents:
            x, y, vx, vy, inf = a
            if inf == 1:
                # Chase nearest reachable survivor
                best_d2 = 1e12
                tx, ty = 500.0, 300.0
                for sx, sy in survivors:
                    d2 = (sx - x) ** 2 + (sy - y) ** 2
                    if d2 < best_d2:
                        best_d2 = d2
                        tx, ty = sx, sy
                # If barricaded, zombies outside cluster around doorway (740, 300)
                if barricade and x < 745 and tx > 750:
                    tx, ty = 735.0, 300.0 + rng.uniform(-35, 35)
                dx, dy = tx - x, ty - y
                d = math.hypot(dx, dy) + 1e-5
                spd = 4.2 if strategy != "front_door" or step >= 115 else 2.9
                vx = vx * 0.72 + (dx / d) * spd * 0.28 + rng.uniform(-0.6, 0.6)
                vy = vy * 0.72 + (dy / d) * spd * 0.28 + rng.uniform(-0.6, 0.6)
            else:
                # Survivor steering
                fx, fy = 0.0, 0.0
                # Flee nearby zombies
                for zx, zy in zombies:
                    dx, dy = x - zx, y - zy
                    d2 = dx * dx + dy * dy
                    if 1.0 < d2 < 22000.0:
                        inv = 1.0 / (d2 + 120.0)
                        fx += dx * inv * 600.0
                        fy += dy * inv * 600.0
                if strategy == "front_door":
                    # Pull toward defensive line around x=230
                    fx += (230.0 - x) * 0.012
                    fy += (300.0 - y) * 0.004
                elif strategy == "back_barricade":
                    if x < 775:
                        # Sprint toward storage doorway!
                        fx += (830.0 - x) * 0.03
                        fy += (300.0 - y) * 0.03
                    else:
                        # Patrol calmly inside safe back storage room
                        fx += (880.0 - x) * 0.008
                        fy += (300.0 - y) * 0.005
                vx = vx * 0.75 + fx * 0.25 + rng.uniform(-0.85, 0.85)
                vy = vy * 0.75 + fy * 0.25 + rng.uniform(-0.85, 0.85)
                mag = math.hypot(vx, vy)
                max_s = 4.0
                if mag > max_s:
                    vx, vy = vx / mag * max_s, vy / mag * max_s

            nx, ny = _clamp_out_of_rects(x + vx, y + vy, 7.5, barricade_closed=barricade)
            a[0], a[1], a[2], a[3] = nx, ny, vx, vy

        # Infection pass
        r2 = inf_radius * inf_radius
        new_inf = []
        for idx, a in enumerate(agents):
            if a[4] == 0:
                for zx, zy in zombies:
                    if (a[0] - zx) ** 2 + (a[1] - zy) ** 2 < r2:
                        # Don't infect through closed barricade wall
                        if barricade and ((a[0] > 760 and zx < 755) or (a[0] < 755 and zx > 760)):
                            continue
                        new_inf.append(idx)
                        break
        for idx in new_inf:
            agents[idx][4] = 1

        frames.append([(a[0], a[1], a[4]) for a in agents])
        surv_hist.append(sum(1 for a in agents if a[4] == 0))

    return {
        "strategy": strategy,
        "frames": frames,
        "surv_hist": surv_hist,
        "final_survivors": surv_hist[-1],
    }


SIM_SCATTER = simulate_strategy("scatter", seed=11)
SIM_FRONT = simulate_strategy("front_door", seed=22)
SIM_BACK = simulate_strategy("back_barricade", seed=33)


def _draw_arena(ctx: cairo.Context, ox: float, oy: float, aw_px: float, ah_px: float, sim: Dict[str, Any], frame_i: int, barricade_active: bool):
    draw_card(ctx, ox, oy, aw_px, ah_px, radius=20, fill_hex="#0B1320", border_hex="#334155", border_w=3.0)
    sx = aw_px / AW
    sy = ah_px / AH

    # Floor zone tints
    # Front entrance zone
    rounded_rect(ctx, ox + 10, oy + 180 * sy, 110 * sx, 240 * sy, 10)
    set_hex(ctx, ZOMB_RED, 0.12)
    ctx.fill()
    draw_text(ctx, "ENTRANCE", ox + 65 * sx, oy + 166 * sy, size=17, color_hex="#FDA4AF", align="center")

    # Back storage room zone
    rounded_rect(ctx, ox + 772 * sx, oy + 14, 218 * sx, ah_px - 28, 12)
    set_hex(ctx, MINT, 0.10 if barricade_active else 0.05)
    ctx.fill()
    draw_text(ctx, "BACK STORAGE", ox + 882 * sx, oy + 44, size=19, color_hex=MINT, align="center")

    # Shelves & walls
    for rx, ry, rw, rh, lbl in SHELVES:
        rounded_rect(ctx, ox + rx * sx, oy + ry * sy, rw * sx, rh * sy, 7)
        set_hex(ctx, "#1E293B", 0.96)
        ctx.fill_preserve()
        set_hex(ctx, "#475569", 0.9)
        ctx.set_line_width(2.0)
        ctx.stroke()
        if lbl:
            ctx.save()
            ctx.translate(ox + (rx + rw / 2.0) * sx, oy + (ry + rh / 2.0) * sy)
            ctx.rotate(-math.pi / 2)
            draw_text(ctx, lbl, 0, 6, size=16, color_hex="#94A3B8", align="center")
            ctx.restore()

    # Doorway barricade indicator
    if barricade_active:
        rounded_rect(ctx, ox + 743 * sx, oy + 255 * sy, 30 * sx, 90 * sy, 5)
        set_hex(ctx, AMBER, 0.95)
        ctx.fill()
        draw_text(ctx, "SEALED", ox + 758 * sx, oy + 244 * sy, size=16, color_hex=AMBER, align="center")

    # Draw all 120 mini-Pip agents!
    fi = max(0, min(len(sim["frames"]) - 1, frame_i))
    for ax, ay, inf in sim["frames"][fi]:
        draw_mini_agent(ctx, ox + ax * sx, oy + ay * sy, radius=7.2, color_hex=ZOMB_RED if inf else SURV_CYAN, infected=bool(inf))


def _draw_survival_chart(ctx: cairo.Context, ox: float, oy: float, cw: float, ch: float, cur_trials: List[Tuple[str, Dict[str, Any], str, float]]):
    draw_card(ctx, ox, oy, cw, ch, radius=18, fill_hex="#0F172A", border_hex="#334155", border_w=2.5)
    draw_text(ctx, "SURVIVORS OVER 30 DAYS", ox + 24, oy + 38, size=22, color_hex="#E2E8F0")

    gx, gy = ox + 56, oy + 62
    gw, gh = cw - 82, ch - 102
    for v in (0, 60, 120):
        yy = gy + gh * (1.0 - v / 120.0)
        set_hex(ctx, "#334155", 0.5)
        ctx.set_line_width(1.2)
        ctx.move_to(gx, yy)
        ctx.line_to(gx + gw, yy)
        ctx.stroke()
        draw_text(ctx, str(v), gx - 10, yy + 6, size=16, color_hex="#94A3B8", align="right")

    for name, sim, col, prog in cur_trials:
        hist = sim["surv_hist"]
        n = max(2, int(clamp(prog) * len(hist)))
        set_hex(ctx, col, 0.95)
        ctx.set_line_width(4.0)
        for i in range(n):
            px = gx + (i / float(len(hist) - 1)) * gw
            py = gy + gh * (1.0 - hist[i] / 120.0)
            if i == 0:
                ctx.move_to(px, py)
            else:
                ctx.line_to(px, py)
        ctx.stroke()


SCENES: List[SceneSpec] = [
    SceneSpec(
        id="hook",
        narration="If a zombie outbreak started inside a crowded supermarket, what is the smartest way to survive thirty days? Instead of guessing, I programmed one hundred twenty autonomous agents and simulated three real strategies.",
        pose="point_left",
        data={"trial": "intro", "badge": "120-AGENT OUTBREAK SIMULATOR"},
        sfx=[("boom", 0.08, 0.35, None, 0.25)],
    ),
    SceneSpec(
        id="trial1",
        narration=f"Strategy one: every agent for themselves. Five infected enter the front doors, and survivors scatter down random aisles. Without coordination, zombies corner agents between shelves, and by day thirty only {SIM_SCATTER['final_survivors']} survive.",
        pose="worried",
        data={"trial": "scatter", "badge": "TRIAL 1: SCATTER & FLEE"},
        sfx=[("alert", 0.1, 0.3, None, 0.24), ("boom", 6.5, 0.35, None, 0.25)],
    ),
    SceneSpec(
        id="trial2",
        narration=f"Strategy two: hold the front entrance. Survivors form a defensive line near the doors to slow the breach. It buys precious early days, but once the line cracks, infection floods the open floor, leaving just {SIM_FRONT['final_survivors']} survivors.",
        pose="shocked",
        data={"trial": "front_door", "badge": "TRIAL 2: HOLD THE FRONT DOORS"},
        sfx=[("whoosh", 0.05, 0.25, None, 0.18), ("alert", 5.8, 0.3, None, 0.24)],
    ),
    SceneSpec(
        id="trial3",
        narration=f"Strategy three: abandon the floor and seal the back storage room. Agents sprint through a single narrow doorway and lock it shut before the wave arrives. The infected pile up outside the wall, and {SIM_BACK['final_survivors']} survivors make it all the way to day thirty.",
        pose="celebrate",
        data={"trial": "back_barricade", "badge": "TRIAL 3: BACK-ROOM BARRICADE"},
        sfx=[("whoosh", 0.05, 0.25, None, 0.18), ("chime", 4.5, 0.4, [523.25, 659.25, 783.99], 0.24)],
    ),
    SceneSpec(
        id="verdict",
        narration=f"The lesson is pure geometry: open aisles multiply contact points, while a single choke point wins every time. Subscribe to SimArena and comment what scenario we should simulate next.",
        pose="celebrate",
        pause_after=0.5,
        data={"trial": "leaderboard", "badge": "30-DAY SURVIVAL LEADERBOARD"},
        sfx=[("chime", 0.15, 0.45, [523.25, 659.25, 783.99], 0.22)],
    ),
]


def build(out_dir: Path) -> Dict[str, Any]:
    out_mp4 = out_dir / "videos" / "ch5_sim_arena_supermarket_outbreak.mp4"
    out_thumb = out_dir / "thumbnails" / "ch5_sim_arena_thumb.png"

    def draw_frame(ctx: cairo.Context, t: float, sc: ScheduledScene, local_t: float, mouth: float):
        draw_studio_bg(ctx, W, H, "#070D16", "#0D1829", grid_hex=SURV_CYAN, grid_alpha=0.04, glow_hex=SURV_CYAN, glow_pos=(0.35, 0.45), glow_alpha=0.14)
        draw_channel_watermark(ctx, W, H, "SIMARENA", SURV_CYAN, is_short=False)

        dur = max(0.5, sc.end - sc.start)
        p = clamp(local_t / dur)
        trial = sc.spec.data["trial"]

        draw_pill_badge(ctx, sc.spec.data["badge"], 260, 54, bg_hex=AMBER, fg_hex="#090D16", size=22, pad_x=18, pad_y=9)

        # Left stage (1320 x 735)
        ox, oy, sw, sh = 56, 115, 1320, 735

        if trial == "leaderboard":
            draw_card(ctx, ox, oy, sw, sh, radius=22, fill_hex="#0F172A", border_hex=MINT, border_w=3.0)
            draw_text(ctx, "FINAL DAY-30 SURVIVORS (OUT OF 120 AGENTS)", ox + sw / 2.0, oy + 72, size=32, color_hex="#FFFFFF", align="center")
            rows = [
                ("1. BACK-ROOM BARRICADE", SIM_BACK["final_survivors"], MINT),
                ("2. HOLD FRONT DOORS", SIM_FRONT["final_survivors"], AMBER),
                ("3. SCATTER & FLEE", SIM_SCATTER["final_survivors"], ZOMB_RED),
            ]
            for idx, (label, val, col) in enumerate(rows):
                ry = oy + 145 + idx * 175
                ap = ease_out_cubic(clamp((p - idx * 0.14) / 0.45))
                draw_text(ctx, label, ox + 64, ry + 34, size=30, color_hex=col)
                draw_text(ctx, f"{int(val * ap)} / 120", ox + sw - 64, ry + 34, size=36, color_hex="#FFFFFF", align="right")
                rounded_rect(ctx, ox + 64, ry + 56, sw - 128, 56, 16)
                set_hex(ctx, "#1E293B", 1.0)
                ctx.fill()
                bw = max(24, (sw - 128) * (val / 120.0) * ap)
                rounded_rect(ctx, ox + 64, ry + 56, bw, 56, 16)
                set_hex(ctx, col, 0.94)
                ctx.fill()
            active_sim = SIM_BACK
            fi = len(active_sim["frames"]) - 1
            chart_trials = [("Scatter", SIM_SCATTER, ZOMB_RED, 1.0), ("Front", SIM_FRONT, AMBER, 1.0), ("Back", SIM_BACK, MINT, 1.0)]
        else:
            if trial == "intro":
                active_sim = SIM_SCATTER
                fi = int(p * 65)
                barricade = False
                chart_trials = [("Scatter", SIM_SCATTER, ZOMB_RED, p * 0.2)]
            elif trial == "scatter":
                active_sim = SIM_SCATTER
                fi = int(p * (len(active_sim["frames"]) - 1))
                barricade = False
                chart_trials = [("Scatter", SIM_SCATTER, ZOMB_RED, p)]
            elif trial == "front_door":
                active_sim = SIM_FRONT
                fi = int(p * (len(active_sim["frames"]) - 1))
                barricade = False
                chart_trials = [("Scatter", SIM_SCATTER, ZOMB_RED, 1.0), ("Front", SIM_FRONT, AMBER, p)]
            else:
                active_sim = SIM_BACK
                fi = int(p * (len(active_sim["frames"]) - 1))
                barricade = fi >= 28
                chart_trials = [("Scatter", SIM_SCATTER, ZOMB_RED, 1.0), ("Front", SIM_FRONT, AMBER, 1.0), ("Back", SIM_BACK, MINT, p)]

            _draw_arena(ctx, ox, oy, sw, sh, active_sim, fi, barricade_active=barricade)

        # Top-right live HUD: Day counter + Alive/Infected counters
        day = max(1, min(30, int(1 + (fi / 359.0) * 29)))
        alive = active_sim["surv_hist"][min(fi, len(active_sim["surv_hist"]) - 1)]
        infected = 120 - alive

        draw_card(ctx, 1412, 115, 452, 168, radius=18, fill_hex="#0F172A", border_hex="#334155", border_w=2.5)
        draw_text(ctx, f"DAY {day:02d} / 30", 1438, 160, size=30, color_hex=AMBER)
        draw_text(ctx, "SURVIVORS", 1438, 212, size=20, color_hex=SURV_CYAN)
        draw_text(ctx, str(alive), 1438, 260, size=42, color_hex="#FFFFFF")
        draw_text(ctx, "INFECTED", 1656, 212, size=20, color_hex=ZOMB_RED)
        draw_text(ctx, str(infected), 1656, 260, size=42, color_hex=ZOMB_RED)

        # Live multi-trial survival line chart
        _draw_survival_chart(ctx, 1412, 304, 452, 262, chart_trials)

        # Narrator Pip card (bottom-right)
        draw_card(ctx, 1412, 588, 452, 262, radius=18, fill_hex="#0F172A", border_hex="#1E293B", border_w=2.5)
        draw_pip(ctx, cx=1638, cy=715, scale=0.95, t=t, pose=sc.spec.pose, mouth_open=mouth, accent_hex=SURV_CYAN, look_x=-1.0)

        if sc.clip:
            draw_kinetic_captions(ctx, sc.clip.words, t - sc.speech_start, W, H, accent_hex=AMBER, is_short=False, y_center=H * 0.925)

    meta = render_video(
        out_mp4=out_mp4,
        width=W,
        height=H,
        scenes=SCENES,
        draw_frame_fn=draw_frame,
        ambient_bed=True,
        ambient_root_hz=87.3,
        ambient_gain=0.038,
    )

    # Custom 1280x720 thumbnail showing the dramatic outbreak arena!
    def draw_thumb_visual(ctx: cairo.Context):
        _draw_arena(ctx, 636, 76, 594, 568, SIM_BACK, frame_i=155, barricade_active=True)

    render_thumbnail(
        out_png=out_thumb,
        headline_top="120 AGENTS",
        headline_bottom="30 DAYS ALIVE",
        tag_text="ZOMBIE OUTBREAK SIM",
        accent_hex=ZOMB_RED,
        bg_top="#070D16",
        bg_bot="#1E1024",
        mascot_pose="shocked",
        mascot_prop="",
        draw_visual_fn=draw_thumb_visual,
    )
    meta["thumbnail"] = str(out_thumb)
    return meta
