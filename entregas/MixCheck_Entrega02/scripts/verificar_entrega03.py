"""Comprueba evidencia guardada, predicciones, grupos, contrato y continuidad de E02."""

import argparse
import json
import math
import re
from pathlib import Path

import joblib
import numpy as np

from adquirir_piloto import read_csv
from piloto_ml import FEATURES, LABEL, load_dataset, metrics, unique_by, write_json


def verify(root, results, repetition=None):
    rows, audit = load_dataset(root, Path("data/muestra/piloto/procedencia.csv"))
    by_id = unique_by(rows, "audio_id")
    predictions = read_csv(results / "predicciones_evaluacion.csv")
    unique_by(predictions, "audio_id")
    assignments = read_csv(results / "particiones.csv")
    groups_by_partition = {}
    for row in assignments:
        groups_by_partition.setdefault(row["particion"], set()).add(row["tema_id"])
    sets = list(groups_by_partition.values())
    if any(left & right for i, left in enumerate(sets) for right in sets[i + 1:]):
        raise ValueError("Solapamiento entre particiones")
    folds = json.loads((results / "folds.json").read_text(encoding="utf-8"))
    if "test" in groups_by_partition:
        expected = {row["audio_id"] for row in assignments if row["particion"] == "test"}
        if expected != {row["audio_id"] for row in predictions}:
            raise ValueError("Predicciones distintas a la prueba reservada")
        for fold in folds:
            train, valid = set(fold["train_tema_ids"]), set(fold["valid_tema_ids"])
            if train & valid or (train | valid) != groups_by_partition["train"]:
                raise ValueError("Validación interna con fuga o canciones perdidas")
    bundle = joblib.load(root / "modelo.joblib")
    x = np.array([[float(by_id[row["audio_id"]][name]) for name in FEATURES] for row in predictions])
    if "test" in groups_by_partition:
        score = bundle["pipeline"].predict_proba(x)[:, 1]
        baseline = (x[:, 0] > bundle["contrato"]["umbral_pp"]).astype(int)
        for row, expected_score, expected_base in zip(predictions, score, baseline):
            if (not math.isclose(float(row["puntuacion_logistica"]), expected_score, abs_tol=1e-12)
                    or int(row["pred_baseline"]) != expected_base
                    or int(row["pred_logistica"]) != int(expected_score >= 0.5)):
                raise ValueError("El artefacto no reproduce las predicciones publicadas")
    report = json.loads((results / "metricas.json").read_text(encoding="utf-8"))["modelos"]
    y = [int(row[LABEL]) for row in predictions]
    for row in predictions:
        source = by_id[row["audio_id"]]
        if row["tema_id"] != source["tema_id"] or int(row[LABEL]) != int(source[LABEL]):
            raise ValueError("Identificadores o etiquetas alterados en predicciones")
    for name in ["baseline", "logistica", "seleccion", "siempre_refuerzo"]:
        pred = [1] * len(y) if name == "siempre_refuerzo" else [int(row[f"pred_{name}"]) for row in predictions]
        actual = metrics(y, pred)
        if any(actual[key] != report[name][key] for key in actual):
            raise ValueError(f"Métricas no reproducidas: {name}")
    for filename in ["descriptores.csv", "comparaciones.csv"]:
        if (results / "gold" / filename).read_bytes() != (root / "preparado/gold" / filename).read_bytes():
            raise ValueError("Gold público distinto al utilizado")
    for layer, name in [("bronze", "inventario"), ("silver", "validacion"), ("gold", "descriptores"), ("gold", "comparaciones")]:
        actual = read_csv(Path(f"data/procesado/demo_verificacion03/{layer}/{name}.csv"))
        expected = read_csv(Path(f"data/muestra/resultados/{name}.csv"))
        if actual != expected:
            raise ValueError(f"La demo de E02 ha cambiado: {name}")
    schema = json.loads(Path("docs/contrato_revision_graves.schema.json").read_text(encoding="utf-8"))
    for filename in ["ejemplo_producto.json", "ejemplo_sin_referencias.json"]:
        example = json.loads((results / filename).read_text(encoding="utf-8"))
        if set(example) != set(schema["required"]) or example["alerta_prioritaria"] is not False:
            raise ValueError("Ejemplo incompatible con el contrato")
        if example["estado_revision_graves"] not in schema["properties"]["estado_revision_graves"]["enum"]:
            raise ValueError("Estado no admitido por el contrato")
    documents = [Path("README.md"), Path("data/muestra/FUENTES.md"),
                 Path("docs/entregas/02_datos_y_preparacion.md"),
                 Path("docs/entregas/03_machine_learning.md"), results / "analisis_errores.md"]
    for document in documents:
        for link in re.findall(r"\[[^\]]+\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
            if "://" in link or link.startswith("#"):
                continue
            target, _, anchor = link.partition("#")
            target = document.parent / target
            if not target.exists():
                raise ValueError(f"Enlace roto: {document}: {link}")
            if anchor and target.suffix == ".md":
                headings = re.findall(r"^#{1,6}\s+(.+)$", target.read_text(encoding="utf-8"), re.M)
                slugs = {re.sub(r"[^\w\s-]", "", value.lower()).replace(" ", "-") for value in headings}
                if anchor not in slugs:
                    raise ValueError(f"Ancla inexistente: {document}: {link}")
    text = Path("docs/entregas/03_machine_learning.md").read_text(encoding="utf-8")
    expected_headings = ["1. Qué problema resuelve el modelo", "2. Datos de entrada y salida",
                         "3. Baseline y selección de modelos", "4. Validación y evaluación",
                         "5. Decisión y uso en el producto"]
    if re.findall(r"^### (.+)$", text, re.M) != expected_headings:
        raise ValueError("Los apartados no coinciden con el PDF")
    repeated = []
    if repetition:
        repeated = ["metricas.json", "seleccion_antes_test.json", "particiones.csv", "folds.json",
                    "busqueda_cv.csv", "predicciones_evaluacion.csv", "errores.csv", "efectos.csv",
                    "ejemplo_producto.json", "ejemplo_sin_referencias.json"]
        for name in repeated:
            if (results / name).read_bytes() != (repetition / name).read_bytes():
                raise ValueError(f"Resultado no determinista: {name}")
    evidence = {"canciones_objetivo": audit["canciones_objetivo"],
                "canciones_referencia": audit["canciones_referencia"],
                "predicciones_verificadas": len(predictions), "metricas_recalculadas": True,
                "artefacto_reproduce_predicciones": "test" in groups_by_partition,
                "grupos_sin_solapamiento": True, "demo02_coincide": True,
                "enlaces_y_apartados_correctos": True, "ejemplos_contrato_correctos": True,
                "archivos_identicos_en_repeticion": repeated}
    write_json(results / "verificacion.json", evidence)
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path("data/privado/piloto"))
    parser.add_argument("--resultados", type=Path, default=Path("resultados/entrega03"))
    parser.add_argument("--repeticion", type=Path)
    args = parser.parse_args()
    verify(args.raiz, args.resultados, args.repeticion)
