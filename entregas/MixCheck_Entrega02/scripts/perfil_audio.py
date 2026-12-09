"""Perfil empírico fijo y un informe para uno o varios pasajes de un solo audio."""

import argparse
import hashlib
import json
import math
import pickle
import subprocess
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from scipy.linalg import helmert
from sklearn.covariance import LedoitWolf
from sklearn.preprocessing import StandardScaler

from adquirir_piloto import read_csv, write_rows, parse_page
from ampliar_corpus import metadata
import preparar_datos as datos

SEED = 2026
NAME = "hip-hop instrumental · versiones publicadas"
BANDS = [f"energia_{name}_pct" for name in datos.BANDS]
DYNAMICS = ["cresta_db", "rango_rms_db"]
BASE_FEATURES = BANDS + DYNAMICS
METRICS = BANDS + ["lufs_i", "true_peak_dbtp"] + DYNAMICS
FEATURES = ["ilr_1", "ilr_2", "ilr_3", *DYNAMICS]
EPSILON_PCT = 0.0001


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def matrix(rows, names):
    values = np.array([[float(r[name]) for name in names] for r in rows])
    if not len(rows) or not np.isfinite(values).all():
        raise ValueError("Variables ausentes o no finitas")
    return values


def features(rows):
    bands = matrix(rows, BANDS)
    if np.any(bands < 0) or not np.allclose(bands.sum(axis=1), 100, atol=0.01):
        raise ValueError("Las seis bandas deben ser no negativas y sumar 100 %")
    # Cuatro partes composicionales -> tres coordenadas ortonormales sin redundancia.
    parts = np.column_stack([bands[:, 0], bands[:, 1], bands[:, 2:4].sum(axis=1), bands[:, 4:6].sum(axis=1)])
    ilr = np.log(np.maximum(parts, EPSILON_PCT)) @ helmert(4, full=False).T
    return np.column_stack([ilr, matrix(rows, DYNAMICS)])


def scores(profile, rows):
    raw = matrix(rows, BASE_FEATURES)
    individual = np.abs((raw - profile["baseline_centro"]) / profile["baseline_escala"])
    model_x = profile["escalado"].transform(features(rows))
    distances = np.sqrt(np.maximum(profile["covarianza"].mahalanobis(model_x), 0))
    return individual.max(axis=1), distances, individual


def build_profile(train, calibration, name, technical=False):
    if any(r.get("etapa") != "publicada" for r in train + calibration):
        raise ValueError("El perfil fijo requiere etapa publicada en ajuste y calibración")
    fit_ids = {r["tema_id"] for r in train}
    cal_ids = {r["tema_id"] for r in calibration}
    if len(train) < 3 or len(calibration) < 2 or len(fit_ids) != len(train) or len(cal_ids) != len(calibration):
        raise ValueError("Se requieren al menos tres canciones únicas de ajuste y dos de calibración")
    if fit_ids & cal_ids or {r["sha256"] for r in train} & {r["sha256"] for r in calibration}:
        raise ValueError("Solapamiento entre ajuste y calibración")
    raw = matrix(train, BASE_FEATURES)
    center = np.median(raw, axis=0)
    scale = np.maximum(1.4826 * np.median(np.abs(raw - center), axis=0), 0.5)
    scaler = StandardScaler().fit(features(train))
    covariance = LedoitWolf().fit(scaler.transform(features(train)))
    profile = {"baseline_centro": center, "baseline_escala": scale,
               "escalado": scaler, "covarianza": covariance}
    base, ml, _ = scores(profile, calibration)
    profile.update(umbral_baseline=max(float(np.quantile(base, 0.90, method="higher")), 1e-6),
                   umbral_ml=max(float(np.quantile(ml, 0.90, method="higher")), 1e-6))
    values = matrix(train, METRICS)
    profile["rangos"] = {key: dict(zip(["p05", "mediana", "p95"], map(float, np.quantile(values[:, i], [0.05, 0.5, 0.95]))))
                         for i, key in enumerate(METRICS)}
    profile["metadatos"] = {
        "id": name, "nombre": NAME, "etapa": "publicada", "grupo": "hip_hop_instrumental",
        "canciones_ajuste": len(train), "productores_ajuste": len({r["artista"] for r in train}),
        "canciones_calibracion": len(calibration), "productores_calibracion": len({r["artista"] for r in calibration}),
        "temas_ajuste": sorted(fit_ids), "temas_calibracion": sorted(cal_ids),
        "hashes_ajuste_calibracion": sorted({r["sha256"] for r in train + calibration}),
        "reparto_ajuste": dict(Counter(r["artista"] for r in train)),
        "reparto_calibracion": dict(Counter(r["artista"] for r in calibration)),
        "predictores_ml": FEATURES, "predictores_baseline": BASE_FEATURES,
        "epsilon_pct": EPSILON_PCT, "semilla": SEED, "cuantil_calibracion": 0.9,
        "regularizacion_ledoit_wolf": float(covariance.shrinkage_),
        "mostrar_ml": False, "validacion": "comprobacion_tecnica" if technical else "pendiente_evaluacion",
        "revision_auditiva": "no_realizada", "interpretacion": "Rangos empíricos del corpus; no son estándares de industria ni notas de calidad.",
    }
    return profile


