"""Keeps VibeDeck up to date on the PC.

start-windows.bat runs this before starting VibeDeck. It asks GitHub for the
latest release of this project; if it is newer than the copy on this PC, it
downloads it and replaces the program files. It never touches your own files:
config.json (your keys), the Pear permission, the caches or anything that
isn't part of the release. Without internet, or if anything goes wrong,
VibeDeck simply starts with the version it has.

Turn it off with  "auto_update": false  in config.json.
Only the Python standard library is used, so it works before any install.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "latchdrift/VibeDeck-Rebel-Edition"
UA = "VibeDeck-updater"

# never replaced, even if a release ever carried them
KEEP = {"config.json", "vibedeck-id.json", "vibedeck-explore.json", "vibedeck-favorites.json", "vibedeck-pear.json", "vibedeck-features.json", "vibedeck-features.tmp",
        "vibedeck-lyrics.json", "vibedeck-genres.json", "vibedeck-artists.json",
        "vibedeck-signing.p12", "vibedeck-signing.b64.txt"}
# not needed on the PC (the Android app, CI) and the .bat that is running right now
SKIP_DIRS = ("android/", ".github/")
SKIP_FILES = {"scripts/start-windows.bat", "scripts/demo-windows.bat"}


def version_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3]) or (0,)


def local_version(root: Path = ROOT) -> str:
    m = re.search(r'__version__\s*=\s*"([^"]+)"', (root / "vibedeck" / "__init__.py").read_text(encoding="utf-8"))
    return m.group(1) if m else "0"


def enabled(root: Path = ROOT) -> bool:
    try:
        return json.loads((root / "config.json").read_text(encoding="utf-8")).get("auto_update", True) is not False
    except (OSError, ValueError):
        return True


def _get(url: str, timeout: float = 8):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def latest(repo: str = REPO, get=_get) -> tuple[str, str] | None:
    """(tag, zip url) of the latest release, or None."""
    rel = json.loads(get(f"https://api.github.com/repos/{repo}/releases/latest", 5))
    tag, url = rel.get("tag_name") or "", rel.get("zipball_url") or ""
    return (tag, url) if tag and url.startswith("https://api.github.com/") else None


def apply_zip(data: bytes, root: Path = ROOT, expect: str = "") -> int:
    """Copy the release's files over the install. Returns how many were written."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        if not names:
            raise ValueError("empty release")
        top = names[0].split("/", 1)[0] + "/"               # GitHub wraps everything in one folder
        init = top + "vibedeck/__init__.py"
        if init not in names:
            raise ValueError("this doesn't look like VibeDeck")
        if expect and version_tuple(local_version_from(z.read(init).decode("utf-8"))) != version_tuple(expect):
            raise ValueError("the release and its files don't match")
        with tempfile.TemporaryDirectory() as tmp:
            staged = []
            for n in names:
                rel = n[len(top):]
                if (not rel or rel.split("/")[-1] in KEEP or rel in SKIP_FILES
                        or rel.startswith(SKIP_DIRS) or ".." in rel.split("/")):
                    continue
                dst = Path(tmp) / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(z.read(n))
                staged.append(rel)
            for rel in staged:                              # only now touch the real files
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(Path(tmp) / rel, target)
    return len(staged)


def local_version_from(text: str) -> str:
    m = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    return m.group(1) if m else "0"


def main() -> int:
    if not enabled():
        return 0
    try:
        mine = local_version()
        found = latest()
        if not found or version_tuple(found[0]) <= version_tuple(mine):
            return 0
        tag, url = found
        print(f"  Updating VibeDeck {mine} -> {tag.lstrip('v')} ...")
        n = apply_zip(_get(url, 60), expect=tag)
        print(f"  Updated ({n} files). Your settings were kept.\n")
    except Exception as e:  # noqa: BLE001  no internet, GitHub busy...: start as is
        print(f"  (update check skipped: {e})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
