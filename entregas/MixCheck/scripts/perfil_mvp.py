"""Reconstrucción verificable del perfil evaluado, usando solo Gold publicado."""

import argparse
import hashlib
from importlib.metadata import version as package_version
import json
from pathlib import Path
import re
import tempfile

import joblib
import numpy as np
from jsonschema import Draft202012Validator

from adquirir_piloto import read_csv
from evaluar_perfil import CRITERION, aggregate, gold_csv_hash, partitions
from perfil_audio import build_profile, scores

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "resultados/ampliacion03"
REGISTRY = ROOT / "data/privado/mvp/perfiles"
SCHEMA = ROOT / "docs/contrato_informe_perfil.schema.json"
ATOL, RTOL = 1e-9, 1e-8


def text_hash(path):
    """Huella de fuente textual: únicamente CRLF -> LF; nunca para audios."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validator():
    schema = read_json(SCHEMA)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def sources():
    names = ["resultados/ampliacion03/" + p for p in
             ["gold/descriptores_corpus.csv", "gold/descriptores_evaluacion.csv", "particiones.csv",
              "protocolo.json", "perfil_ampliado.json", "predicciones.csv", "metricas.json"]]
    names += ["docs/contrato_informe_perfil.schema.json", "requirements-mvp.txt", "requirements.txt",
              "scripts/perfil_audio.py", "scripts/preparar_datos.py", "scripts/evaluar_perfil.py",
              "scripts/perfil_mvp.py"]
    return {name: text_hash(ROOT / name) for name in names}


def verify_profile(profile=None):
    corpus = read_csv(EVIDENCE / "gold/descriptores_corpus.csv")
    protocol = read_json(EVIDENCE / "protocolo.json")
    if protocol["hash_gold"] != gold_csv_hash(EVIDENCE / "gold/descriptores_corpus.csv"):
        raise ValueError("La huella canónica de Gold no coincide con el protocolo")
    if protocol["criterio_uso_ml_antes_test"] != CRITERION:
        raise ValueError("El criterio previo no coincide con el código")
    assigned, exploratory = partitions(corpus)
    if assigned != read_csv(EVIDENCE / "particiones.csv") or exploratory != protocol["test_exploratorio"]:
        raise ValueError("Las particiones publicadas no coinciden con la regla del protocolo")
    by_id = {r["tema_id"]: r for r in corpus}
    fit = [by_id[r["tema_id"]] for r in assigned if r["particion"] == "ajuste"]
    cal = [by_id[r["tema_id"]] for r in assigned if r["particion"] == "calibracion"]
    test = [by_id[r["tema_id"]] for r in assigned if r["particion"] == "prueba"]
    if {r["artista"] for r in fit + cal} & {r["artista"] for r in test}:
        raise ValueError("Productores de prueba presentes en desarrollo")
    rebuilt = build_profile(fit, cal, "ampliado")
    candidate = rebuilt if profile is None else profile
    published = read_json(EVIDENCE / "perfil_ampliado.json")
    for key in ["umbral_baseline", "umbral_ml"]:
        np.testing.assert_allclose(candidate[key], published[key], atol=ATOL, rtol=RTOL)
    for key in ["baseline_centro", "baseline_escala"]:
        np.testing.assert_allclose(candidate[key], rebuilt[key], atol=ATOL, rtol=RTOL)
    np.testing.assert_allclose(candidate["escalado"].mean_, rebuilt["escalado"].mean_, atol=ATOL, rtol=RTOL)
    np.testing.assert_allclose(candidate["escalado"].scale_, rebuilt["escalado"].scale_, atol=ATOL, rtol=RTOL)
    np.testing.assert_allclose(candidate["covarianza"].covariance_, rebuilt["covarianza"].covariance_, atol=ATOL, rtol=RTOL)
    for metric, values in candidate["rangos"].items():
        for stat, value in values.items():
            np.testing.assert_allclose(value, published["rangos"][metric][stat], atol=ATOL, rtol=RTOL)
    for key, value in rebuilt["metadatos"].items():
        if key in {"validacion", "mostrar_ml", "regularizacion_ledoit_wolf"}:
            continue
        if value != published[key] or candidate["metadatos"][key] != value:
            raise ValueError(f"Metadato de perfil distinto de la evidencia: {key}")
    np.testing.assert_allclose(candidate["metadatos"]["regularizacion_ledoit_wolf"],
                               published["regularizacion_ledoit_wolf"], atol=ATOL, rtol=RTOL)
    descriptors = read_csv(EVIDENCE / "gold/descriptores_evaluacion.csv")
    predictions = [r for r in read_csv(EVIDENCE / "predicciones.csv") if r["perfil"] == "ampliado"]
    if [r["audio_id"] for r in descriptors] != [r["audio_id"] for r in predictions]:
        raise ValueError("Descriptores y predicciones no corresponden")
    base, ml, _ = scores(candidate, descriptors)
    for method, actual in [("baseline", base), ("ml", ml)]:
        np.testing.assert_allclose(actual, [float(r[f"score_{method}"]) for r in predictions], atol=ATOL, rtol=RTOL)
        np.testing.assert_array_equal(actual > candidate[f"umbral_{method}"],
                                      [bool(int(r[f"marca_{method}"])) for r in predictions])
    for row in predictions:
        for key in ["marca_baseline", "marca_ml"]:
            row[key] = int(row[key])
    metrics = read_json(EVIDENCE / "metricas.json")
    for method in ["baseline", "ml"]:
        if aggregate(predictions, "ampliado", method) != metrics["ampliado"][method]:
            raise ValueError("Las métricas publicadas no corresponden a las predicciones")
    decision = metrics["decision"]
    expected_show = all(decision["criterios"].values()) and not exploratory
    if expected_show != decision["mostrar_ml"] or published["mostrar_ml"] != expected_show:
        raise ValueError("Decisión de uso inconsistente con la evidencia")
    # La asociación a la evaluación solo se hace DESPUÉS de verificar su equivalencia.
    candidate["metadatos"].update(mostrar_ml=expected_show, validacion=published["validacion"],
                                  test_exploratorio=exploratory)
    checks = {"gold_canonico_correcto": True, "particiones_reproducidas": True,
              "canciones_inventariadas": len(corpus), "ajuste": len(fit), "calibracion": len(cal),
              "prueba": len(test), "versiones_verificadas": len(descriptors),
              "productores_prueba": sorted({r["artista"] for r in test}),
              "umbrales_puntuaciones_marcas_metricas_equivalentes": True,
              "atol": ATOL, "rtol": RTOL, "decision": decision,
              "alcance": "Reconstrucción desde Gold; no descarga ni reprocesa los originales."}
    return candidate, checks


def prepare(registry=REGISTRY):
    profile, checks = verify_profile()
    provenance = {"fuentes_texto_crlf_a_lf": sources(), "contrato_version": 2,
                  "dependencias": {p: package_version(p) for p in ["numpy", "scipy", "scikit-learn", "joblib"]},
                  "configuracion": {"semilla": 2026, "etapa": "publicada", "grupo": "hip_hop_instrumental",
                                    "experimental_por_defecto": False, "atol": ATOL, "rtol": RTOL}}
    identifier = "ampliado-" + hashlib.sha256(json.dumps(provenance, sort_keys=True).encode()).hexdigest()[:16]
    destination = registry / identifier
    if destination.exists():
        return load(identifier, registry)
    registry.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=registry, prefix="construccion-") as temporary:
        temp = Path(temporary)
        joblib.dump(profile, temp / "perfil.joblib")
        manifest = {"version": identifier, **provenance,
                    "sha256_artefacto": hashlib.sha256((temp / "perfil.joblib").read_bytes()).hexdigest(),
                    "verificacion": checks}
        (temp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # Los nombres son inmutables: otras versiones verificadas no se sobrescriben.
        temp.rename(destination)
    return destination / "perfil.joblib", manifest


def load(identifier, registry=REGISTRY):
    if not re.fullmatch(r"ampliado-[0-9a-f]{16}", identifier):
        raise ValueError("Identificador de versión no válido; use listar")
    directory = registry / identifier
    manifest = read_json(directory / "manifest.json")
    artifact = directory / "perfil.joblib"
    if manifest["version"] != identifier or manifest["contrato_version"] != 2:
        raise ValueError("Manifiesto de perfil incompatible")
    if hashlib.sha256(artifact.read_bytes()).hexdigest() != manifest["sha256_artefacto"]:
        raise ValueError("El artefacto ha cambiado; recupere una copia verificada o reconstruya en otro registro")
    # También en rollback: una versión anterior debe seguir siendo equivalente a la evidencia.
    _, checks = verify_profile(joblib.load(artifact))
    if checks != manifest["verificacion"]:
        raise ValueError("La evidencia de esta versión no es compatible con el código/evaluación actual")
    return artifact, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=["preparar", "verificar", "listar"])
    parser.add_argument("--registro", type=Path, default=REGISTRY)
    args = parser.parse_args()
    try:
        if args.accion == "verificar":
            _, result = verify_profile()
        elif args.accion == "preparar":
            _, result = prepare(args.registro)
        else:
            result = [p.parent.name for p in sorted(args.registro.glob("*/manifest.json"))]
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, AssertionError, KeyError) as exc:
        parser.exit(1, f"Perfil no verificado: {exc}\n")


if __name__ == "__main__":
    main()
