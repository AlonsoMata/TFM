"""Controles técnicos; los datos sintéticos de estas pruebas no evalúan el piloto."""

import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import piloto_ml as ml
import preparar_datos as datos
from adquirir_piloto import parse_page, write_rows


class PilotTests(unittest.TestCase):
    def test_publicada_and_previous_stages(self):
        row = dict.fromkeys(datos.REQUIRED + datos.OPTIONAL, "x")
        row.update(rol="objetivo", inicio_s="30", audio_id="A")
        for stage in ["publicada", "mezcla", "master", "demo"]:
            self.assertEqual(datos.validate_entry({**row, "etapa": stage}, Counter({"A": 1})), 30)
        with self.assertRaises(ValueError):
            datos.validate_entry({**row, "etapa": "desconocida"}, Counter({"A": 1}))

    def test_variants_change_bass_but_volume_control_does_not(self):
        time = np.arange(96_000) / 48_000
        signal = 0.1 * np.sin(2 * np.pi * 100 * time) + 0.1 * np.sin(2 * np.pi * 1000 * time)
        audio = np.column_stack([signal, signal])
        family, _ = ml.make_family(audio)
        shares = [datos.spectral_shares(row[3], 48_000)["energia_grave_pct"] for row in family]
        self.assertAlmostEqual(shares[0], shares[1], places=4)
        self.assertTrue(all(b > a for a, b in zip([shares[0], *shares[2:-1]], shares[2:])))
        for _, _, _, version in family:
            self.assertLessEqual(np.abs(version).max(), 10 ** (-6 / 20) + 1e-6)
            self.assertEqual(version.dtype, np.float32)

    def test_group_folds_never_separate_versions(self):
        groups = np.repeat([f"T{i}" for i in range(10)], 5)
        labels = np.tile([0, 0, 1, 1, 1], 10)
        x = np.zeros((50, 3))
        seen = []
        for train, valid in ml.folds_for(x, labels, groups):
            self.assertFalse(set(groups[train]) & set(groups[valid]))
            seen.extend(valid)
        self.assertEqual(sorted(seen), list(range(50)))

    def test_scaler_is_fitted_only_on_training(self):
        x = np.arange(120, dtype=float).reshape(40, 3)
        x[30:] += 1_000_000
        y = np.tile([0, 0, 1, 1, 1], 8)
        selection = {"baseline": {"parametro": 5}, "logistica": {"parametro": 1}}
        _, _, _, model = ml.prediction_block(x, y, np.arange(30), np.arange(30, 40), selection)
        np.testing.assert_allclose(model.named_steps["escalado"].mean_, x[:30].mean(axis=0))

    def test_nested_validation_never_exposes_outer_test_to_tuning(self):
        groups = np.repeat([f"T{i}" for i in range(6)], 5)
        labels = np.tile([0, 0, 1, 1, 1], 6)
        x = np.arange(90, dtype=float).reshape(30, 3)
        for train, test in ml.folds_for(x, labels, groups):
            _, _, folds = ml.tune(x[train], labels[train], groups[train], "externo")
            for fold in folds:
                self.assertFalse(set(fold["train_tema_ids"]) & set(groups[test]))
                self.assertFalse(set(fold["valid_tema_ids"]) & set(groups[test]))

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            ml.unique_by([{"audio_id": "A"}, {"audio_id": "A"}], "audio_id")

    def test_missing_comparison_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            write_rows(root / "procedencia.csv", [{"tema_id": "T"}], ["tema_id"])
            write_rows(root / "variantes.csv", [{"audio_id": "A"}], ["audio_id"])
            write_rows(root / "manifiesto.csv", [{"audio_id": "A"}], ["audio_id"])
            write_rows(root / "preparado/gold/comparaciones.csv", [], ["audio_id"])
            write_rows(root / "preparado/gold/descriptores.csv", [{"audio_id": "A"}], ["audio_id"])
            write_rows(root / "preparado/silver/validacion.csv", [], ["motivo"])
            with self.assertRaisesRegex(ValueError, "comparaciones perdidas"):
                ml.load_dataset(root, root / "procedencia.csv")

    def test_no_references_abstains_without_score(self):
        result = ml.product_output({"audio_id": "A", "tema_id": "T"}, None, {"elegido": "baseline"})
        self.assertEqual(result["estado_revision_graves"], "sin_referencias_comparables")
        self.assertIsNone(result["delta_energia_grave_pp"])
        self.assertIsNone(result["puntuacion_refuerzo_experimental"])

    def test_inference_rejects_wrong_join_and_nonfinite_features(self):
        desc = {"audio_id": "A", "tema_id": "T", **ml.CONTEXT}
        comp = {**desc, "tema_id": "OTRO", "n_referencias": 1, "referencia_ids": "R"}
        with self.assertRaisesRegex(ValueError, "no corresponde"):
            ml.product_output(desc, comp, {"elegido": "baseline"})
        comp.update(tema_id="T", **dict.fromkeys(ml.FEATURES, "nan"))
        with self.assertRaisesRegex(ValueError, "no finitos"):
            ml.product_output(desc, comp, {"elegido": "baseline"})

    def test_experimental_prediction_never_enables_mvp_alert(self):
        desc = {"audio_id": "A", "tema_id": "T", **ml.CONTEXT}
        comp = {**desc, "n_referencias": 1, "referencia_ids": "R", **dict.fromkeys(ml.FEATURES, 20)}
        result = ml.product_output(desc, comp, {"elegido": "baseline", "umbral_pp": -10})
        self.assertEqual(result["prediccion_refuerzo_experimental"], 1)
        self.assertEqual(result["estado_revision_graves"], "comparacion_descriptiva")
        self.assertFalse(result["alerta_prioritaria"])
    def test_fma_license_and_instrumental_are_checked_per_track(self):
        page = '<a rel="license" href="https://creativecommons.org/licenses/by-nc/4.0">CC</a>'
        with self.assertRaisesRegex(ValueError, "CC BY 4.0"):
            parse_page(page)
        page = page.replace("by-nc/4.0", "by/4.0") + " Hip-Hop Instrumental No"
        with self.assertRaisesRegex(ValueError, "Instrumental Yes"):
            parse_page(page)


if __name__ == "__main__":
    unittest.main()
