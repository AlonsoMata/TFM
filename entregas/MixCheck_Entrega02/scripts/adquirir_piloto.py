"""Adquiere originales públicos de FMA y verifica cada ficha y fragmento.

Los audios y las fichas completas permanecen en data/privado/. El registro
público contiene atribución, licencia, URLs, hashes y validación técnica.
"""

import argparse
import csv
import html
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import preparar_datos as datos

AGENT = "MixCheckPersonal/0.1 (academic audio analysis)"
FIELDS = [
    "tema_id", "rol", "artista", "titulo", "url_origen", "url_descarga",
    "licencia", "licencia_url", "fecha_consulta_utc", "ficha_sha256",
    "sha256", "archivo", "inicio_s", "seccion", "sample_rate_hz", "canales",
    "codec", "bloques_activos_pct", "ai_declarada", "criterio_referencia",
]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_rows(path, rows, fields=FIELDS):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fetch(url):
    if urlparse(url).scheme != "https":
        raise ValueError("Solo se permite HTTPS")
    return urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=40)


def parse_page(page):
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))
    licenses = re.findall(r'<a\b[^>]*rel=["\']license["\'][^>]*href=["\']([^"\']+)', page)
    if not any(url.rstrip("/") == "https://creativecommons.org/licenses/by/4.0" for url in licenses):
        raise ValueError("La ficha no acredita CC BY 4.0")
    if not re.search(r"\bInstrumental\s+Yes\b", text):
        raise ValueError("La ficha no declara Instrumental Yes")
    if not re.search(r"Hip[ -]Hop", text, re.I):
        raise ValueError("La ficha no identifica hip-hop")
    matches = re.findall(r"data-track-info='([^']+)'", page)
    if not matches:
        raise ValueError("Falta data-track-info en la ficha")
    track = json.loads(html.unescape(matches[0]))
    if urlparse(track["fileUrl"]).hostname != "files.freemusicarchive.org":
        raise ValueError("El enlace no pertenece al alojamiento público esperado")
    ai = re.search(r"AI generated\?\s*(Yes|No)", text)
    return track, ai.group(1) if ai else "no_indicada"


def acquire(candidates, root, registry, limit=None, offline=False):
    rows = read_csv(candidates)
    if limit:
        rows = rows[:limit]
    ids = [row["tema_id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("tema_id repetido en candidatas")
    previous = {row["tema_id"]: row for row in read_csv(registry)} if registry.exists() else {}
    if offline:
        rows = [row for row in rows if row["tema_id"] in previous]
        if not rows:
            raise ValueError("No hay canciones previamente verificadas para comprobar sin red")
    accepted, rejected, hashes = [], [], set()
    for row in rows:
        tema = row["tema_id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", tema):
            raise ValueError("tema_id no válido para ruta local")
        try:
            snapshot = root / "fichas" / f"{tema}.html"
            audio = root / "originales" / f"{tema}.mp3"
            old = previous.get(tema)
            if offline:
                if not old or old["url_origen"] != row["url_origen"]:
                    raise ValueError("Sin registro previo para verificación sin red")
                if datos.file_hash(snapshot) != old["ficha_sha256"]:
                    raise ValueError("La ficha local ha cambiado")
                page = snapshot.read_text(encoding="utf-8")
                checked_at = old["fecha_consulta_utc"]
            else:
                if urlparse(row["url_origen"]).hostname != "freemusicarchive.org":
                    raise ValueError("La ficha debe pertenecer a FMA")
                with fetch(row["url_origen"]) as response:
                    page = response.read().decode("utf-8")
                snapshot.parent.mkdir(parents=True, exist_ok=True)
                snapshot.write_text(page, encoding="utf-8")
                checked_at = datetime.now(timezone.utc).isoformat()
            track, ai = parse_page(page)
            if not audio.exists():
                if offline:
                    raise ValueError("Falta el original local")
                audio.parent.mkdir(parents=True, exist_ok=True)
                partial = audio.with_suffix(".part")
                try:
                    with fetch(track["fileUrl"]) as response, partial.open("wb") as file:
                        while block := response.read(1024 * 1024):
                            file.write(block)
                    partial.replace(audio)
                finally:
                    partial.unlink(missing_ok=True)
            digest = datos.file_hash(audio)
            if old and digest != old["sha256"]:
                raise ValueError("El original no coincide con el hash ya registrado")
            if digest in hashes:
                raise ValueError("Original duplicado por SHA-256")
            rate, channels, codec = datos.probe(audio)
            fragment = datos.read_segment(audio, float(row["inicio_s"]), rate)
            metrics = datos.describe_segment(fragment, rate)
            result = {
                **row, "artista": track["artistName"], "titulo": track["title"],
                "url_descarga": track["fileUrl"], "licencia": "CC-BY-4.0",
                "licencia_url": "https://creativecommons.org/licenses/by/4.0/",
                "fecha_consulta_utc": checked_at, "ficha_sha256": datos.file_hash(snapshot),
                "sha256": digest, "archivo": f"originales/{tema}.mp3",
                "sample_rate_hz": rate, "canales": channels, "codec": codec,
                "bloques_activos_pct": metrics["bloques_activos_pct"], "ai_declarada": ai,
            }
            accepted.append(result)
            hashes.add(digest)
            print(f"Aceptada {tema}: {result['artista']} / {result['titulo']}", flush=True)
        except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
            rejected.append({"tema_id": tema, "url_origen": row["url_origen"], "motivo": str(exc)})
            print(f"Rechazada {tema}: {exc}", flush=True)
    if not offline:
        write_rows(registry, accepted)
        write_rows(registry.with_name("incidencias_adquisicion.csv"), rejected,
                   ["tema_id", "url_origen", "motivo"])
    else:
        write_rows(root / "incidencias_verificacion.csv", rejected,
                   ["tema_id", "url_origen", "motivo"])
    print(f"Adquisición: {len(accepted)} canciones verificadas, {len(rejected)} incidencias")
    return 0 if accepted and (not offline or not rejected) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidatas", type=Path, default=Path("data/muestra/piloto/candidatas.csv"))
    parser.add_argument("--raiz", type=Path, default=Path("data/privado/piloto"))
    parser.add_argument("--registro", type=Path, default=Path("data/muestra/piloto/procedencia.csv"))
    parser.add_argument("--limite", type=int)
    parser.add_argument("--sin-red", action="store_true")
    args = parser.parse_args()
    return acquire(args.candidatas, args.raiz, args.registro, args.limite, args.sin_red)


if __name__ == "__main__":
    raise SystemExit(main())
