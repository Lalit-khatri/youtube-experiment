#!/usr/bin/env python3
"""Build Episode #1 for all 5 experimental YouTube channels ($0 local pipeline)."""

import argparse
import json
from pathlib import Path

from channels import (
    ch1_system_secrets,
    ch2_atlas_origins,
    ch3_odds_lab,
    ch4_chord_sense,
    ch5_sim_arena,
)
from engine.pipeline import make_contact_sheet

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "output"
QA_DIR = ROOT / ".cache" / "qa"

CHANNELS = [
    (
        "ch1",
        "SystemSecrets",
        "16:9 Mid-Length",
        "Why Supermarkets Put Milk at the Very Back (5 Hidden Design Traps)",
        "Ever walk into a grocery store for a $4 carton of milk and leave with a $60 receipt? Here are the 5 engineered layout traps supermarkets use to maximize impulse spending.",
        ["supermarket psychology", "hidden design", "consumer psychology", "animated explainer", "how stores trick you"],
        ch1_system_secrets.build,
    ),
    (
        "ch2",
        "AtlasOrigins",
        "9:16 Short",
        "The Battle of Cannae in 45 Seconds: How Hannibal Trapped 86,000 Romans #shorts",
        "In 216 BCE, Hannibal Barca was outnumbered nearly 2-to-1 by Rome and executed history's most famous double envelopment. Watch the tactical map unfold in 45 seconds.",
        ["battle of cannae", "hannibal", "ancient history", "military tactics", "animated map", "shorts"],
        ch2_atlas_origins.build,
    ),
    (
        "ch3",
        "OddsLab",
        "9:16 Short",
        "Why the Martingale Betting Strategy Always Fails (1,000 Players Simulated) #shorts",
        "Doubling your bet after every loss sounds unbeatable — until you run a 1,000-player Monte Carlo simulation on American roulette (18/38 odds).",
        ["martingale strategy", "roulette math", "probability paradox", "monte carlo simulation", "casino math", "shorts"],
        ch3_odds_lab.build,
    ),
    (
        "ch4",
        "ChordSense",
        "9:16 Short",
        "Why One Piano Key Turns a Happy Chord Sad (Hear the Physics) #shorts",
        "Drop a single note (E4 to Eb4) and C Major instantly becomes C Minor. Hear the live chords and see the 4:5:6 vs 10:12:15 wave-physics ratio.",
        ["music theory", "major vs minor", "chord physics", "psychoacoustics", "piano visualizer", "shorts"],
        ch4_chord_sense.build,
    ),
    (
        "ch5",
        "SimArena",
        "16:9 Mid-Length",
        "I Simulated 120 Agents in a Supermarket Zombie Outbreak (3 Strategies Tested)",
        "If a zombie outbreak started inside a supermarket, would scattering, holding the front doors, or sealing the back storage room save the most people? We ran a 120-agent physics simulation over 30 days to find out.",
        ["zombie simulation", "agent simulation", "survival strategy", "physics simulator", "supermarket survival"],
        ch5_sim_arena.build,
    ),
]


def main():
    parser = argparse.ArgumentParser(description="Build Episode #1 videos for all 5 channels.")
    parser.add_argument("--only", nargs="*", help="Subset of channel keys to build (e.g., ch1 ch4)")
    args = parser.parse_args()

    selected = set(args.only) if args.only else {c[0] for c in CHANNELS}
    manifest = []

    for key, ch_name, fmt, title, desc, tags, builder in CHANNELS:
        if key not in selected:
            continue
        print(f"\n=== Building {key.upper()} ({ch_name} — {fmt}) ===")
        stats = builder(OUT_DIR)
        mp4_path = Path(stats["path"])
        qa_png = QA_DIR / f"{key}_qa_sheet.png"
        make_contact_sheet(mp4_path, qa_png, cols=4, rows=2)
        print(f"    QA contact sheet: {qa_png}")
        manifest.append(
            {
                "channel_key": key,
                "channel_name": ch_name,
                "format": fmt,
                "title": title,
                "description": desc,
                "tags": tags,
                "video_file": str(mp4_path.relative_to(ROOT)),
                "thumbnail_file": str(Path(stats["thumbnail"]).relative_to(ROOT)) if stats.get("thumbnail") else None,
                "width": stats["width"],
                "height": stats["height"],
                "duration_sec": stats["duration_sec"],
                "size_mb": stats["size_mb"],
            }
        )

    meta_path = OUT_DIR / "metadata.json"
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    # Merge with existing manifest if --only was used
    if args.only and meta_path.exists():
        old = {m["channel_key"]: m for m in json.loads(meta_path.read_text())}
        for m in manifest:
            old[m["channel_key"]] = m
        manifest = [old[k] for k in sorted(old.keys())]
    meta_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"\nSaved upload manifest -> {meta_path}")


if __name__ == "__main__":
    main()
