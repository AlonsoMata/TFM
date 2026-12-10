"""Captura dos estados del mockup local; no ejecuta el análisis de audio."""

import argparse
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--navegador", type=Path, help="Ruta a Chrome o Edge")
    args = parser.parse_args()
    assets = Path(__file__).resolve().parent
    root = assets.parents[2]
    candidates = [
        Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
    ]
    browser = args.navegador or next((p for p in candidates if p.is_file()), None)
    if browser is None or not browser.is_file():
        parser.error("Indica Chrome o Edge con --navegador RUTA")
    profile = root / "data/privado/mockup04/captura"
    profile.mkdir(parents=True, exist_ok=True)
    base = (assets / "mixcheck_mockup_04.html").as_uri()
    for query, name in [("", "mixcheck_mockup_04.png"),
                        ("?ejemplo=sin-perfil-comparable", "mixcheck_mockup_04_sin_comparacion.png")]:
        destination = assets / name
        command = [str(browser), "--headless", "--disable-gpu", "--no-first-run",
                   "--no-default-browser-check", "--hide-scrollbars",
                   "--force-device-scale-factor=1", "--window-size=1280,1200",
                   f"--user-data-dir={profile}", f"--screenshot={destination}", base + query]
        result = subprocess.run(command, capture_output=True, text=True, timeout=40,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode or not destination.is_file():
            raise RuntimeError(f"No se pudo capturar {name}: {result.stderr[-1500:]}")
        print(destination.relative_to(root))


if __name__ == "__main__":
    main()
