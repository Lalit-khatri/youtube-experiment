"""Zelva Studio–style graphic-novel 9:16 Short composer (2.5D camera motion, VFX, captions, audio).

Accepts either:
  1. Static graphic-novel keyframe images (animated with smooth oversampled 30fps camera
     choreography, damped impact shake, atmospheric wind/alarm/siren/dust VFX, and vignette), OR
  2. Full AI Image-to-Video (I2V) MP4 clips produced by `engine/zelva_i2v.py` (Wan / Higgsfield / Fal).
"""

import math
import random
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cairo

from .audio import AudioEvent, mix_audio_track
from .draw import clamp, ease_in_out_cubic, ease_out_cubic, lerp, set_hex
from .pipeline import SceneSpec, ScheduledScene, build_timeline, make_contact_sheet
from .tts import WordTiming


@dataclass
class ZelvaShot:
    id: str
    narration: str
    image_path: Path
    camera: str = "zoom_in"  # zoom_in, zoom_out, pan_left, pan_right, pan_up, bank_tilt, macro_push
    shake_at: float = -1.0   # local_t to trigger damped impact camera shake
    shake_mag: float = 18.0
    vfx: str = ""            # "", "gale_wind", "cockpit_alarm", "sirens", "dust_warm"
    flash_cut: bool = False
    pause_after: float = 0.16
    sfx: List[Tuple] = field(default_factory=list)


def _load_image_as_cairo_surface(img_path: Path, target_w: int = 1350, target_h: int = 2400) -> cairo.ImageSurface:
    """Decode any JPG/PNG via FFmpeg into an oversampled BGRA Cairo ImageSurface (cover crop)."""
    vf = f"scale={target_w}:{target_h}:force_original_aspect_ratio=increase,crop={target_w}:{target_h},format=bgra"
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(img_path), "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgra", "pipe:1"]
    )
    buf = bytearray(raw)
    return cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, target_w, target_h, target_w * 4)


def _draw_outlined_zelva_captions(
    ctx: cairo.Context,
    words: List[WordTiming],
    local_t: float,
    w: int,
    h: int,
):
    """Exact Zelva Studio caption style: bold golden-yellow & white text with crisp heavy black ink outline (no box)."""
    if not words or local_t < 0:
        return
    active_idx = -1
    for i, wt in enumerate(words):
        if wt.start <= local_t <= wt.end + 0.08:
            active_idx = i
            break
    if active_idx == -1:
        if local_t > words[-1].end + 0.16:
            return
        active_idx = max(0, min(len(words) - 1, sum(1 for wt in words if wt.start <= local_t) - 1))

    chunk_size = 4
    ci = active_idx // chunk_size
    chunk = words[ci * chunk_size : (ci + 1) * chunk_size]
    if not chunk:
        return

    font_size = 64.0
    cy = h * 0.775

    ctx.save()
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(font_size)
    space_w = ctx.text_extents(" ").x_advance + 4
    widths = [ctx.text_extents(wt.word).width for wt in chunk]
    total_w = sum(widths) + space_w * (len(chunk) - 1)

    max_w = w * 0.86
    if total_w > max_w:
        font_size *= max_w / total_w
        ctx.set_font_size(font_size)
        space_w = ctx.text_extents(" ").x_advance + 3
        widths = [ctx.text_extents(wt.word).width for wt in chunk]
        total_w = sum(widths) + space_w * (len(chunk) - 1)

    cur_x = (w - total_w) / 2.0
    for idx_in_chunk, (wt, ww) in enumerate(zip(chunk, widths)):
        is_active = (ci * chunk_size + idx_in_chunk) == active_idx
        ext = ctx.text_extents(wt.word)
        tx = cur_x - ext.x_bearing
        ty = cy

        # Soft drop shadow
        ctx.move_to(tx + 3, ty + 6)
        ctx.text_path(wt.word)
        ctx.set_source_rgba(0, 0, 0, 0.72)
        ctx.fill()

        # Crisp heavy black graphic-novel ink stroke + yellow/white fill
        ctx.move_to(tx, ty)
        ctx.text_path(wt.word)
        ctx.set_source_rgba(0.03, 0.03, 0.05, 0.98)
        ctx.set_line_width(13.0)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()

        if is_active:
            set_hex(ctx, "#FACC15", 1.0)
        else:
            set_hex(ctx, "#FEF9C3", 0.96)
        ctx.fill()
        cur_x += ww + space_w

    ctx.restore()


