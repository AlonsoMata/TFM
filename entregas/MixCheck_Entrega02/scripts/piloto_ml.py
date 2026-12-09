"""Genera variantes, reutiliza Gold, evalúa por canción y produce la salida del MVP."""

import argparse
import json
import math
import platform
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import scipy
import sklearn
from scipy.io import wavfile
from scipy.signal import lfilter, lfilter_zi, resample_poly
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import preparar_datos as datos
from adquirir_piloto import read_csv, write_rows

SEED = 2026
FEATURES = ["delta_energia_grave_pp", "delta_energia_subgrave_pp", "delta_energia_medio_bajo_pp"]
THRESHOLDS = [-30, -20, -10, 0, 5, 10, 15, 20, 30, 50, 101]
CS = [0.1, 1.0, 10.0]
CONTEXT = {"grupo": "hip_hop_instrumental", "etapa": "publicada", "seccion": "pasaje_instrumental_activo"}
LABEL = "refuerzo_graves_aplicado"
MEANING = "Comparación descriptiva para escuchar. El detector experimental no ha demostrado utilidad para priorizar alertas ni acredita exceso de graves percibido."


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def unique_by(rows, key):
    values = [row[key] for row in rows]
    if any(not value for value in values) or len(values) != len(set(values)):
        raise ValueError(f"{key} vacío o duplicado")
    return dict(zip(values, rows))


def bass_boost(audio, gain, rate=48_000):
    """Biquad peaking de RBJ: +gain dB, centro 120 Hz, Q=0.7, en ambos canales."""
    amplitude = 10 ** (gain / 40)
    omega = 2 * np.pi * 120 / rate
    alpha = np.sin(omega) / (2 * 0.7)
    b = np.array([1 + alpha * amplitude, -2 * np.cos(omega), 1 - alpha * amplitude])
    a = np.array([1 + alpha / amplitude, -2 * np.cos(omega), 1 - alpha / amplitude])
    b, a = b / a[0], a / a[0]
    state = lfilter_zi(b, a)[:, None] * audio[0][None, :]
    return lfilter(b, a, audio, axis=0, zi=state)[0]


def make_family(audio):
    versions = [("original", 0, 0.0, audio),
                ("volumen", 0, 0.0, audio * 10 ** (3 / 20))]
    versions += [(f"refuerzo_{gain:g}", 1, gain, bass_boost(audio, gain)) for gain in (1.5, 3.0, 6.0)]
    peak = max(float(np.max(np.abs(version[3]))) for version in versions)
    if not math.isfinite(peak) or peak <= 0:
        raise ValueError("Familia sin amplitud finita")
    # Una sola ganancia para TODA la familia, calculada antes de exportar.
    # -6 dBFS de pico de muestra deja margen adicional para picos entre muestras.
    scale = 10 ** (-6 / 20) / peak
    return [(kind, label, gain, (signal * scale).astype(np.float32))
            for kind, label, gain, signal in versions], 20 * math.log10(scale)


