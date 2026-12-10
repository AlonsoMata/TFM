"""Prepara descriptores y comparaciones de fragmentos estéreo para MixCheck."""

import argparse
import csv
import hashlib
import json
import math
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlparse
from urllib.request import urlopen

import numpy as np
from scipy.signal import resample_poly, welch

DURATION = 20
ANALYSIS_RATE = 48_000
BANDS = {
    "subgrave": (20, 60),
    "grave": (60, 250),
    "medio_bajo": (250, 500),
    "medio": (500, 2_000),
    "presencia": (2_000, 6_000),
    "agudo": (6_000, 20_000),
}
REQUIRED = [
    "audio_id", "tema_id", "version", "rol", "grupo", "etapa", "seccion",
    "inicio_s", "archivo", "fuente", "permiso",
]
OPTIONAL = ["url", "sha256_esperado"]
AUDIO_METRICS = [
    "lufs_i", "true_peak_dbtp", "cresta_db", "rango_rms_db",
    *(f"energia_{band}_pct" for band in BANDS),
]
COMPARABLE_CONTEXT = ("grupo", "etapa", "seccion")
TRACE_FIELDS = [*REQUIRED, *OPTIONAL, "sha256", "sample_rate_hz", "canales", "codec"]
DESCRIPTOR_FIELDS = [
    "audio_id", "tema_id", "version", "rol", *COMPARABLE_CONTEXT, "inicio_s",
    "duracion_s", "bloques_activos_pct", "muestras_cerca_fs_pct", *AUDIO_METRICS,
]
COMPARISON_FIELDS = [
    "audio_id", "tema_id", *COMPARABLE_CONTEXT, "n_referencias", "referencia_ids",
    *(f"delta_{metric[:-4]}_pp" if metric.endswith("_pct") else f"delta_{metric}"
      for metric in AUDIO_METRICS),
]


def read_manifest(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = set(REQUIRED) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Faltan columnas: {', '.join(sorted(missing))}")
        return [
            {name: (row.get(name) or "").strip() for name in REQUIRED + OPTIONAL}
            for row in reader
        ]


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: round(value, 6) if isinstance(value, (float, np.floating)) else value
                for key, value in row.items()
            })


def file_hash(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def locate_audio(row, root, download):
    relative = Path(row["archivo"])
    path = (root / relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(root):
        raise ValueError("archivo debe ser una ruta relativa dentro del directorio de audio")
    expected = row["sha256_esperado"].lower()
    if not path.is_file() and download and row["url"]:
        if urlparse(row["url"]).scheme != "https" or not expected:
            raise ValueError("La descarga requiere una URL HTTPS y sha256_esperado")
        path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent) as temp:
            partial = Path(temp) / "audio"
            with urlopen(row["url"], timeout=40) as response, partial.open("wb") as file:
                shutil.copyfileobj(response, file)
            if file_hash(partial) != expected:
                raise ValueError("La descarga no coincide con el SHA-256 del manifiesto")
            partial.replace(path)
    if not path.is_file():
        raise ValueError("No se encuentra el archivo de audio")
    return path


def probe(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
         "stream=sample_rate,channels,codec_name", "-of", "json", str(path)],
        capture_output=True,
    )
    if result.returncode:
        raise ValueError("ffprobe no pudo abrir el audio")
    streams = json.loads(result.stdout)["streams"]
    if not streams:
        raise ValueError("El archivo carece de pista de audio")
    stream = streams[0]
    rate, channels = int(stream["sample_rate"]), int(stream["channels"])
    if channels != 2 or rate < 44_100:
        raise ValueError("Se requiere estéreo de al menos 44,1 kHz")
    return rate, channels, stream["codec_name"]


def read_segment(path, start, rate):
    first_sample = round(start * rate)
    end_sample = first_sample + DURATION * rate
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-map", "0:a:0",
         "-af", f"atrim=start_sample={first_sample}:end_sample={end_sample}",
         "-f", "f32le", "pipe:1"],
        capture_output=True,
    )
    if result.returncode:
        raise ValueError("FFmpeg no pudo decodificar el fragmento")
    audio = np.frombuffer(result.stdout, dtype="<f4").reshape(-1, 2)
    if len(audio) != DURATION * rate:
        raise ValueError("El archivo no contiene un fragmento completo de 20 segundos")
    if not np.isfinite(audio).all():
        raise ValueError("El fragmento contiene muestras no finitas")
    return audio


def measure_loudness(audio, rate):
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-f", "f32le", "-ar", str(rate),
         "-ac", "2", "-i", "pipe:0", "-af", "loudnorm=print_format=json", "-f",
         "null", "-"],
        input=audio.tobytes(), capture_output=True, check=True,
    )
    report = result.stderr.decode(errors="replace")
    start, end = report.rfind("{"), report.rfind("}")
    values = json.loads(report[start:end + 1])
    measures = float(values["input_i"]), float(values["input_tp"])
    if not all(math.isfinite(value) for value in measures):
        raise ValueError("El medidor no obtuvo valores de entrada finitos")
    return measures


