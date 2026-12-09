# youtube-experiment

A **$0, 100% open-source, code-driven YouTube video production engine** built to test 5 distinct faceless animated channels without relying on generic AI slideshows.

All 5 channels share one modular Python + Cairo + Piper Neural TTS + FFmpeg pipeline and one reusable 2D vector mascot (**Pip**), so adding new episodes only requires writing a scene spec / simulation parameters.

## The 5 Experimental Channels (Episode #1 Built & Ready)

| # | Channel | Format | Episode #1 | Video Output | Thumbnail |
| :---: | :--- | :---: | :--- | :--- | :--- |
| 1 | **SystemSecrets** | 16:9 Mid-Length | *Why Supermarkets Put Milk at the Very Back (5 Hidden Design Traps)* | `output/videos/ch1_system_secrets_supermarket_traps.mp4` | `output/thumbnails/ch1_system_secrets_thumb.png` |
| 2 | **AtlasOrigins** | 9:16 Short | *The Battle of Cannae in 45 Seconds: How Hannibal Trapped 86,000 Romans* | `output/videos/ch2_atlas_origins_cannae_short.mp4` | — |
| 3 | **OddsLab** | 9:16 Short | *Why the Martingale Strategy Always Fails (1,000 Players Simulated)* | `output/videos/ch3_odds_lab_martingale_short.mp4` | — |
| 4 | **ChordSense** | 9:16 Short | *Why One Piano Key Turns a Happy Chord Sad (Hear the Physics)* | `output/videos/ch4_chord_sense_major_vs_minor_short.mp4` | — |
| 5 | **SimArena** | 16:9 Mid-Length | *I Simulated 120 Agents in a Supermarket Zombie Outbreak (3 Strategies Tested)* | `output/videos/ch5_sim_arena_supermarket_outbreak.mp4` | `output/thumbnails/ch5_sim_arena_thumb.png` |

Ready-to-paste YouTube titles, descriptions, and tags are in [`output/metadata.json`](output/metadata.json).

## Architecture ($0 Stack)

- **Narration (`engine/tts.py`):** Local offline neural TTS via [Piper](https://github.com/rhasspy/piper) (`en_US-ryan-high.onnx`, MIT/open-source, runs on CPU at ~0.2x real-time). Automatically extracts a 30 Hz audio amplitude envelope to lip-sync Pip's mouth and estimates per-word timings for kinetic captions.
- **Audio & Music Synthesis (`engine/audio.py`):** Pure-Python 44.1 kHz stereo mixer with procedural SFX (pops, whooshes, booms, alerts), subtle speech-ducked ambient beds, and warm multi-harmonic piano/pad chord synthesis (used for frame-synced Major vs. Minor physics demos in Channel 4). Normalized via FFmpeg `loudnorm`.
- **2D Vector Engine & Reusable Mascot (`engine/draw.py`, `engine/mascot.py`, `engine/captions.py`):** Hardware-crisp anti-aliased vector graphics via `python3-cairo` streamed directly as raw `BGRA` into FFmpeg (`libx264` + `aac`) with zero temporary frame files on disk.
- **Thumbnails (`engine/thumbnail.py`):** Programmatic 1280×720 high-contrast thumbnails for 16:9 channels.

## Quickstart

### Prerequisites (Linux / Debian / Ubuntu)
```bash
sudo apt install python3 python3-cairo ffmpeg
```

### Build All 5 Videos
The first run automatically downloads Piper TTS + the `en_US-ryan-high` voice into `.cache/piper/` (gitignored).
```bash
python3 build_all.py
```

Or build a single channel:
```bash
python3 build_all.py --only ch4
```