def generate(registry, root):
    sources = read_csv(registry)
    unique_by(sources, "tema_id")
    if len({row["sha256"] for row in sources}) != len(sources):
        raise ValueError("Canciones duplicadas por hash")
    if not any(row["rol"] == "referencia" for row in sources):
        raise ValueError("Falta un banco de referencias")
    manifest, labels = [], []
    for row in sources:
        tema = row["tema_id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", tema):
            raise ValueError("tema_id no válido para ruta local")
        if row["licencia"] != "CC-BY-4.0" or row["seccion"] != CONTEXT["seccion"]:
            raise ValueError(f"Licencia o sección incompatible: {tema}")
        source = (root / row["archivo"]).resolve()
        if not source.is_relative_to(root.resolve()) or datos.file_hash(source) != row["sha256"]:
            raise ValueError(f"Ruta o hash del original incorrecto: {tema}")
        rate, _, _ = datos.probe(source)
        audio = datos.read_segment(source, float(row["inicio_s"]), rate)
        divisor = math.gcd(rate, 48_000)
        audio = resample_poly(audio, 48_000 // divisor, rate // divisor, axis=0).astype(np.float64)
        if row["rol"] == "referencia":
            scale = 10 ** (-6 / 20) / np.max(np.abs(audio))
            family = [("referencia", None, 0.0, (audio * scale).astype(np.float32))]
            shared_gain = 20 * math.log10(scale)
        else:
            family, shared_gain = make_family(audio)
        for kind, label, eq_gain, signal in family:
            audio_id = f"{tema}_{kind.replace('.', 'p')}"
            relative = f"wav/{audio_id}.wav"
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            wavfile.write(path, 48_000, signal)
            digest = datos.file_hash(path)
            manifest.append({
                "audio_id": audio_id, "tema_id": tema, "version": kind, "rol": row["rol"],
                **CONTEXT, "inicio_s": 0, "archivo": relative, "fuente": row["url_origen"],
                "permiso": row["licencia"], "url": "", "sha256_esperado": digest,
            })
            if label is not None:
                labels.append({
                    "audio_id": audio_id, "tema_id": tema, "artista": row["artista"], LABEL: label,
                    "tipo_transformacion": "refuerzo" if label else kind,
                    "ganancia_eq_db": eq_gain, "frecuencia_hz": 120 if label else 0,
                    "q": 0.7 if label else 0, "ganancia_volumen_db": 3 if kind == "volumen" else 0,
                    "ganancia_comun_db": shared_gain, "inicio_original_s": row["inicio_s"],
                    "sha256_original": row["sha256"], "sha256_variante": digest,
                })
        print(f"Variantes exportadas: {tema}", flush=True)
    write_rows(root / "manifiesto.csv", manifest, datos.REQUIRED + datos.OPTIONAL)
    if not labels:
        raise ValueError("No hay canciones objetivo")
    write_rows(root / "variantes.csv", labels, list(labels[0]))
    code = datos.run(root / "manifiesto.csv", root.resolve(), root / "preparado", False)
    if code:
        raise ValueError("Falló la preparación de Gold")
    _, audit = load_dataset(root, registry)
    write_json(root / "auditoria_preparacion.json", audit)
    return audit


def load_dataset(root, registry):
    provenance = unique_by(read_csv(registry), "tema_id")
    meta = unique_by(read_csv(root / "variantes.csv"), "audio_id")
    gold = unique_by(read_csv(root / "preparado/gold/comparaciones.csv"), "audio_id")
    descriptors = unique_by(read_csv(root / "preparado/gold/descriptores.csv"), "audio_id")
    manifest = unique_by(read_csv(root / "manifiesto.csv"), "audio_id")
    issues = read_csv(root / "preparado/silver/validacion.csv")
    if issues or set(meta) != set(gold) or set(manifest) != set(descriptors):
        raise ValueError("Incidencias, comparaciones perdidas o correspondencia incompleta de IDs")
    hashes = [row["sha256_esperado"] for row in manifest.values()]
    if len(set(hashes)) != len(hashes):
        raise ValueError("Variantes idénticas por hash")
    ref_rows = [row for row in manifest.values() if row["rol"] == "referencia"]
    ref_ids = {row["audio_id"] for row in ref_rows}
    ref_themes = {row["tema_id"] for row in ref_rows}
    target_themes = {row["tema_id"] for row in meta.values()}
    if ref_themes & target_themes:
        raise ValueError("Solapamiento entre objetivos y banco de referencias")
    for audio_id, desc in descriptors.items():
        if float(desc["true_peak_dbtp"]) > -1 or float(desc["muestras_cerca_fs_pct"]) != 0:
            raise ValueError(f"Margen de pico insuficiente: {audio_id}")
    dataset, effects = [], []
    for audio_id, metadata in meta.items():
        comparison, entry = gold[audio_id], manifest[audio_id]
        tema = metadata["tema_id"]
        if any(row["tema_id"] != tema for row in (comparison, entry, descriptors[audio_id])):
            raise ValueError("La unión no conserva tema_id")
        if metadata["artista"] != provenance[tema]["artista"]:
            raise ValueError("Artista inconsistente con procedencia")
        if (metadata["sha256_variante"] != entry["sha256_esperado"]
                or metadata["sha256_original"] != provenance[tema]["sha256"]):
            raise ValueError("Los hashes de las etiquetas no corresponden al manifiesto y procedencia")
        if set(comparison["referencia_ids"].split("|")) != ref_ids or int(comparison["n_referencias"]) != len(ref_ids):
            raise ValueError("Banco de referencias desigual o incompleto")
        if any(comparison[key] != value for key, value in CONTEXT.items()):
            raise ValueError("Contexto incompatible")
        label = int(metadata[LABEL])
        if (metadata["tipo_transformacion"] not in {"original", "volumen", "refuerzo"}
                or label not in (0, 1) or label != int(metadata["tipo_transformacion"] == "refuerzo")
                or not math.isfinite(float(metadata["ganancia_eq_db"]))
                or bool(label) != (float(metadata["ganancia_eq_db"]) > 0)):
            raise ValueError("Etiqueta inconsistente con transformación")
        values = [float(comparison[name]) for name in FEATURES]
        if not np.isfinite(values).all():
            raise ValueError("Predictores ausentes o no finitos")
        original = descriptors[f"{tema}_original"]
        energy_change = float(descriptors[audio_id]["energia_grave_pct"]) - float(original["energia_grave_pct"])
        if label and energy_change <= 0.05:
            raise ValueError(f"Refuerzo sin efecto medible en 60–250 Hz: {audio_id}")
        if not label and abs(energy_change) > 0.0001:
            raise ValueError(f"El control cambia el reparto espectral: {audio_id}")
        effects.append({"audio_id": audio_id, "tema_id": tema,
                        "ganancia_eq_db": metadata["ganancia_eq_db"], "cambio_grave_pp": energy_change})
        dataset.append({**comparison, **metadata,
                        "energia_grave_original_pct": original["energia_grave_pct"]})
    for tema in target_themes:
        changes = sorted((float(row["ganancia_eq_db"]), row["cambio_grave_pp"])
                         for row in effects if row["tema_id"] == tema and float(row["ganancia_eq_db"]) > 0)
        if any(b[1] <= a[1] for a, b in zip(changes, changes[1:])):
            raise ValueError("Las intensidades no producen cambios crecientes")
    write_rows(root / "efectos.csv", effects, list(effects[0]))
    return dataset, {
        "canciones_objetivo": len(target_themes), "canciones_referencia": len(ref_themes),
        "fragmentos_objetivo": len(meta), "fragmentos_referencia": len(ref_ids),
        "clases": dict(Counter(row[LABEL] for row in meta.values())),
        "solapamiento_temas_banco_objetivos": [], "comparaciones_perdidas": 0,
        "duplicados_hash": 0, "predictores_no_finitos": 0, "incidencias_silver": 0,
        "min_cambio_refuerzo_grave_pp": min(row["cambio_grave_pp"] for row in effects if float(row["ganancia_eq_db"]) > 0),
        "max_cambio_control_absoluto_pp": max(abs(row["cambio_grave_pp"]) for row in effects if float(row["ganancia_eq_db"]) == 0),
        "max_true_peak_dbtp": max(float(row["true_peak_dbtp"]) for row in descriptors.values()),
        "contexto": CONTEXT,
    }


def logistic(c):
    return Pipeline([("escalado", StandardScaler()),
                     ("modelo", LogisticRegression(C=c, l1_ratio=0, solver="lbfgs",
                                                   max_iter=2000, random_state=SEED))])


def folds_for(x, y, groups, count=5):
    n = min(count, len(set(groups)))
    if n < 2:
        raise ValueError("Se necesitan al menos dos canciones independientes para validación interna")
    folds = list(StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=SEED).split(x, y, groups))
    for train, valid in folds:
        if set(groups[train]) & set(groups[valid]) or len(set(y[train])) != 2 or len(set(y[valid])) != 2:
            raise ValueError("Fold con fuga entre canciones o sin ambas clases")
    return folds


