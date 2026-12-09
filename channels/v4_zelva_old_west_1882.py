"""V4 Zelva Studio Graphic-Novel Dark Comedy: 'A Completely Normal Tuesday in 1882' (~2m 45s).

26 locked-style European ligne-claire graphic-novel shots anchored to one master
5-character reference sheet (Arthur, Jeb, Phineas, Horace, Otis), rendered at
1080x1920 30fps with deadpan comedic silence beats, Old-West VFX (desert dust,
magnesium flash smoke, shattering ice, coyote-bait embers, warm lamp dust),
Western foley SFX (guitar twang, hardtack crack, rope snap, explosion, nail ping),
Piper neural narration, and golden-yellow outlined Zelva Studio captions.
"""

from pathlib import Path
from typing import Any, Dict, List

from engine.zelva_studio import ZelvaShot, render_zelva_short

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "zelva_old_west_1882"


def get_shots() -> List[ZelvaShot]:
    return [
        # === ACT I: THE HOOK & THE MORNING ===
        ZelvaShot(
            id="west_shot01",
            narration="Everyone thinks the Wild West killed you in a dramatic shootout at high noon. If you stayed out of saloons, you were fine. Right?",
            image_path=ASSETS_DIR / "west_shot01.jpg",
            camera="zoom_in",
            vfx="desert_dust",
            pause_after=0.35,
            sfx=[("twang", 0.15, 1.2, [146.83], 0.24), ("whoosh", 0.1, 0.9, None, 0.14)],
        ),
        ZelvaShot(
            id="west_shot02",
            narration="Meet Arthur. It's Tuesday morning in eighteen eighty-two. He doesn't own a gun. He just wants to make it to bedtime.",
            image_path=ASSETS_DIR / "west_shot02.jpg",
            camera="zoom_out",
            vfx="desert_dust",
            pause_after=0.18,
            sfx=[("twang", 0.1, 0.9, [196.0], 0.18)],
        ),
        ZelvaShot(
            id="west_shot03",
            narration="Eight oh-five AM. His neighbor Jeb offers him a fresh glass of milk. Arthur politely passes. Good call.",
            image_path=ASSETS_DIR / "west_shot03.jpg",
            camera="zoom_in",
            vfx="desert_dust",
            pause_after=0.18,
            sfx=[("pop", 2.8, 0.18, None, 0.16)],
        ),
        ZelvaShot(
            id="west_shot04",
            narration="That cow spent the morning grazing on white snakeroot, a weed packed with tremetol toxin that passes straight into the milk.",
            image_path=ASSETS_DIR / "west_shot04.jpg",
            camera="macro_push",
            vfx="",
            pause_after=0.22,
            sfx=[("boom", 0.2, 0.45, None, 0.22)],
        ),
        ZelvaShot(
            id="west_shot05",
            narration="Frontier doctors blamed witches. It actually killed Abraham Lincoln's mother. Jeb won't make it to Thursday.",
            image_path=ASSETS_DIR / "west_shot05.jpg",
            camera="zoom_in",
            vfx="desert_dust",
            pause_after=0.42,  # deadpan comedic beat!
            sfx=[("twang", 4.6, 1.1, [110.0], 0.24)],
        ),
        ZelvaShot(
            id="west_shot06",
            narration="Okay, no milk. Arthur decides he'll just stay hydrated with town well water... and immediately changes his mind.",
            image_path=ASSETS_DIR / "west_shot06.jpg",
            camera="pan_up",
            vfx="desert_dust",
            pause_after=0.32,
            sfx=[("tick", 2.5, 0.15, None, 0.18), ("ping", 4.1, 0.35, [520.0], 0.16)],
        ),
        # === ACT II: PHOTOGRAPHY, MEDICINE & DENTISTRY ===
        ZelvaShot(
            id="west_shot07",
            narration="Ten-fifteen AM. Arthur stops to watch his friend Barnaby get a nice family portrait. Bad idea. In the eighteen-eighties, indoor photography ran on magnesium flash powder.",
            image_path=ASSETS_DIR / "west_shot07.jpg",
            camera="pan_right",
            vfx="dust_warm",
            pause_after=0.16,
            sfx=[("tick", 0.5, 0.1, None, 0.15), ("tick", 2.0, 0.1, None, 0.15), ("tick", 3.5, 0.1, None, 0.15)],
        ),
        ZelvaShot(
            id="west_shot08",
            narration="Basically an open frying pan of raw bomb dust, mixed by hand, lit with a match, inside a wooden shed.",
            image_path=ASSETS_DIR / "west_shot08.jpg",
            camera="macro_push",
            vfx="dust_warm",
            pause_after=0.35,  # beat before "Smile."
            sfx=[("crack", 3.8, 0.22, None, 0.28)],
        ),
        ZelvaShot(
            id="west_shot09",
            narration="Smile.",
            image_path=ASSETS_DIR / "west_shot09.jpg",
            camera="zoom_out",
            shake_at=0.45,
            shake_mag=30.0,
            vfx="flash_smoke",
            flash_cut=True,
            pause_after=1.15,  # let explosion echo & settle!
            sfx=[("boom", 0.42, 0.85, None, 0.45), ("crack", 0.48, 0.45, None, 0.32)],
        ),
        ZelvaShot(
            id="west_shot10",
            narration="Early photographers blew up their own studios so often, newspapers barely bothered putting it on page one.",
            image_path=ASSETS_DIR / "west_shot10.jpg",
            camera="zoom_in",
            vfx="flash_smoke",
            pause_after=0.28,
            sfx=[("whoosh", 0.1, 0.7, None, 0.16)],
        ),
        ZelvaShot(
            id="west_shot11",
            narration="Twelve-thirty PM. The smoke gives Arthur a tiny tickle in his throat, so he makes the single worst mistake you could make in eighteen eighty-two: he buys medicine.",
            image_path=ASSETS_DIR / "west_shot11.jpg",
            camera="pan_up",
            vfx="desert_dust",
            pause_after=0.20,
            sfx=[("twang", 0.15, 0.9, [220.0], 0.22), ("pop", 6.2, 0.2, None, 0.25)],
        ),
        ZelvaShot(
            id="west_shot12",
            narration="Unregulated patent medicines promised to cure everything from baldness to melancholy. The actual recipe? Sixty-five percent grain alcohol, raw morphine, chloroform, and a celebratory pinch of arsenic.",
            image_path=ASSETS_DIR / "west_shot12.jpg",
            camera="macro_push",
            vfx="dust_warm",
            pause_after=0.22,
            sfx=[
                ("boom", 4.9, 0.25, None, 0.22),
                ("boom", 6.2, 0.25, None, 0.24),
                ("boom", 7.3, 0.25, None, 0.26),
                ("boom", 8.8, 0.35, None, 0.30),
            ],
        ),
        ZelvaShot(
            id="west_shot13",
            narration="Technically, it did cure his cough. Mostly because you can't cough when your nervous system shuts down.",
            image_path=ASSETS_DIR / "west_shot13.jpg",
            camera="zoom_in",
            vfx="desert_dust",
            pause_after=0.45,
            sfx=[("ping", 1.8, 0.5, [1320.0], 0.18), ("boom", 3.1, 0.35, None, 0.30)],
        ),
        ZelvaShot(
            id="west_shot14",
            narration="Two-forty PM. Arthur tries eating lunch, a piece of hardtack baked roughly during the Civil War, and cracks a molar straight in half.",
            image_path=ASSETS_DIR / "west_shot14.jpg",
            camera="zoom_in",
            shake_at=4.6,
            shake_mag=16.0,
            vfx="desert_dust",
            pause_after=0.20,
            sfx=[("crack", 4.55, 0.25, None, 0.38)],
        ),
        ZelvaShot(
            id="west_shot15",
            narration="In a frontier town, your barber was also your dentist, your surgeon, and occasionally your blacksmith. There was no Novocain, no sterilization, and he definitely just used those pliers on a mule.",
            image_path=ASSETS_DIR / "west_shot15.jpg",
            camera="macro_push",
            vfx="dust_warm",
            pause_after=0.25,
            sfx=[("ping", 0.6, 0.35, [880.0], 0.20), ("boom", 6.8, 0.45, None, 0.26)],
        ),
        ZelvaShot(
            id="west_shot16",
            narration="Arthur decides an infected tooth sounds way more survivable than Otis.",
            image_path=ASSETS_DIR / "west_shot16.jpg",
            camera="pan_left",
            vfx="desert_dust",
            pause_after=0.25,
            sfx=[("crack", 0.12, 0.22, None, 0.26), ("whoosh", 0.2, 0.55, None, 0.22)],
        ),
        ZelvaShot(
            id="west_shot17",
            narration="Almost five o'clock. Two hours until dark. Just walk straight home, touch nothing, and survive.",
            image_path=ASSETS_DIR / "west_shot17.jpg",
            camera="pan_up",
            vfx="dust_warm",
            pause_after=0.25,
            sfx=[("twang", 0.2, 1.3, [146.83], 0.18)],
        ),
        # === ACT III: DUSK CHAOS & THE TWIST ENDING ===
        ZelvaShot(
            id="west_shot18",
            narration="Four-fifty PM. Walking past the ice house, Arthur hears a gentle sound nobody on the frontier ever wants to hear above their head.",
            image_path=ASSETS_DIR / "west_shot18.jpg",
            camera="pan_up",
            vfx="",
            pause_after=0.22,
            sfx=[("crack", 3.6, 0.16, None, 0.24), ("crack", 4.6, 0.16, None, 0.28), ("crack", 5.3, 0.22, None, 0.36)],
        ),
        ZelvaShot(
            id="west_shot19",
            narration="Three hundred pounds of river ice, hoisted by a rope that had been fraying since eighteen seventy-eight.",
            image_path=ASSETS_DIR / "west_shot19.jpg",
            camera="zoom_out",
            shake_at=0.25,
            shake_mag=26.0,
            vfx="ice_shatter",
            flash_cut=True,
            pause_after=0.20,
            sfx=[("boom", 0.22, 0.6, None, 0.42), ("crack", 0.28, 0.45, None, 0.34)],
        ),
        ZelvaShot(
            id="west_shot20",
            narration="The crash spooks a mule. The mule kicks a lantern. The lantern hits a barrel of strychnine coyote bait. Just a standard Tuesday.",
            image_path=ASSETS_DIR / "west_shot20.jpg",
            camera="zoom_out",
            shake_at=1.6,
            shake_mag=14.0,
            vfx="fire_sparks",
            pause_after=0.30,
            sfx=[("crack", 1.5, 0.25, None, 0.28), ("whoosh", 2.2, 0.9, None, 0.28), ("boom", 2.3, 0.55, None, 0.30)],
        ),
        ZelvaShot(
            id="west_shot21",
            narration="Seven-fifteen PM. Arthur reaches his own front porch. No outlaws. No milk. No exploding cameras. No poisoned tonics. No blacksmith dentistry.",
            image_path=ASSETS_DIR / "west_shot21.jpg",
            camera="zoom_out",
            vfx="dust_warm",
            pause_after=0.20,
            sfx=[("chord", 0.4, 3.6, [196.0, 246.94, 293.66, 392.0], 0.16)],
        ),
        ZelvaShot(
            id="west_shot22",
            narration="He locks the deadbolt. Hangs up his hat. He actually beat the Wild West, purely through basic common sense.",
            image_path=ASSETS_DIR / "west_shot22.jpg",
            camera="zoom_in",
            vfx="dust_warm",
            pause_after=0.22,
            sfx=[("crack", 0.7, 0.16, None, 0.26), ("chord", 2.0, 2.8, [261.63, 329.63, 392.0], 0.18)],
        ),
        ZelvaShot(
            id="west_shot23",
            narration="He pulls off his boots, walks over to blow out the lamp, and takes one final step across his own porch floorboard...",
            image_path=ASSETS_DIR / "west_shot23.jpg",
            camera="zoom_in",
            vfx="dust_warm",
            pause_after=0.35,  # suspense pause right before the nail!
            sfx=[("boom", 1.2, 0.2, None, 0.16), ("boom", 1.8, 0.2, None, 0.16)],
        ),
        ZelvaShot(
            id="west_shot24",
            narration="directly onto a single rusty horseshoe nail.",
            image_path=ASSETS_DIR / "west_shot24.jpg",
            camera="macro_push",
            vfx="",
            pause_after=0.55,  # deadpan punchline silence!
            sfx=[("ping", 1.4, 0.65, [1980.0], 0.34)],
        ),
        ZelvaShot(
            id="west_shot25",
            narration="In eighteen eighty-two, the tetanus vaccine wouldn't be invented for another forty-two years. Nobody needed a six-shooter in the Old West. A nail did the job just fine.",
            image_path=ASSETS_DIR / "west_shot25.jpg",
            camera="zoom_in",
            vfx="",
            pause_after=0.35,
            sfx=[("twang", 6.2, 1.5, [110.0], 0.26)],
        ),
        ZelvaShot(
            id="west_shot26",
            narration="Rest in peace, Arthur. Follow for more absurd ways ordinary people actually died in history.",
            image_path=ASSETS_DIR / "west_shot26.jpg",
            camera="zoom_out",
            vfx="desert_dust",
            pause_after=0.65,
            sfx=[("chord", 0.2, 4.0, [146.83, 174.61, 220.0], 0.20)],
        ),
    ]


def build(out_dir: Path) -> Dict[str, Any]:
    out_mp4 = out_dir / "videos" / "v4_zelva_old_west_1882_tuesday.mp4"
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
