# youtube-experiment

A **$0 / open-source programmatic YouTube video production repo** exploring high-performing faceless animated formats.

## Highlight Prototypes (Ready to Watch)

| Version | Style Reference | Format | Video | Output |
| :---: | :--- | :---: | :--- | :--- |
| **V8 (Featured — Financial True Crime)** | **Zelva Studio** (Real I2V Graphic Novel) | 9:16 Short (78.9s, 24fps) | *How One 28-Year-Old Clerk Bankrupted the Queen's Bank* (1995 Barings Bank / £1 buyout) | `output/videos/v8_econ_c_1995_barings_bank_animated.mp4` |
| **V7 (Featured — Personal Finance)** | **Zelva Studio** (Real I2V Graphic Novel) | 9:16 Short (72.9s, 24fps) | *Why Your Grandpa Bought a House on One Salary — And You Can't* (1965 vs. 2025 FRED/Census) | `output/videos/v7_econ_b_1965_vs_2025_house_animated.mp4` |
| **V6 (Featured — Economic Collapse)** | **Zelva Studio** (Real I2V Graphic Novel) | 9:16 Short (76.3s, 24fps) | *A Completely Normal Tuesday in 1923 Germany* (Weimar Hyperinflation) | `output/videos/v6_econ_a_1923_hyperinflation_animated.mp4` |
| **V5 (Full Motion)** | **Zelva Studio** (Real I2V Animated Graphic Novel) | 9:16 Short (104.4s, 24fps) | *A Completely Normal Tuesday in 1882* (14 real I2V animated clips, curiosity-gap hook, original Western score) | `output/videos/v5_zelva_old_west_1882_animated.mp4` |

### 8-Minute 16:9 High-RPM Long-Form Pilots (Local Masters in `output/longform/`, Gitignored >100 MB)

| Film | Format | Runtime & Specs | Shots / Score | Local Path |
| :---: | :--- | :---: | :---: | :--- |
| **Film A** | Economic Collapse Tuesday | `8m 41s` (`1920×1080`, `24fps`, `301.2 MB`) | 52 I2V clips · 5 movements | `output/longform/long_a_1923_hyperinflation_16x9_1080p.mp4` |
| **Film B** | Personal Finance / Housing | `8m 30s` (`1920×1080`, `24fps`, `277.8 MB`) | 52 I2V clips · 5 movements | `output/longform/long_b_1965_vs_2025_house_16x9_1080p.mp4` |
| **Film C** | Financial True Crime | `8m 48s` (`1920×1080`, `24fps`, `282.9 MB`) | 52 I2V clips · 5 movements | `output/longform/long_c_1995_barings_bank_16x9_1080p.mp4` |
| **V4 (2.5D Archive)** | **Zelva Studio** (2.5D Ken-Burns Keyframes) | 9:16 3-min Short (176.4s) | *A Completely Normal Tuesday in 1882* (26 shots, 5 locked characters) | `output/videos/v4_zelva_old_west_1882_tuesday.mp4` |
| **V3 (2.5D Archive)** | **Zelva Studio** (2.5D Keyframe Prototype) | 9:16 Short (68.3s) | *British Airways Flight 5390: Sucked Out at 17,300 Feet* | `output/videos/v3_zelva_flight5390_short.mp4` |
| **V2** | **MasterMind** (3D PBR Physics Stage) | 9:16 Short (31.8s) | *Can a Steel Viking Axe Split a 9mm Bullet?* | `output/videos/v2_mastermind_3d_bullet_vs_axe_short.mp4` |

### V3 & V4 Zelva Studio Pipeline (`engine/zelva_studio.py` + `channels/v4_zelva_old_west_1882.py`)
- **Locked Character Reference + Style Sheet:** Master character turnarounds (`assets/zelva_old_west_1882/west_char_ref.jpg`, `assets/zelva_flight5390/char_ref.jpg`) + consistent European ligne-claire / Moebius graphic-novel panels (`west_shot01`–`west_shot26` for V4; `shot01`–`shot10` for V3).
- **2.5D Motion & VFX Engine:** Oversampled 30fps Cairo camera choreography (`zoom_in`, `zoom_out`, `pan_left/right`, `bank_tilt`, `macro_push`, damped impact camera shake), layered atmospheric VFX (`desert_dust`, `flash_smoke`, `ice_shatter`, `fire_sparks`, `gale_wind`, `cockpit_alarm`, `sirens`, `dust_warm`, vignette, flash cuts), Piper neural narration (`en_US-ryan-high.onnx`), synthesized Western/cinematic SFX & chords, and bold golden-yellow outlined Zelva captions.
- **Optional Full-Motion I2V Upgrade (`engine/zelva_i2v.py`):** Drop in a Fal/Wan/Higgsfield API key to convert each keyframe panel into a 3–5s image-to-video clip while reusing the exact same audio, SFX, and caption pipeline.

```bash
python3 -m channels.v4_zelva_old_west_1882
python3 -m channels.v3_zelva_flight5390
```

---

## V1 Multi-Channel 2D Experiments (Archive)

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
