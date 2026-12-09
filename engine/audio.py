"""Pure-Python 44.1kHz stereo audio synthesizer, SFX generator, and voiceover mixer."""

import array
import math
import random
import struct
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

SR = 44100


@dataclass
class AudioEvent:
    kind: str  # "pop", "whoosh", "tick", "boom", "chime", "chord", "alert"
    time: float
    duration: float = 0.25
    gain: float = 0.25
    freqs: Optional[List[float]] = None


def _read_wav_as_float(path: Path) -> Tuple[int, List[float]]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        nchan = wf.getnchannels()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    samples = struct.unpack(f"<{nframes * nchan}h", raw)
    if nchan > 1:
        samples = samples[::nchan]
    return sr, [s / 32768.0 for s in samples]


def _resample_linear(samples: List[float], src_sr: int, dst_sr: int = SR) -> List[float]:
    if src_sr == dst_sr or not samples:
        return samples
    ratio = src_sr / float(dst_sr)
    out_len = int(len(samples) / ratio)
    n = len(samples)
    out = [0.0] * out_len
    for i in range(out_len):
        pos = i * ratio
        idx = int(pos)
        frac = pos - idx
        s0 = samples[idx]
        s1 = samples[idx + 1] if idx + 1 < n else s0
        out[i] = s0 + (s1 - s0) * frac
    return out


def _add_mono(buf_l: List[float], buf_r: List[float], start_sec: float, sig: List[float], gain: float = 1.0, pan: float = 0.0):
    i0 = int(start_sec * SR)
    n = len(buf_l)
    gl = gain * (1.0 - max(0.0, pan))
    gr = gain * (1.0 + min(0.0, pan))
    for k, v in enumerate(sig):
        idx = i0 + k
        if 0 <= idx < n:
            buf_l[idx] += v * gl
            buf_r[idx] += v * gr


def synth_sfx(ev: AudioEvent) -> Tuple[List[float], List[float]]:
    n = max(1, int(ev.duration * SR))
    rng = random.Random(int(ev.time * 1000) + len(ev.kind) * 31)
    left = [0.0] * n
    right = [0.0] * n

    if ev.kind == "pop":
        for i in range(n):
            t = i / SR
            p = i / n
            freq = 320.0 + 480.0 * (1.0 - p) ** 2
            env = math.sin(math.pi * min(1.0, p * 4.0)) * ((1.0 - p) ** 2.2)
            v = math.sin(2 * math.pi * freq * t) * env
            left[i] = right[i] = v

    elif ev.kind == "tick":
        for i in range(n):
            t = i / SR
            p = i / n
            env = math.exp(-p * 18.0)
            v = (math.sin(2 * math.pi * 1200 * t) * 0.6 + math.sin(2 * math.pi * 2400 * t) * 0.4) * env
            left[i] = right[i] = v

    elif ev.kind == "chime":
        freqs = ev.freqs or [523.25, 659.25, 783.99]
        for i in range(n):
            t = i / SR
            p = i / n
            env = min(1.0, t / 0.015) * math.exp(-p * 5.0)
            v = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
            left[i] = right[i] = v * env

    elif ev.kind == "boom":
        for i in range(n):
            t = i / SR
            p = i / n
            freq = 125.0 * math.exp(-p * 2.5) + 38.0
            env = min(1.0, t / 0.01) * math.exp(-p * 4.2)
            v = (math.sin(2 * math.pi * freq * t) * 0.8 + math.sin(2 * math.pi * freq * 2.0 * t) * 0.2) * env
            left[i] = right[i] = v

    elif ev.kind == "alert":
        for i in range(n):
            t = i / SR
            p = i / n
            freq = 440.0 if p < 0.5 else 330.0
            env = min(1.0, t / 0.01) * (1.0 - p * 0.7)
            v = (math.sin(2 * math.pi * freq * t) * 0.7 + math.sin(2 * math.pi * freq * 1.5 * t) * 0.3) * env
            left[i] = right[i] = v

    elif ev.kind == "whoosh":
        prev = 0.0
        for i in range(n):
            p = i / n
            env = math.sin(math.pi * p) ** 1.6
            alpha = 0.04 + 0.18 * math.sin(math.pi * p)
            white = rng.uniform(-1.0, 1.0)
            prev = prev + alpha * (white - prev)
            left[i] = prev * env * 0.9
            right[i] = prev * env * 0.9

    elif ev.kind == "twang":
        # Dry Old-West acoustic guitar / jaw-harp bend pluck
        f0 = (ev.freqs[0] if ev.freqs else 146.83)
        for i in range(n):
            t = i / SR
            p = i / n
            # Slight downward bluesy pitch bend
            f = f0 * (1.0 - 0.045 * (p ** 0.7))
            env = min(1.0, t / 0.006) * math.exp(-p * 3.8)
            v = (
                0.55 * math.sin(2 * math.pi * f * t)
                + 0.28 * math.sin(2 * math.pi * 2 * f * t) * math.exp(-p * 2.0)
                + 0.14 * math.sin(2 * math.pi * 3 * f * t) * math.exp(-p * 3.5)
                + 0.08 * math.sin(2 * math.pi * 4 * f * t) * math.exp(-p * 5.0)
            )
            left[i] = right[i] = v * env

    elif ev.kind == "crack":
        # Sharp dry snap (broken tooth, snapped hemp rope, splintering wood)
        for i in range(n):
            t = i / SR
            p = i / n
            env = math.exp(-p * 22.0)
            noise = rng.uniform(-1.0, 1.0)
            tone = math.sin(2 * math.pi * 920 * t) * 0.4 + math.sin(2 * math.pi * 2100 * t) * 0.3
            left[i] = right[i] = (noise * 0.65 + tone * 0.35) * env

    elif ev.kind == "ping":
        # Stark metallic nail ping / comedic deadpan freeze glint
        f0 = (ev.freqs[0] if ev.freqs else 1760.0)
        for i in range(n):
            t = i / SR
            p = i / n
            env = min(1.0, t / 0.004) * math.exp(-p * 6.5)
            v = math.sin(2 * math.pi * f0 * t) * 0.7 + math.sin(2 * math.pi * f0 * 2.756 * t) * 0.3
            left[i] = right[i] = v * env

    elif ev.kind == "chord":
        # Rich, warm electric-piano / harmonic pad chord (great for music theory!)
        freqs = ev.freqs or [261.63, 329.63, 392.00]
        inv_len = 1.0 / max(1, len(freqs))
        attack = 0.035
        release = min(0.35, ev.duration * 0.35)
        for i in range(n):
            t = i / SR
            rem = ev.duration - t
            a = min(1.0, t / attack)
            r = min(1.0, max(0.0, rem / release))
            decay = 0.65 + 0.35 * math.exp(-t * 1.8)
            env = a * r * decay
            vl = 0.0
            vr = 0.0
            for idx, f in enumerate(freqs):
                # Subtle stereo detune & warm harmonics (1st, 2nd, 3rd, 4th)
                w1 = 2 * math.pi * f * t
                w_l = 2 * math.pi * (f * 0.9992) * t
                w_r = 2 * math.pi * (f * 1.0008) * t
                harm = (
                    0.58 * math.sin(w1)
                    + 0.24 * math.sin(2 * w1) * math.exp(-t * 1.5)
                    + 0.11 * math.sin(3 * w1) * math.exp(-t * 2.8)
                    + 0.05 * math.sin(4 * w1) * math.exp(-t * 4.0)
                )
                vl += (harm * 0.8 + 0.2 * math.sin(w_l)) * inv_len
                vr += (harm * 0.8 + 0.2 * math.sin(w_r)) * inv_len
            left[i] = vl * env
            right[i] = vr * env

    return left, right


