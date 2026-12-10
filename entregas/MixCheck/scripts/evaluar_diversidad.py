"""Compara el perfil publicado y un candidato equilibrado sobre pruebas congeladas."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import joblib

from adquirir_piloto import read_csv
from evaluar_perfil import aggregate, gold_csv_hash, paired_metrics
from perfil_audio import SEED, build_profile, scores, write_json
from perfil_mvp import EVIDENCE, verify_profile
import preparar_datos as datos


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "resultados/diversidad_estudio"
SECOND = ROOT / "resultados/segundo_productor"
RULE = "Por productor, cuatro canciones de ajuste y dos de calibración según SHA-256(2026|tema_id)"


def check_admission(rows, history):
    seen = {row["sha256"] for row in history}
    artists = {row["artista"].strip().casefold() for row in history}
    known_ids = {row["tema_id"] for row in history}
    for row in rows:
        if (row["sha256"] in seen or row["artista"].strip().casefold() in artists or row["tema_id"] in known_ids):
            raise ValueError(f"{row['tema_id']}: productor, identificador o audio ya presente")
        if (row["etapa"] != "publicada" or row["destino"] != "desarrollo" or row["ai_declarada"] != "No"
                or row["licencia"] not in {"CC-BY-4.0", "CC0-1.0"} or float(row["inicio_s"]) != 30
                or "hip-hop" not in row["generos_ficha"].casefold()):
            raise ValueError(f"{row['tema_id']}: procedencia incompatible con el protocolo")
        seen.add(row["sha256"])
        known_ids.add(row["tema_id"])


def new_descriptors(rows):
    descriptors = []
    for row in rows:
        path = ROOT / row["ruta_local"]
        if datos.file_hash(path) != row["sha256"]:
            raise ValueError(f"{row['tema_id']}: huella del audio distinta de la procedencia")
        rate, _, codec = datos.probe(path)
        if codec != "mp3":
            raise ValueError(f"{row['tema_id']}: códec de entrada no válido")
        measures = datos.describe_segment(datos.read_segment(path, 30, rate), rate)
        descriptors.append({**row, **{key: float(value) for key, value in measures.items()}})
    return descriptors


def balanced_additions(rows):
    by_artist = defaultdict(list)
    for row in rows:
        by_artist[row["artista"]].append(row)
    fit, calibration = [], []
    for _, subset in sorted(by_artist.items()):
        if len(subset) < 6:
            continue
        ordered = sorted(subset, key=lambda row: hashlib.sha256(f"{SEED}|{row['tema_id']}".encode()).hexdigest())
        fit.extend(ordered[:4])
        calibration.extend(ordered[4:6])
    return fit, calibration


def evaluate(registry, output, local, use_gold):
    historic = read_csv(EVIDENCE / "particiones.csv")
    external = read_csv(SECOND / "procedencia.csv")
    rows = read_csv(registry)
    if not rows:
        raise ValueError("El registro de nuevas pistas está vacío")
    check_admission(rows, historic + external)
    gold_path = output / "descriptores_nuevos.json"
    if use_gold:
        bundle = json.loads(gold_path.read_text(encoding="utf-8"))
        if bundle["procedencia_sha256"] != gold_csv_hash(registry):
            raise ValueError("La procedencia no coincide con los descriptores congelados")
        additions = bundle["pistas"]
        keys = ("tema_id", "artista", "sha256", "etapa")
        if [tuple(row[k] for k in keys) for row in rows] != [tuple(row[k] for k in keys) for row in additions]:
            raise ValueError("Los descriptores y su procedencia tienen identidades distintas")
    else:
        additions = new_descriptors(rows)
        write_json(gold_path, {"procedencia_sha256": gold_csv_hash(registry), "pistas": additions})
    new_fit, new_cal = balanced_additions(additions)
    if not new_fit:
        raise ValueError("Ningún productor nuevo alcanza seis pistas verificadas")
    corpus = {row["tema_id"]: row for row in read_csv(EVIDENCE / "gold/descriptores_corpus.csv")}
    historic_fit = [corpus[row["tema_id"]] for row in historic if row["particion"] == "ajuste"]
    historic_cal = [corpus[row["tema_id"]] for row in historic if row["particion"] == "calibracion"]
    fit, cal = historic_fit + new_fit, historic_cal + new_cal
    test_paths = [EVIDENCE / "gold/descriptores_evaluacion.csv", SECOND / "gold/descriptores_evaluacion.csv"]
    test = [row for path in test_paths for row in read_csv(path)]
    test_artists = sorted({row["artista"] for row in test})
    if ({row["artista"].casefold() for row in fit + cal} & {artist.casefold() for artist in test_artists}
            or {row["tema_id"] for row in fit + cal} & {row["tema_id"] for row in test}):
        raise ValueError("Fuga de productor o pista entre desarrollo y prueba")
    frozen, _ = verify_profile()
    candidate = build_profile(fit, cal, "diversidad_estudio")
    local.mkdir(parents=True, exist_ok=True)
    fingerprint = hashlib.sha256("|".join((gold_csv_hash(registry), gold_csv_hash(gold_path),
                                           gold_csv_hash(EVIDENCE / "gold/descriptores_corpus.csv"),
                                           gold_csv_hash(Path(__file__)))).encode()).hexdigest()[:16]
    artifact = local / f"diversidad-{fingerprint}.joblib"
    joblib.dump(candidate, artifact)
    predictions = []
    for name, profile in (("vigente", frozen), ("candidato", candidate)):
        base, ml, _ = scores(profile, test)
        for row, b, d in zip(test, base, ml):
            predictions.append({**{k: row[k] for k in ("audio_id", "artista", "tema_id", "tipo")}, "perfil": name,
                                "score_baseline": float(b), "score_ml": float(d),
                                "marca_baseline": bool(b > profile["umbral_baseline"]),
                                "marca_ml": bool(d > profile["umbral_ml"])})
    summary = {}
    for name in ("vigente", "candidato"):
        summary[name] = {method: {"conjunto": aggregate(predictions, name, method),
                                  "por_productor": {artist: aggregate(predictions, name, method, artist) for artist in test_artists}}
                         for method in ("baseline", "ml")}
    _, calibration_distances, _ = scores(candidate, cal)
    result = {"alcance": "Comparación de un candidato sobre prueba congelada ya conocida, sin promoción automática.",
              "candidato": artifact.stem,
              "regla": RULE, "nuevas_reserva": sorted({row["tema_id"] for row in additions}
                                                     - {row["tema_id"] for row in new_fit + new_cal}), "desarrollo": {
                  "ajuste": [{k: row[k] for k in ("tema_id", "artista", "sha256")} for row in fit],
                  "calibracion": [{k: row[k] for k in ("tema_id", "artista", "sha256")} for row in cal]},
              "productores_prueba": test_artists, "pasajes_prueba": len(test),
              "sha256_prueba": {path.relative_to(ROOT).as_posix(): gold_csv_hash(path) for path in test_paths},
              "sha256_procedencia": gold_csv_hash(registry), "sha256_gold_nuevo": gold_csv_hash(gold_path),
              "umbral_modelo": {"vigente": frozen["umbral_ml"], "candidato": candidate["umbral_ml"]},
              "distancias_calibracion_candidato": [{"tema_id": row["tema_id"], "artista": row["artista"], "distancia": float(distance)}
                                                   for row, distance in zip(cal, calibration_distances)],
              "metricas": summary, "comparacion_pareada": paired_metrics(predictions)}
    write_json(output / "metricas.json", result)
    print(f"Candidato: {len(fit)} ajuste, {len(cal)} calibración, {len({r['artista'] for r in fit})} productores.")
    for name, values in summary.items():
        metrics = values["ml"]["conjunto"]
        print(f"{name}: sensibilidad {metrics['sensibilidad_alteraciones']:.3f}, originales marcados {metrics['original']['marcados']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registro", type=Path, default=RESULTS / "procedencia.csv")
    parser.add_argument("--salida", type=Path, default=RESULTS)
    parser.add_argument("--local", type=Path, default=ROOT / "data/privado/diversidad")
    parser.add_argument("--solo-gold", action="store_true", help="Reconstruye sin descargar ni leer audio")
    args = parser.parse_args()
    evaluate(args.registro, args.salida, args.local, args.solo_gold)
