"""Builds the Linux package: dist/gm-engine_<version>_all.deb.

    python3 packaging/linux/build_deb.py

It packs the engine as it stands in this folder (every file Git tracks or would track, so uncommitted
changes go in too), less what only Windows or development uses. Needs dpkg-deb, which Debian and Ubuntu have.

Installed, the engine is in /usr/share/gm-engine, `gm-engine` opens the play window (and runs any gm command
given after it), and GM Engine is in the desktop's menu. Each user plays from their own copy of the engine,
which `gm-engine` keeps up to date: see the comment at the top of packaging/linux/gm-engine.
"""

import datetime
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1]
DIST = ENGINE / "dist"
NAME = "gm-engine"
# Left out of the package: Windows launchers, the Linux one for a checkout, tests, and this folder.
LEAVE_OUT = re.compile(r"(^|/)\.gitignore$|\.cmd$|^Play\.sh$|^tests/|^packaging/|^dist/")
DEPENDS = ["python3 (>= 3.10)", "python3-webview", "python3-tk", "git", "xdg-utils"]
DESCRIPTION = """A game master for solo narratives, run by Claude Code
 You say what kind of narrative you want and make one character. The GM
 builds the world and a campaign in it, keeps both to itself, and runs
 everything but your character, writing what happens as prose.
 .
 Needs Claude Code installed and signed in (https://claude.com/claude-code).
 Codex, if it is installed and signed in, paints the pictures."""


def version():
    """VERSION's "Alpha 0.0.1" as Debian orders it: 0.0.1~alpha, which comes before 0.0.1."""
    text = (ENGINE / "VERSION").read_text(encoding="utf-8").strip()
    number = re.search(r"\d+(?:\.\d+)*", text)
    if not number:
        sys.exit(f"VERSION has no number in it: {text!r}")
    stage = re.sub(r"[^a-z0-9]+", "", text.replace(number.group(0), "").lower())
    return number.group(0) + (f"~{stage}" if stage else "")


def files():
    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ENGINE,
                            capture_output=True, check=True).stdout.decode("utf-8").split("\0")
    return sorted(f for f in listed if f and not LEAVE_OUT.search(f) and (ENGINE / f).is_file())


def build_id():
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ENGINE, capture_output=True, text=True).stdout.strip()
    return f"{version()} {head or 'nogit'} {datetime.datetime.now().isoformat(timespec='seconds')}"


def put(src, dst, mode=0o644):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    dst.chmod(mode)


def main():
    if not shutil.which("dpkg-deb"):
        sys.exit("Building the package needs dpkg-deb (on Debian or Ubuntu: sudo apt install dpkg).")
    ver = version()
    root = DIST / f"{NAME}_{ver}_all"
    if root.exists():
        shutil.rmtree(root)
    share = root / "usr" / "share"

    for f in files():
        put(ENGINE / f, share / NAME / f)
    (share / NAME / ".build").write_text(build_id() + "\n", encoding="utf-8")
    (share / NAME / ".build").chmod(0o644)

    put(HERE / "gm-engine", root / "usr" / "bin" / NAME, 0o755)
    put(HERE / "gm-engine.desktop", share / "applications" / f"{NAME}.desktop")
    put(ENGINE / "engine" / "gui" / "dice.png", share / "icons" / "hicolor" / "256x256" / "apps" / f"{NAME}.png")
    doc = share / "doc" / NAME
    doc.mkdir(parents=True, exist_ok=True)
    (doc / "copyright").write_text(
        "GM Engine, by Gravelight Studios.\n\n"
        "The music in /usr/share/gm-engine/Audio/BGM is by others: LICENSES.txt in that folder says\n"
        "where each track came from and on what terms. three.js (engine/gui/three.min.js) is under the\n"
        "MIT license. Cinzel and Cormorant Garamond (engine/gui/fonts) are under the SIL Open Font License.\n",
        encoding="utf-8")
    (doc / "copyright").chmod(0o644)

    for d in [root, *root.rglob("*")]:
        if d.is_dir():
            d.chmod(0o755)
    size = sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) // 1024
    control = root / "DEBIAN" / "control"
    control.parent.mkdir(parents=True, exist_ok=True)
    control.parent.chmod(0o755)
    control.write_text(
        f"Package: {NAME}\nVersion: {ver}\nArchitecture: all\nMaintainer: Gravelight Studios <noreply@invalid>\n"
        f"Installed-Size: {size}\nDepends: {', '.join(DEPENDS)}\nSection: games\nPriority: optional\n"
        f"Description: {DESCRIPTION}\n", encoding="utf-8")
    control.chmod(0o644)

    deb = DIST / f"{NAME}_{ver}_all.deb"
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(root), str(deb)], check=True)
    shutil.rmtree(root)
    print(f"Built {deb}")


if __name__ == "__main__":
    main()
