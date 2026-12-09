"""V2 Prototype 2 (Fern / Lemmino 3D Documentary Style): Real Three.js WebGL2 PBR 16:9 Film.

Inspired by Fern-style 3D documentaries: moody dark 3D relief map with glowing red
laser pin over PARIS, rim-lit matte-grey 3D human mannequins with crimson tie & Swiss
editorial typography (ANDRÉ POISSON), candlelit walnut war-room desk with forged sealed
ministry letter, and towering night-fog 3D Eiffel Tower lattice. Zero cartoon robot.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

from engine.audio import mix_audio_track
from engine.pipeline import SceneSpec, build_timeline, make_contact_sheet
from engine.render3d import capture_single_frame, render_threejs_video

W, H = 1920, 1080

SCENES: List[SceneSpec] = [
    SceneSpec(
        id="paris_map",
        narration="Paris, May nineteen twenty-five. In a luxury hotel overlooking the Seine, five wealthy scrap-metal dealers were secretly summoned by the French government.",
        pause_after=0.22,
        sfx=[("boom", 0.12, 0.55, None, 0.30)],
    ),
    SceneSpec(
        id="mannequins",
        narration="One man stood out from the crowd: André Poisson — an ambitious dealer desperate to earn respect among Paris's industrial elite. He was the perfect target.",
        pause_after=0.22,
        sfx=[("whoosh", 0.1, 0.45, None, 0.22), ("boom", 2.6, 0.45, None, 0.26)],
    ),
    SceneSpec(
        id="desk_letter",
        narration="On a mahogany table sat an official stamped ministry letter declaring the Eiffel Tower too rusted to maintain — and quietly offering all seven thousand tons of iron for private scrap.",
        pause_after=0.22,
        sfx=[("whoosh", 0.08, 0.4, None, 0.20), ("tick", 4.0, 0.12, None, 0.18)],
    ),
    SceneSpec(
        id="eiffel_tower",
        narration="Poisson handed over seventy thousand francs in cash — plus a bribe — to secure the winning bid. By morning, the minister had vanished to Vienna. Victor Lustig had just sold the Eiffel Tower, and months later, he came back and tried to sell it a second time.",
        pause_after=0.55,
        sfx=[("boom", 0.15, 0.65, None, 0.32), ("boom", 8.2, 0.75, None, 0.34)],
    ),
]


def _build_html(timeline_json: str, total_dur: float) -> str:
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{ width: 100%; height: 100%; overflow: hidden; background: #05070c; font-family: 'DejaVu Sans', Arial, sans-serif; }}
  #webgl {{ position: fixed; inset: 0; width: 100%; height: 100%; display: block; }}
  #hud {{ position: fixed; inset: 0; pointer-events: none; }}
  .vignette {{
    position: fixed; inset: 0;
    background: radial-gradient(ellipse at center, transparent 48%, rgba(0,0,0,0.72) 100%);
  }}
  .map-tag {{
    position: absolute; left: 50.5%; top: 30%;
    color: #f8fafc; font-size: 18px; letter-spacing: 3.5px; font-weight: 700;
    text-shadow: 0 0 14px rgba(239,68,68,0.85);
    opacity: 0;
  }}
  .date-badge {{
    position: absolute; left: 5%; top: 7%;
    font-size: 15px; letter-spacing: 3px; color: #f87171; font-weight: 700;
    border-left: 3px solid #ef4444; padding-left: 12px;
    opacity: 0;
  }}
  .dossier-title {{
    position: absolute; left: 59%; top: 40%;
    color: #f8fafc; opacity: 0;
  }}
  .dossier-title .name {{
    font-size: 38px; font-weight: 900; letter-spacing: 2px;
    border-bottom: 2px solid #ef4444; padding-bottom: 8px;
  }}
  .dossier-title .role {{
    font-size: 20px; color: #94a3b8; margin-top: 10px; letter-spacing: 1px;
  }}
  .caption-wrap {{
    position: absolute; bottom: 6.5%; left: 50%; transform: translateX(-50%);
    width: 76%; text-align: center;
  }}
  .caption-box {{
    display: inline-block;
    background: rgba(5, 8, 15, 0.72);
    padding: 10px 22px;
    border-radius: 6px;
    font-size: 28px; font-weight: 700; line-height: 1.3;
    color: #f1f5f9;
    text-shadow: 0 2px 8px rgba(0,0,0,0.9);
  }}
  .caption-box .hi {{ color: #fbbf24; }}
</style>
</head>
<body>
<canvas id="webgl"></canvas>
<div id="hud">
  <div class="vignette"></div>
  <div id="dateBadge" class="date-badge">PARIS • MAY 1925</div>
  <div id="mapTag" class="map-tag">PARIS</div>
  <div id="dossierTitle" class="dossier-title">
    <div class="name">ANDRÉ POISSON</div>
    <div class="role">Scrap metal dealer, Paris</div>
  </div>
  <div class="caption-wrap"><div id="capBox" class="caption-box"></div></div>
</div>

<script src="__THREE_JS__"></script>
<script>
try {{
  const TIMELINE = {timeline_json};

  const canvas = document.getElementById('webgl');
  const renderer = new THREE.WebGLRenderer({{ canvas, antialias: true, preserveDrawingBuffer: true }});
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  renderer.outputEncoding = THREE.sRGBEncoding;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#05070c');
  scene.fog = new THREE.FogExp2('#060911', 0.042);

  const camera = new THREE.PerspectiveCamera(38, window.innerWidth / window.innerHeight, 0.1, 180);

  // Subtle dark studio environment for metallic & satin reflections
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envS = new THREE.Scene(); envS.background = new THREE.Color('#0b101d');
  const el1 = new THREE.Mesh(new THREE.PlaneGeometry(16, 8), new THREE.MeshBasicMaterial({{ color: 0xe2e8f0, side: THREE.DoubleSide }}));
  el1.position.set(8, 12, 8); el1.lookAt(0,0,0); envS.add(el1);
  const el2 = new THREE.Mesh(new THREE.PlaneGeometry(14, 6), new THREE.MeshBasicMaterial({{ color: 0xf59e0b, side: THREE.DoubleSide }}));
  el2.position.set(-10, 6, -8); el2.lookAt(0,0,0); envS.add(el2);
  scene.environment = pmrem.fromScene(envS, 0.05).texture;

  // 4 isolated 3D scene groups toggled per shot
  const gMap = new THREE.Group();
  const gMann = new THREE.Group();
  const gDesk = new THREE.Group();
  const gTower = new THREE.Group();
  scene.add(gMap, gMann, gDesk, gTower);

  // =========================================================================
  // SHOT 1: DARK 3D RELIEF MAP OF FRANCE / PARIS + GLOWING RED LASER LINE
  // =========================================================================
  {{
    gMap.add(new THREE.AmbientLight(0x1e293b, 0.6));
    const mapKey = new THREE.DirectionalLight(0x94a3b8, 1.3);
    mapKey.position.set(6, 12, 5); gMap.add(mapKey);
    const redGlow = new THREE.PointLight(0xef4444, 4.5, 16);
    redGlow.position.set(0, 1.2, 0); gMap.add(redGlow);

    // Textured dark terrain plane with subtle topographic relief
    const geo = new THREE.PlaneGeometry(42, 42, 80, 80);
    geo.rotateX(-Math.PI / 2);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {{
      const x = p.getX(i), z = p.getZ(i);
      const h = (Math.sin(x * 0.35) * Math.cos(z * 0.35) + Math.sin(x * 0.9 + z * 0.6) * 0.35) * 0.42;
      p.setY(i, h);
    }}
    geo.computeVertexNormals();
    const mapMesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({{ color: '#111827', roughness: 0.85, metalness: 0.15 }}));
    gMap.add(mapMesh);

    const grid = new THREE.GridHelper(42, 42, 0x334155, 0x1e293b);
    grid.position.y = 0.05;
    gMap.add(grid);

    // Glowing Paris ring + vertical beacon + laser trajectory east toward Vienna!
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.045, 12, 40), new THREE.MeshBasicMaterial({{ color: '#ef4444' }}));
    ring.rotation.x = Math.PI / 2; ring.position.set(0, 0.25, 0); gMap.add(ring);
    const outerRing = new THREE.Mesh(new THREE.TorusGeometry(0.82, 0.02, 10, 40), new THREE.MeshBasicMaterial({{ color: '#f87171', transparent: true, opacity: 0.55 }}));
    outerRing.rotation.x = Math.PI / 2; outerRing.position.set(0, 0.25, 0); gMap.add(outerRing);
    gMap.userData.outerRing = outerRing;

    const beacon = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 2.8, 12), new THREE.MeshBasicMaterial({{ color: '#fca5a5' }}));
    beacon.position.set(0, 1.65, 0); gMap.add(beacon);

    // Glowing red horizontal laser line streaking right
    const laser = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 18, 12), new THREE.MeshBasicMaterial({{ color: '#ef4444' }}));
    laser.rotation.z = Math.PI / 2; laser.position.set(9, 0.28, 0); gMap.add(laser);
    const laserHalo = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 18, 12), new THREE.MeshBasicMaterial({{ color: '#ef4444', transparent: true, opacity: 0.24 }}));
    laserHalo.rotation.z = Math.PI / 2; laserHalo.position.set(9, 0.28, 0); gMap.add(laserHalo);
    gMap.userData.laser = laser; gMap.userData.laserHalo = laserHalo;
  }}

  // =========================================================================
  // SHOT 2: RIM-LIT GREY 3D MANNEQUIN LINEUP (FERN SIGNATURE AESTHETIC)
  // =========================================================================
  {{
    // Subtle dark editorial grid wall behind mannequins
    const wallC = document.createElement('canvas'); wallC.width = 512; wallC.height = 512;
    const wg = wallC.getContext('2d'); wg.fillStyle = '#070a10'; wg.fillRect(0,0,512,512);
    wg.strokeStyle = 'rgba(148,163,184,0.14)'; wg.lineWidth = 2;
    for (let i = 0; i <= 512; i += 64) {{ wg.beginPath(); wg.moveTo(i,0); wg.lineTo(i,512); wg.stroke(); wg.beginPath(); wg.moveTo(0,i); wg.lineTo(512,i); wg.stroke(); }}
    const wTex = new THREE.CanvasTexture(wallC); wTex.wrapS = wTex.wrapT = THREE.RepeatWrapping; wTex.repeat.set(8, 4);
    const backWall = new THREE.Mesh(new THREE.PlaneGeometry(28, 14), new THREE.MeshStandardMaterial({{ map: wTex, roughness: 0.9 }}));
    backWall.position.set(0, 2.5, -3.2); gMann.add(backWall);

    const floorM = new THREE.Mesh(new THREE.PlaneGeometry(30, 20), new THREE.MeshStandardMaterial({{ color: '#090d16', roughness: 0.45, metalness: 0.25 }}));
    floorM.rotation.x = -Math.PI / 2; floorM.receiveShadow = true; gMann.add(floorM);

    // Harsh dramatic overhead + crisp side key spotlight (Fern chiaroscuro!)
    const keySpot = new THREE.SpotLight(0xf8fafc, 5.2, 26, Math.PI / 5.5, 0.55, 1.0);
    keySpot.position.set(-2.2, 7.2, 4.5);
    keySpot.target.position.set(0.0, 2.0, 0);
    keySpot.castShadow = true; keySpot.shadow.mapSize.set(2048, 2048);
    gMann.add(keySpot, keySpot.target);

    const rimSpot = new THREE.DirectionalLight(0x64748b, 0.9);
    rimSpot.position.set(6, 5, -5); gMann.add(rimSpot);

    function makeMannequin(hasCrimsonTie, brightness) {{
      const g = new THREE.Group();
      const mat = new THREE.MeshStandardMaterial({{
        color: new THREE.Color().setScalar(brightness),
        roughness: 0.42,
        metalness: 0.14,
      }});
      // Sculpted anatomical head + neck + shoulders + tapered torso + arms + legs
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.28, 28, 24), mat);
      head.scale.set(0.84, 1.08, 0.92); head.position.set(0, 2.86, 0); head.castShadow = true; g.add(head);
      const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.13, 0.28, 20), mat);
      neck.position.set(0, 2.52, 0); g.add(neck);
      const chest = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.30, 0.92, 24), mat);
      chest.scale.set(1.0, 1.0, 0.62); chest.position.set(0, 1.98, 0); chest.castShadow = true; g.add(chest);
      const pelvis = new THREE.Mesh(new THREE.CylinderGeometry(0.29, 0.31, 0.38, 20), mat);
      pelvis.scale.set(1.0, 1.0, 0.65); pelvis.position.set(0, 1.38, 0); g.add(pelvis);
      for (const s of [-1, 1]) {{
        const sh = new THREE.Mesh(new THREE.SphereGeometry(0.14, 16, 16), mat);
        sh.position.set(s * 0.46, 2.34, 0); g.add(sh);
        const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.085, 1.05, 16), mat);
        arm.position.set(s * 0.49, 1.82, 0); arm.rotation.z = s * 0.06; arm.castShadow = true; g.add(arm);
        const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.095, 1.32, 18), mat);
        leg.position.set(s * 0.17, 0.66, 0); leg.castShadow = true; g.add(leg);
      }}
      if (hasCrimsonTie) {{
        const tieMat = new THREE.MeshStandardMaterial({{ color: '#dc2626', roughness: 0.35, metalness: 0.1, emissive: '#450a0a', emissiveIntensity: 0.35 }});
        const knot = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.13, 4), tieMat);
        knot.position.set(0, 2.35, 0.25); knot.rotation.z = Math.PI; g.add(knot);
        const bladeT = new THREE.Mesh(new THREE.BoxGeometry(0.095, 0.68, 0.03), tieMat);
        bladeT.position.set(0, 1.98, 0.265); g.add(bladeT);
      }}
      return g;
    }}

    // 5 scrap-metal dealers lined up; center-right target (#3, x=0.0) wears stark crimson tie!
    const xs = [-3.8, -2.0, 0.0, 2.0, 3.8];
    xs.forEach((x, idx) => {{
      const isTarget = idx === 2;
      const m = makeMannequin(isTarget, isTarget ? 0.68 : 0.32);
      m.position.set(x, 0, isTarget ? 0.45 : -0.35);
      gMann.add(m);
    }});
  }}

  // =========================================================================
  // SHOT 3: MOODY WALNUT WAR-ROOM TABLE WITH FORGED MINISTRY LETTER & WAX SEAL
  // =========================================================================
  {{
    const deskSpot = new THREE.SpotLight(0xffedd5, 4.6, 22, Math.PI / 4.2, 0.65, 1.0);
    deskSpot.position.set(0.5, 6.2, 1.5); deskSpot.castShadow = true; deskSpot.shadow.mapSize.set(2048, 2048);
    gDesk.add(deskSpot);
    gDesk.add(new THREE.AmbientLight(0x1e293b, 0.35));

    // Dark walnut wood table surface
    const wc = document.createElement('canvas'); wc.width = 512; wc.height = 512;
    const wg = wc.getContext('2d'); wg.fillStyle = '#23160f'; wg.fillRect(0,0,512,512);
    for (let i = 0; i < 120; i++) {{
      wg.strokeStyle = i % 2 === 0 ? 'rgba(10,5,2,0.4)' : 'rgba(92,58,36,0.22)';
      wg.lineWidth = 2 + (i % 4);
      wg.beginPath(); wg.moveTo(0, i * 4.3); wg.lineTo(512, i * 4.3 + Math.sin(i)*6); wg.stroke();
    }}
    const tableTex = new THREE.CanvasTexture(wc); tableTex.encoding = THREE.sRGBEncoding;
    const table = new THREE.Mesh(new THREE.BoxGeometry(16, 0.4, 10), new THREE.MeshStandardMaterial({{ map: tableTex, roughness: 0.45, metalness: 0.08 }}));
    table.position.set(0, -0.2, 0); table.receiveShadow = true; gDesk.add(table);

    // Forged French Ministry Document with realistic aged parchment texture & red stamp!
    const dc = document.createElement('canvas'); dc.width = 512; dc.height = 680;
    const dg = dc.getContext('2d');
    dg.fillStyle = '#ece3ce'; dg.fillRect(0, 0, 512, 680);
    // Subtle aged edges
    const edgeGrd = dg.createRadialGradient(256, 340, 120, 256, 340, 380);
    edgeGrd.addColorStop(0, 'rgba(255,255,255,0)'); edgeGrd.addColorStop(1, 'rgba(120,88,48,0.32)');
    dg.fillStyle = edgeGrd; dg.fillRect(0, 0, 512, 680);
    dg.fillStyle = '#1e293b'; dg.font = 'bold 24px serif'; dg.textAlign = 'center';
    dg.fillText('RÉPUBLIQUE FRANÇAISE', 256, 72);
    dg.font = '16px serif'; dg.fillText('MINISTÈRE DES POSTES ET TÉLÉGRAPHES', 256, 102);
    dg.fillStyle = '#991b1b'; dg.fillRect(90, 118, 332, 3);
    // Typewriter lines
    dg.fillStyle = '#334155';
    for (let r = 0; r < 14; r++) {{
      const lw = r % 4 === 3 ? 210 : 340;
      dg.fillRect(86, 165 + r * 26, lw, 6);
    }}
    // Bold red CONFIDENTIAL stamp
    dg.save(); dg.translate(310, 460); dg.rotate(-0.22);
    dg.strokeStyle = '#b91c1c'; dg.lineWidth = 5; dg.strokeRect(-110, -28, 220, 56);
    dg.fillStyle = '#b91c1c'; dg.font = 'bold 26px sans-serif'; dg.fillText('CONFIDENTIEL', 0, 10);
    dg.restore();

    const docTex = new THREE.CanvasTexture(dc); docTex.encoding = THREE.sRGBEncoding;
    const doc = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.025, 3.0), new THREE.MeshStandardMaterial({{ map: docTex, roughness: 0.85 }}));
    doc.position.set(-0.6, 0.02, 0.1); doc.rotation.y = 0.08; doc.castShadow = true; gDesk.add(doc);

    // Glossy 3D red wax seal on the letter
    const seal = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.26, 0.05, 24), new THREE.MeshStandardMaterial({{ color: '#b91c1c', roughness: 0.25, metalness: 0.1 }}));
    seal.position.set(-1.15, 0.05, 1.05); seal.castShadow = true; gDesk.add(seal);

    // Fanned stack of 100-Franc vintage banknotes beside the document!
    const bc = document.createElement('canvas'); bc.width = 256; bc.height = 140;
    const bg = bc.getContext('2d');
    bg.fillStyle = '#d6d3c4'; bg.fillRect(0, 0, 256, 140);
    bg.strokeStyle = '#3f6212'; bg.lineWidth = 8; bg.strokeRect(10, 10, 236, 120);
    bg.fillStyle = '#1f2937'; bg.font = 'bold 28px serif'; bg.textAlign = 'center';
    bg.fillText('100 FRANCS', 128, 80);
    const billTex = new THREE.CanvasTexture(bc); billTex.encoding = THREE.sRGBEncoding;
    const billMat = new THREE.MeshStandardMaterial({{ map: billTex, roughness: 0.78 }});
    for (let i = 0; i < 9; i++) {{
      const bill = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.014, 0.92), billMat);
      bill.position.set(1.65 + i * 0.06, 0.02 + i * 0.018, 0.2 - i * 0.05);
      bill.rotation.y = -0.35 + i * 0.08;
      bill.castShadow = true;
      gDesk.add(bill);
    }}
  }}

  // =========================================================================
  // SHOT 4: TOWERING ARCHITECTURAL 3D EIFFEL TOWER LATTICE IN MIDNIGHT FOG
  // =========================================================================
  {{
    const towerFloor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshStandardMaterial({{ color: '#070b14', roughness: 0.35, metalness: 0.4 }}));
    towerFloor.rotation.x = -Math.PI / 2; gTower.add(towerFloor);

    // Warm golden architectural uplights + cool moonlight rim!
    const upLight = new THREE.PointLight(0xf59e0b, 6.5, 32);
    upLight.position.set(0, 2.2, 2.8); gTower.add(upLight);
    const moon = new THREE.DirectionalLight(0x60a5fa, 1.3);
    moon.position.set(-10, 16, -8); gTower.add(moon);

    const ironMat = new THREE.MeshStandardMaterial({{ color: '#64748b', metalness: 0.82, roughness: 0.34 }});
    const goldMat = new THREE.MeshStandardMaterial({{ color: '#fbbf24', emissive: '#d97706', emissiveIntensity: 0.65, metalness: 0.6, roughness: 0.3 }});

    // Procedural Eiffel Tower curved 4-leg lattice + 3 observation decks + spire!
    function towerWidth(y) {{
      // Exponential Eiffel curve from y=0 (w=3.2) to y=14.5 (w=0.18)
      return 0.16 + 3.05 * Math.pow(1.0 - y / 14.8, 2.2);
    }}
    const steps = 24;
    for (let i = 0; i < steps; i++) {{
      const y0 = (i / steps) * 14.2;
      const y1 = ((i + 1) / steps) * 14.2;
      const w0 = towerWidth(y0), w1 = towerWidth(y1);
      const corners = [[-1,-1],[1,-1],[1,1],[-1,1]];
      corners.forEach(([sx, sz], ci) => {{
        const p0 = new THREE.Vector3(sx * w0, y0, sz * w0);
        const p1 = new THREE.Vector3(sx * w1, y1, sz * w1);
        const dir = new THREE.Vector3().subVectors(p1, p0);
        const len = dir.length();
        const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.075 * (1 - y0/18), 0.095 * (1 - y0/18), len, 8), ironMat);
        beam.position.copy(p0).addScaledVector(dir, 0.5);
        beam.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0), dir.clone().normalize());
        gTower.add(beam);

        // Horizontal cross-bracing every 2 levels
        if (i % 2 === 1 && i >= 3) {{
          const [nx, nz] = corners[(ci + 1) % 4];
          const q0 = new THREE.Vector3(nx * w0, y0, nz * w0);
          const hdir = new THREE.Vector3().subVectors(q0, p0);
          const hbar = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, hdir.length(), 6), ironMat);
          hbar.position.copy(p0).addScaledVector(hdir, 0.5);
          hbar.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0), hdir.clone().normalize());
          gTower.add(hbar);
        }}
      }});
    }}
    // 3 glowing observation decks
    for (const [dy, dw] of [[3.0, 2.1], [6.4, 1.15], [12.4, 0.36]]) {{
      const deck = new THREE.Mesh(new THREE.BoxGeometry(dw * 2.1, 0.24, dw * 2.1), ironMat);
      deck.position.set(0, dy, 0); gTower.add(deck);
      const glow = new THREE.Mesh(new THREE.BoxGeometry(dw * 2.16, 0.07, dw * 2.16), goldMat);
      glow.position.set(0, dy, 0); gTower.add(glow);
    }}
    // Spire & red aviation beacon
    const spire = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.08, 1.8, 10), ironMat);
    spire.position.set(0, 15.1, 0); gTower.add(spire);
    const tipBeacon = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), new THREE.MeshBasicMaterial({{ color: '#ef4444' }}));
    tipBeacon.position.set(0, 16.0, 0); gTower.add(tipBeacon);
  }}

  const clamp = (v, a=0, b=1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const easeOut = t => 1 - Math.pow(1 - clamp(t), 3);
  const easeInOut = t => {{ t = clamp(t); return t < 0.5 ? 4*t*t*t : 1 - Math.pow(-2*t+2, 3)/2; }};

  const dateBadge = document.getElementById('dateBadge');
  const mapTag = document.getElementById('mapTag');
  const dossierTitle = document.getElementById('dossierTitle');
  const capBox = document.getElementById('capBox');

  function updateCaptions(t) {{
    let activeScene = TIMELINE[TIMELINE.length - 1];
    for (const s of TIMELINE) if (t >= s.start && t < s.end) {{ activeScene = s; break; }}
    const rel = t - activeScene.speech_start;
    const words = activeScene.words || [];
    if (!words.length || rel < 0 || rel > words[words.length - 1].end + 0.15) {{
      capBox.style.opacity = '0'; return activeScene;
    }}
    capBox.style.opacity = '1';
    let wi = 0;
    for (let i = 0; i < words.length; i++) if (rel >= words[i].start) wi = i;
    const chunk = Math.floor(wi / 8);
    const slice = words.slice(chunk * 8, chunk * 8 + 8);
    capBox.innerHTML = slice.map((w, idx) => (chunk * 8 + idx) === wi ? `<span class="hi">${{w.word}}</span>` : w.word).join(' ');
    return activeScene;
  }}

  window.renderFrame = function(t) {{
    const sc = updateCaptions(t);
    const localT = Math.max(0, t - sc.start);
    const dur = Math.max(0.5, sc.end - sc.start);
    const p = clamp(localT / dur);

    gMap.visible = sc.id === 'paris_map';
    gMann.visible = sc.id === 'mannequins';
    gDesk.visible = sc.id === 'desk_letter';
    gTower.visible = sc.id === 'eiffel_tower';

    dateBadge.style.opacity = '0';
    mapTag.style.opacity = '0';
    dossierTitle.style.opacity = '0';

    if (sc.id === 'paris_map') {{
      scene.fog.density = 0.048;
      camera.position.set(lerp(-2.5, 1.5, easeInOut(p)), lerp(7.8, 5.2, easeOut(p)), lerp(9.5, 6.2, easeOut(p)));
      camera.lookAt(lerp(0.0, 1.4, p), 0.3, 0);
      const pulse = 1.0 + 0.18 * Math.sin(t * 6.0);
      gMap.userData.outerRing.scale.set(pulse, pulse, 1);
      const lp = easeOut(clamp((p - 0.18) / 0.6));
      gMap.userData.laser.scale.set(1, Math.max(0.01, lp), 1);
      gMap.userData.laser.position.x = 9 * lp;
      gMap.userData.laserHalo.scale.set(1, Math.max(0.01, lp), 1);
      gMap.userData.laserHalo.position.x = 9 * lp;
      dateBadge.textContent = 'PARIS • MAY 1925';
      dateBadge.style.opacity = easeOut(clamp(p * 3.0));
      mapTag.style.opacity = easeOut(clamp((p - 0.1) * 3.0));

    }} else if (sc.id === 'mannequins') {{
      scene.fog.density = 0.032;
      // Smooth editorial dolly locking onto target mannequin (x=0.0) on left-center with name on right!
      camera.position.set(lerp(-3.2, 0.85, easeInOut(p)), lerp(2.2, 2.25, p), lerp(5.4, 3.6, easeInOut(p)));
      camera.lookAt(lerp(-1.2, 0.75, easeInOut(p)), 2.05, 0.1);
      dossierTitle.style.opacity = easeOut(clamp((p - 0.32) / 0.25));

    }} else if (sc.id === 'desk_letter') {{
      scene.fog.density = 0.04;
      // Slow cinematic overhead push-in across forged letter & cash fan
      camera.position.set(lerp(-1.2, 0.45, easeInOut(p)), lerp(4.8, 3.5, easeInOut(p)), lerp(3.4, 2.3, easeInOut(p)));
      camera.lookAt(lerp(-0.3, 0.25, p), 0.0, 0.1);
      dateBadge.textContent = 'FORGED MINISTRY OFFER • 7,000 TONS';
      dateBadge.style.opacity = easeOut(clamp(p * 3.0));

    }} else {{
      scene.fog.density = 0.024;
      // Sweeping low-angle crane shot ascending the illuminated 3D Eiffel Tower!
      const ang = lerp(-0.35, 0.45, easeInOut(p));
      const rad = lerp(17.5, 14.5, p);
      camera.position.set(Math.sin(ang) * rad, lerp(3.2, 11.5, easeInOut(p)), Math.cos(ang) * rad);
      camera.lookAt(0, lerp(5.5, 9.5, easeInOut(p)), 0);
      dateBadge.textContent = '70,000 FRANCS STOLEN • SOLD TWICE';
      dateBadge.style.opacity = easeOut(clamp((p - 0.15) * 2.5));
    }}

    renderer.render(scene, camera);
  }};

  window.renderFrame(0);
  window.__READY = true;
}} catch (e) {{
  window.__ERR = String(e && e.stack || e);
}}
</script>
</body>
</html>
"""


