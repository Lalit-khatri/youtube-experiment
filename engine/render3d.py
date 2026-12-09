"""Headless Chrome + Three.js WebGL2 PBR 3D frame renderer (pure Python CDP, $0)."""

import base64
import hashlib
import json
import os
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
THREE_JS_PATH = ROOT / ".cache" / "three" / "three.min.js"
THREE_JS_URL = "https://cdn.jsdelivr.net/npm/three@0.146.0/build/three.min.js"


def ensure_three_js() -> Path:
    THREE_JS_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not THREE_JS_PATH.exists():
        urllib.request.urlretrieve(THREE_JS_URL, THREE_JS_PATH)
    return THREE_JS_PATH


class _SimpleWS:
    """Minimal RFC6455 WebSocket client for localhost Chrome DevTools Protocol."""

    def __init__(self, ws_url: str):
        assert ws_url.startswith("ws://")
        rest = ws_url[5:]
        hostport, path = rest.split("/", 1)
        host, port_s = hostport.split(":")
        self.sock = socket.create_connection((host, int(port_s)), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {hostport}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode()
        self.sock.sendall(req)
        resp = b""
        while b"\r\n\r\n" not in resp:
            resp += self.sock.recv(4096)
        assert b"101 " in resp.splitlines()[0], f"WS handshake failed: {resp[:200]}"
        self._buf = resp.split(b"\r\n\r\n", 1)[1]
        self._msg_id = 0

    def _recv_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("WebSocket closed")
            self._buf += chunk
        out = self._buf[:n]
        self._buf = self._buf[n:]
        return out

    def send_text(self, text: str):
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        n = len(payload)
        header = bytearray([0x81])
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", n))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", n))
        header.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def recv_text(self) -> str:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            data = self._recv_exact(length)
            if opcode == 1:
                return data.decode("utf-8")
            elif opcode == 8:
                raise EOFError("WS close frame")
            elif opcode == 9:
                # Pong
                self.sock.sendall(bytes([0x8A, 0x80]) + b"\x00\x00\x00\x00")

    def call(self, method: str, params: Optional[dict] = None) -> dict:
        self._msg_id += 1
        mid = self._msg_id
        self.send_text(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.recv_text())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error in {method}: {msg['error']}")
                return msg.get("result", {})

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def _find_free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def render_threejs_video(
    html_content: str,
    out_mp4: Path,
    audio_wav: Path,
    width: int,
    height: int,
    duration_sec: float,
    fps: int = 30,
    render_scale: float = 1.0,
) -> dict:
    """
    Launch Headless Chrome with WebGL2 (SwiftShader), step `window.renderFrame(t)` deterministically,
    capture PNG frames via CDP `Page.captureScreenshot`, and pipe directly to FFmpeg H.264 + AAC.
    """
    t0 = time.time()
    ensure_three_js()
    rw = int(width * render_scale)
    rh = int(height * render_scale)
    port = _find_free_port()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        html_path = td_p / "scene.html"
        # Embed absolute file:// path to local three.min.js
        html_final = html_content.replace("__THREE_JS__", f"file://{THREE_JS_PATH}")
        html_path.write_text(html_final)

        chrome_cmd = [
            "google-chrome",
            "--headless=new",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--enable-unsafe-swiftshader",
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-webgl",
            "--ignore-gpu-blocklist",
            f"--window-size={rw},{rh}",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={td_p / 'prof'}",
            f"file://{html_path}",
        ]
        chrome = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        ws = None
        try:
            # Wait for DevTools JSON endpoint
            ws_url = None
            for _ in range(80):
                try:
                    targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=1).read())
                    for tg in targets:
                        if tg.get("type") == "page" and tg.get("webSocketDebuggerUrl"):
                            ws_url = tg["webSocketDebuggerUrl"]
                            break
                    if ws_url:
                        break
                except Exception:
                    time.sleep(0.1)
            if not ws_url:
                raise RuntimeError("Chrome DevTools failed to start")

            ws = _SimpleWS(ws_url)
            ws.call("Emulation.setDeviceMetricsOverride", {
                "width": rw, "height": rh, "deviceScaleFactor": 1, "mobile": False
            })

            # Wait until scene reports window.__READY === true
            for _ in range(100):
                res = ws.call("Runtime.evaluate", {"expression": "!!window.__READY", "returnByValue": True})
                if res.get("result", {}).get("value") is True:
                    break
                time.sleep(0.05)
            else:
                err = ws.call("Runtime.evaluate", {"expression": "window.__ERR || 'timeout'", "returnByValue": True})
                raise RuntimeError(f"Three.js scene never became ready: {err}")

            total_frames = int(duration_sec * fps)
            vf_scale = f"scale={width}:{height}:flags=lanczos" if render_scale != 1.0 else "null"
            ff_cmd = [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "image2pipe", "-vcodec", "png", "-r", str(fps), "-i", "pipe:0",
                "-i", str(audio_wav),
                "-map", "0:v:0", "-map", "1:a:0",
                "-vf", vf_scale,
                "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k",
                "-af", "loudnorm=I=-15:TP=-1.5:LRA=11",
                "-movflags", "+faststart", "-shortest",
                str(out_mp4),
            ]
            ff = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
            assert ff.stdin is not None

            for f in range(total_frames):
                t = f / float(fps)
                ws.call("Runtime.evaluate", {"expression": f"window.renderFrame({t:.5f})", "returnByValue": False})
                shot = ws.call("Page.captureScreenshot", {"format": "png", "fromSurface": True})
                ff.stdin.write(base64.b64decode(shot["data"]))

            ff.stdin.close()
            ret = ff.wait()
            if ret != 0:
                raise RuntimeError(f"FFmpeg exited with code {ret}")
        finally:
            if ws:
                ws.close()
            chrome.terminate()
            try:
                chrome.wait(timeout=5)
            except Exception:
                chrome.kill()

    elapsed = time.time() - t0
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[3D OK] {out_mp4.name}: {width}x{height} | {duration_sec:.1f}s ({int(duration_sec*fps)}f) | {size_mb:.2f} MB | {elapsed:.1f}s")
    return {
        "path": str(out_mp4),
        "width": width,
        "height": height,
        "duration_sec": round(duration_sec, 2),
        "size_mb": round(size_mb, 2),
        "render_sec": round(elapsed, 1),
    }