def tune(x, y, groups, context):
    folds = folds_for(x, y, groups)
    trials = []
    for name, candidates in [("baseline", THRESHOLDS), ("logistica", CS)]:
        for parameter in candidates:
            scores = []
            for fold, (train, valid) in enumerate(folds):
                if name == "baseline":
                    pred = (x[valid, 0] > parameter).astype(int)
                else:
                    pred = logistic(parameter).fit(x[train], y[train]).predict(x[valid])
                score = float(f1_score(y[valid], pred, zero_division=0))
                scores.append(score)
                trials.append({"contexto": context, "modelo": name, "parametro": parameter,
                               "fold": fold, "f1": score})
            # Se elige después, sobre medias de las mismas particiones.
    summaries = {}
    for name, candidates in [("baseline", THRESHOLDS), ("logistica", CS)]:
        options = []
        for value in candidates:
            scores = [row["f1"] for row in trials if row["modelo"] == name and row["parametro"] == value]
            options.append({"parametro": value, "f1_media": float(np.mean(scores)), "f1_folds": scores})
        summaries[name] = max(options, key=lambda row: (row["f1_media"], row["parametro"] if name == "baseline" else -row["parametro"]))
    gain = summaries["logistica"]["f1_media"] - summaries["baseline"]["f1_media"]
    wins = sum(a > b for a, b in zip(summaries["logistica"]["f1_folds"], summaries["baseline"]["f1_folds"]))
    chosen = "logistica" if gain >= 0.03 and wins >= math.ceil(0.6 * len(folds)) else "baseline"
    return {"elegido": chosen, "mejora_f1_cv": gain, "folds_mejora": wins,
            "baseline": summaries["baseline"], "logistica": summaries["logistica"]}, trials, [
        {"contexto": context, "fold": fold, "train_tema_ids": sorted(set(groups[train])),
         "valid_tema_ids": sorted(set(groups[valid]))} for fold, (train, valid) in enumerate(folds)]


