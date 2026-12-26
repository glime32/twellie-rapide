#!/usr/bin/env python3
from __future__ import annotations
import subprocess, sys, tempfile, xml.etree.ElementTree as ET, zipfile
from pathlib import Path

if len(sys.argv) < 2:
    print("Usage : python3 tools/essais.py construit/Twellie-opti.wgt")
    raise SystemExit(0)
p = Path(sys.argv[1])
with zipfile.ZipFile(p, "r") as z:
    assert z.testzip() is None
    ET.fromstring(z.read("config.xml").decode("utf-8"))
    h = z.read("index.html").decode("utf-8")
    assert h.count("channel-page-scene.js") == 1
    assert "lang/de.js" not in z.namelist()
    assert "assets/icon/favicon.ico" not in z.namelist()
    assert "PLAYER_BUFFER_FOR_PLAY" in z.read("platform/player.js").decode("utf-8")
    with tempfile.TemporaryDirectory() as td:
        for name in z.namelist():
            if name.endswith(".js"):
                f = Path(td) / Path(name).name
                f.write_bytes(z.read(name))
                subprocess.run(["node", "--check", str(f)], check=True)
print(f"OK .wgt Twellie ({p.stat().st_size:,} o)")
