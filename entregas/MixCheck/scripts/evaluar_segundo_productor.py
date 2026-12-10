"""Evalúa un productor externo con el perfil ampliado congelado y agrega la prueba histórica."""

import argparse
from pathlib import Path

import joblib

from adquirir_piloto import read_csv, write_rows
from evaluar_perfil import CRITERION, aggregate, build_test, gold_csv_hash, paired_metrics
from perfil_audio import BASE_FEATURES, scores, write_json
from perfil_mvp import EVIDENCE, prepare


def evaluate(registry, output, local):
    rows = read_csv(registry)
    history = read_csv(EVIDENCE / "particiones.csv")
    artists = {row["artista"] for row in rows}
    themes = {row["tema_id"] for row in rows}
    hashes = {row["sha256"] for row in rows}
    if len(artists) != 1 or len(themes) != len(rows) or len(hashes) != len(rows):
        raise ValueError("Se requiere un solo productor externo con canciones y audios únicos")
    if (artists & {row["artista"] for row in history} or themes & {row["tema_id"] for row in history}
            or hashes & {row["sha256"] for row in history}):
        raise ValueError("El productor, tema o audio ya figura en las particiones históricas")
    if any(row["destino"] != "evaluacion" or row["etapa"] != "publicada"
           or row["licencia"] not in {"CC-BY-4.0", "CC0-1.0"} or float(row["inicio_s"]) != 30
           for row in rows):
        raise ValueError("El registro debe acreditar versiones publicadas, permiso y pasajes de 30–50 s")
    if output.resolve() == EVIDENCE.resolve():
        raise ValueError("El ensayo complementario debe tener su propia salida")
    artifact, manifest = prepare()
    profile = joblib.load(artifact)
    assigned = [{"tema_id": theme, "particion": "prueba"} for theme in sorted(themes)]
    descriptors = build_test(rows, assigned, output, local)
    base, ml, individual = scores(profile, descriptors)
    new = []
    for i, row in enumerate(descriptors):
        new.append({"perfil": "ampliado", "audio_id": row["audio_id"], "tema_id": row["tema_id"],
                    "artista": row["artista"], "tipo": row["tipo"],
                    "score_baseline": float(base[i]), "score_ml": float(ml[i]),
                    "umbral_baseline": profile["umbral_baseline"], "umbral_ml": profile["umbral_ml"],
                    "marca_baseline": int(base[i] > profile["umbral_baseline"]),
                    "marca_ml": int(ml[i] > profile["umbral_ml"]),
                    "metrica_mayor_desviacion": BASE_FEATURES[int(individual[i].argmax())]})

    historical = [row for row in read_csv(EVIDENCE / "predicciones.csv") if row["perfil"] == "ampliado"]
    for row in historical:
        for method in ("baseline", "ml"):
            row[f"score_{method}"] = float(row[f"score_{method}"])
            row[f"marca_{method}"] = int(row[f"marca_{method}"])
    combined = historical + new
    methods = ("baseline", "ml")
    test_artists = sorted({row["artista"] for row in combined})
    metrics = {method: aggregate(combined, "ampliado", method) for method in methods}
    per_artist = {artist: {method: aggregate(combined, "ampliado", method, artist) for method in methods}
                  for artist in test_artists}
    max_increase = max(m["ml"]["original"]["proporcion_marcada"] - m["baseline"]["original"]["proporcion_marcada"]
                       for m in per_artist.values())
    originals = {row["tema_id"]: row for row in combined if row["tipo"] == "original"}
    max_control = max(abs(row[f"score_{method}"] - originals[row["tema_id"]][f"score_{method}"])
                      for row in combined if row["tipo"] == "ganancia_3db" for method in methods)
    improvement = metrics["ml"]["sensibilidad_alteraciones"] - metrics["baseline"]["sensibilidad_alteraciones"]
    checks = {
        "sensibilidad": improvement >= CRITERION["mejora_sensibilidad_min"],
        "marcas_originales": metrics["ml"]["original"]["proporcion_marcada"] <= CRITERION["max_marcas_originales"],
        "marcas_ganancia": metrics["ml"]["ganancia_3db"]["proporcion_marcada"] <= CRITERION["max_marcas_ganancia"],
        "productores": len(test_artists) >= CRITERION["min_productores_prueba"],
        "por_productor": max_increase <= CRITERION["max_aumento_marcas_por_productor"],
        "control_volumen": max_control <= CRITERION["tolerancia_control_puntuacion"],
    }
    write_rows(output / "predicciones.csv", new, list(new[0]))
    paired = paired_metrics(combined)
    write_rows(output / "comparacion_pareada_conjunta.csv", paired, list(paired[0]))
    for name in ("gold/descriptores_evaluacion.csv", "efectos.csv", "predicciones.csv", "comparacion_pareada_conjunta.csv"):
        path = output / name
        path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    write_json(output / "metricas.json", {
        "perfil_version": manifest["version"], "perfil_sha256": manifest["sha256_artefacto"],
        "predicciones_historicas_sha256": gold_csv_hash(EVIDENCE / "predicciones.csv"),
        "registro_nuevo_sha256": gold_csv_hash(registry), "productor_nuevo": next(iter(artists)),
        "nuevas_canciones": len(rows), "productores_prueba": test_artists, "canciones_prueba": len(originals),
        "metricas_conjuntas": metrics, "por_productor": per_artist, "criterio_previo": CRITERION,
        "comprobaciones": checks, "criterio_completo_cumplido": all(checks.values()),
        "mejora_sensibilidad": improvement, "max_aumento_marcas_originales_por_productor": max_increase,
        "max_cambio_puntuacion_ganancia": max_control, "mostrar_ml_en_perfil": profile["metadatos"]["mostrar_ml"],
        "alcance": "Comparabilidad documental y técnica. Las marcas de originales no son etiquetas de defecto.",
    })
    print(f"{len(rows)} canciones nuevas, {len(originals)} en prueba conjunta, criterio completo: {all(checks.values())}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registro", type=Path, default=Path("resultados/segundo_productor/procedencia.csv"))
    parser.add_argument("--salida", type=Path, default=Path("resultados/segundo_productor"))
    parser.add_argument("--local", type=Path, default=Path("data/privado/segundo_productor"))
    args = parser.parse_args()
    evaluate(args.registro, args.salida, args.local)