def metrics(y, pred):
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"f1": float(f1_score(y, pred, zero_division=0)),
            "precision": float(precision_score(y, pred, zero_division=0)),
            "recall": float(recall_score(y, pred, zero_division=0)),
            "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
            "matriz_confusion": [[int(tn), int(fp)], [int(fn), int(tp)]]}


def interval_by_song(y, pred, groups):
    rng = np.random.default_rng(SEED)
    themes = np.unique(groups)
    scores = []
    for _ in range(500):
        indices = np.concatenate([np.flatnonzero(groups == tema) for tema in rng.choice(themes, len(themes), replace=True)])
        scores.append(f1_score(y[indices], pred[indices], zero_division=0))
    return [float(v) for v in np.percentile(scores, [2.5, 97.5])]


def prediction_block(x, y, train, test, selection):
    model = logistic(selection["logistica"]["parametro"]).fit(x[train], y[train])
    baseline = (x[test, 0] > selection["baseline"]["parametro"]).astype(int)
    probabilities = model.predict_proba(x[test])[:, 1]
    return baseline, (probabilities >= 0.5).astype(int), probabilities, model


def product_output(descriptor, comparison, artifact, pipeline=None):
    output = {"schema_version": 1, "audio_id": descriptor["audio_id"],
              "tema_id": descriptor["tema_id"], "estado_revision_graves": "sin_referencias_comparables",
              "delta_energia_grave_pp": None, "n_referencias": 0,
              "enfoque": artifact["elegido"], "puntuacion_refuerzo_experimental": None,
              "prediccion_refuerzo_experimental": None, "alerta_prioritaria": False,
              "significado": "Añade referencias de otros temas con el mismo grupo, etapa y sección para poder comparar."}
    if comparison is None:
        return output
    if any(descriptor[key] != comparison[key] for key in ["audio_id", "tema_id", *CONTEXT]):
        raise ValueError("La comparación no corresponde al fragmento solicitado")
    if any(comparison.get(key) != value for key, value in CONTEXT.items()):
        output.update(estado_revision_graves="fuera_de_alcance",
                      significado="El experimento solo se evaluó con hip-hop instrumental publicado y pasajes activos.")
        return output
    count = int(comparison["n_referencias"])
    ref_ids = comparison["referencia_ids"].split("|")
    if count < 1 or len(ref_ids) != count or len(set(ref_ids)) != count:
        raise ValueError("Referencias inconsistentes")
    values = np.array([[float(comparison[name]) for name in FEATURES]])
    if not np.isfinite(values).all():
        raise ValueError("Predictores no finitos en inferencia")
    score = None
    if artifact["elegido"] == "baseline":
        prediction = bool(values[0, 0] > artifact["umbral_pp"])
    else:
        if pipeline is None:
            raise ValueError("Falta el Pipeline ajustado")
        score = float(pipeline.predict_proba(values)[0, 1])
        prediction = score >= 0.5
    output.update(estado_revision_graves="comparacion_descriptiva",
                  delta_energia_grave_pp=float(values[0, 0]), n_referencias=count,
                  prediccion_refuerzo_experimental=int(prediction),
                  puntuacion_refuerzo_experimental=score, significado=MEANING)
    return output