def capture_single_frame(html_content: str, out_png: Path, width: int, height: int, t: float = 0.0) -> Path:
    """Quick 1-frame render for thumbnails or instant visual QA."""
    ensure_three_js()
    port = _find_free_port()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        html_path = td_p / "scene.html"
        html_path.write_text(html_content.replace("__THREE_JS__", f"file://{THREE_JS_PATH}"))
        chrome = subprocess.Popen([
            "google-chrome", "--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
            "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader",
            "--enable-webgl", "--ignore-gpu-blocklist",
            f"--window-size={width},{height}", f"--remote-debugging-port={port}",
            f"--user-data-dir={td_p / 'prof'}", f"file://{html_path}",
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ws = None
        try:
            ws_url = None
            for _ in range(80):
                try:
                    targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=1).read())
                    for tg in targets:
                        if tg.get("type") == "page" and tg.get("webSocketDebuggerUrl"):
                            ws_url = tg["webSocketDebuggerUrl"]
                            break
                    if ws_url:
                        break
                except Exception:
                    time.sleep(0.1)
            ws = _SimpleWS(ws_url)
            ws.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
            for _ in range(100):
                res = ws.call("Runtime.evaluate", {"expression": "!!window.__READY", "returnByValue": True})
                if res.get("result", {}).get("value") is True:
                    break
                time.sleep(0.05)
            ws.call("Runtime.evaluate", {"expression": f"window.renderFrame({t:.5f})", "returnByValue": False})
            shot = ws.call("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            out_png.write_bytes(base64.b64decode(shot["data"]))
        finally:
            if ws:
                ws.close()
            chrome.terminate()
            try:
                chrome.wait(timeout=5)
            except Exception:
                chrome.kill()
    return out_png
