"""Arranque local con comprobación previa de Python, paquetes y FFmpeg."""

import importlib
from importlib.metadata import version
import os
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    if sys.version_info[:2] != (3, 13):
        raise SystemExit("Usa Python 3.13 para reproducir el entorno fijado del MVP.")
    required = {"numpy": "2.3.5", "scipy": "1.17.0", "scikit-learn": "1.8.0", "joblib": "1.5.3", "jsonschema": "4.26.0"}
    try:
        for package, expected in required.items():
            importlib.import_module("sklearn" if package == "scikit-learn" else package)
            if version(package) != expected:
                raise ImportError(f"Versión de {package} distinta de {expected}")
    except (ImportError, OSError) as exc:
        raise SystemExit(f"Dependencias no disponibles: {exc}\nEjecuta: {sys.executable} -m pip install -r requirements-mvp.txt")
    for program in ["ffmpeg", "ffprobe"]:
        if not shutil.which(program):
            raise SystemExit(f"Falta {program}. Instala FFmpeg y añade ffmpeg y ffprobe al PATH; abre otra terminal.")
        try:
            subprocess.run([program, "-version"], capture_output=True, check=True, timeout=5,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError) as exc:
            raise SystemExit(f"No se puede ejecutar {program}. Revisa la instalación de FFmpeg: {type(exc).__name__}")
    if "--comprobar" in sys.argv:
        print("Python 3.13, dependencias fijadas, FFmpeg y ffprobe: correctos")
        return
    sys.path.insert(0, str(root))
    from app.server import main as serve
    serve()


if __name__ == "__main__":
    main()