def evaluate(root, registry, output, test_artist="JMHBM"):
    rows, audit = load_dataset(root, registry)
    x = np.array([[float(row[name]) for name in FEATURES] for row in rows])
    y = np.array([int(row[LABEL]) for row in rows])
    groups = np.array([row["tema_id"] for row in rows])
    artists = np.array([row["artista"] for row in rows])
    train = np.flatnonzero(artists != test_artist)
    test = np.flatnonzero(artists == test_artist)
    fixed = len(set(groups[train])) >= 8 and len(set(groups[test])) >= 5
    if not fixed and len(set(groups)) < 6:
        raise ValueError("Menos de seis canciones objetivo: no se publicarán métricas de ML")
    output.mkdir(parents=True, exist_ok=True)
    protocol = {
        "semilla": SEED, "test_artista_solicitado": test_artist,
        "estrategia": "test_artista_reservado" if fixed else "cv_agrupada_anidada",
        "predictores": FEATURES, "umbrales_baseline_pp": THRESHOLDS, "C_logistica": CS,
        "regla_seleccion": "Logística solo si mejora F1 media interna >=0.03 y gana en >=60% de folds; si no, baseline.",
        "criterio_antes_test": True, "umbral_probabilidad_logistica": 0.5,
        "hash_comparaciones": datos.file_hash(root / "preparado/gold/comparaciones.csv"),
        "hash_variantes": datos.file_hash(root / "variantes.csv"),
        "comparabilidad": "Selección documental por estilo y carácter instrumental; sin escucha auditiva realizada.",
    }
    # Se escribe ANTES del ajuste y de cualquier predicción de prueba.
    write_json(output / "protocolo.json", protocol)
    folds_saved, trials, predictions, selections = [], [], [], []
    assignments = []
    if fixed:
        if set(groups[train]) & set(groups[test]) or set(artists[train]) & set(artists[test]):
            raise ValueError("Solapamiento de canciones o artistas entre train y test")
        selection, trial, saved = tune(x[train], y[train], groups[train], "train")
        selections.append(selection)
        trials.extend(trial)
        folds_saved.extend(saved)
        write_json(output / "seleccion_antes_test.json", selection)
        blocks = [(0, train, test, selection)]
        for i, row in enumerate(rows):
            assignments.append({"audio_id": row["audio_id"], "tema_id": row["tema_id"],
                                "artista": row["artista"], "particion": "train" if i in set(train) else "test"})
    else:
        blocks = []
        for fold, (outer_train, outer_test) in enumerate(folds_for(x, y, groups)):
            selection, trial, saved = tune(x[outer_train], y[outer_train], groups[outer_train], f"externo_{fold}")
            blocks.append((fold, outer_train, outer_test, selection))
            selections.append(selection)
            trials.extend(trial)
            folds_saved.extend(saved)
            for i in outer_test:
                assignments.append({"audio_id": rows[i]["audio_id"], "tema_id": rows[i]["tema_id"],
                                    "artista": rows[i]["artista"], "particion": f"oof_{fold}"})
    provenance = read_csv(registry)
    ref_sources = [row for row in provenance if row["rol"] == "referencia"]
    for row in ref_sources:
        assignments.append({"audio_id": f"{row['tema_id']}_referencia", "tema_id": row["tema_id"],
                            "artista": row["artista"], "particion": "banco_referencias"})
    ref_themes = {row["tema_id"] for row in ref_sources}
    if ref_themes & set(groups):
        raise ValueError("Canción del banco presente entre los objetivos")
    partition_by_theme = {}
    for row in assignments:
        partition_by_theme.setdefault(row["tema_id"], set()).add(row["particion"])
    if any(len(partitions) != 1 for partitions in partition_by_theme.values()):
        raise ValueError("Una canción aparece en varias particiones")
    write_rows(output / "particiones.csv", assignments, list(assignments[0]))
    write_json(output / "folds.json", folds_saved)
    write_rows(output / "busqueda_cv.csv", trials, list(trials[0]))
    for fold, train_idx, test_idx, selection in blocks:
        base, ml, scores, fitted = prediction_block(x, y, train_idx, test_idx, selection)
        high_bass_cut = float(np.percentile([float(rows[i]["energia_grave_original_pct"])
                                           for i in train_idx if rows[i]["tipo_transformacion"] == "original"], 75))
        for j, i in enumerate(test_idx):
            row = rows[i]
            predictions.append({
                "audio_id": row["audio_id"], "tema_id": row["tema_id"], "artista": row["artista"],
                "fold": fold, LABEL: int(y[i]), "tipo_transformacion": row["tipo_transformacion"],
                "ganancia_eq_db": row["ganancia_eq_db"],
                "delta_energia_grave_pp": float(x[i, 0]),
                "energia_grave_original_pct": float(row["energia_grave_original_pct"]),
                "grave_original_alto_segun_train": int(float(row["energia_grave_original_pct"]) >= high_bass_cut),
                "pred_baseline": int(base[j]), "pred_logistica": int(ml[j]),
                "puntuacion_logistica": float(scores[j]), "seleccion_fold": selection["elegido"],
                "pred_seleccion": int(ml[j] if selection["elegido"] == "logistica" else base[j]),
            })
    if not fixed:
        # Artefacto de uso: se ajusta con todo el corpus tras cerrar las predicciones OOF.
        # Su rendimiento se informa mediante pred_seleccion de la validación anidada.
        selection, _, _ = tune(x, y, groups, "ajuste_final")
        fitted = logistic(selection["logistica"]["parametro"]).fit(x, y)
    chosen = selection["elegido"]
    artifact = {"schema_version": 1, "elegido": chosen, "predictores": FEATURES,
                "umbral_pp": selection["baseline"]["parametro"],
                "C": selection["logistica"]["parametro"], "semilla": SEED,
                "significado": MEANING, "contexto": CONTEXT, "alertas_mvp_habilitadas": False}
    joblib.dump({"contrato": artifact, "pipeline": fitted}, root / "modelo.joblib")
    write_json(output / "modelo.json", artifact)
    write_rows(output / "predicciones_evaluacion.csv", predictions, list(predictions[0]))
    true = np.array([row[LABEL] for row in predictions])
    eval_groups = np.array([row["tema_id"] for row in predictions])
    report = {}
    for name in ["baseline", "logistica", "seleccion"]:
        pred = np.array([row[f"pred_{name}"] for row in predictions])
        report[name] = {**metrics(true, pred), "f1_ic95_bootstrap_canciones": interval_by_song(true, pred, eval_groups)}
    # Diagnóstico de la métrica: F1 puede ser alto aunque no se discrimine.
    report["siempre_refuerzo"] = metrics(true, np.ones_like(true))
    write_json(output / "metricas.json", {"estrategia": protocol["estrategia"], "modelos": report})
    write_rows(output / "matrices_confusion.csv", [
        {"modelo": name, **{key: values[key] for key in ["tn", "fp", "fn", "tp"]}}
        for name, values in report.items()], ["modelo", "tn", "fp", "fn", "tp"])
    errors, breakdown = [], []
    for name in ["baseline", "logistica"]:
        for kind in sorted({row["tipo_transformacion"] for row in predictions}):
            subset = [row for row in predictions if row["tipo_transformacion"] == kind]
            breakdown.append({"modelo": name, "tipo": kind, "fragmentos": len(subset),
                              **{key: value for key, value in metrics(
                                  [row[LABEL] for row in subset], [row[f"pred_{name}"] for row in subset]).items()
                                 if key != "matriz_confusion"}})
        for row in predictions:
            if row[f"pred_{name}"] != row[LABEL]:
                errors.append({"modelo": name, "error": "FP" if row[f"pred_{name}"] else "FN", **row})
    write_rows(output / "errores.csv", errors, ["modelo", "error", *predictions[0]])
    write_rows(output / "metricas_por_transformacion.csv", breakdown, list(breakdown[0]))
    audit.update({
        "estrategia": protocol["estrategia"], "canciones_evaluadas": len(set(eval_groups)),
        "fragmentos_evaluados": len(predictions), "clases_evaluacion": dict(Counter(map(int, true))),
        "canciones_train": len(set(groups[train])) if fixed else None,
        "fragmentos_train": len(train) if fixed else None,
        "clases_train": dict(Counter(map(int, y[train]))) if fixed else None,
        "artistas_train": sorted(set(artists[train])) if fixed else None,
        "artistas_test": sorted(set(artists[test])) if fixed else None,
        "artistas_banco": sorted({row["artista"] for row in ref_sources}),
        "solapamiento_artistas_train_test": sorted(set(artists[train]) & set(artists[test])) if fixed else None,
        "solapamiento_artistas_test_banco": sorted(set(artists[test]) & {row["artista"] for row in ref_sources}) if fixed else None,
        "solapamiento_artistas_train_banco": sorted(set(artists[train]) & {row["artista"] for row in ref_sources}) if fixed else None,
        "solapamiento_temas_train_test": [], "escuchas_realizadas": 0,
        "versiones": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                      "scikit_learn": sklearn.__version__, "ffmpeg": subprocess.run(
                          ["ffmpeg", "-version"], capture_output=True, text=True, check=True).stdout.splitlines()[0]},
    })
    write_json(output / "auditoria.json", audit)
    (output / "gold").mkdir(exist_ok=True)
    for name in ["comparaciones.csv", "descriptores.csv"]:
        shutil.copyfile(root / "preparado/gold" / name, output / "gold" / name)
    shutil.copyfile(root / "efectos.csv", output / "efectos.csv")
    # Ejemplos tomados de una predicción real, sin inventar sus cifras.
    first = predictions[0]["audio_id"]
    descriptor = next(row for row in read_csv(root / "preparado/gold/descriptores.csv") if row["audio_id"] == first)
    comparison = next(row for row in rows if row["audio_id"] == first)
    write_json(output / "ejemplo_producto.json", product_output(descriptor, comparison, artifact, fitted))
    write_json(output / "ejemplo_sin_referencias.json", product_output(descriptor, None, artifact, fitted))
    print(json.dumps({"seleccion": artifact, "resultados": report, "auditoria": audit}, ensure_ascii=False, indent=2))


