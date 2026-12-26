#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
USERSCRIPT_URL = "https://cdn.jsdelivr.net/npm/@foxreis/tizentube/dist/userScript.js"
def check_js(code: str, label: str) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(code)
        tmp = f.name
    try:
        subprocess.run(["node", "--check", tmp], check=True)
    finally:
        os.unlink(tmp)
    print(f"  node --check OK : {label}")


def strip_js_comments(code: str) -> str:
    """Retire commentaires JS et lignes vides sans casser chaînes ni regex."""
    out: list[str] = []
    i = 0
    n = len(code)
    prev_sig = ""
    prev_word = ""
    regex_prev = set("=(:,[!&|?{};+~^-*%<>")
    regex_words = {
        "return", "case", "typeof", "void", "delete", "throw",
        "in", "instanceof", "of", "new", "yield", "await", "else", "do",
    }
    while i < n:
        ch = code[i]
        # Chaînes / template literals
        if ch in ('"', "'", "`"):
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                c = code[i]
                out.append(c)
                if c == "\\" and i + 1 < n:
                    out.append(code[i + 1])
                    i += 2
                    continue
                i += 1
                if c == quote:
                    break
            prev_sig = quote
            prev_word = ""
            continue
        # Commentaire ligne //
        if ch == "/" and i + 1 < n and code[i + 1] == "/":
            i += 2
            while i < n and code[i] != "\n":
                i += 1
            continue
        # Commentaire bloc /* ... */
        if ch == "/" and i + 1 < n and code[i + 1] == "*":
            i += 2
            while i + 1 < n and not (code[i] == "*" and code[i + 1] == "/"):
                i += 1
            i += 2
            out.append(" ")
            continue
        # Littéral regex /.../
        if ch == "/" and (not prev_sig or prev_sig in regex_prev or prev_word in regex_words):
            out.append(ch)
            i += 1
            in_class = False
            while i < n:
                c = code[i]
                out.append(c)
                if c == "\\" and i + 1 < n:
                    out.append(code[i + 1])
                    i += 2
                    continue
                if c == "[":
                    in_class = True
                elif c == "]":
                    in_class = False
                elif c == "/" and not in_class:
                    i += 1
                    break
                elif c == "\n":
                    i += 1
                    break
                i += 1
            prev_sig = "/"
            prev_word = ""
            continue
        # Identifiant / mot-clé
        if ch.isalpha() or ch in ("_", "$"):
            j = i + 1
            while j < n and (code[j].isalnum() or code[j] in ("_", "$")):
                j += 1
            word = code[i:j]
            out.append(word)
            prev_word = word
            prev_sig = word[-1]
            i = j
            continue
        out.append(ch)
        if not ch.isspace():
            prev_sig = ch
            prev_word = ""
        i += 1
    lines = [ln.strip() for ln in "".join(out).split("\n")]
    return "\n".join(ln for ln in lines if ln) + "\n"


def strip_css_comments(css: str) -> str:
    css = re.sub(r"/\*[\s\S]*?\*/", "", css)
    lines = [ln.strip() for ln in css.split("\n")]
    return "\n".join(ln for ln in lines if ln) + "\n"


def require_replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise RuntimeError(f"Ancre introuvable ({label}) : {old[:80]!r}")
    return text.replace(old, new, 1)


def extract_balanced_object(s: str, open_brace_idx: int) -> tuple[str, int]:
    if s[open_brace_idx] != "{":
        raise RuntimeError("Index d'ouverture invalide pour objet JS")
    depth = 0
    in_str: str | None = None
    esc = False
    for idx in range(open_brace_idx, len(s)):
        ch = s[idx]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == in_str:
                in_str = None
        else:
            if ch in ('"', "'", "`"):
                in_str = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return s[open_brace_idx : idx + 1], idx + 1
    raise RuntimeError("Accolades déséquilibrées dans le script JS")


def patch_twellie(src: Path, dst: Path) -> None:
    print(f"[Twellie] {src.name} -> {dst.name}")
    unused_langs = {"de", "es", "it", "nl", "pl", "pt-br", "ru", "sv", "tr", "uk"}
    unused_icons = {
        "assets/icon/apple-touch-icon.png",
        "assets/icon/favicon-16.png",
        "assets/icon/favicon-32.png",
        "assets/icon/favicon.ico",
        "assets/icon/icon_85_70.png",
        "assets/icon/icon_95_78.png",
        "assets/icon/icon_106_87.png",
        "assets/icon/icon_115_95.png",
    }
    saved_js = 0
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            name = item.filename
            if name in ("signature1.xml", "author-signature.xml") or name in unused_icons:
                continue
            if name.startswith("lang/") and name[5:-3] in unused_langs:
                continue
            data = zin.read(name)
            if name == "index.html":
                html = data.decode("utf-8")
                for lang in unused_langs:
                    html = html.replace(f'  <script src="lang/{lang}.js"></script>\n', "")
                dup = '  <script src="core/scenes/channel-scene.js"></script>\n  <script src="core/scenes/channel-page-scene.js"></script>\n'
                html = require_replace(html, dup, '  <script src="core/scenes/channel-scene.js"></script>\n', "Twellie duplicate script")
                data = html.encode("utf-8")
            elif name == "core/config.js":
                js = data.decode("utf-8")
                js = require_replace(js, "language: 'en'", "language: 'fr'", "Twellie language")
                js = require_replace(js, "pageSize: 30", "pageSize: 20", "Twellie pageSize")
                js = strip_js_comments(js)
                check_js(js, "Twellie/core/config.js")
                data = js.encode("utf-8")
            elif name == "platform/player.js":
                js = data.decode("utf-8")
                old_buf = "av.setStreamingProperty('ADAPTIVE_INFO', 'STARTBITRATE=HIGHEST|SKIPBITRATE=LOWEST');"
                new_buf = (
                    old_buf
                    + "\n            av.setBufferingParam('PLAYER_BUFFER_FOR_PLAY', 'PLAYER_BUFFER_SIZE_IN_SECOND', 1);"
                    + "\n            av.setBufferingParam('PLAYER_BUFFER_FOR_RESUME', 'PLAYER_BUFFER_SIZE_IN_SECOND', 2);"
                )
                js = require_replace(js, old_buf, new_buf, "Twellie AVPlay buffer")
                js = strip_js_comments(js)
                check_js(js, "Twellie/platform/player.js")
                data = js.encode("utf-8")
            elif name.endswith(".js"):
                raw = data.decode("utf-8")
                cleaned = strip_js_comments(raw)
                saved_js += len(raw) - len(cleaned)
                data = cleaned.encode("utf-8")
            elif name == "ui/styles.css":
                css = data.decode("utf-8")
                css = re.sub(r"transition\s*:[^;}]+;?", "", css)
                css = re.sub(r"box-shadow\s*:[^;}]+;?", "", css)
                data = strip_css_comments(css).encode("utf-8")
            elif name == "config.xml":
                ET.fromstring(data.decode("utf-8"))
            zout.writestr(item, data)
    print(f"  Twellie JS commentaires retirés : -{saved_js:,} o")
    print(f"  OK : {src.stat().st_size:,} -> {dst.stat().st_size:,} o")


def main() -> int:
    ap = argparse.ArgumentParser(description="Alléger et accélérer Twellie (.wgt) sur télé Samsung Tizen.")
    ap.add_argument("entree", type=Path, help="Paquet Twellie .wgt d'origine")
    ap.add_argument("-o", "--sortie", type=Path, default=ROOT / "construit/Twellie-opti.wgt", help="Paquet .wgt de sortie")
    args = ap.parse_args()
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    patch_twellie(args.entree, args.sortie)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