def _draw_vfx(ctx: cairo.Context, vfx: str, w: int, h: int, t: float, local_t: float):
    ctx.save()
    if vfx == "gale_wind":
        # High-speed icy wind streaks & frost particles whipping diagonally across frame
        for i in range(42):
            seed = i * 97.31
            speed = 1800.0 + (i % 7) * 320.0
            px = ((seed * 37.0 + t * speed) % (w + 500)) - 250
            py = ((seed * 73.0 + t * speed * 0.24) % (h + 200)) - 100
            length = 95.0 + (i % 5) * 48.0
            alpha = 0.14 + (i % 4) * 0.06
            set_hex(ctx, "#E0F2FE", alpha)
            ctx.set_line_width(2.0 + (i % 3) * 1.1)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(px, py)
            ctx.line_to(px - length, py - length * 0.22)
            ctx.stroke()
    elif vfx == "cockpit_alarm":
        # Pulsing crimson cockpit master-caution glow + fast air mist
        pulse = 0.5 + 0.5 * math.sin(t * 9.5)
        rg = cairo.RadialGradient(w * 0.5, h * 0.5, w * 0.25, w * 0.5, h * 0.5, h * 0.72)
        rg.add_color_stop_rgba(0.0, 0.94, 0.20, 0.20, 0.0)
        rg.add_color_stop_rgba(1.0, 0.94, 0.18, 0.12, 0.28 * pulse)
        ctx.set_source(rg)
        ctx.rectangle(0, 0, w, h)
        ctx.fill()
        # Subtle cockpit wind dust
        for i in range(24):
            px = ((i * 193.0 + t * 1250.0) % (w + 300)) - 150
            py = ((i * 311.0 + t * 240.0) % h)
            set_hex(ctx, "#BAE6FD", 0.18)
            ctx.set_line_width(2.0)
            ctx.move_to(px, py)
            ctx.line_to(px - 65, py - 14)
            ctx.stroke()
    elif vfx == "sirens":
        # Flashing red/blue emergency airport truck edge reflections
        red_p = max(0.0, math.sin(t * 11.0))
        blue_p = max(0.0, -math.sin(t * 11.0))
        rl = cairo.RadialGradient(w * 0.12, h * 0.65, 20, w * 0.12, h * 0.65, w * 0.65)
        rl.add_color_stop_rgba(0.0, 0.98, 0.22, 0.22, 0.22 * red_p)
        rl.add_color_stop_rgba(1.0, 0.98, 0.22, 0.22, 0.0)
        ctx.set_source(rl)
        ctx.rectangle(0, 0, w, h)
        ctx.fill()

        bl = cairo.RadialGradient(w * 0.88, h * 0.65, 20, w * 0.88, h * 0.65, w * 0.65)
        bl.add_color_stop_rgba(0.0, 0.22, 0.55, 0.98, 0.22 * blue_p)
        bl.add_color_stop_rgba(1.0, 0.22, 0.55, 0.98, 0.0)
        ctx.set_source(bl)
        ctx.rectangle(0, 0, w, h)
        ctx.fill()
    elif vfx == "dust_warm":
        # Slow floating warm lamp dust motes
        for i in range(28):
            ang = t * 0.45 + i * 1.7
            px = (i * 137.5 + math.sin(ang) * 42.0) % w
            py = (i * 211.3 - t * (16.0 + (i % 5) * 6.0)) % h
            r = 2.0 + (i % 3) * 1.4
            ctx.arc(px, py, r, 0, 2 * math.pi)
            set_hex(ctx, "#FDE68A", 0.16 + 0.12 * math.sin(t * 2.2 + i))
            ctx.fill()
    elif vfx == "desert_dust":
        # Warm Old-West ochre dust motes & dry breeze streaks
        for i in range(30):
            px = ((i * 173.1 + t * (110.0 + (i % 5) * 45.0)) % (w + 160)) - 80
            py = ((i * 241.7 + math.sin(t * 1.3 + i) * 35.0) % h)
            r = 1.8 + (i % 3) * 1.3
            ctx.arc(px, py, r, 0, 2 * math.pi)
            set_hex(ctx, "#F5D0A9", 0.16 + 0.08 * math.sin(t * 2.0 + i))
            ctx.fill()
    elif vfx == "flash_smoke":
        # Rising silver magnesium smoke wisps after studio flash explosion
        for i in range(18):
            px = (i * 149.0 + math.sin(t * 1.1 + i) * 60.0) % w
            py = (h - ((local_t * (95.0 + (i % 4) * 35.0) + i * 110.0) % (h + 260)))
            r = 55.0 + (i % 5) * 28.0
            ctx.arc(px, py, r, 0, 2 * math.pi)
            set_hex(ctx, "#E2E8F0", 0.07)
            ctx.fill()
    elif vfx == "ice_shatter":
        # Falling glistening ice chips catching amber dusk lamplight
        for i in range(36):
            ft = (local_t + (i % 7) * 0.08)
            px = (w * 0.5 + math.sin(i * 3.1) * (120 + ft * 280)) % w
            py = (h * 0.25 + ft * (520 + (i % 5) * 140)) % (h + 120)
            s = 5.0 + (i % 4) * 3.5
            ctx.move_to(px, py - s)
            ctx.line_to(px + s * 0.7, py)
            ctx.line_to(px, py + s)
            ctx.line_to(px - s * 0.7, py)
            ctx.close_path()
            set_hex(ctx, "#E0F2FE", 0.52)
            ctx.fill()
    elif vfx == "fire_sparks":
        # Rising glowing orange embers & warm flicker from coyote-bait fire
        flick = 0.5 + 0.5 * math.sin(t * 16.0)
        rg = cairo.RadialGradient(w * 0.5, h * 0.85, 40, w * 0.5, h * 0.85, h * 0.65)
        rg.add_color_stop_rgba(0.0, 0.98, 0.45, 0.10, 0.18 + 0.08 * flick)
        rg.add_color_stop_rgba(1.0, 0.98, 0.45, 0.10, 0.0)
        ctx.set_source(rg)
        ctx.rectangle(0, 0, w, h)
        ctx.fill()
        for i in range(36):
            px = (i * 127.0 + math.sin(t * 2.6 + i) * 55.0) % w
            py = (h - ((t * (180.0 + (i % 6) * 55.0) + i * 93.0) % (h + 120)))
            r = 2.2 + (i % 3) * 1.4
            ctx.arc(px, py, r, 0, 2 * math.pi)
            set_hex(ctx, "#FBBF24" if i % 2 == 0 else "#FB923C", 0.72)
            ctx.fill()

    # Subtle cinematic vignette (keeps focus on characters & makes captions pop)
    vig = cairo.RadialGradient(w * 0.5, h * 0.46, w * 0.34, w * 0.5, h * 0.5, h * 0.72)
    vig.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
    vig.add_color_stop_rgba(1.0, 0.02, 0.03, 0.07, 0.46)
    ctx.set_source(vig)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()
    ctx.restore()