def predict(descriptors, comparisons, audio_id, artifact_path, output):
    desc = unique_by(read_csv(descriptors), "audio_id")
    comp = unique_by(read_csv(comparisons), "audio_id")
    if audio_id not in desc or desc[audio_id]["rol"] != "objetivo":
        raise ValueError("El objetivo no tiene un fragmento válido en descriptores.csv")
    bundle = joblib.load(artifact_path)
    result = product_output(desc[audio_id], comp.get(audio_id), bundle["contrato"], bundle["pipeline"])
    write_json(output, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=["generar", "evaluar", "predecir"])
    parser.add_argument("--raiz", type=Path, default=Path("data/privado/piloto"))
    parser.add_argument("--registro", type=Path, default=Path("data/muestra/piloto/procedencia.csv"))
    parser.add_argument("--resultados", type=Path, default=Path("resultados/entrega03"))
    parser.add_argument("--test-artista", default="JMHBM")
    parser.add_argument("--audio-id")
    parser.add_argument("--descriptores", type=Path)
    parser.add_argument("--comparaciones", type=Path)
    parser.add_argument("--salida", type=Path, default=Path("data/privado/piloto/salida_producto.json"))
    args = parser.parse_args()
    try:
        if args.accion == "generar":
            generate(args.registro, args.raiz)
        elif args.accion == "evaluar":
            evaluate(args.raiz, args.registro, args.resultados, args.test_artista)
        else:
            if not args.audio_id or not args.descriptores or not args.comparaciones:
                parser.error("predecir exige --audio-id, --descriptores y --comparaciones")
            predict(args.descriptores, args.comparaciones, args.audio_id, args.raiz / "modelo.joblib", args.salida)
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
