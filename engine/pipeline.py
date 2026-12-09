"""Direct Cairo-to-FFmpeg streaming video pipeline + contact-sheet QA generator."""

import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import cairo

from .audio import AudioEvent, mix_audio_track
from .tts import SpeechClip, synthesize


@dataclass
class SceneSpec:
    id: str
    narration: str
    pose: str = "neutral"
    pause_before: float = 0.0
    pause_after: float = 0.22
    min_duration: float = 0.0
    data: Dict[str, Any] = field(default_factory=dict)
    sfx: List[Tuple[str, float, float, Optional[List[float]]]] = field(default_factory=list)
    # Each sfx tuple: (kind, offset_sec_from_scene_start, duration, optional_freqs)


@dataclass
class ScheduledScene:
    spec: SceneSpec
    clip: Optional[SpeechClip]
    start: float
    speech_start: float
    end: float

    def mouth_open_at(self, t: float) -> float:
        if not self.clip or t < self.speech_start:
            return 0.0
        rel = t - self.speech_start
        idx = int(rel * 30)
        if 0 <= idx < len(self.clip.envelope):
            return self.clip.envelope[idx]
        return 0.0


def build_timeline(scenes: List[SceneSpec], length_scale: float = 0.93) -> Tuple[List[ScheduledScene], List[Tuple[float, Path]], List[AudioEvent], float]:
    scheduled: List[ScheduledScene] = []
    speech_placements: List[Tuple[float, Path]] = []
    events: List[AudioEvent] = []
    cursor = 0.0

    for sc in scenes:
        start = cursor
        speech_start = start + sc.pause_before
        clip = synthesize(sc.narration, length_scale=length_scale) if sc.narration.strip() else None
        speech_end = speech_start + (clip.duration if clip else 0.0)
        end = max(speech_end + sc.pause_after, start + sc.min_duration)
        scheduled.append(ScheduledScene(spec=sc, clip=clip, start=start, speech_start=speech_start, end=end))
        if clip:
            speech_placements.append((speech_start, clip.wav_path))
        for item in sc.sfx:
            kind = item[0]
            off = item[1]
            dur = item[2]
            freqs = item[3] if len(item) > 3 else None
            gain = item[4] if len(item) > 4 else 0.24
            events.append(AudioEvent(kind=kind, time=start + off, duration=dur, gain=gain, freqs=freqs))
        cursor = end

    return scheduled, speech_placements, events, cursor


def render_video(
    out_mp4: Path,
    width: int,
    height: int,
    scenes: List[SceneSpec],
    draw_frame_fn: Callable[[cairo.Context, float, ScheduledScene, float, float], None],
    fps: int = 30,
    ambient_bed: bool = True,
    ambient_root_hz: float = 110.0,
    ambient_gain: float = 0.042,
    extra_audio_events: Optional[List[AudioEvent]] = None,
    length_scale: float = 0.93,
) -> Dict[str, Any]:
    t0 = time.time()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    scheduled, speech_placements, events, total_dur = build_timeline(scenes, length_scale=length_scale)
    if extra_audio_events:
        events.extend(extra_audio_events)

    tmp_wav = out_mp4.with_suffix(".tmp.wav")
    mix_audio_track(
        total_duration=total_dur,
        speech_placements=speech_placements,
        events=events,
        out_wav=tmp_wav,
        ambient_bed=ambient_bed,
        ambient_root_hz=ambient_root_hz,
        ambient_gain=ambient_gain,
    )

    total_frames = int(total_dur * fps)
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-s",
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-i",
        str(tmp_wav),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "21",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-af",
        "loudnorm=I=-15:TP=-1.5:LRA=11",
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = cairo.Context(surface)

    s_idx = 0
    for f in range(total_frames):
        t = f / float(fps)
        while s_idx + 1 < len(scheduled) and t >= scheduled[s_idx].end:
            s_idx += 1
        sc = scheduled[s_idx]
        local_t = max(0.0, t - sc.start)
        mouth = sc.mouth_open_at(t)
        draw_frame_fn(ctx, t, sc, local_t, mouth)
        surface.flush()
        proc.stdin.write(surface.get_data())

    proc.stdin.close()
    ret = proc.wait()
    if tmp_wav.exists():
        tmp_wav.unlink()
    if ret != 0:
        raise RuntimeError(f"FFmpeg failed with exit code {ret} for {out_mp4}")

    elapsed = time.time() - t0
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[OK] {out_mp4.name}: {width}x{height} | {total_dur:.1f}s ({total_frames}f) | {size_mb:.2f} MB | rendered in {elapsed:.1f}s")
    return {
        "path": str(out_mp4),
        "width": width,
        "height": height,
        "duration_sec": round(total_dur, 2),
        "frames": total_frames,
        "size_mb": round(size_mb, 2),
        "render_sec": round(elapsed, 1),
    }


def make_contact_sheet(mp4_path: Path, out_png: Path, cols: int = 4, rows: int = 2) -> Path:
    """Extract an evenly spaced keyframe grid for fast visual QA."""
    dur_str = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(mp4_path)],
        text=True,
    ).strip()
    dur = max(1.0, float(dur_str))
    n = cols * rows
    fps_expr = f"{n / dur:.4f}"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(mp4_path),
        "-vf",
        f"fps={fps_expr},scale=420:-1,tile={cols}x{rows}",
        "-frames:v",
        "1",
        str(out_png),
    ]
    subprocess.run(cmd, check=True)
    return out_png