def render_zelva_short(
    shots: List[ZelvaShot],
    out_mp4: Path,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    ambient_root_hz: float = 73.42,  # moody D2 tension pad
) -> Dict[str, Any]:
    t0 = time.time()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    # Convert ZelvaShots to SceneSpecs & build exact TTS timeline
    specs = [
        SceneSpec(
            id=sh.id,
            narration=sh.narration,
            pause_after=sh.pause_after,
            sfx=sh.sfx,
        )
        for sh in shots
    ]
    scheduled, speech_placements, events, total_dur = build_timeline(specs, length_scale=0.92)

    # Preload oversampled Cairo surfaces for all shots (1350x2400 = 1.25x headroom for smooth pan/zoom!)
    sw, sh_px = 1350, 2400
    surfaces: Dict[str, cairo.ImageSurface] = {}
    shot_map: Dict[str, ZelvaShot] = {}
    for sh in shots:
        surfaces[sh.id] = _load_image_as_cairo_surface(sh.image_path, sw, sh_px)
        shot_map[sh.id] = sh

    # Mix full narration + SFX + subtle dark-thriller drone bed
    tmp_wav = out_mp4.with_suffix(".tmp.wav")
    mix_audio_track(
        total_duration=total_dur,
        speech_placements=speech_placements,
        events=events,
        out_wav=tmp_wav,
        ambient_bed=True,
        ambient_root_hz=ambient_root_hz,
        ambient_gain=0.038,
    )

    total_frames = int(total_dur * fps)
    ff_cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgra",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "pipe:0",
        "-i", str(tmp_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-af", "loudnorm=I=-15:TP=-1.5:LRA=11",
        "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    out_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = cairo.Context(out_surf)

    s_idx = 0
    for f in range(total_frames):
        t = f / float(fps)
        while s_idx + 1 < len(scheduled) and t >= scheduled[s_idx].end:
            s_idx += 1
        sc = scheduled[s_idx]
        sh = shot_map[sc.spec.id]
        src = surfaces[sc.spec.id]
        local_t = max(0.0, t - sc.start)
        dur = max(0.5, sc.end - sc.start)
        p = clamp(local_t / dur)

        # Smooth per-shot camera transform (scale + pan + subtle banking roll + impact shake)
        base_scale = width / float(sw)  # 0.80 -> full cover with 25% zoom/pan headroom
        zoom = 1.04
        tx, ty, rot = 0.0, 0.0, 0.0

        if sh.camera == "zoom_in":
            zoom = lerp(1.07, 1.18, ease_in_out_cubic(p))
        elif sh.camera == "zoom_out":
            zoom = lerp(1.19, 1.07, ease_out_cubic(p))
        elif sh.camera == "macro_push":
            zoom = lerp(1.08, 1.24, ease_in_out_cubic(p))
            ty = lerp(0.0, -28.0, p)
        elif sh.camera == "pan_left":
            zoom = 1.16
            tx = lerp(55.0, -55.0, ease_in_out_cubic(p))
        elif sh.camera == "pan_right":
            zoom = 1.16
            tx = lerp(-55.0, 55.0, ease_in_out_cubic(p))
        elif sh.camera == "pan_up":
            zoom = 1.16
            ty = lerp(65.0, -65.0, ease_in_out_cubic(p))
        elif sh.camera == "bank_tilt":
            zoom = lerp(1.10, 1.19, ease_in_out_cubic(p))
            rot = lerp(-0.025, 0.032, ease_in_out_cubic(p))
            tx = lerp(-38.0, 38.0, p)

        # Damped handheld / impact camera shake!
        if sh.shake_at >= 0 and local_t >= sh.shake_at:
            dt_s = local_t - sh.shake_at
            decay = math.exp(-dt_s * 5.2)
            if decay > 0.02:
                tx += math.sin(dt_s * 72.0) * sh.shake_mag * decay
                ty += math.cos(dt_s * 58.0) * sh.shake_mag * 0.7 * decay
                rot += math.sin(dt_s * 45.0) * 0.014 * decay
        elif sh.vfx in ("gale_wind", "cockpit_alarm"):
            # Subtle aircraft turbulence micro-vibration
            tx += math.sin(t * 23.0) * 3.0
            ty += math.cos(t * 19.0) * 2.5

        ctx.save()
        ctx.set_source_rgb(0.02, 0.03, 0.06)
        ctx.paint()
        ctx.translate(width / 2.0 + tx, height / 2.0 + ty)
        ctx.rotate(rot)
        ctx.scale(base_scale * zoom, base_scale * zoom)
        ctx.translate(-sw / 2.0, -sh_px / 2.0)
        ctx.set_source_surface(src, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
        ctx.paint()
        ctx.restore()

        # Layered atmospheric VFX & vignette
        _draw_vfx(ctx, sh.vfx, width, height, t, local_t)

        # Crisp micro flash on explosive cut
        if sh.flash_cut and local_t < 0.16:
            fa = (1.0 - local_t / 0.16) ** 2 * 0.55
            ctx.set_source_rgba(1.0, 0.96, 0.85, fa)
            ctx.rectangle(0, 0, width, height)
            ctx.fill()

        # Exact Zelva Studio golden-yellow/white outlined captions
        if sc.clip:
            _draw_outlined_zelva_captions(ctx, sc.clip.words, t - sc.speech_start, width, height)

        out_surf.flush()
        proc.stdin.write(out_surf.get_data())

    proc.stdin.close()
    ret = proc.wait()
    if tmp_wav.exists():
        tmp_wav.unlink()
    if ret != 0:
        raise RuntimeError(f"FFmpeg exited with code {ret}")

    elapsed = time.time() - t0
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    qa_png = out_mp4.parent.parent.parent / ".cache" / "qa" / f"{out_mp4.stem}_qa.png"
    make_contact_sheet(out_mp4, qa_png, cols=5, rows=2)
    print(f"[ZELVA OK] {out_mp4.name}: {width}x{height} | {total_dur:.1f}s ({total_frames}f) | {size_mb:.2f} MB | {elapsed:.1f}s")
    return {
        "path": str(out_mp4),
        "qa_sheet": str(qa_png),
        "width": width,
        "height": height,
        "duration_sec": round(total_dur, 2),
        "size_mb": round(size_mb, 2),
        "render_sec": round(elapsed, 1),
    }