def mix_audio_track(
    total_duration: float,
    speech_placements: List[Tuple[float, Path]],
    events: List[AudioEvent],
    out_wav: Path,
    ambient_bed: bool = True,
    ambient_root_hz: float = 110.0,
    ambient_gain: float = 0.045,
) -> Path:
    n = int(math.ceil(total_duration * SR))
    buf_l = [0.0] * n
    buf_r = [0.0] * n

    # Track speech activity for gentle ducking of ambient bed
    speech_mask = [0.0] * (int(total_duration * 20) + 2)

    for start_sec, wav_path in speech_placements:
        sr, sig = _read_wav_as_float(wav_path)
        sig44 = _resample_linear(sig, sr, SR)
        _add_mono(buf_l, buf_r, start_sec, sig44, gain=0.92, pan=0.0)
        b0 = max(0, int(start_sec * 20))
        b1 = min(len(speech_mask), int((start_sec + len(sig44) / SR) * 20) + 1)
        for bi in range(b0, b1):
            speech_mask[bi] = 1.0

    # Subtle ambient lo-fi synth bed (warm fifth + octave pulse, ducked under speech)
    if ambient_bed and ambient_gain > 0:
        f1 = ambient_root_hz
        f2 = ambient_root_hz * 1.5
        f3 = ambient_root_hz * 2.0
        for i in range(n):
            t = i / SR
            bi = min(len(speech_mask) - 1, int(t * 20))
            duck = 0.45 if speech_mask[bi] > 0.5 else 1.0
            fade_in = min(1.0, t / 1.5)
            fade_out = min(1.0, max(0.0, (total_duration - t) / 1.5))
            pulse = 0.82 + 0.18 * math.sin(2 * math.pi * 0.45 * t)
            pad = (
                0.55 * math.sin(2 * math.pi * f1 * t)
                + 0.28 * math.sin(2 * math.pi * f2 * t + 0.3)
                + 0.17 * math.sin(2 * math.pi * f3 * t + 0.9)
            )
            g = ambient_gain * duck * fade_in * fade_out * pulse
            buf_l[i] += pad * g
            buf_r[i] += pad * g * 0.97

    # Mix SFX & musical chord events
    for ev in events:
        sl, sr_sig = synth_sfx(ev)
        i0 = int(ev.time * SR)
        for k in range(len(sl)):
            idx = i0 + k
            if 0 <= idx < n:
                buf_l[idx] += sl[k] * ev.gain
                buf_r[idx] += sr_sig[k] * ev.gain

    # Soft-clip limiter so audio never harshly distorts
    interleaved = array.array("h", [0] * (n * 2))
    for i in range(n):
        vl = math.tanh(buf_l[i] * 1.05)
        vr = math.tanh(buf_r[i] * 1.05)
        interleaved[2 * i] = int(max(-32767, min(32767, vl * 31500)))
        interleaved[2 * i + 1] = int(max(-32767, min(32767, vr * 31500)))

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())
    return out_wav
