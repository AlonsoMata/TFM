"""Integración real HTTP -> CLI -> FFmpeg -> perfil reconstruido; sin FMA."""

import copy
import hashlib
import http.client
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import quote

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.server import AnalysisError, Handler, MixCheckServer, run_analysis, validate_config
from explicar_perfil import explain_passages, spectral_variant
from perfil_audio import BANDS, scores
from perfil_mvp import EVIDENCE, load, prepare, validator, verify_profile


def synthetic_audio(path, seconds=40.2):
    t = np.arange(round(seconds * 48000)) / 48000
    envelope = .7 + .25 * np.sin(2 * np.pi * .17 * t)
    left = envelope * (.13 * np.sin(2 * np.pi * 85 * t) + .05 * np.sin(2 * np.pi * 340 * t) + .025 * np.sin(2 * np.pi * 3200 * t))
    right = envelope * (.12 * np.sin(2 * np.pi * 85 * t + .12) + .045 * np.sin(2 * np.pi * 340 * t) + .03 * np.sin(2 * np.pi * 7000 * t))
    wavfile.write(path, 48000, (np.column_stack([left, right]) * 32767).astype(np.int16))


def encode_reference(source, destination, gain):
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(source), '-af',
                    f'volume={gain}dB', '-codec:a', 'libmp3lame', str(destination)], check=True)
    return destination


class ProfileReleaseTests(unittest.TestCase):
    def test_gold_partitions_scores_metrics_and_validated_metadata(self):
        profile, evidence = verify_profile()
        self.assertEqual((evidence['ajuste'], evidence['calibracion'], evidence['prueba']), (12, 6, 8))
        self.assertEqual(evidence['versiones_verificadas'], 40)
        self.assertFalse(profile['metadatos']['mostrar_ml'])
        self.assertEqual(profile['metadatos']['validacion'], 'piloto_exploratorio_sin_etiquetas_perceptivas')

    def test_release_immutable_reload_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as folder:
            registry = Path(folder)
            path, manifest = prepare(registry)
            self.assertEqual(load(manifest['version'], registry)[0], path)
            path.write_bytes(path.read_bytes() + b'modificado')
            with self.assertRaisesRegex(ValueError, 'artefacto ha cambiado'):
                load(manifest['version'], registry)

    def test_wrong_gold_hash_is_rejected(self):
        with patch('perfil_mvp.gold_csv_hash', return_value='alterado'):
            with self.assertRaisesRegex(ValueError, 'huella'):
                verify_profile()

    def test_published_product_examples_match_schema(self):
        check = validator()
        for name in ['informe_dos_pasajes.json', 'informe_experimental.json', 'informe_sin_perfil_comparable.json']:
            report = json.loads((EVIDENCE / name).read_text(encoding='utf-8'))
            check.validate(report)
        report['pasajes'][0]['puntuacion_ml'] = 1
        self.assertTrue(list(check.iter_errors(report)))

    def test_explanation_prioritizes_crest_perturbation_and_leaves_typical_passage_without_fix(self):
        profile, _ = verify_profile()
        report = json.loads((EVIDENCE / 'informe_experimental.json').read_text(encoding='utf-8'))
        original, changed = report['pasajes']
        changed['metricas']['cresta_db'] += 48
        _, distances, _ = scores(profile, [changed['metricas']])
        changed.update(puntuacion_ml=float(distances[0]), marca_ml=True)
        snapshot = copy.deepcopy(report)
        detail = explain_passages(report, profile)
        self.assertEqual(report, snapshot)
        self.assertEqual(detail['pasajes'][original['pasaje_id']]['hallazgos'], [])
        crest = detail['pasajes'][changed['pasaje_id']]['hallazgos'][0]
        self.assertEqual((crest['dimension'], crest['direccion']), ('cresta_db', 'alto'))
        self.assertAlmostEqual(crest['centro_modelo'], profile['escalado'].mean_[-2])
        self.assertGreater(crest['reduccion'], 0)
        changed['puntuacion_ml'] += 0.1
        with self.assertRaisesRegex(ValueError, 'no reproduce'):
            explain_passages(report, profile)

    def test_spectral_counterfactual_preserves_the_composition(self):
        means = dict(zip(BANDS, [10, 30, 20, 20, 15, 5]))
        adjusted = spectral_variant(means, BANDS[2:4], 20)
        self.assertAlmostEqual(sum(adjusted.values()), 100)
        self.assertAlmostEqual(sum(adjusted[key] for key in BANDS[2:4]), 20)
        self.assertAlmostEqual(adjusted[BANDS[1]] / adjusted[BANDS[0]], 3)


class MvpIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.temporary.name)
        cls.profile, cls.manifest = prepare(cls.directory / 'perfiles')
        cls.audio = cls.directory / 'audio_privado_no_registrar.wav'
        synthetic_audio(cls.audio)
        cls.payload = cls.audio.read_bytes()
        cls.server = MixCheckServer(('127.0.0.1', 0), cls.profile, cls.manifest, cls.directory / 'log.jsonl')
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()
        cls.temporary.cleanup()

    def config(self, **changes):
        return {'archivo': self.audio.name, 'etapa': 'publicada', 'pasajes': [{'nombre': 'A', 'inicio_s': 0}, {'nombre': 'B', 'inicio_s': 20}], 'experimental': False, **changes}

    def post(self, config, payload=None, origin=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=180)
        headers = {'Content-Type': 'application/octet-stream', 'X-MixCheck-Config': quote(json.dumps(config))}
        if origin:
            headers['Origin'] = origin
        connection.request('POST', '/api/analyze', self.payload if payload is None else payload, headers)
        response = connection.getresponse(); code = response.status
        body = json.loads(response.read()); connection.close()
        return code, body

    def test_new_audio_two_valid_passages_and_temporary_cleanup(self):
        directories = []
        def capture(audio, config, profile, output):
            directories.append(audio.parent)
            return run_analysis(audio, config, profile, output)
        with patch.object(self.server, 'analyzer', capture):
            code, body = self.post(self.config())
        self.assertEqual(code, 200, body)
        report = body['informe']; validator().validate(report)
        self.assertEqual([p['estado'] for p in report['pasajes']], ['comparacion_valida'] * 2)
        self.assertTrue(all(p['puntuacion_ml'] is None for p in report['pasajes']))
        self.assertNotIn('detalle_experimental', body)
        self.assertTrue(all(not path.exists() for path in directories))

    def test_one_incomplete_passage_preserves_valid_one(self):
        code, body = self.post(self.config(pasajes=[{'nombre':'Válido','inicio_s':0},{'nombre':'Incompleto','inicio_s':39}]))
        self.assertEqual(code, 200)
        self.assertEqual([p['estado'] for p in body['informe']['pasajes']], ['comparacion_valida', 'audio_invalido'])
        self.assertEqual(body['informe']['pasajes'][1]['metricas'], {})

    def test_incompatible_stage_keeps_measurements_without_comparison(self):
        code, body = self.post(self.config(etapa='mezcla'))
        self.assertEqual(code, 200)
        for passage in body['informe']['pasajes']:
            self.assertEqual(passage['estado'], 'sin_perfil_comparable')
            self.assertTrue(passage['metricas']); self.assertFalse(passage['diferencias'])

    def test_personal_mp3s_compare_in_reggaeton_and_preserve_frozen_profile(self):
        refs = [encode_reference(self.audio, self.directory / f'referencia_{i}.mp3', gain)
                for i, gain in enumerate((-3, -9))]
        contents = [path.read_bytes() for path in refs] + [b'mp3 no valido']
        names = [path.name for path in refs] + ['malformado.mp3', 'duplicado.mp3']
        contents.append(contents[0])
        config = self.config(grupo='reggaeton', etapa='mezcla', experimental=True,
                             referencias=[{'archivo': name, 'inicio_s': 5, 'bytes': len(content)}
                                          for name, content in zip(names, contents)])
        before = self.profile.read_bytes()
        code, body = self.post(config, self.payload + b''.join(contents))
        self.assertEqual(code, 200, body)
        report = body['informe']
        self.assertEqual(report['grupo_declarado'], 'reggaeton')
        self.assertNotIn('detalle_experimental', body)
        self.assertTrue(all(p['estado'] == 'sin_perfil_comparable' and p['puntuacion_ml'] is None
                            for p in report['pasajes']))
        personal = body['referencias_usuario']
        self.assertEqual(personal['n_validas'], 2)
        first, second, malformed, duplicate = personal['pistas']
        self.assertEqual((first['inicio_s'], first['fin_s']), (5, 25))
        self.assertEqual(len(personal['medianas']), 10)
        lufs = [ref['metricas']['lufs_i'] for ref in (first, second)]
        self.assertGreater(lufs[0] - lufs[1], 5)
        self.assertAlmostEqual(personal['medianas']['lufs_i'], sum(lufs) / 2)
        self.assertTrue(malformed['motivo'])
        self.assertIn('mismos bytes', duplicate['motivo'])
        self.assertEqual(self.profile.read_bytes(), before)
        log = (self.directory / 'log.jsonl').read_text(encoding='utf-8')
        self.assertTrue(all(name not in log for name in names))

    def test_reference_framing_and_metadata_limits(self):
        ref = {'archivo': 'referencia.mp3', 'inicio_s': 0, 'bytes': 1}
        configs = [
            self.config(referencias=[ref] * 6), self.config(referencias=[{**ref, 'archivo': 'archivo.wav'}]),
            self.config(referencias=[{**ref, 'bytes': 0}]), self.config(referencias=[ref]),
            self.config(referencias=[{**ref, 'inicio_s': float('nan')}]),
        ]
        for config in configs:
            with self.subTest(config=config):
                code, _ = self.post(config, payload=b'x')
                self.assertEqual(code, 400)

    def test_missing_profile_keeps_measurements(self):
        with patch.object(self.server, 'profile_path', self.directory / 'no_existe.joblib'):
            code, body = self.post(self.config())
        self.assertEqual(code, 200)
        self.assertTrue(all(p['estado'] == 'sin_perfil_disponible' and p['metricas'] for p in body['informe']['pasajes']))

    def test_experimental_is_explicit_and_provides_order(self):
        code, body = self.post(self.config(experimental=True))
        self.assertEqual(code, 200)
        self.assertEqual(body['informe']['modo'], 'experimental')
        self.assertTrue(all(p['puntuacion_ml'] is not None for p in body['informe']['pasajes']))
        self.assertEqual(len(body['informe']['orden_escucha_sugerido']), 2)
        detail = body['detalle_experimental']
        self.assertGreater(detail['umbral'], 0)
        self.assertEqual(set(detail['pasajes']), {p['pasaje_id'] for p in body['informe']['pasajes']})
        for passage in body['informe']['pasajes']:
            findings = detail['pasajes'][passage['pasaje_id']]['hallazgos']
            self.assertTrue(findings)
            self.assertEqual(findings, sorted(findings, key=lambda finding: finding['reduccion'], reverse=True))
            for finding in findings:
                self.assertAlmostEqual(finding['distancia_simulada'] + finding['reduccion'], passage['puntuacion_ml'])
                self.assertTrue(finding['escucha'] and finding['prueba'])

    def test_unavailable_explanation_keeps_valid_report(self):
        with patch('app.server.explain_passages', side_effect=ValueError('fallo simulado')):
            code, body = self.post(self.config(experimental=True))
        self.assertEqual(code, 200, body)
        self.assertNotIn('detalle_experimental', body)
        self.assertTrue(body['informe']['orden_escucha_sugerido'])

    def test_audio_already_in_profile_is_descriptive_without_ml(self):
        import joblib
        from preparar_datos import file_hash
        profile = joblib.load(self.profile)
        profile['metadatos']['hashes_ajuste_calibracion'].append(file_hash(self.audio))
        path = self.directory / 'perfil_hash_conocido.joblib'; joblib.dump(profile, path)
        manifest = {**self.manifest, 'sha256_artefacto':hashlib.sha256(path.read_bytes()).hexdigest()}
        with patch.object(self.server, 'profile_path', path), patch.object(self.server, 'manifest', manifest):
            code, body = self.post(self.config(experimental=True))
        self.assertEqual(code, 200)
        self.assertTrue(all(p['estado'] == 'audio_del_ajuste' and p['diferencias'] and p['puntuacion_ml'] is None for p in body['informe']['pasajes']))
        self.assertIsNone(body['informe']['orden_escucha_sugerido'])

    def test_invalid_audio_returns_a_contract_valid_report(self):
        code, body = self.post(self.config(), b'no es un audio')
        self.assertEqual(code, 200)
        validator().validate(body['informe'])
        self.assertTrue(all(p['estado'] == 'audio_invalido' and not p['metricas'] for p in body['informe']['pasajes']))

    def test_input_paths_nonfinite_duplicates_and_external_origin_are_rejected(self):
        for config in [self.config(archivo='../secreto.wav'), self.config(perfil='arbitrario'), self.config(pasajes=[{'nombre':'A','inicio_s':float('nan')}]), self.config(pasajes=[{'nombre':'A','inicio_s':0}]*2)]:
            code, _ = self.post(config, payload=b'x')
            self.assertEqual(code, 400)
        code, _ = self.post(self.config(), payload=b'', origin='https://externo.invalid')
        self.assertEqual(code, 403)

    def test_duplicate_request_is_rejected(self):
        with self.server.analysis_lock:
            code, _ = self.post(self.config(), payload=b'x')
        self.assertEqual(code, 409)

    def test_execution_failure_logs_without_private_data_or_old_report(self):
        original_send = Handler.send
        lock_at_response = []

        def capture_send(handler, code, payload):
            lock_at_response.append(handler.server.analysis_lock.locked())
            return original_send(handler, code, payload)

        with (patch.object(self.server, 'analyzer', side_effect=AnalysisError('ruta/privada no exponer')),
              patch.object(Handler, 'send', capture_send)):
            code, body = self.post(self.config())
        self.assertEqual(code, 500); self.assertNotIn('informe', body)
        self.assertEqual(lock_at_response, [False])
        log = (self.directory / 'log.jsonl').read_text(encoding='utf-8')
        self.assertNotIn(self.audio.name, log); self.assertNotIn(str(self.directory), log)
        entry = json.loads(log.splitlines()[-1])
        self.assertEqual(entry['resultado'], 'error_analisis')
        self.assertIn('duracion_s', entry); self.assertEqual(entry['perfil_version'], self.manifest['version'])

    def test_cli_failure_timeout_and_bad_contract_are_not_successes(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'informe.json'
            output.write_text('{}', encoding='utf-8')
            for result, error in [(subprocess.CompletedProcess([],1),None), (None,subprocess.TimeoutExpired([],180)), (subprocess.CompletedProcess([],0),None)]:
                def runner(*args, **kwargs):
                    self.assertFalse(kwargs['shell'])
                    if error:
                        raise error
                    return result
                with self.assertRaises(AnalysisError):
                    run_analysis(self.audio, self.config(), self.profile, output, runner=runner)


if __name__ == '__main__':
    unittest.main()