def spectral_shares(audio, rate):
    divisor = math.gcd(rate, ANALYSIS_RATE)
    if rate != ANALYSIS_RATE:
        audio = resample_poly(audio, ANALYSIS_RATE // divisor, rate // divisor, axis=0)
    frequencies, density = welch(audio, ANALYSIS_RATE, window="hann", nperseg=8192,
                                 noverlap=4096, axis=0)
    stereo_power = density.mean(axis=1, dtype=np.float64)
    powers = {
        band: float(stereo_power[(frequencies >= lower) & (frequencies < upper)].sum())
        for band, (lower, upper) in BANDS.items()
    }
    total = sum(powers.values())
    if total <= 0:
        raise ValueError("El fragmento carece de energía medible entre 20 Hz y 20 kHz")
    return {f"energia_{band}_pct": 100 * value / total for band, value in powers.items()}


def describe_segment(audio, rate):
    blocks = audio.reshape(50, DURATION * rate // 50, 2)
    block_power = np.mean(np.square(blocks, dtype=np.float64), axis=(1, 2))
    peak_power = block_power.max()
    active = block_power > max(1e-7, peak_power * 1e-4)
    if np.count_nonzero(active) < len(blocks) / 2:
        raise ValueError("Menos de 10 segundos de bloques activos")
    rms_db = 10 * np.log10(block_power[active])
    lufs, true_peak = measure_loudness(audio, rate)
    active_audio = blocks[active]
    crest = 20 * np.log10(np.abs(active_audio).max()) - 10 * np.log10(block_power[active].mean())
    return {
        "duracion_s": DURATION,
        "bloques_activos_pct": 100 * active.mean(),
        "muestras_cerca_fs_pct": 100 * (np.abs(audio) >= 0.999).mean(),
        "lufs_i": lufs,
        "true_peak_dbtp": true_peak,
        "cresta_db": crest,
        "rango_rms_db": np.percentile(rms_db, 90) - np.percentile(rms_db, 10),
        **spectral_shares(audio, rate),
    }


def validate_entry(row, id_counts):
    empty = [key for key in REQUIRED if not row[key]]
    if empty:
        raise ValueError(f"Campos obligatorios vacíos: {', '.join(empty)}")
    if id_counts[row["audio_id"]] > 1:
        raise ValueError("audio_id repetido")
    if row["rol"] not in {"objetivo", "referencia"}:
        raise ValueError("rol debe ser objetivo o referencia")
    if row["etapa"] not in {"mezcla", "master", "demo", "publicada"}:
        raise ValueError("etapa debe ser mezcla, master, demo o publicada")
    start = float(row["inicio_s"])
    if not math.isfinite(start) or start < 0:
        raise ValueError("inicio_s debe ser finito y no negativo")
    return start


def comparisons(descriptors, issues):
    references = [row for row in descriptors if row["rol"] == "referencia"]
    rows = []
    for target in descriptors:
        if target["rol"] != "objetivo":
            continue
        eligible = {}
        for ref in references:
            if (ref["tema_id"] != target["tema_id"]
                    and all(ref[key] == target[key] for key in COMPARABLE_CONTEXT)):
                eligible.setdefault(ref["tema_id"], ref)
        if not eligible:
            issues.append({"audio_id": target["audio_id"], "fase": "gold",
                           "motivo": "No hay referencias de otros temas para el grupo, etapa y sección"})
            continue
        selected = list(eligible.values())
        row = {
            **target, "n_referencias": len(selected),
            "referencia_ids": "|".join(ref["audio_id"] for ref in selected),
        }
        for metric in AUDIO_METRICS:
            name = f"delta_{metric[:-4]}_pp" if metric.endswith("_pct") else f"delta_{metric}"
            row[name] = target[metric] - np.median([ref[metric] for ref in selected])
        rows.append(row)
    return rows


def run(manifest, audio_root, output, download):
    descriptors, trace, issues = [], [], []
    rows = read_manifest(manifest)
    id_counts = Counter(row["audio_id"] for row in rows)
    seen_hashes = {}
    for row in rows:
        audio_id = row["audio_id"]
        try:
            start = validate_entry(row, id_counts)
            path = locate_audio(row, audio_root, download)
            digest = file_hash(path)
            if row["sha256_esperado"] and digest != row["sha256_esperado"].lower():
                raise ValueError("El audio local no coincide con el SHA-256 esperado")
            if digest in seen_hashes:
                raise ValueError(f"Archivo idéntico al ya aceptado como {seen_hashes[digest]}")
            rate, channels, codec = probe(path)
            trace.append({**row, "sha256": digest, "sample_rate_hz": rate,
                          "canales": channels, "codec": codec})
            audio = read_segment(path, start, rate)
            metrics = describe_segment(audio, rate)
            descriptors.append({**row, "inicio_s": start, **metrics})
            seen_hashes[digest] = audio_id
        except (ValueError, OSError, KeyError, OverflowError, subprocess.CalledProcessError) as exc:
            reason = str(exc) if not isinstance(exc, subprocess.CalledProcessError) else "Falló loudnorm"
            issues.append({"audio_id": audio_id, "fase": "ingesta_o_silver", "motivo": reason})

    deltas = comparisons(descriptors, issues)
    write_csv(output / "bronze" / "inventario.csv", TRACE_FIELDS, trace)
    write_csv(output / "silver" / "validacion.csv", ["audio_id", "fase", "motivo"], issues)
    write_csv(output / "gold" / "descriptores.csv", DESCRIPTOR_FIELDS, descriptors)
    write_csv(output / "gold" / "comparaciones.csv", COMPARISON_FIELDS, deltas)
    print(f"{len(descriptors)}/{len(rows)} fragmentos válidos, {len(deltas)} comparaciones, "
          f"{len(issues)} incidencias. Salida: {output}")
    return 0 if descriptors else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifiesto", type=Path, required=True)
    parser.add_argument("--audios", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--descargar", action="store_true", help="Permite descargar las URL autorizadas")
    args = parser.parse_args()
    try:
        if not all(shutil.which(binary) for binary in ("ffmpeg", "ffprobe")):
            raise ValueError("Instala FFmpeg y añade ffmpeg y ffprobe al PATH")
        return run(args.manifiesto, args.audios.resolve(), args.salida, args.descargar)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
