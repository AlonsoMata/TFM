"""Perfiles inicial/ampliado y evaluación común con productores reservados."""

import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import joblib
import numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter, lfilter_zi, resample_poly

from adquirir_piloto import read_csv, write_rows
import preparar_datos as datos
from perfil_audio import (BASE_FEATURES, BANDS, DYNAMICS, METRICS, SEED, build_profile,
                          save_profile, scores, write_json)

OUTPUT = Path("resultados/ampliacion03")
LOCAL = Path("data/privado/perfil")
CRITERION = {"mejora_sensibilidad_min": 0.10, "max_marcas_originales": 0.25,
             "max_marcas_ganancia": 0.25, "max_aumento_marcas_por_productor": 0.10,
             "min_productores_prueba": 2, "tolerancia_control_puntuacion": 0.0001}


def gold_csv_hash(path):
    """Huella del CSV Gold: solo normaliza los bytes CRLF a LF."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def partitions(rows):
    themes = [r["tema_id"] for r in rows]
    if len(set(themes)) != len(themes) or len({r["sha256"] for r in rows}) != len(rows):
        raise ValueError("Duplicados de canción o hash")
    by_artist = defaultdict(list)
    test = [r for r in rows if r["destino"] == "evaluacion"]
    exploratory = not test
    # Solo se utiliza si no ha podido adquirirse ningún productor reservado nuevo.
    if exploratory:
        test = [r for r in rows if r["artista"] == "JMHBM"]
    test_ids = {r["tema_id"] for r in test}
    test_artists = {r["artista"] for r in test}
    for row in rows:
        if row["tema_id"] not in test_ids:
            if row["artista"] in test_artists:
                raise ValueError("El productor reservado aparece en desarrollo")
            by_artist[row["artista"]].append(row)
    assignments = []
    for artist, subset in sorted(by_artist.items()):
        subset = sorted(subset, key=lambda r: hashlib.sha256(f"{SEED}|{r['tema_id']}".encode()).hexdigest())
        for i, row in enumerate(subset):
            role = "ajuste" if i < 4 else "calibracion" if i < 6 else "reserva_no_usada"
            assignments.append({"tema_id": row["tema_id"], "artista": artist, "particion": role,
                                "origen": row["origen"], "sha256": row["sha256"]})
    assignments += [{"tema_id": r["tema_id"], "artista": r["artista"], "particion": "prueba",
                     "origen": r["origen"], "sha256": r["sha256"]} for r in test]
    if not test:
        raise ValueError("No hay canciones reservadas para evaluación")
    return assignments, exploratory


def construct(gold, output=OUTPUT, local=LOCAL):
    rows = read_csv(gold / "descriptores_corpus.csv")
    assigned, exploratory = partitions(rows)
    by_id = {r["tema_id"]:r for r in rows}
    output.mkdir(parents=True, exist_ok=True)
    protocol = {"semilla": SEED, "test_exploratorio": exploratory,
                "regla_particion": "Productores con destino evaluacion reservados completos; hasta 4 temas de ajuste y 2 de calibracion por productor de desarrollo, orden SHA256(seed|tema_id).",
                "calibracion": "Cuantil empírico 0.90 superior de puntuaciones en originales de calibración; nunca variantes ni test.",
                "criterio_uso_ml_antes_test": CRITERION,
                "comparacion_ampliacion": "Mismo test nuevo ajeno a ambos perfiles; inicial solo datos anteriores, ampliado incorpora productores nuevos de desarrollo.",
                "datos_iniciales": 28, "productores_iniciales": 2,
                "datos_actuales": len(rows), "productores_actuales": len({r['artista'] for r in rows}),
                "hash_gold": gold_csv_hash(gold / "descriptores_corpus.csv"),
                "escuchas_realizadas": 0}
    # El protocolo y asignaciones se escriben antes de generar alteraciones o puntuar test.
    write_json(output / "protocolo.json", protocol)
    write_rows(output / "particiones.csv", assigned, list(assigned[0]))
    for name in ["inicial", "ampliado"]:
        selected = [a for a in assigned if name == "ampliado" or a["origen"] == "inicial"]
        train = [by_id[a["tema_id"]] for a in selected if a["particion"] == "ajuste"]
        cal = [by_id[a["tema_id"]] for a in selected if a["particion"] == "calibracion"]
        test_ids = {a["tema_id"] for a in assigned if a["particion"] == "prueba"}
        if test_ids & {r["tema_id"] for r in train + cal}:
            raise ValueError("Test presente en ajuste o calibración")
        profile = build_profile(train, cal, name)
        profile["metadatos"]["test_exploratorio"] = exploratory
        save_profile(profile, local / f"{name}.joblib")
        write_json(output / f"perfil_{name}.json", {**profile["metadatos"], "rangos": profile["rangos"],
                   "umbral_baseline": profile["umbral_baseline"], "umbral_ml": profile["umbral_ml"]})
        print(f"Perfil {name}: {len(train)} ajuste / {len(cal)} calibración; {profile['metadatos']['productores_ajuste']} productores", flush=True)
    return assigned


def peak_eq(audio, gain, frequency, rate=48000):
    amplitude = 10 ** (gain / 40)
    omega = 2 * np.pi * frequency / rate
    alpha = np.sin(omega) / 1.4
    b = np.array([1 + alpha * amplitude, -2 * np.cos(omega), 1 - alpha * amplitude])
    a = np.array([1 + alpha / amplitude, -2 * np.cos(omega), 1 - alpha / amplitude])
    b, a = b / a[0], a / a[0]
    return lfilter(b, a, audio, axis=0, zi=lfilter_zi(b,a)[:,None] * audio[0][None,:])[0]


def variants(audio):
    family = [("original",0,0,audio), ("ganancia_3db",0,3,audio * 10 ** (3/20)),
              ("grave_1p5db",120,1.5,peak_eq(audio,1.5,120)),
              ("grave_6db",120,6,peak_eq(audio,6,120)),
              ("presencia_6db",4000,6,peak_eq(audio,6,4000))]
    peak = max(float(np.max(np.abs(signal))) for _,_,_,signal in family)
    scale = 10 ** (-6/20) / peak
    return [(kind,freq,gain,(signal*scale).astype(np.float32)) for kind,freq,gain,signal in family], 20*math.log10(scale)


def build_test(rows, assigned, output, local):
    test_ids = {a["tema_id"] for a in assigned if a["particion"] == "prueba"}
    descriptors, labels = [], []
    for row in rows:
        if row["tema_id"] not in test_ids:
            continue
        path = Path(row["ruta_local"])
        if datos.file_hash(path) != row["sha256"]:
            raise ValueError("Original de prueba modificado")
        rate,_,_ = datos.probe(path)
        audio = datos.read_segment(path, float(row["inicio_s"]), rate)
        divisor = math.gcd(rate,48000)
        audio = resample_poly(audio,48000//divisor,rate//divisor,axis=0).astype(np.float64)
        family, common_gain = variants(audio)
        original = None
        for kind, frequency, gain, signal in family:
            audio_id = f"{row['tema_id']}_{kind}"
            wave = local / "evaluacion_wav" / f"{audio_id}.wav"
            wave.parent.mkdir(parents=True, exist_ok=True)
            wavfile.write(wave,48000,signal)
            values = datos.describe_segment(datos.read_segment(wave,0,48000),48000)
            if values["true_peak_dbtp"] > -1 or values["muestras_cerca_fs_pct"] != 0:
                raise ValueError("Margen de pico insuficiente")
            if original is None:
                original = values
            bass_change = values["energia_grave_pct"] - original["energia_grave_pct"]
            presence_change = values["energia_presencia_pct"] - original["energia_presencia_pct"]
            if kind.startswith("grave") and bass_change <= 0.05:
                raise ValueError("El refuerzo grave no produce efecto medible")
            if kind.startswith("presencia") and presence_change <= 0.05:
                raise ValueError("El refuerzo de presencia no produce efecto medible")
            labels.append({"audio_id":audio_id,"tema_id":row["tema_id"],"tipo":kind,"frecuencia_hz":frequency,
                           "ganancia_db":gain,"ganancia_comun_db":common_gain,"inicio_original_s":row["inicio_s"],
                           "sha256_original":row["sha256"],"sha256_variante":datos.file_hash(wave),
                           "cambio_grave_pp":bass_change,"cambio_presencia_pp":presence_change})
            descriptors.append({"audio_id":audio_id,"tema_id":row["tema_id"],"artista":row["artista"],
                                "tipo":kind, "inicio_original_s":row["inicio_s"],"inicio_s":0, **values})
        print(f"Evaluación preparada: {row['tema_id']}", flush=True)
    if not descriptors:
        raise ValueError("Test vacío")
    write_rows(local / "transformaciones.csv",labels,list(labels[0]))
    write_rows(output / "gold/descriptores_evaluacion.csv",descriptors,list(descriptors[0]))
    write_rows(output / "efectos.csv",labels,list(labels[0]))
    return descriptors


def aggregate(predictions, profile, method, artist=None):
    subset = [r for r in predictions if r["perfil"] == profile and (artist is None or r["artista"] == artist)]
    rates = {}
    for kind in sorted({r["tipo"] for r in subset}):
        selected = [r for r in subset if r["tipo"] == kind]
        marked = sum(r[f"marca_{method}"] for r in selected)
        rates[kind] = {"canciones":len({r['tema_id'] for r in selected}),"fragmentos":len(selected),
                       "marcados":marked,"proporcion_marcada":marked/len(selected)}
    changes = [r for r in subset if r["tipo"] not in {"original","ganancia_3db"}]
    rates["sensibilidad_alteraciones"] = sum(r[f"marca_{method}"] for r in changes)/len(changes)
    return rates


def paired_metrics(predictions):
    result = []
    for name in sorted({r['perfil'] for r in predictions}):
        subset = [r for r in predictions if r['perfil']==name]
        originals = {r['tema_id']:r for r in subset if r['tipo']=='original'}
        for method in ['baseline','ml']:
            for kind in sorted({r['tipo'] for r in subset if r['tipo']!='original'}):
                changed = [r for r in subset if r['tipo']==kind]
                eligible = [r for r in changed if not originals[r['tema_id']][f'marca_{method}']]
                new_marks = sum(r[f'marca_{method}'] for r in eligible)
                result.append({'perfil':name,'metodo':method,'tipo':kind,'canciones':len(changed),
                               'originales_no_marcados':len(eligible),'nuevas_marcas':new_marks,
                               'proporcion_nueva_marca':new_marks/len(eligible) if eligible else None,
                               'de_marcado_a_no_marcado':sum(originals[r['tema_id']][f'marca_{method}'] and not r[f'marca_{method}'] for r in changed),
                               'cambio_medio_score':float(np.mean([r[f'score_{method}']-originals[r['tema_id']][f'score_{method}'] for r in changed]))})
    return result


def evaluate(gold, output=OUTPUT, local=LOCAL):
    rows = read_csv(gold / "descriptores_corpus.csv")
    assigned = read_csv(output / "particiones.csv")
    profiles = {name:joblib.load(local/f"{name}.joblib") for name in ["inicial","ampliado"]}
    test_ids = {r['tema_id'] for r in assigned if r['particion']=='prueba'}
    for profile in profiles.values():
        if test_ids & set(profile['metadatos']['temas_ajuste'] + profile['metadatos']['temas_calibracion']):
            raise ValueError('Fuga de canciones de prueba')
    descriptors = build_test(rows,assigned,output,local)
    predictions, max_control = [], 0.0
    for name, profile in profiles.items():
        baseline, model, individual = scores(profile,descriptors)
        for i, row in enumerate(descriptors):
            predictions.append({"perfil":name,"audio_id":row['audio_id'],"tema_id":row['tema_id'],
                                "artista":row['artista'],"tipo":row['tipo'],
                                "score_baseline":float(baseline[i]),"score_ml":float(model[i]),
                                "umbral_baseline":profile['umbral_baseline'],"umbral_ml":profile['umbral_ml'],
                                "marca_baseline":int(baseline[i]>profile['umbral_baseline']),
                                "marca_ml":int(model[i]>profile['umbral_ml']),
                                "metrica_mayor_desviacion":BASE_FEATURES[int(individual[i].argmax())]})
        by_id = {r['audio_id']:r for r in predictions if r['perfil']==name}
        for tema in test_ids:
            original, volume = by_id[f'{tema}_original'], by_id[f'{tema}_ganancia_3db']
            max_control = max(max_control,abs(original['score_baseline']-volume['score_baseline']),abs(original['score_ml']-volume['score_ml']))
    artists = sorted({r['artista'] for r in descriptors})
    report = {name:{method:aggregate(predictions,name,method) for method in ['baseline','ml']} for name in profiles}
    breakdown = []
    for name in profiles:
        for method in ['baseline','ml']:
            for artist in [None,*artists]:
                for kind, values in aggregate(predictions,name,method,artist).items():
                    if isinstance(values,dict):
                        breakdown.append({"perfil":name,"metodo":method,"productor":artist or 'TODOS',"tipo":kind,**values})
    expanded = report['ampliado']
    improvement = expanded['ml']['sensibilidad_alteraciones'] - expanded['baseline']['sensibilidad_alteraciones']
    worst_increase = max(aggregate(predictions,'ampliado','ml',artist)['original']['proporcion_marcada']-
                         aggregate(predictions,'ampliado','baseline',artist)['original']['proporcion_marcada'] for artist in artists)
    checks = {'sensibilidad':improvement>=CRITERION['mejora_sensibilidad_min'],
              'marcas_originales':expanded['ml']['original']['proporcion_marcada']<=CRITERION['max_marcas_originales'],
              'marcas_ganancia':expanded['ml']['ganancia_3db']['proporcion_marcada']<=CRITERION['max_marcas_ganancia'],
              'productores':len(artists)>=CRITERION['min_productores_prueba'],
              'por_productor':worst_increase<=CRITERION['max_aumento_marcas_por_productor'],
              'control_volumen':max_control<=CRITERION['tolerancia_control_puntuacion']}
    show = all(checks.values()) and not profiles['ampliado']['metadatos']['test_exploratorio']
    report['decision'] = {'mostrar_ml':show,'criterios':checks,'mejora_sensibilidad':improvement,
                          'max_cambio_puntuacion_ganancia':max_control,'canciones_test':len(test_ids),'productores_test':artists,
                          'interpretacion':'Originales sin etiquetas auditivas de calidad; marcas no equivalen a defectos.'}
    report['aporte_ampliacion'] = {method:{'cambio_sensibilidad':report['ampliado'][method]['sensibilidad_alteraciones']-report['inicial'][method]['sensibilidad_alteraciones'],
                                          'cambio_marcas_originales':report['ampliado'][method]['original']['proporcion_marcada']-report['inicial'][method]['original']['proporcion_marcada']}
                                  for method in ['baseline','ml']}
    for name, profile in profiles.items():
        profile['metadatos'].update(mostrar_ml=show if name=='ampliado' else False,
                                    validacion='piloto_exploratorio_sin_etiquetas_perceptivas')
        save_profile(profile,local/f'{name}.joblib')
        write_json(output/f'perfil_{name}.json',{**profile['metadatos'],'rangos':profile['rangos'],
                                                'umbral_baseline':profile['umbral_baseline'],'umbral_ml':profile['umbral_ml']})
    write_json(output/'metricas.json',report)
    write_rows(output/'predicciones.csv',predictions,list(predictions[0]))
    write_rows(output/'metricas_por_productor.csv',breakdown,list(breakdown[0]))
    cases = [r for r in predictions if ((r['tipo'] in {'original','ganancia_3db'} and (r['marca_ml'] or r['marca_baseline']))
                                      or (r['tipo'] not in {'original','ganancia_3db'} and (not r['marca_ml'] or not r['marca_baseline'])))]
    write_rows(output/'casos_revision.csv',cases,list(predictions[0]))
    paired = paired_metrics(predictions)
    write_rows(output/'comparacion_pareada.csv',paired,list(paired[0]))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('accion',choices=['construir','evaluar'])
    parser.add_argument('--gold',type=Path,default=OUTPUT/'gold')
    parser.add_argument('--resultados',type=Path,default=OUTPUT)
    parser.add_argument('--local',type=Path,default=LOCAL)
    args = parser.parse_args()
    if args.accion=='construir':
        construct(args.gold,args.resultados,args.local)
    else:
        evaluate(args.gold,args.resultados,args.local)