def build(out_dir: Path, preview_only: bool = False) -> Dict[str, Any]:
    scheduled, speech_placements, events, total_dur = build_timeline(SCENES, length_scale=0.93)
    tl_payload = [
        {
            "id": sc.spec.id,
            "start": sc.start,
            "speech_start": sc.speech_start,
            "end": sc.end,
            "words": [{"word": w.word, "start": w.start, "end": w.end} for w in (sc.clip.words if sc.clip else [])],
        }
        for sc in scheduled
    ]
    html = _build_html(json.dumps(tl_payload), total_dur)

    if preview_only:
        qa_dir = out_dir.parent / ".cache" / "qa"
        previews = []
        for idx, name in enumerate(["map", "mannequins", "desk", "tower"]):
            sc = scheduled[idx]
            mid_t = sc.start + (sc.end - sc.start) * 0.65
            p = capture_single_frame(html, qa_dir / f"v2_fern_preview_{name}.png", 960, 540, t=mid_t)
            previews.append(str(p))
        return {"previews": previews, "duration": total_dur}

    out_mp4 = out_dir / "videos" / "v2_fern_3d_eiffel_tower_scam.mp4"
    out_thumb = out_dir / "thumbnails" / "v2_fern_3d_eiffel_thumb.png"
    tmp_wav = out_mp4.with_suffix(".tmp.wav")
    mix_audio_track(total_dur, speech_placements, events, tmp_wav, ambient_bed=True, ambient_root_hz=65.4, ambient_gain=0.042)
    try:
        meta = render_threejs_video(html, out_mp4, tmp_wav, W, H, total_dur, fps=30, render_scale=0.6667)
    finally:
        if tmp_wav.exists():
            tmp_wav.unlink()
    # Capture crisp 1280x720 thumbnail from the iconic Mannequin + Crimson Tie shot!
    capture_single_frame(html, out_thumb, 1280, 720, t=scheduled[1].start + (scheduled[1].end - scheduled[1].start) * 0.72)
    qa_png = out_dir.parent / ".cache" / "qa" / "v2_fern_qa.png"
    make_contact_sheet(out_mp4, qa_png, cols=4, rows=2)
    meta["thumbnail"] = str(out_thumb)
    meta["qa_sheet"] = str(qa_png)
    return meta
