"""Test the Android decoder download with real curl, a loopback server and a fake SDK."""
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
JAR = b"fixture decoder"
COMPILE = 42


class Maven(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.requests += 1
        if not self.server.replies:
            self.send_error(404)
            return
        status, body = self.server.replies.pop(0)
        self.send_response(status)
        self.end_headers()
        self.wfile.write(body)


def exercise(work, server):
    # Change only the URL and checksum in a disposable copy. Stop at the first SDK command.
    script = (ROOT / "android/build.sh").read_text()
    script, urls = re.subn(r"https://repo\.maven\.apache\.org/\S+",
                           f"http://127.0.0.1:{server.server_port}/fixture.jar", script)
    script, pins = re.subn(r"[a-f0-9]{64}", sha256(JAR).hexdigest(), script)
    assert urls == pins == 1
    build = work / "android/build.sh"
    build.parent.mkdir()
    build.write_text(script)
    for item in ("parent", "portal", "android/bridge.js", "android/NOTICE"):
        (work / item).symlink_to(ROOT / item)
    compiler = work / "build-tools/35.0.0/aapt2"
    compiler.parent.mkdir(parents=True)
    compiler.write_text(f"#!/bin/sh\nexit {COMPILE}\n")
    compiler.chmod(0o700)
    cache = work / ".cache/flask-and-lamp/core-3.5.3.jar"
    env = dict(HOME=str(work), ANDROID_HOME=str(work), PATH=os.environ["PATH"])

    def run(replies, expected):
        server.requests = 0
        server.replies = list(replies)
        result = subprocess.run(["sh", build, "--unsigned"], env=env, timeout=25,
                                capture_output=True, text=True)
        assert server.requests == len(replies), result.stderr
        assert result.returncode == expected, result.stderr
        assert set(cache.parent.iterdir()) == ({cache} if cache.exists() else set())

    run([(429, b"busy")] * 4, 22)
    assert not cache.exists()
    run([(200, b"wrong checksum")], 1)
    assert not cache.exists()
    run([(429, b"busy"), (200, JAR)], COMPILE)
    assert cache.read_bytes() == JAR
    run([], COMPILE)
    cache.write_bytes(b"truncated")
    run([(200, b"another bad response")], 1)
    assert cache.read_bytes() == b"truncated"
    run([(200, JAR)], COMPILE)
    assert cache.read_bytes() == JAR


if __name__ == "__main__":
    with TemporaryDirectory() as directory, HTTPServer(("127.0.0.1", 0), Maven) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            exercise(Path(directory), server)
        finally:
            server.shutdown()
            worker.join()
    print("Android download retries, checksum rejection, offline reuse and repair passed")