def save_profile(profile, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(profile, path)
    write_json(path.with_suffix(".json"), {**profile["metadatos"], "rangos": profile["rangos"],
                                         "umbral_baseline": profile["umbral_baseline"], "umbral_ml": profile["umbral_ml"]})


def source_rows():
    sources = []
    current_registry = Path("data/privado/perfil/registro_inicial_actual.csv")
    current = {r["tema_id"]:r for r in read_csv(current_registry)} if current_registry.exists() else {}
    for row in read_csv(Path("data/muestra/piloto/procedencia.csv")):
        if row["tema_id"] in current:
            verified = current[row["tema_id"]]
            if verified["sha256"] != row["sha256"]:
                raise ValueError("La descarga inicial no coincide con los hashes históricos")
            row = {**row, "ficha_sha256":verified["ficha_sha256"], "fecha_consulta_utc":verified["fecha_consulta_utc"]}
        sources.append({**row, "ruta_local": f"data/privado/piloto/{row['archivo']}", "etapa": "publicada",
                        "destino": "desarrollo", "origen": "inicial", "revision_auditiva": "no_realizada",
                        "motivo": "corpus inicial documentado; versión publicada"})
    new = Path("data/muestra/perfil/procedencia_nueva.csv")
    if new.exists():
        sources += [{**row, "origen": "nuevo"} for row in read_csv(new)]
    return sources


def prepare(output, limit=None):
    sources = source_rows()
    if limit:
        sources = sources[:limit]
    rows, seen, ids = [], set(), set()
    for row in sources:
        tema = row["tema_id"]
        if tema in ids or row["sha256"] in seen:
            raise ValueError("Canción duplicada por tema_id o SHA-256")
        path = Path(row["ruta_local"])
        if datos.file_hash(path) != row["sha256"]:
            raise ValueError(f"El original ha cambiado: {tema}")
        # La primera comprobación también relee la licencia y declaración instrumental.
        card_root = Path("data/privado/piloto" if row["origen"] == "inicial" else "data/privado/perfil")
        card = card_root / "fichas" / f"{tema}.html"
        if datos.file_hash(card) != row["ficha_sha256"]:
            raise ValueError(f"Ficha modificada: {tema}")
        page = card.read_text(encoding="utf-8")
        if row["origen"] == "inicial":
            track, _ = parse_page(page)
        else:
            track, _, _ = metadata(page)
        if track["title"] != row["titulo"] or track["artistName"] != row["artista"]:
            raise ValueError("Procedencia no corresponde a la ficha")
        rate, _, _ = datos.probe(path)
        measures = datos.describe_segment(datos.read_segment(path, float(row["inicio_s"]), rate), rate)
        rows.append({**{k: row[k] for k in ["tema_id", "artista", "titulo", "ruta_local", "sha256", "inicio_s", "etapa", "destino", "origen", "licencia", "url_origen"]},
                     "audio_id": tema, "seccion": "pasaje_instrumental_activo", "revision_auditiva": "no_realizada", **measures})
        seen.add(row["sha256"])
        ids.add(tema)
        print(f"Gold original: {tema}", flush=True)
    output.mkdir(parents=True, exist_ok=True)
    inventory_fields = ["tema_id", "artista", "titulo", "url_origen", "licencia", "licencia_url", "fecha_consulta_utc",
                        "sha256", "etapa", "origen", "destino", "revision_auditiva", "motivo"]
    write_rows(output / "inventario_corpus.csv", [{k:r.get(k, "") for k in inventory_fields} for r in sources], inventory_fields)
    write_rows(output / "descriptores_corpus.csv", rows, list(rows[0]))
    write_json(output / "corpus.json", {"canciones": len(rows), "productores": len({r['artista'] for r in rows}),
                                       "por_productor": dict(Counter(r["artista"] for r in rows)),
                                       "canciones_iniciales": sum(r["origen"] == "inicial" for r in rows),
                                       "canciones_nuevas": sum(r["origen"] == "nuevo" for r in rows),
                                       "revision_auditiva": "no_realizada"})
    return rows


def profile_view(profile):
    if profile is None:
        return {"nombre": NAME, "etapa": "publicada", "canciones_ajuste": 0, "productores_ajuste": 0,
                "estado": "no_disponible"}
    meta = profile["metadatos"]
    return {k:meta[k] for k in ["id", "nombre", "etapa", "grupo", "canciones_ajuste", "productores_ajuste",
                               "canciones_calibracion", "productores_calibracion", "mostrar_ml", "validacion", "interpretacion"]}


def load_profile(path):
    if not path.is_file():
        return None, "No existe el artefacto del perfil"
    try:
        profile = joblib.load(path)
        profile_view(profile)
        for key in ["escalado", "covarianza", "baseline_centro", "baseline_escala", "rangos", "umbral_baseline", "umbral_ml"]:
            if key not in profile:
                raise ValueError(f"El artefacto no contiene {key}")
        if profile["metadatos"]["etapa"] != "publicada" or profile["metadatos"]["grupo"] != "hip_hop_instrumental":
            raise ValueError("Artefacto de otro perfil")
        return profile, None
    except (OSError, ValueError, KeyError, TypeError, EOFError, AttributeError, pickle.UnpicklingError) as exc:
        return None, f"Perfil no utilizable: {exc}"


def analyze(audio, passages, profile, stage="publicada", group="hip_hop_instrumental", experimental=False):
    if not passages or len({name for name, _ in passages}) != len(passages) or any(not name.strip() for name, _ in passages):
        raise ValueError("Los pasajes deben tener nombres no vacíos y únicos")
    report = {"schema_version": 2, "archivo": audio.name, "sha256": None,
              "etapa_declarada": stage, "grupo_declarado": group, "perfil": profile_view(profile),
              "modo": "experimental" if experimental else "descriptivo", "pasajes": [], "orden_escucha_sugerido": None}
    try:
        report["sha256"] = datos.file_hash(audio)
        rate, channels, codec = datos.probe(audio)
        report.update(sample_rate_hz=rate, canales=channels, codec=codec)
        audio_error = None
    except (ValueError, OSError) as exc:
        audio_error = str(exc)
    for name, start in passages:
        item = {"pasaje_id": hashlib.sha256(f"{report['sha256']}|{name}|{start}".encode()).hexdigest()[:16],
                "nombre": name, "inicio_s": start if math.isfinite(start) else None, "duracion_s": 20,
                "fin_s": start + 20 if math.isfinite(start) else None,
                "estado": "audio_invalido", "motivo": None, "metricas": {}, "diferencias": {},
                "baseline": None, "puntuacion_ml": None, "marca_ml": None, "metricas_a_escuchar": []}
        report["pasajes"].append(item)
        try:
            if audio_error:
                raise ValueError(audio_error)
            if not math.isfinite(start) or start < 0:
                raise ValueError("inicio_s debe ser finito y no negativo")
            measures = datos.describe_segment(datos.read_segment(audio, start, rate), rate)
            item["metricas"] = {k: float(v) for k,v in measures.items()}
            if profile is None:
                item.update(estado="sin_perfil_disponible", motivo="Mediciones disponibles; falta un perfil ajustado.")
                continue
            if stage != "publicada" or group != "hip_hop_instrumental":
                item.update(estado="sin_perfil_comparable", motivo="El perfil corresponde a hip-hop instrumental publicado; se conservan las mediciones.")
                continue
            item["diferencias"] = {key: {"mediana_perfil": profile["rangos"][key]["mediana"],
                                         "p05_perfil": profile["rangos"][key]["p05"], "p95_perfil": profile["rangos"][key]["p95"],
                                         "delta": float(measures[key]) - profile["rangos"][key]["mediana"],
                                         "unidad_delta": "pp" if key in BANDS else "LU" if key == "lufs_i" else "dB"}
                                    for key in METRICS}
            base, ml, individual = scores(profile, [measures])
            item.update(estado="comparacion_valida", baseline={"desviacion_maxima": float(base[0]),
                        "umbral_calibrado": profile["umbral_baseline"], "marca_empirica": bool(base[0] > profile["umbral_baseline"])})
            item["metricas_a_escuchar"] = [BASE_FEATURES[i] for i in np.argsort(-individual[0])[:3]]
            if report["sha256"] in profile["metadatos"]["hashes_ajuste_calibracion"]:
                item.update(estado="audio_del_ajuste", motivo="Audio presente en ajuste o calibración; comparación descriptiva sin inferencia independiente.")
                continue
            if experimental or profile["metadatos"]["mostrar_ml"]:
                item.update(puntuacion_ml=float(ml[0]), marca_ml=bool(ml[0] > profile["umbral_ml"]))
        except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
            # Un fallo de comparación no debe borrar una medición ya válida.
            item.update(estado="sin_perfil_disponible" if item["metricas"] else "audio_invalido", motivo=str(exc),
                        diferencias={}, baseline=None, puntuacion_ml=None, marca_ml=None, metricas_a_escuchar=[])
    scored = [p for p in report["pasajes"] if p["puntuacion_ml"] is not None]
    if scored:
        report["orden_escucha_sugerido"] = [p["pasaje_id"] for p in sorted(scored, key=lambda p:p["puntuacion_ml"], reverse=True)]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=["preparar", "comprobar", "analizar"])
    parser.add_argument("--gold", type=Path, default=Path("resultados/ampliacion03/gold"))
    parser.add_argument("--perfil", type=Path, default=Path("data/privado/perfil/ampliado.joblib"))
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--pasaje", action="append", default=[])
    parser.add_argument("--etapa", default="publicada")
    parser.add_argument("--grupo", default="hip_hop_instrumental")
    parser.add_argument("--experimental", action="store_true")
    parser.add_argument("--salida", type=Path, default=Path("data/privado/perfil/informe.json"))
    args = parser.parse_args()
    try:
        if args.accion == "preparar":
            prepare(args.gold)
        elif args.accion == "comprobar":
            rows = prepare(Path("data/privado/perfil/primera_comprobacion"), limit=5)
            profile = build_profile(rows[:3], rows[3:], "tecnico_5_canciones", technical=True)
            save_profile(profile, Path("data/privado/perfil/tecnico.joblib"))
            target = Path("data/privado/piloto/originales/F019.mp3")
            write_json(args.salida, analyze(target, [("Pasaje A",30),("Pasaje B",60)], profile))
        else:
            if not args.audio or not args.pasaje:
                parser.error("analizar requiere --audio y al menos un --pasaje Nombre:inicio")
            passages = [(name, float(start)) for name,start in (v.rsplit(":",1) for v in args.pasaje)]
            profile, reason = load_profile(args.perfil)
            report = analyze(args.audio, passages, profile, args.etapa, args.grupo, args.experimental)
            if reason:
                report["perfil"]["motivo_no_disponible"] = reason
            write_json(args.salida, report)
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
