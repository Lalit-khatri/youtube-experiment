"""V3 Prototype (Zelva Studio Graphic-Novel True-Story Style): British Airways Flight 5390.

10 locked-style European ligne-claire graphic-novel frames anchored to one master
character reference sheet (Captain Tim Lancaster + Flight Attendant Nigel Ogden),
brought to life at 1080x1920 30fps with smooth camera choreography, impact shake,
atmospheric wind/alarm/siren/dust VFX, sound design, Piper neural voiceover, and
bold golden-yellow outlined Zelva Studio captions.
"""

from pathlib import Path
from typing import Any, Dict, List

from engine.zelva_studio import ZelvaShot, render_zelva_short

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "zelva_flight5390"


def get_shots() -> List[ZelvaShot]:
    return [
        ZelvaShot(
            id="shot01_blowout",
            narration="At seventeen thousand three hundred feet, the cockpit windshield exploded, and the captain was sucked straight out the window.",
            image_path=ASSETS_DIR / "shot01_blowout.jpg",
            camera="zoom_out",
            shake_at=1.9,
            shake_mag=26.0,
            vfx="gale_wind",
            flash_cut=True,
            sfx=[("boom", 1.85, 0.55, None, 0.40), ("whoosh", 0.2, 1.4, None, 0.22)],
        ),
        ZelvaShot(
            id="shot02_grab",
            narration="Flight attendant Nigel Ogden lunged through the freezing gale and grabbed the captain's ankles with both hands.",
            image_path=ASSETS_DIR / "shot02_grab.jpg",
            camera="zoom_in",
            shake_at=0.05,
            shake_mag=14.0,
            vfx="cockpit_alarm",
            sfx=[("whoosh", 0.05, 0.45, None, 0.24), ("alert", 2.2, 0.3, None, 0.16)],
        ),
        ZelvaShot(
            id="shot03_cockpit_chaos",
            narration="Hurricane-force winds tore the cockpit apart. Flight charts whipped through the air as warning alarms screamed.",
            image_path=ASSETS_DIR / "shot03_cockpit_chaos.jpg",
            camera="pan_right",
            vfx="cockpit_alarm",
            sfx=[("alert", 0.2, 0.3, None, 0.18), ("alert", 2.4, 0.3, None, 0.18), ("whoosh", 1.0, 0.7, None, 0.20)],
        ),
        ZelvaShot(
            id="shot04_fuselage_wind",
            narration="Outside in minus seventeen degree air, Captain Tim Lancaster was slammed flat against the frozen roof. Everyone thought he was already dead.",
            image_path=ASSETS_DIR / "shot04_fuselage_wind.jpg",
            camera="pan_left",
            vfx="gale_wind",
            sfx=[("boom", 0.15, 0.5, None, 0.28), ("whoosh", 0.4, 1.2, None, 0.22)],
        ),
        ZelvaShot(
            id="shot05_crew_chain",
            narration="The crew begged Nigel to let go, terrified the captain's body would smash into an engine and kill all eighty-seven people aboard.",
            image_path=ASSETS_DIR / "shot05_crew_chain.jpg",
            camera="zoom_in",
            vfx="cockpit_alarm",
            sfx=[("alert", 0.3, 0.3, None, 0.15), ("boom", 3.5, 0.45, None, 0.25)],
        ),
        ZelvaShot(
            id="shot06_nigel_eyes",
            narration="But Nigel refused. With frostbite and a dislocated shoulder, he locked his grip and held on for twenty-two agonizing minutes.",
            image_path=ASSETS_DIR / "shot06_nigel_eyes.jpg",
            camera="macro_push",
            vfx="gale_wind",
            sfx=[("boom", 0.1, 0.5, None, 0.26)],
        ),
        ZelvaShot(
            id="shot07_descent",
            narration="With one windshield gone and half the instruments blind, the co-pilot dove through dark storm clouds toward a tiny runway in Southampton.",
            image_path=ASSETS_DIR / "shot07_descent.jpg",
            camera="bank_tilt",
            vfx="",
            sfx=[("whoosh", 0.1, 0.9, None, 0.22)],
        ),
        ZelvaShot(
            id="shot08_touchdown",
            narration="Wheels slammed onto the wet tarmac with fire trucks racing beside them—and every single passenger walked off alive.",
            image_path=ASSETS_DIR / "shot08_touchdown.jpg",
            camera="zoom_out",
            shake_at=0.35,
            shake_mag=20.0,
            vfx="sirens",
            flash_cut=True,
            sfx=[("boom", 0.3, 0.55, None, 0.36), ("whoosh", 0.4, 0.8, None, 0.22)],
        ),
        ZelvaShot(
            id="shot09_hospital",
            narration="Miraculously, Captain Lancaster suffered only fractures and frostbite. Five months later, he was back in the cockpit flying commercial jets.",
            image_path=ASSETS_DIR / "shot09_hospital.jpg",
            camera="zoom_in",
            vfx="dust_warm",
            sfx=[("chord", 0.15, 3.2, [261.63, 329.63, 392.00, 493.88], 0.22)],
        ),
        ZelvaShot(
            id="shot10_bolts_twist",
            narration="And the cause of the entire disaster? A mechanic the night before had eyeballed eighty-four windshield bolts that were just point six millimeters too thin.",
            image_path=ASSETS_DIR / "shot10_bolts_twist.jpg",
            camera="macro_push",
            vfx="dust_warm",
            pause_after=0.55,
            sfx=[("boom", 0.1, 0.7, None, 0.34), ("chord", 3.4, 2.8, [146.83, 174.61, 220.00], 0.22)],
        ),
    ]


def build(out_dir: Path) -> Dict[str, Any]:
    out_mp4 = out_dir / "videos" / "v3_zelva_flight5390_short.mp4"
    return render_zelva_short(
        shots=get_shots(),
        out_mp4=out_mp4,
        width=1080,
        height=1920,
        fps=30,
        ambient_root_hz=73.42,
    )


if __name__ == "__main__":
    print(build(Path(__file__).resolve().parent.parent / "output"))
