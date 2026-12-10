"""Verifica pistas nuevas por ficha; no altera el inventario histórico ni sus audios."""

import argparse
import html
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from adquirir_piloto import fetch, read_csv, write_rows
import preparar_datos as datos

LICENSES = {"https://creativecommons.org/licenses/by/4.0": "CC-BY-4.0",
            "https://creativecommons.org/publicdomain/zero/1.0": "CC0-1.0"}


def metadata(page):
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))
    links = re.findall(r'<a\b[^>]*rel=["\']license["\'][^>]*href=["\']([^"\']+)', page)
    license_url = next((v.rstrip("/") for v in links if v.rstrip("/") in LICENSES), None)
    if not license_url:
        raise ValueError("La ficha no acredita CC BY 4.0 ni CC0 1.0")
    if not re.search(r"\bInstrumental\s+Yes\b", text):
        raise ValueError("Instrumental Yes no consta en la ficha")
    if not re.search(r"hip[ -]?hop", text, re.I):
        raise ValueError("Hip-hop no consta en la ficha")
    track = json.loads(html.unescape(re.findall(r"data-track-info='([^']+)'", page)[0]))
    if urlparse(track["fileUrl"]).hostname != "files.freemusicarchive.org":
        raise ValueError("Alojamiento de audio inesperado")
    ai = re.search(r"AI generated\?\s*(Yes|No)", text)
    return track, license_url + "/", ai.group(1) if ai else "no_indicada"


def acquire(candidates, registry, root, offline=False):
    previous = {r["tema_id"]: r for r in read_csv(registry)} if registry.exists() else {}
    accepted, discarded, seen = [], [], set()
    for row in read_csv(candidates):
        if offline and row["tema_id"] not in previous:
            continue
        record = {**row, "artista": "", "titulo": "", "etapa": "publicada", "motivo": "",
                  "licencia": "", "licencia_url": "", "fecha_consulta_utc": "", "sha256": "", "ficha_sha256": ""}
        try:
            tema = row["tema_id"]
            if not re.fullmatch(r"N[0-9]+", tema) or urlparse(row["url_origen"]).hostname != "freemusicarchive.org":
                raise ValueError("Identificador o ficha no válidos")
            card = root / "fichas" / f"{tema}.html"
            audio = root / "originales" / f"{tema}.mp3"
            if not offline:
                with fetch(row["url_origen"]) as response:
                    page = response.read().decode("utf-8")
                card.parent.mkdir(parents=True, exist_ok=True)
                card.write_text(page, encoding="utf-8")
            else:
                if datos.file_hash(card) != previous[tema]["ficha_sha256"]:
                    raise ValueError("La ficha almacenada ha cambiado")
                page = card.read_text(encoding="utf-8")
            track_info = re.findall(r"data-track-info='([^']+)'", page)
            if track_info:
                info = json.loads(html.unescape(track_info[0]))
                record.update(artista=info["artistName"], titulo=info["title"])
            record.update(fecha_consulta_utc=datetime.now(timezone.utc).isoformat(), ficha_sha256=datos.file_hash(card))
            for url in re.findall(r'<a\b[^>]*rel=["\']license["\'][^>]*href=["\']([^"\']+)', page):
                if url.rstrip("/") in LICENSES:
                    record.update(licencia=LICENSES[url.rstrip("/")], licencia_url=url.rstrip("/")+"/")
                    break
            track, license_url, ai = metadata(page)
            record.update(artista=track["artistName"], titulo=track["title"], licencia=LICENSES[license_url.rstrip("/")],
                          licencia_url=license_url, ai_declarada=ai)
            if not audio.exists():
                if offline:
                    raise ValueError("Falta el original local; --sin-red no descarga archivos")
                audio.parent.mkdir(parents=True, exist_ok=True)
                part = audio.with_suffix(".part")
                try:
                    with fetch(track["fileUrl"]) as response, part.open("wb") as file:
                        while block := response.read(1024 * 1024):
                            file.write(block)
                    part.replace(audio)
                finally:
                    part.unlink(missing_ok=True)
            digest = datos.file_hash(audio)
            if tema in previous and digest != previous[tema]["sha256"]:
                raise ValueError("Hash distinto al registrado")
            if digest in seen:
                raise ValueError("Audio duplicado")
            rate, channels, codec = datos.probe(audio)
            measures = datos.describe_segment(datos.read_segment(audio, float(row["inicio_s"]), rate), rate)
            record.update(url_descarga=track["fileUrl"], sha256=digest, ficha_sha256=datos.file_hash(card),
                          ruta_local=audio.as_posix(), sample_rate_hz=rate, canales=channels, codec=codec,
                          bloques_activos_pct=measures["bloques_activos_pct"],
                          fecha_consulta_utc=previous[tema]["fecha_consulta_utc"] if offline else datetime.now(timezone.utc).isoformat(),
                          revision_documental="instrumental e hip-hop según ficha; pasaje activo 30–50 s", revision_auditiva="no_realizada",
                          motivo="productor nuevo; licencia individual y formato comprobados")
            accepted.append(record)
            seen.add(digest)
            print(f"Aceptada {tema}: {record['artista']} / {record['titulo']} ({record['licencia']})", flush=True)
        except (ValueError, OSError, KeyError, IndexError, subprocess.CalledProcessError) as exc:
            record["motivo"] = str(exc)
            discarded.append(record)
            print(f"Descartada {row['tema_id']}: {exc}", flush=True)
    if not offline:
        if accepted:
            write_rows(registry, accepted, list(accepted[0]))
        fields = ["tema_id", "destino", "url_origen", "inicio_s", "artista", "titulo", "etapa", "licencia",
                  "licencia_url", "fecha_consulta_utc", "sha256", "ficha_sha256", "motivo"]
        write_rows(registry.with_name("descartes.csv"), [{k:r.get(k, "") for k in fields} for r in discarded], fields)
    print(f"Nuevas: {len(accepted)} canciones, {len({r['artista'] for r in accepted})} productores, {len(discarded)} descartes")
    return 0 if accepted and (not offline or not discarded) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidatas", type=Path, default=Path("data/muestra/perfil/candidatas_nuevas.csv"))
    parser.add_argument("--registro", type=Path, default=Path("data/muestra/perfil/procedencia_nueva.csv"))
    parser.add_argument("--raiz", type=Path, default=Path("data/privado/perfil"))
    parser.add_argument("--sin-red", action="store_true")
    args = parser.parse_args()
    raise SystemExit(acquire(args.candidatas, args.registro, args.raiz, args.sin_red))
