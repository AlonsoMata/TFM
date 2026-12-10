"""Adaptador HTTP local al CLI de E03. El navegador solo aporta bytes de audio."""

import argparse
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import unquote
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from perfil_mvp import load, prepare, validator

MAX_BYTES = 50 * 1024 * 1024
SUFFIXES = {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac", ".aif", ".aiff"}


class InputError(ValueError):
    pass


class AnalysisError(RuntimeError):
    pass


def validate_config(config):
    if not isinstance(config, dict) or set(config) != {"archivo", "etapa", "pasajes", "experimental"}:
        raise InputError("La petición debe incluir archivo, etapa, pasajes y experimental")
    name = config["archivo"]
    if not isinstance(name, str) or not name.strip() or len(name) > 160 or re.search(r'[\\/:\x00-\x1f]', name):
        raise InputError("El nombre del archivo no es válido")
    if Path(name).suffix.lower() not in SUFFIXES:
        raise InputError("Elige WAV, MP3, FLAC, OGG, M4A, AAC o AIFF")
    if config["etapa"] not in {"publicada", "mezcla", "master", "demo"} or type(config["experimental"]) is not bool:
        raise InputError("Etapa o modo no válido")
    passages = config["pasajes"]
    if not isinstance(passages, list) or not 1 <= len(passages) <= 12:
        raise InputError("Añade entre uno y doce pasajes")
    names = set()
    for passage in passages:
        if not isinstance(passage, dict) or set(passage) != {"nombre", "inicio_s"}:
            raise InputError("Cada pasaje necesita nombre e inicio_s")
        label, start = passage["nombre"], passage["inicio_s"]
        if not isinstance(label, str) or not label.strip() or len(label) > 60 or label != label.strip() or re.search(r'[\x00-\x1f]', label) or label in names:
            raise InputError("Los nombres de pasaje deben ser únicos, sin controles y de 1 a 60 caracteres")
        if type(start) not in (int, float) or not math.isfinite(start) or not 0 <= start <= 86400:
            raise InputError("El inicio debe ser un número entre 0 y 86400 segundos")
        names.add(label)
    return config


def sanitize(report, forbidden=()):
    """Los errores nunca devuelven directorios temporales o rutas privadas."""
    for passage in report.get("pasajes", []):
        reason = passage.get("motivo")
        if reason and (any(str(p) in reason for p in forbidden) or re.search(r'[A-Za-z]:[\\/]|/(?:tmp|home|Users)/', reason)):
            passage["motivo"] = "No se pudo completar este pasaje. Revisa el archivo o consulta el registro local."
    report.get("perfil", {}).pop("motivo_no_disponible", None)
    return report


def run_analysis(audio_path, config, profile_path, output_path, runner=subprocess.run):
    command = [sys.executable, str(ROOT / "scripts/perfil_audio.py"), "analizar", "--audio", str(audio_path),
               "--perfil", str(profile_path), "--etapa", config["etapa"], "--grupo", "hip_hop_instrumental",
               "--salida", str(output_path)]
    for passage in config["pasajes"]:
        command.append(f"--pasaje={passage['nombre']}:{passage['inicio_s']}")
    if config["experimental"]:
        command.append("--experimental")
    try:
        result = runner(command, cwd=ROOT, shell=False, capture_output=True, timeout=180,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode:
            raise AnalysisError("El analizador no pudo completar la petición. Consulta el registro local y comprueba FFmpeg.")
        report = json.loads(output_path.read_text(encoding="utf-8"))
        sanitize(report, (audio_path.parent, profile_path, ROOT))
        validator().validate(report)
        return report
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        raise AnalysisError("No se obtuvo un informe válido. Comprueba las dependencias y vuelve a intentarlo.") from exc
    except AnalysisError:
        raise
    except Exception as exc:
        # Incluye salida incompatible con el contrato; el detalle no cruza al navegador.
        raise AnalysisError("La salida del analizador no cumple el contrato. Consulta el registro local.") from exc


class MixCheckServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, profile_path, manifest, log_path=None, analyzer=run_analysis):
        super().__init__(address, Handler)
        self.profile_path, self.manifest = profile_path, manifest
        self.log_path = log_path or ROOT / "data/privado/mvp/logs/diagnostico.jsonl"
        self.analyzer, self.analysis_lock, self.log_lock = analyzer, threading.Lock(), threading.Lock()
        self.version = manifest["version"] if manifest else "sin_perfil"

    def record(self, request_id, started, outcome, statuses=None, error_type=None):
        record = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "peticion": request_id,
                  "duracion_s": round(time.monotonic() - started, 3), "resultado": outcome,
                  "estados_pasajes": statuses if statuses is not None else [], "perfil_version": self.version}
        if error_type:
            record["tipo_error"] = error_type
        # Sin audio, nombres de archivo, nombres de pasaje, rutas, hash de audio o stderr.
        with self.log_lock:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(35)

    def log_message(self, *_):
        pass

    def allowed_origin(self):
        port = self.server.server_port
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        return host in hosts and (origin is None or origin == f"http://{host}")

    def send(self, code, payload, content_type="application/json; charset=utf-8"):
        raw = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode() if not isinstance(payload, bytes) else payload
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        try:
            self.end_headers()
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionError):
            # Cerrar una pestaña no es un fallo del análisis ni debe emitir rutas en un traceback.
            self.close_connection = True

    def do_GET(self):
        if not self.allowed_origin():
            return self.send(403, {"error": "Origen no permitido"})
        if self.path == "/api/health":
            return self.send(200, {"estado": "listo", "perfil_version": self.server.version,
                                   "perfil_disponible": bool(self.server.manifest) and self.server.profile_path.is_file(), "limite_bytes": MAX_BYTES})
        assets = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                  "/style.css": ("style.css", "text/css; charset=utf-8")}
        if self.path not in assets:
            return self.send(404, {"error": "Recurso no disponible"})
        name, mime = assets[self.path]
        return self.send(200, (ROOT / "app/static" / name).read_bytes(), mime)

    def do_POST(self):
        request_id, started = uuid.uuid4().hex[:12], time.monotonic()
        if not self.allowed_origin():
            return self.send(403, {"error": "Origen no permitido"})
        if self.path != "/api/analyze":
            return self.send(404, {"error": "Recurso no disponible"})
        acquired = False
        try:
            if self.headers.get("Content-Type") != "application/octet-stream":
                raise InputError("Envía un archivo de audio")
            header = self.headers.get("X-MixCheck-Config", "")
            if len(header) > 8192:
                raise InputError("La configuración es demasiado larga")
            config = validate_config(json.loads(unquote(header)))
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BYTES:
                raise InputError("El archivo debe tener entre 1 byte y 50 MiB")
            acquired = self.server.analysis_lock.acquire(blocking=False)
            if not acquired:
                return self.send(409, {"error": "Ya hay un análisis en curso. Espera a que termine."})
            with tempfile.TemporaryDirectory(prefix="mixcheck-mvp-") as temporary:
                directory = Path(temporary)
                audio = directory / config["archivo"]
                remaining = length
                with audio.open("wb") as file:
                    while remaining:
                        chunk = self.rfile.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise InputError("La transferencia del archivo quedó incompleta")
                        file.write(chunk)
                        remaining -= len(chunk)
                if self.server.manifest and self.server.profile_path.is_file():
                    digest = hashlib.sha256(self.server.profile_path.read_bytes()).hexdigest()
                    if digest != self.server.manifest["sha256_artefacto"]:
                        raise AnalysisError("El artefacto del perfil ha cambiado")
                report = self.server.analyzer(audio, config, self.server.profile_path, directory / "informe.json")
                validator().validate(report)
                statuses = [{"indice": index, "estado": p["estado"]} for index, p in enumerate(report["pasajes"], 1)]
            self.server.record(request_id, started, "informe", statuses)
            return self.send(200, {"informe": report, "perfil_version": self.server.version})
        except (InputError, ValueError, TypeError) as exc:
            self.server.record(request_id, started, "entrada_rechazada", error_type=type(exc).__name__)
            return self.send(400, {"error": str(exc) if isinstance(exc, InputError) else "La petición no es válida", "peticion": request_id})
        except Exception as exc:
            self.server.record(request_id, started, "error_analisis", error_type=type(exc).__name__)
            return self.send(500, {"error": "No se pudo completar el análisis. Comprueba FFmpeg y el registro local.", "peticion": request_id})
        finally:
            if acquired:
                self.server.analysis_lock.release()
            self.close_connection = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puerto", type=int, default=8765)
    parser.add_argument("--perfil-version", help="Versión local previamente verificada (solo administrador)")
    parser.add_argument("--sin-perfil", action="store_true", help="Comprobar el modo de mediciones sin perfil")
    args = parser.parse_args()
    try:
        if args.sin_perfil:
            artifact, manifest = ROOT / "data/privado/mvp/perfil-ausente.joblib", None
        else:
            artifact, manifest = load(args.perfil_version) if args.perfil_version else prepare()
        with MixCheckServer(("127.0.0.1", args.puerto), artifact, manifest) as server:
            print(f"MixCheck Personal: http://127.0.0.1:{server.server_port} · perfil {server.version}", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        parser.exit(1, f"No se puede iniciar MixCheck: {exc}\nComprueba las dependencias y ejecuta scripts/perfil_mvp.py verificar.\n")


if __name__ == "__main__":
    main()
