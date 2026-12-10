"""Pruebas técnicas; las señales/filas sintéticas no se publican como evaluación musical."""

import copy
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import perfil_audio as profile
from evaluar_perfil import gold_csv_hash, partitions, variants


def rows(n=10):
    result=[]
    rng=np.random.default_rng(42)
    for i in range(n):
        energy=rng.dirichlet(np.ones(6))*100
        result.append({**dict(zip(profile.BANDS,energy)),"cresta_db":10+i/3,"rango_rms_db":2+i/5,
                       "lufs_i":-14+i/10,"true_peak_dbtp":-2,"tema_id":f"T{i}","sha256":f"HASH{i}",
                       "artista":"A" if i<6 else "B","origen":"inicial","destino":"desarrollo","etapa":"publicada"})
    return result


class GoldHashTests(unittest.TestCase):
    def test_gold_hash_normalizes_only_crlf(self):
        # BOM, espacios y un CR aislado dentro de un campo deben conservarse.
        lf = b'\xef\xbb\xbftema_id,valor,nota\nT001,24.5,"a\rb" \n'
        crlf = lf.replace(b"\n", b"\r\n")
        with tempfile.TemporaryDirectory() as folder:
            lf_path = Path(folder) / "lf.csv"
            crlf_path = Path(folder) / "crlf.csv"
            lf_path.write_bytes(lf)
            crlf_path.write_bytes(crlf)
            self.assertEqual(gold_csv_hash(lf_path), gold_csv_hash(crlf_path))
            self.assertEqual(gold_csv_hash(crlf_path), hashlib.sha256(lf).hexdigest())
            self.assertEqual(profile.datos.file_hash(crlf_path), hashlib.sha256(crlf).hexdigest())
            self.assertNotEqual(profile.datos.file_hash(lf_path), profile.datos.file_hash(crlf_path))

    def test_gold_hash_changes_with_real_data(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "gold.csv"
            path.write_bytes(b"tema_id,valor\nT001,24.5\n")
            original = gold_csv_hash(path)
            path.write_bytes(b"tema_id,valor\r\nT001,24.6\r\n")
            self.assertNotEqual(original, gold_csv_hash(path))


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.rows=rows()
        self.profile=profile.build_profile(self.rows[:6],self.rows[6:8],"prueba")

    def test_composition_has_only_three_coordinates_and_handles_zero(self):
        data=rows(1)
        for key in profile.BANDS:data[0][key]=0
        data[0][profile.BANDS[0]]=100
        values=profile.features(data)
        self.assertEqual(values.shape,(1,5))
        self.assertTrue(np.isfinite(values).all())
        data[0][profile.BANDS[1]]=1
        with self.assertRaises(ValueError):profile.features(data)

    def test_gain_context_and_identifiers_do_not_enter_predictors(self):
        data=copy.deepcopy(self.rows[8:])
        for row in data:
            row.update(lufs_i=100,true_peak_dbtp=50,artista="OTRO",tema_id="PARAMETRO",ganancia_eq_db=100)
        before=profile.scores(self.profile,self.rows[8:])
        after=profile.scores(self.profile,data)
        np.testing.assert_array_equal(before[0],after[0])
        np.testing.assert_array_equal(before[1],after[1])

    def test_scaler_fits_only_training_and_threshold_uses_calibration(self):
        np.testing.assert_allclose(self.profile["escalado"].mean_,profile.features(self.rows[:6]).mean(axis=0))
        base,ml,_=profile.scores(self.profile,self.rows[6:8])
        self.assertEqual(self.profile["umbral_baseline"],max(base))
        self.assertEqual(self.profile["umbral_ml"],max(ml))

    def test_overlap_between_fit_and_calibration_is_rejected(self):
        with self.assertRaises(ValueError):profile.build_profile(self.rows[:6],self.rows[5:8],"malo")
        data=copy.deepcopy(self.rows[6:8]);data[0]["sha256"]=self.rows[0]["sha256"]
        with self.assertRaises(ValueError):profile.build_profile(self.rows[:6],data,"malo")
        data=copy.deepcopy(self.rows[6:8]);data[0]["etapa"]="mezcla"
        with self.assertRaises(ValueError):profile.build_profile(self.rows[:6],data,"malo")

    def test_incompatible_profile_is_handled_as_unavailable(self):
        with patch.object(Path,"is_file",return_value=True),patch.object(profile.joblib,"load",return_value={"contrato":{}}):
            loaded,reason=profile.load_profile(Path("historico.joblib"))
        self.assertIsNone(loaded)
        self.assertIn("no utilizable",reason)

    def test_partitions_reserve_producers_and_balance_development(self):
        data=rows(14)
        for i,row in enumerate(data):
            row["artista"]="A" if i<6 else "B" if i<12 else "NUEVO"
            row["destino"]="evaluacion" if i>=12 else "desarrollo"
        assigned,exploratory=partitions(data)
        self.assertFalse(exploratory)
        self.assertEqual({r['artista'] for r in assigned if r['particion']=='prueba'},{'NUEVO'})
        self.assertEqual(sum(r['particion']=='ajuste' for r in assigned),8)
        self.assertEqual(sum(r['particion']=='calibracion' for r in assigned),4)

    def run_report(self,stage="publicada",available=True,experimental=False,failed_probe=False):
        def segment(path,start,rate):
            if start>100:raise ValueError("No hay un fragmento completo")
            return np.zeros((2,2))
        with patch.object(profile.datos,"file_hash",return_value="AUDIO_NUEVO"), \
             patch.object(profile.datos,"probe",side_effect=ValueError("Se requiere estéreo") if failed_probe else None,return_value=(48000,2,"wav")), \
             patch.object(profile.datos,"read_segment",side_effect=segment), \
             patch.object(profile.datos,"describe_segment",return_value={k:float(v) for k,v in self.rows[8].items() if k in profile.METRICS}):
            return profile.analyze(Path("unico.wav"),[("Verso",30),("Estribillo",60),("Fuera",999)],
                                   self.profile if available else None,stage=stage,experimental=experimental)

    def test_one_audio_multiple_passages_keeps_valid_results(self):
        report=self.run_report()
        self.assertEqual(len(report['pasajes']),3)
        self.assertEqual([r['estado'] for r in report['pasajes']],['comparacion_valida','comparacion_valida','audio_invalido'])
        self.assertEqual(len({r['pasaje_id'] for r in report['pasajes']}),3)
        self.assertTrue(all(r['puntuacion_ml'] is None for r in report['pasajes']))

    def test_context_outside_profile_keeps_measurements(self):
        report=self.run_report(stage="mezcla")
        self.assertEqual(report['pasajes'][0]['estado'],'sin_perfil_comparable')
        self.assertTrue(report['pasajes'][0]['metricas'])
        self.assertFalse(report['pasajes'][0]['diferencias'])

    def test_missing_profile_keeps_measurements(self):
        report=self.run_report(available=False)
        self.assertEqual(report['pasajes'][0]['estado'],'sin_perfil_disponible')
        self.assertTrue(report['pasajes'][0]['metricas'])

    def test_mono_invalid_audio_has_no_invented_measurements(self):
        report=self.run_report(failed_probe=True)
        self.assertTrue(all(r['estado']=='audio_invalido' and not r['metricas'] for r in report['pasajes']))

    def test_experimental_mode_exposes_distance_and_ranking(self):
        report=self.run_report(experimental=True)
        self.assertIsNotNone(report['pasajes'][0]['puntuacion_ml'])
        self.assertEqual(len(report['orden_escucha_sugerido']),2)

    def test_common_headroom_and_uniform_gain(self):
        t=np.arange(48000)/48000
        audio=np.column_stack([np.sin(2*np.pi*100*t),np.sin(2*np.pi*100*t)])*.1
        family,_=variants(audio)
        np.testing.assert_allclose(family[1][3],family[0][3]*10**(3/20),atol=1e-7)
        self.assertTrue(all(np.abs(signal).max()<=10**(-6/20)+1e-6 for _,_,_,signal in family))


if __name__=='__main__':unittest.main()
