"""V2 Prototype 1 (MasterMind 3D Physics Style): Real Three.js WebGL2 PBR 9:16 Short.

Inspired by 63M-view 3D physics Shorts: bright blue-grid studio stage, forged dark
gunmetal Viking axe with carved filigree & leather-wrapped walnut haft, burnished
copper 9mm bullet, glowing laser alignment + ruler, slow-mo 3D bullet split & sparks.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

from engine.audio import mix_audio_track
from engine.pipeline import SceneSpec, build_timeline, make_contact_sheet
from engine.render3d import capture_single_frame, render_threejs_video

W, H = 1080, 1920

SCENES: List[SceneSpec] = [
    SceneSpec(
        id="hook",
        narration="What actually happens if you fire a nine-millimeter bullet straight into the sharp edge of a Viking battle axe?",
        pause_after=0.18,
        sfx=[("boom", 0.15, 0.35, None, 0.30)],
    ),
    SceneSpec(
        id="laser_measure",
        narration="The bullet screams through the air at three hundred eighty meters per second, lined up dead-center with a hardened steel blade less than half a millimeter thin.",
        pause_after=0.18,
        sfx=[("whoosh", 0.1, 0.45, None, 0.25), ("tick", 2.2, 0.12, None, 0.22)],
    ),
    SceneSpec(
        id="impact",
        narration="On impact, the softer copper jacket and lead core cannot deform the tempered steel. Instead, the angled wedge slices the bullet cleanly in two, blasting molten copper shards sideways.",
        pause_after=0.25,
        sfx=[("boom", 0.35, 0.55, None, 0.42), ("chime", 0.38, 0.28, [2400, 3800, 5100], 0.20)],
    ),
    SceneSpec(
        id="physics_verdict",
        narration="Hardened steel ranks sixty on the Rockwell scale, while lead is barely five. So in slow motion, the ancient axe wins every single time.",
        pause_after=0.45,
        sfx=[("whoosh", 0.1, 0.35, None, 0.20), ("chime", 4.5, 0.45, [440, 554.37, 659.25], 0.18)],
    ),
]


def _build_html(timeline_json: str, total_dur: float) -> str:
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{ width: 100%; height: 100%; overflow: hidden; background: #2b6cb0; font-family: 'DejaVu Sans', Arial, sans-serif; }}
  #webgl {{ position: fixed; inset: 0; width: 100%; height: 100%; display: block; }}
  #hud {{ position: fixed; inset: 0; pointer-events: none; }}
  .speed-tag {{
    position: absolute;
    background: linear-gradient(135deg, #ef4444, #991b1b);
    color: #fff;
    font-weight: 900;
    font-size: 24px;
    padding: 7px 16px;
    border-radius: 6px;
    border: 2px solid rgba(255,255,255,0.9);
    box-shadow: 0 6px 20px rgba(0,0,0,0.45);
    transform: translate(-50%, -50%);
    opacity: 0;
  }}
  .ruler-bar {{
    position: absolute;
    left: 11%;
    top: 47.5%;
    width: 38%;
    height: 18px;
    background: repeating-linear-gradient(90deg, #fff 0 2px, transparent 2px 9px), rgba(255,255,255,0.20);
    border-top: 2px solid #fff;
    border-bottom: 2px solid #fff;
    box-shadow: 0 0 16px rgba(255,255,255,0.55);
    opacity: 0;
  }}
  .stat-card {{
    position: absolute;
    top: 7%;
    left: 50%;
    transform: translateX(-50%);
    display: flex;
    gap: 14px;
    opacity: 0;
  }}
  .stat-pill {{
    background: rgba(9, 17, 34, 0.88);
    border: 2px solid rgba(255,255,255,0.28);
    border-radius: 12px;
    padding: 12px 20px;
    color: #fff;
    text-align: center;
    box-shadow: 0 10px 30px rgba(0,0,0,0.45);
    min-width: 190px;
  }}
  .stat-pill .lbl {{ font-size: 13px; letter-spacing: 1.5px; color: #93c5fd; font-weight: 700; }}
  .stat-pill .val {{ font-size: 28px; font-weight: 900; margin-top: 2px; }}
  .caption-wrap {{
    position: absolute;
    bottom: 10%;
    left: 50%;
    transform: translateX(-50%);
    width: 88%;
    text-align: center;
  }}
  .caption-line {{
    display: inline-block;
    font-size: 36px;
    font-weight: 900;
    line-height: 1.24;
    color: #ffffff;
    text-shadow:
      -3px -3px 0 #000, 3px -3px 0 #000, -3px 3px 0 #000, 3px 3px 0 #000,
      0 5px 14px rgba(0,0,0,0.85);
  }}
  .caption-line .hi {{ color: #facc15; }}
</style>
</head>
<body>
<canvas id="webgl"></canvas>
<div id="hud">
  <div id="speedTag" class="speed-tag">380 m/s</div>
  <div id="rulerBar" class="ruler-bar"></div>
  <div id="statCard" class="stat-card">
    <div class="stat-pill"><div class="lbl">LEAD CORE</div><div class="val" style="color:#fb923c">5 HB</div></div>
    <div class="stat-pill"><div class="lbl">HARDENED STEEL</div><div class="val" style="color:#38bdf8">60 HRC</div></div>
  </div>
  <div class="caption-wrap"><div id="capLine" class="caption-line"></div></div>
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
  renderer.toneMappingExposure = 1.08;
  renderer.outputEncoding = THREE.sRGBEncoding;

  const scene = new THREE.Scene();

  // Bright daylight blue studio sky dome
  const skyMat = new THREE.ShaderMaterial({{
    side: THREE.BackSide,
    uniforms: {{
      topCol: {{ value: new THREE.Color('#447ec9') }},
      midCol: {{ value: new THREE.Color('#b6d4f2') }},
      botCol: {{ value: new THREE.Color('#2c63ad') }},
    }},
    vertexShader: `varying vec3 vPos; void main() {{ vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }}`,
    fragmentShader: `
      uniform vec3 topCol, midCol, botCol;
      varying vec3 vPos;
      void main() {{
        float h = normalize(vPos).y;
        vec3 col = h >= 0.0 ? mix(midCol, topCol, pow(h, 0.55)) : mix(midCol, botCol, clamp(-h * 3.0, 0.0, 1.0));
        gl_FragColor = vec4(col, 1.0);
      }}
    `
  }});
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(140, 32, 24), skyMat));

  // High-contrast studio PMREM environment so gunmetal steel looks dark & metallic (not washed-out blue!)
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color('#182030');
  const softbox1 = new THREE.Mesh(new THREE.PlaneGeometry(18, 10), new THREE.MeshBasicMaterial({{ color: 0xffffff, side: THREE.DoubleSide }}));
  softbox1.position.set(12, 16, 12); softbox1.lookAt(0,0,0); envScene.add(softbox1);
  const softbox2 = new THREE.Mesh(new THREE.PlaneGeometry(16, 6), new THREE.MeshBasicMaterial({{ color: 0xffdfb8, side: THREE.DoubleSide }}));
  softbox2.position.set(-14, 7, 6); softbox2.lookAt(0,0,0); envScene.add(softbox2);
  const rimStrip = new THREE.Mesh(new THREE.PlaneGeometry(24, 3), new THREE.MeshBasicMaterial({{ color: 0x93c5fd, side: THREE.DoubleSide }}));
  rimStrip.position.set(0, 12, -16); rimStrip.lookAt(0,0,0); envScene.add(rimStrip);
  scene.environment = pmrem.fromScene(envScene, 0.035).texture;

  const camera = new THREE.PerspectiveCamera(35, window.innerWidth / window.innerHeight, 0.1, 220);

  // Studio daylight lighting
  scene.add(new THREE.HemisphereLight(0xe0f2fe, 0x1e3a8a, 0.7));
  const sun = new THREE.DirectionalLight(0xfff7ed, 2.4);
  sun.position.set(7, 15, 11);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 1; sun.shadow.camera.far = 60;
  sun.shadow.camera.left = -15; sun.shadow.camera.right = 15;
  sun.shadow.camera.top = 15; sun.shadow.camera.bottom = -15;
  sun.shadow.bias = -0.0005;
  scene.add(sun);

  const rim = new THREE.DirectionalLight(0xbfdbfe, 1.25);
  rim.position.set(-11, 5, -9);
  scene.add(rim);

  // Clean blue engineering grid floor + blueprint backdrop
  function makeGridTex(bg, maj, min, rep) {{
    const c = document.createElement('canvas'); c.width = 512; c.height = 512;
    const g = c.getContext('2d');
    g.fillStyle = bg; g.fillRect(0, 0, 512, 512);
    g.strokeStyle = min; g.lineWidth = 2;
    for (let i = 0; i <= 512; i += 64) {{
      g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 512); g.stroke();
      g.beginPath(); g.moveTo(0, i); g.lineTo(512, i); g.stroke();
    }}
    g.strokeStyle = maj; g.lineWidth = 6;
    g.strokeRect(0, 0, 512, 512);
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep, rep);
    t.anisotropy = 8; t.encoding = THREE.sRGBEncoding;
    return t;
  }}

  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(160, 160),
    new THREE.MeshStandardMaterial({{ map: makeGridTex('#2e6bbf', 'rgba(224,242,254,0.75)', 'rgba(191,219,254,0.22)', 32), roughness: 0.78, metalness: 0.04 }})
  );
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -4.2;
  floor.receiveShadow = true;
  scene.add(floor);

  const blueprintWall = new THREE.Mesh(
    new THREE.PlaneGeometry(70, 70),
    new THREE.MeshStandardMaterial({{ map: makeGridTex('#2b66b8', 'rgba(219,234,254,0.42)', 'rgba(191,219,254,0.16)', 16), roughness: 0.9, transparent: true, opacity: 0.0 }})
  );
  blueprintWall.position.set(0, 4, -5.5);
  blueprintWall.receiveShadow = true;
  scene.add(blueprintWall);

  // Smooth procedural walnut wood texture
  function makeWoodTex() {{
    const c = document.createElement('canvas'); c.width = 256; c.height = 512;
    const g = c.getContext('2d');
    const grd = g.createLinearGradient(0, 0, 256, 0);
    grd.addColorStop(0, '#4a2511'); grd.addColorStop(0.5, '#6b3a1d'); grd.addColorStop(1, '#3e1e0d');
    g.fillStyle = grd; g.fillRect(0, 0, 256, 512);
    for (let i = 0; i < 90; i++) {{
      g.strokeStyle = i % 2 === 0 ? 'rgba(28,12,4,0.28)' : 'rgba(145,88,44,0.18)';
      g.lineWidth = 1.5 + (i % 3);
      g.beginPath();
      const x = (i * 29) % 256;
      g.moveTo(x, 0); g.bezierCurveTo(x + 8, 170, x - 8, 340, x + 2, 512); g.stroke();
    }}
    const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; return t;
  }}

  // Smooth fine brushed gunmetal steel texture (NO zebra pattern!) + subtle engraved Nordic emblem
  function makeBrushedSteelTex() {{
    const c = document.createElement('canvas'); c.width = 512; c.height = 512;
    const g = c.getContext('2d');
    const grd = g.createLinearGradient(0, 0, 512, 0);
    grd.addColorStop(0.0, '#c8d1dc');  // gleaming razor edge on left
    grd.addColorStop(0.16, '#717b8a');
    grd.addColorStop(0.55, '#4b5563'); // forged dark gunmetal body
    grd.addColorStop(1.0, '#333b48');
    g.fillStyle = grd; g.fillRect(0, 0, 512, 512);
    // Fine horizontal brushed micro-streaks
    let s = 42;
    const r = () => {{ s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }};
    for (let i = 0; i < 1200; i++) {{
      g.fillStyle = r() > 0.5 ? 'rgba(255,255,255,0.035)' : 'rgba(0,0,0,0.045)';
      g.fillRect(r() * 512, r() * 512, 30 + r() * 90, 1.5);
    }}
    const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; return t;
  }}

  // === BUILD HIGH-DETAIL 3D VIKING AXE ===
  const axeGroup = new THREE.Group();
  axeGroup.position.set(1.0, 0, 0);
  scene.add(axeGroup);

  const handle = new THREE.Mesh(
    new THREE.CylinderGeometry(0.15, 0.20, 6.2, 28),
    new THREE.MeshStandardMaterial({{ map: makeWoodTex(), roughness: 0.68, metalness: 0.04 }})
  );
  handle.position.set(0.65, -1.1, 0);
  handle.castShadow = true; handle.receiveShadow = true;
  axeGroup.add(handle);

  // Leather grip wraps + brass pommel cap
  const leatherMat = new THREE.MeshStandardMaterial({{ color: '#2b1a10', roughness: 0.85 }});
  for (let i = 0; i < 9; i++) {{
    const wrap = new THREE.Mesh(new THREE.TorusGeometry(0.195, 0.034, 10, 28), leatherMat);
    wrap.position.set(0.65, -3.7 + i * 0.21, 0);
    wrap.rotation.x = Math.PI / 2 + 0.14;
    wrap.castShadow = true;
    axeGroup.add(wrap);
  }}
  const pommel = new THREE.Mesh(
    new THREE.CylinderGeometry(0.22, 0.18, 0.25, 24),
    new THREE.MeshStandardMaterial({{ color: '#b45309', metalness: 0.88, roughness: 0.28 }})
  );
  pommel.position.set(0.65, -4.08, 0);
  axeGroup.add(pommel);

  // Forged Bearded Viking Blade (facing LEFT -X)
  const bladeShape = new THREE.Shape();
  bladeShape.moveTo(0.62, 0.50);
  bladeShape.quadraticCurveTo(-0.32, 0.85, -1.35, 1.72);
  bladeShape.quadraticCurveTo(-1.74, 0.05, -1.32, -1.55);
  bladeShape.quadraticCurveTo(-0.42, -0.70, 0.62, -0.44);
  bladeShape.closePath();

  const bladeGeo = new THREE.ExtrudeGeometry(bladeShape, {{
    depth: 0.26, bevelEnabled: true, bevelThickness: 0.13, bevelSize: 0.11, bevelSegments: 5
  }});
  bladeGeo.center();
  // Normalize UVs smoothly across X/Y so brushed steel maps cleanly from razor edge to socket!
  const pos = bladeGeo.attributes.position;
  const uv = bladeGeo.attributes.uv;
  for (let i = 0; i < pos.count; i++) {{
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const tEdge = Math.max(0.03, Math.min(1.0, (x + 1.45) / 2.3));
    pos.setZ(i, z * Math.pow(tEdge, 0.95));
    uv.setXY(i, tEdge, (y + 1.7) / 3.4);
  }}
  bladeGeo.computeVertexNormals();

  const blade = new THREE.Mesh(
    bladeGeo,
    new THREE.MeshStandardMaterial({{
      map: makeBrushedSteelTex(),
      metalness: 0.88,
      roughness: 0.28,
      envMapIntensity: 1.35,
    }})
  );
  blade.position.set(-0.22, 0.85, 0);
  blade.castShadow = true; blade.receiveShadow = true;
  axeGroup.add(blade);

  // Subtle chamfered iron spine along blade back (clean geometry, zero clipping)
  const collar = new THREE.Mesh(
    new THREE.CylinderGeometry(0.25, 0.25, 1.0, 28),
    new THREE.MeshStandardMaterial({{ color: '#3b4252', metalness: 0.88, roughness: 0.30 }})
  );
  collar.position.set(0.65, 0.85, 0);
  collar.castShadow = true;
  axeGroup.add(collar);

  // Glowing coral blade edge arc (Shot 2)
  const edgePts = [];
  for (let i = 0; i <= 32; i++) {{
    const u = i / 32;
    const y = -1.52 + u * 3.25;
    const x = -1.52 - Math.sin(u * Math.PI) * 0.20;
    edgePts.push(new THREE.Vector3(x, y + 0.74, 0));
  }}
  const edgeGlowMat = new THREE.MeshBasicMaterial({{ color: '#ff5c7c', transparent: true, opacity: 0.0 }});
  const edgeGlow = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(edgePts), 40, 0.032, 8, false), edgeGlowMat);
  axeGroup.add(edgeGlow);

  // Laser alignment beam (Shot 2)
  const laserMat = new THREE.MeshBasicMaterial({{ color: '#ff4d6d', transparent: true, opacity: 0.0 }});
  const laserBeam = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 7.0, 12), laserMat);
  laserBeam.rotation.z = Math.PI / 2;
  scene.add(laserBeam);

  // === BUILD BURNISHED COPPER 9MM BULLET ===
  function makeBullet(halfSide) {{
    const pts = [
      new THREE.Vector2(0.001, -0.52),
      new THREE.Vector2(0.19, -0.52),
      new THREE.Vector2(0.20, -0.20),
      new THREE.Vector2(0.18, -0.16),
      new THREE.Vector2(0.20, -0.12),
      new THREE.Vector2(0.19, 0.10),
      new THREE.Vector2(0.13, 0.34),
      new THREE.Vector2(0.05, 0.50),
      new THREE.Vector2(0.001, 0.57),
    ];
    const geo = halfSide === 0
      ? new THREE.LatheGeometry(pts, 36)
      : new THREE.LatheGeometry(pts, 22, halfSide > 0 ? 0 : Math.PI, Math.PI);
    geo.rotateZ(-Math.PI / 2);
    const mat = new THREE.MeshStandardMaterial({{
      color: '#b85d19',
      metalness: 0.92,
      roughness: 0.18,
      envMapIntensity: 1.5,
      side: THREE.DoubleSide,
    }});
    const m = new THREE.Mesh(geo, mat);
    m.castShadow = true;
    return m;
  }}

  const wholeBullet = makeBullet(0);
  scene.add(wholeBullet);
  const halfTop = makeBullet(1);
  const halfBot = makeBullet(-1);
  halfTop.visible = false; halfBot.visible = false;
  scene.add(halfTop); scene.add(halfBot);

  // 70 crisp metallic copper shards & glowing sparks (smaller, sharper, more cinematic!)
  const shards = [];
  const copperMat = new THREE.MeshStandardMaterial({{ color: '#a84e14', metalness: 0.92, roughness: 0.22 }});
  const leadMat = new THREE.MeshStandardMaterial({{ color: '#475569', metalness: 0.85, roughness: 0.35 }});
  const sparkMat = new THREE.MeshBasicMaterial({{ color: '#fde047' }});
  let seed = 9001;
  const rand = () => {{ seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }};

  for (let i = 0; i < 70; i++) {{
    const isSpark = i >= 44;
    const geo = isSpark
      ? new THREE.OctahedronGeometry(0.022 + rand() * 0.022, 0)
      : new THREE.DodecahedronGeometry(0.028 + rand() * 0.048, 0);
    const m = new THREE.Mesh(geo, isSpark ? sparkMat : (i % 3 === 0 ? leadMat : copperMat));
    m.scale.set(1.2 + rand() * 0.9, 0.35 + rand() * 0.55, 0.55 + rand() * 0.75);
    m.visible = false; m.castShadow = !isSpark;
    scene.add(m);
    const side = i % 2 === 0 ? 1 : -1;
    shards.push({{
      mesh: m,
      vx: 1.4 + rand() * 5.2,
      vy: (rand() - 0.45) * 4.0,
      vz: side * (0.9 + rand() * 4.4),
      rx: (rand() - 0.5) * 16, ry: (rand() - 0.5) * 16, rz: (rand() - 0.5) * 16,
      isSpark,
    }});
  }}

  // Helpers
  const clamp = (v, a=0, b=1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const easeOut = t => 1 - Math.pow(1 - clamp(t), 3);
  const easeInOut = t => {{ t = clamp(t); return t < 0.5 ? 4*t*t*t : 1 - Math.pow(-2*t+2, 3)/2; }};

  const speedTag = document.getElementById('speedTag');
  const rulerBar = document.getElementById('rulerBar');
  const statCard = document.getElementById('statCard');
  const capLine = document.getElementById('capLine');

  function updateCaptions(t) {{
    let activeScene = TIMELINE[TIMELINE.length - 1];
    for (const s of TIMELINE) {{ if (t >= s.start && t < s.end) {{ activeScene = s; break; }} }}
    const rel = t - activeScene.speech_start;
    const words = activeScene.words || [];
    if (!words.length || rel < 0 || rel > words[words.length - 1].end + 0.15) {{
      capLine.innerHTML = ''; return activeScene;
    }}
    let wi = 0;
    for (let i = 0; i < words.length; i++) if (rel >= words[i].start) wi = i;
    const chunk = Math.floor(wi / 4);
    const slice = words.slice(chunk * 4, chunk * 4 + 4);
    capLine.innerHTML = slice.map((w, idx) => (chunk * 4 + idx) === wi ? `<span class="hi">${{w.word}}</span>` : w.word).join(' ');
    return activeScene;
  }}

  const IMPACT_X = -0.72; // world X of axe razor edge

  window.renderFrame = function(t) {{
    const sc = updateCaptions(t);
    const localT = Math.max(0, t - sc.start);
    const dur = Math.max(0.5, sc.end - sc.start);
    const p = clamp(localT / dur);

    speedTag.style.opacity = '0';
    rulerBar.style.opacity = '0';
    statCard.style.opacity = '0';
    laserMat.opacity = 0.0;
    edgeGlowMat.opacity = 0.0;
    blueprintWall.material.opacity = 0.0;
    axeGroup.rotation.set(0, 0, 0);

    if (sc.id === 'hook') {{
      // Shot 1: Wide studio angle showing full axe + shadow + incoming copper bullet
      camera.position.set(lerp(-3.5, -1.2, easeInOut(p)), lerp(1.5, 0.9, p), lerp(13.0, 10.5, easeOut(p)));
      camera.lookAt(-0.4, 0.2, 0);

      wholeBullet.visible = true;
      halfTop.visible = false; halfBot.visible = false;
      shards.forEach(s => s.mesh.visible = false);

      const bx = lerp(-7.5, -2.0, easeOut(p));
      wholeBullet.position.set(bx, 0.85, 0);
      wholeBullet.rotation.x = t * 24.0;

      const v3 = wholeBullet.position.clone().project(camera);
      speedTag.style.left = clamp((v3.x * 0.5 + 0.5) * 100, 18, 82) + '%';
      speedTag.style.top = clamp((-v3.y * 0.5 + 0.5) * 100 - 7, 15, 72) + '%';
      speedTag.textContent = '380 m/s';
      speedTag.style.opacity = p > 0.12 ? '1' : '0';

    }} else if (sc.id === 'laser_measure') {{
      // Shot 2: Clean MasterMind side-profile blueprint showing full axe head + haft + bullet + laser!
      camera.position.set(lerp(-1.2, -0.8, p), 0.45, lerp(13.2, 11.4, easeInOut(p)));
      camera.lookAt(-0.8, 0.45, 0);
      blueprintWall.material.opacity = easeOut(clamp(p * 3.0));

      wholeBullet.visible = true;
      halfTop.visible = false; halfBot.visible = false;
      shards.forEach(s => s.mesh.visible = false);

      const bx = lerp(-3.6, -1.65, easeInOut(p));
      wholeBullet.position.set(bx, 0.85, 0);
      wholeBullet.rotation.x = t * 6.0;

      const gap = Math.max(0.05, IMPACT_X - (bx + 0.52));
      laserBeam.scale.set(1, gap / 7.0, 1);
      laserBeam.position.set(bx + 0.52 + gap / 2.0, 0.85, 0);
      laserMat.opacity = 0.90;
      edgeGlowMat.opacity = clamp((p - 0.22) * 2.6);

      rulerBar.style.opacity = (p > 0.10 && p < 0.72) ? '0.92' : '0';
      speedTag.style.left = '30%';
      speedTag.style.top = '39%';
      speedTag.textContent = p > 0.55 ? '0.4 mm EDGE' : '380 m/s';
      speedTag.style.opacity = '1';

    }} else if (sc.id === 'impact') {{
      // Shot 3: Crisp slow-motion impact — full blade & copper fragments clearly framed!
      const hitT = clamp((p - 0.10) / 0.90);
      const ang = lerp(0.24, 0.88, easeInOut(hitT));
      const shake = (hitT > 0.0 && hitT < 0.16) ? Math.sin(t * 95) * 0.12 * (1 - hitT / 0.16) : 0;
      const rad = lerp(7.8, 9.2, hitT);
      camera.position.set(-0.2 + Math.sin(ang) * rad + shake, 0.95 + shake * 0.5, Math.cos(ang) * rad);
      camera.lookAt(0.0, 0.55, 0);

      if (hitT <= 0.01) {{
        wholeBullet.visible = true;
        halfTop.visible = false; halfBot.visible = false;
        wholeBullet.position.set(lerp(-1.65, IMPACT_X - 0.35, p / 0.10), 0.85, 0);
        shards.forEach(s => s.mesh.visible = false);
      }} else {{
        wholeBullet.visible = false;
        halfTop.visible = true; halfBot.visible = true;
        axeGroup.rotation.z = -Math.sin(hitT * 24) * 0.025 * Math.exp(-hitT * 4.5);

        const dt = hitT * 1.15;
        halfTop.position.set(IMPACT_X - 0.05 + dt * 3.4, 0.85 + dt * 0.35 - 0.6 * dt * dt, 0.14 + dt * 1.35);
        halfTop.rotation.set(dt * 1.6, dt * 0.6, dt * 0.25);
        halfBot.position.set(IMPACT_X - 0.05 + dt * 3.4, 0.85 - dt * 0.22 - 0.6 * dt * dt, -0.14 - dt * 1.35);
        halfBot.rotation.set(-dt * 1.7, -dt * 0.6, -dt * 0.22);

        shards.forEach(s => {{
          s.mesh.visible = true;
          const st = dt * (s.isSpark ? 1.45 : 0.92);
          s.mesh.position.set(IMPACT_X + 0.12 + s.vx * st, 0.85 + s.vy * st - 1.35 * st * st, s.vz * st);
          s.mesh.rotation.set(s.rx * st, s.ry * st, s.rz * st);
        }});
      }}

    }} else {{
      // Shot 4: Hero 3D orbital reveal + Lead vs Hardened Steel stat pills
      const ang = lerp(0.88, -0.45, easeInOut(p));
      const rad = lerp(9.2, 10.6, p);
      camera.position.set(0.2 + Math.sin(ang) * rad, lerp(1.1, 1.5, p), Math.cos(ang) * rad);
      camera.lookAt(0.1, 0.35, 0);

      wholeBullet.visible = false;
      halfTop.visible = true; halfBot.visible = true;
      const dt = 1.15 + p * 0.55;
      halfTop.position.set(IMPACT_X - 0.05 + dt * 3.2, 0.85 + dt * 0.3 - 0.65 * dt * dt, 0.14 + dt * 1.35);
      halfBot.position.set(IMPACT_X - 0.05 + dt * 3.2, 0.85 - dt * 0.2 - 0.65 * dt * dt, -0.14 - dt * 1.35);
      shards.forEach(s => {{
        s.mesh.visible = !s.isSpark;
        const st = dt * 0.90;
        s.mesh.position.set(IMPACT_X + 0.12 + s.vx * st, 0.85 + s.vy * st - 1.4 * st * st, s.vz * st);
        s.mesh.rotation.set(s.rx * st, s.ry * st, s.rz * st);
      }});
      statCard.style.opacity = easeOut(clamp(p * 3.0));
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
    scheduled, speech_placements, events, total_dur = build_timeline(SCENES, length_scale=0.92)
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
        p1 = capture_single_frame(html, qa_dir / "v2_mastermind_preview_laser.png", 540, 960, t=scheduled[1].start + 2.8)
        p2 = capture_single_frame(html, qa_dir / "v2_mastermind_preview_impact.png", 540, 960, t=scheduled[2].start + 3.0)
        return {"previews": [str(p1), str(p2)], "duration": total_dur}

    out_mp4 = out_dir / "videos" / "v2_mastermind_3d_bullet_vs_axe_short.mp4"
    tmp_wav = out_mp4.with_suffix(".tmp.wav")
    mix_audio_track(total_dur, speech_placements, events, tmp_wav, ambient_bed=True, ambient_root_hz=98.0, ambient_gain=0.032)
    try:
        meta = render_threejs_video(html, out_mp4, tmp_wav, W, H, total_dur, fps=30, render_scale=0.6667)
    finally:
        if tmp_wav.exists():
            tmp_wav.unlink()
    qa_png = out_dir.parent / ".cache" / "qa" / "v2_mastermind_qa.png"
    make_contact_sheet(out_mp4, qa_png, cols=4, rows=2)
    meta["qa_sheet"] = str(qa_png)
    return meta
