"""Verifica perfiles, separación, puntuaciones, informes y continuidad histórica."""

import json
from pathlib import Path
import subprocess

import joblib
import numpy as np

from adquirir_piloto import read_csv
from perfil_audio import build_profile, features, scores, write_json
from evaluar_perfil import aggregate, CRITERION, gold_csv_hash


def verify():
    output=Path('resultados/ampliacion03')
    corpus=read_csv(output/'gold/descriptores_corpus.csv')
    by_id={r['tema_id']:r for r in corpus}
    assert len(by_id)==len(corpus)==len({r['sha256'] for r in corpus})
    assignments=read_csv(output/'particiones.csv')
    assert len(assignments)==len(corpus) and len({r['tema_id'] for r in assignments})==len(corpus)
    test={r['tema_id'] for r in assignments if r['particion']=='prueba'}
    test_artists={by_id[tema]['artista'] for tema in test}
    development={r['artista'] for r in assignments if r['particion'] in {'ajuste','calibracion'}}
    assert not test_artists & development
    descriptors=read_csv(output/'gold/descriptores_evaluacion.csv')
    assert len({r['audio_id'] for r in descriptors})==len(descriptors)==len(test)*5
    predictions=read_csv(output/'predicciones.csv')
    for row in predictions:
        for key in ['marca_baseline','marca_ml']:row[key]=int(row[key])
        for key in ['score_baseline','score_ml']:row[key]=float(row[key])
    metrics=json.loads((output/'metricas.json').read_text(encoding='utf-8'))
    protocol=json.loads((output/'protocolo.json').read_text(encoding='utf-8'))
    assert protocol['hash_gold']==gold_csv_hash(output/'gold/descriptores_corpus.csv'), 'Huella Gold incompatible con el protocolo'
    assert protocol['criterio_uso_ml_antes_test']==CRITERION
    for name in ['inicial','ampliado']:
        profile=joblib.load(Path('data/privado/perfil')/f'{name}.joblib')
        meta=profile['metadatos']
        fit=set(meta['temas_ajuste']);cal=set(meta['temas_calibracion'])
        assert not fit & cal and not (fit|cal)&test
        assert not {by_id[t]['sha256'] for t in fit|cal} & {by_id[t]['sha256'] for t in test}
        np.testing.assert_allclose(profile['escalado'].mean_,features([by_id[t] for t in meta['temas_ajuste']]).mean(axis=0))
        rebuilt=build_profile([by_id[t] for t in meta['temas_ajuste']],
                              [by_id[t] for t in meta['temas_calibracion']],name)
        np.testing.assert_allclose(profile['covarianza'].covariance_,rebuilt['covarianza'].covariance_,atol=1e-12)
        np.testing.assert_allclose([profile['umbral_baseline'],profile['umbral_ml']],
                                   [rebuilt['umbral_baseline'],rebuilt['umbral_ml']],atol=1e-12)
        actual_base,actual_ml,_=scores(profile,descriptors)
        saved=[r for r in predictions if r['perfil']==name]
        assert [r['audio_id'] for r in saved]==[r['audio_id'] for r in descriptors]
        np.testing.assert_allclose([r['score_baseline'] for r in saved],actual_base,atol=1e-10)
        np.testing.assert_allclose([r['score_ml'] for r in saved],actual_ml,atol=1e-10)
        np.testing.assert_array_equal([r['marca_baseline'] for r in saved],actual_base>profile['umbral_baseline'])
        np.testing.assert_array_equal([r['marca_ml'] for r in saved],actual_ml>profile['umbral_ml'])
        for method in ['baseline','ml']:
            assert aggregate(predictions,name,method)==metrics[name][method]
    valid=json.loads((output/'informe_dos_pasajes.json').read_text(encoding='utf-8'))
    outside=json.loads((output/'informe_sin_perfil_comparable.json').read_text(encoding='utf-8'))
    experimental=json.loads((output/'informe_experimental.json').read_text(encoding='utf-8'))
    assert len(valid['pasajes'])==2 and all(r['estado']=='comparacion_valida' for r in valid['pasajes'])
    source=next(r for r in corpus if r['sha256']==valid['sha256'])
    assert float(source['inicio_s'])==valid['pasajes'][0]['inicio_s']
    for metric,value in valid['pasajes'][0]['metricas'].items():
        assert np.isclose(float(source[metric]),value,atol=1e-10)
    for a,b in zip(valid['pasajes'],outside['pasajes']):
        assert a['metricas']==b['metricas'] and b['estado']=='sin_perfil_comparable' and not b['diferencias']
        if not metrics['decision']['mostrar_ml']:assert a['puntuacion_ml'] is None
    assert all(r['puntuacion_ml'] is not None for r in experimental['pasajes'])
    assert len(experimental['orden_escucha_sugerido'])==2
    for layer,name in [('bronze','inventario'),('silver','validacion'),('gold','descriptores'),('gold','comparaciones')]:
        assert read_csv(Path(f'data/procesado/demo_verificacion_ampliacion/{layer}/{name}.csv'))==read_csv(Path(f'data/muestra/resultados/{name}.csv'))
    protected=['scripts/preparar_datos.py','scripts/piloto_ml.py','tests/test_piloto_ml.py','docs/contrato_revision_graves.schema.json','resultados/entrega03']
    diff=subprocess.run(['git','diff','--name-only','HEAD','--',*protected],capture_output=True,text=True,check=True).stdout.strip()
    assert not diff,f'Cambios en artefactos históricos: {diff}'
    evidence={'canciones':len(corpus),'productores':len({r['artista'] for r in corpus}),
              'canciones_test':len(test),'productores_test':sorted(test_artists),'versiones_evaluadas':len(descriptors),
              'grupos_y_hashes_sin_solapamiento':True,'escalado_solo_ajuste':True,'predicciones_reproducidas':True,
              'informes_reales_dos_pasajes':True,'mediciones_conservadas_fuera_perfil':True,'modo_experimental_ejecutado':True,
              'metricas_informe_coinciden_gold_original':True,
              'perfiles_y_umbrales_reconstruidos_desde_sus_particiones':True,
              'demo02_identica':True,'historico_sin_cambios':True}
    write_json(output/'verificacion.json',evidence)
    print(json.dumps(evidence,ensure_ascii=False,indent=2))


if __name__=='__main__':verify()
