"""Local neural TTS synthesis (Piper) with audio envelope + word-timing extraction."""

import hashlib
import math
import re
import struct
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from .setup_tts import CACHE_DIR, ensure_piper


@dataclass
class WordTiming:
    word: str
    start: float
    end: float


@dataclass
class SpeechClip:
    text: str
    wav_path: Path
    duration: float
    sample_rate: int
    envelope: List[float]  # 30 Hz normalized RMS amplitude [0..1] for lip-sync
    words: List[WordTiming]


def _read_wav_mono(wav_path: Path) -> Tuple[int, List[int]]:
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        nchan = wf.getnchannels()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    total = nframes * nchan
    samples = struct.unpack(f"<{total}h", raw)
    if nchan > 1:
        samples = samples[::nchan]
    return sr, list(samples)


def _trim_silence(wav_path: Path, threshold: int = 350, pad_sec: float = 0.04) -> None:
    sr, samples = _read_wav_mono(wav_path)
    if not samples:
        return
    start_i = 0
    for i, s in enumerate(samples):
        if abs(s) > threshold:
            start_i = max(0, i - int(pad_sec * sr))
            break
    end_i = len(samples)
    for i in range(len(samples) - 1, -1, -1):
        if abs(samples[i]) > threshold:
            end_i = min(len(samples), i + int(pad_sec * sr))
            break
    if end_i <= start_i:
        return
    trimmed = samples[start_i:end_i]
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(trimmed)}h", *trimmed))


def _compute_envelope(sr: int, samples: List[int], fps: int = 30) -> List[float]:
    hop = max(1, sr // fps)
    env = []
    peak = 1.0
    for i in range(0, len(samples), hop):
        chunk = samples[i : i + hop]
        if not chunk:
            break
        rms = math.sqrt(sum(x * x for x in chunk) / len(chunk))
        env.append(rms)
        if rms > peak:
            peak = rms
    return [min(1.0, v / (peak * 0.85)) for v in env]


def _estimate_word_timings(text: str, duration: float) -> List[WordTiming]:
    tokens = [w for w in text.strip().split() if w]
    if not tokens:
        return []
    weights = []
    for tok in tokens:
        clean = re.sub(r"[^A-Za-z0-9]", "", tok)
        w = max(2.2, len(clean) * 1.0)
        if tok.endswith((",", ";", ":", "—", "-")):
            w += 2.2
        elif tok.endswith((".", "!", "?")):
            w += 3.5
        weights.append(w)
    total_w = sum(weights)
    out = []
    cursor = 0.0
    for tok, w in zip(tokens, weights):
        seg = duration * (w / total_w)
        out.append(WordTiming(word=tok, start=cursor, end=cursor + seg))
        cursor += seg
    return out


def synthesize(text: str, length_scale: float = 0.93, noise_scale: float = 0.55) -> SpeechClip:
    piper_bin, model_path = ensure_piper()
    out_dir = CACHE_DIR / "clips"
    out_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(f"{text}|{length_scale}|{noise_scale}".encode()).hexdigest()[:16]
    wav_path = out_dir / f"{key}.wav"

    if not wav_path.exists():
        cmd = [
            str(piper_bin),
            "--model",
            str(model_path),
            "--length_scale",
            f"{length_scale:.2f}",
            "--noise_scale",
            f"{noise_scale:.2f}",
            "--output_file",
            str(wav_path),
        ]
        subprocess.run(cmd, input=text.encode("utf-8"), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _trim_silence(wav_path)

    sr, samples = _read_wav_mono(wav_path)
    duration = len(samples) / float(sr)
    env = _compute_envelope(sr, samples, fps=30)
    words = _estimate_word_timings(text, duration)
    return SpeechClip(
        text=text,
        wav_path=wav_path,
        duration=duration,
        sample_rate=sr,
        envelope=env,
        words=words,
    )
