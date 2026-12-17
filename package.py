"""Build the standalone game with PyInstaller.

Usage:  python3 package.py       (or:  make package)

The result is dist/pac-man-<system>/ and a zip of it, ready to upload as
a free, unlisted build on itch.io. PyInstaller builds for the system it
runs on: build on Linux for a Linux package, on Windows for Windows, etc.
The assigned A-Maze-ing package must be installed in the same Python.
"""
import importlib.util
import os
import platform
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "pac-man"
LAUNCHERS = {
    "play.sh": '#!/bin/sh\ncd "$(dirname "$0")"\n./pac-man config.json\n',
    "play.bat": "@echo off\r\ncd /d \"%~dp0\"\r\npac-man.exe config.json\r\n"
                "pause\r\n",
}


def check_requirements() -> str | None:
    """Return a problem description, or None if the build can start."""
    if importlib.util.find_spec("PyInstaller") is None:
        return "PyInstaller is missing: run  make install"
    if importlib.util.find_spec("pygame") is None:
        return "pygame is missing: run  make install"
    if importlib.util.find_spec("mazegenerator") is None:
        return ("the A-Maze-ing package is not installed: run  "
                "make install MAZE_PACKAGE=<wheel>")
    required = ["pacman.png", "font.png"]
    required += [f"ghost{i}.png" for i in range(1, 5)]
    for name in required:
        if not (ROOT / "assets" / name).is_file():
            return f"missing required image: assets/{name}"
    return None


def run_pyinstaller() -> int:
    """Build the single executable in build/."""
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--onefile", "--name", NAME,
        "--distpath", str(ROOT / "build" / "bin"),
        "--workpath", str(ROOT / "build" / "work"),
        "--specpath", str(ROOT / "build"),
        "--paths", str(ROOT),
        "--hidden-import", "mazegenerator",
        "--add-data", f"{ROOT / 'assets'}{os.pathsep}assets",
        str(ROOT / "pac-man.py"),
    ]
    print("Running:", " ".join(command))
    return subprocess.call(command, cwd=ROOT)


def assemble(system: str) -> Path:
    """Copy the executable and the player files into one folder."""
    folder = ROOT / "dist" / f"{NAME}-{system}"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    suffix = ".exe" if system == "windows" else ""
    shutil.copy2(ROOT / "build" / "bin" / f"{NAME}{suffix}", folder)
    shutil.copy2(ROOT / "config.json", folder / "config.json")
    shutil.copy2(ROOT / "packaging" / "PLAYING.txt", folder / "PLAYING.txt")
    shutil.copy2(ROOT / "assets" / "FONT_LICENSE.txt",
                 folder / "FONT_LICENSE.txt")
    for name, content in LAUNCHERS.items():
        if (name == "play.bat") == (system == "windows"):
            path = folder / name
            path.write_bytes(content.encode())
            path.chmod(0o755)
    return folder


def make_zip(folder: Path) -> Path:
    """Zip the folder (keeping the executable permission)."""
    archive = folder.with_suffix(".zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as handle:
        for path in sorted(folder.rglob("*")):
            info = zipfile.ZipInfo.from_file(path, path.relative_to(
                folder.parent))
            if path.is_dir():
                continue
            with open(path, "rb") as source:
                handle.writestr(info, source.read(), zipfile.ZIP_DEFLATED)
    return archive


def main() -> int:
    """Build, assemble and zip. Returns the exit status."""
    problem = check_requirements()
    if problem:
        print(f"Error: {problem}", file=sys.stderr)
        return 1
    try:
        return build_package()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Error: packaging failed: {exc}", file=sys.stderr)
        return 1


def build_package() -> int:
    """Run the builder and assemble a distribution after preflight."""
    status = run_pyinstaller()
    if status != 0:
        print("Error: PyInstaller failed.", file=sys.stderr)
        return 1
    system = platform.system().lower()
    folder = assemble(system)
    archive = make_zip(folder)
    print(f"Package ready: {folder}\nZip for itch.io: {archive}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
