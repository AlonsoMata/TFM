"""Explica la puntuación del perfil fijo con cambios hipotéticos en sus entradas."""

import math

import numpy as np
from scipy.special import softmax

from perfil_audio import BANDS, DYNAMICS, helmert, scores


# Son las cuatro partes que features() convierte a tres coordenadas ILR.
GROUPS = (
    ("subgrave", "Subgrave (20–60 Hz)", BANDS[:1]),
    ("grave", "Grave (60–250 Hz)", BANDS[1:2]),
    ("medios", "Medios (250 Hz–2 kHz)", BANDS[2:4]),
    ("presencia_agudo", "Presencia y agudos (2–20 kHz)", BANDS[4:]),
)

# Hipótesis de escucha y pruebas reversibles por dimensión y dirección. El
# modelo ordena qué mostrar; los textos no atribuyen la causa a una fuente.
GUIDE = {
    "subgrave": {
        "alto": ("Comprueba si la cola de las notas graves tapa el siguiente golpe.",
                 "Si lo oyes, acorta la cola o baja un poco la fuente grave que identifiques. Compara el pasaje antes y después al mismo volumen."),
        "bajo": ("Escucha si las notas más bajas pierden peso en un sistema que reproduzca subgrave.",
                 "Si falta peso, revisa el filtro paso alto o el nivel de la fuente grave. Repite la escucha antes de reforzar todo el estéreo."),
    },
    "grave": {
        "alto": ("Escucha si distingues el ataque del bombo y las notas del bajo cuando coinciden.",
                 "Si se tapan, baja un poco la fuente que lo provoca o prueba un recorte suave en esa pista. Vuelve a escuchar a volumen igualado."),
        "bajo": ("Escucha si al bombo o al bajo les falta cuerpo cuando entra el arreglo completo.",
                 "Si falta cuerpo, recupera un poco el nivel de la pista que lo aporta o revisa sus filtros. Compara con el ajuste desactivado."),
    },
    "medios": {
        "alto": ("Escucha si acordes y melodías se acumulan y dificultan seguir el elemento principal.",
                 "Si pierdes claridad, prueba a bajar la pista que enmascara o a suavizar un pico concreto. Comprueba que el motivo principal conserva cuerpo."),
        "bajo": ("Escucha en un altavoz pequeño si el motivo principal pierde cuerpo o definición.",
                 "Si pierde presencia, revisa recortes en medios o sube un poco la pista del motivo. Compara a volumen igualado."),
    },
    "presencia_agudo": {
        "alto": ("Escucha si platos, percusión o transitorios brillantes sobresalen de forma fatigante.",
                 "Si una pista concreta molesta, baja su nivel o automatiza los golpes que sobresalen. Escucha el estribillo completo para comprobar que conserva brillo."),
        "bajo": ("Escucha si los ataques y los detalles brillantes se distinguen en el arreglo.",
                 "Si quedan tapados, recupera un poco el nivel o el brillo en la pista que los aporta. Comprueba que la escucha sigue siendo cómoda."),
    },
    "cresta_db": {
        "alto": ("Escucha si algún golpe aislado destaca mucho más que el cuerpo del pasaje.",
                 "Si molesta, prueba ganancia de clip o automatización en los golpes afectados. Revisa si sigue habiendo pegada al igualar el volumen."),
        "bajo": ("Escucha si los ataques pierden pegada al entrar el arreglo completo.",
                 "Si es así, prueba a reducir la limitación o compresión de la pista o del bus que los aplana. Compara con la misma sonoridad."),
    },
    "rango_rms_db": {
        "alto": ("Comprueba si partes del motivo quedan enterradas cuando cambia el nivel dentro del pasaje.",
                 "Si la variación distrae, prueba automatización puntual en la pista afectada. Conserva los cambios de intensidad intencionados."),
        "bajo": ("Escucha si las frases y los golpes mantienen un contraste acorde con el arreglo.",
                 "Si buscabas más movimiento, compara con menos compresión de bus o recupera contraste mediante automatización."),
    },
}

DYNAMIC_LABELS = {"cresta_db": "Factor de cresta", "rango_rms_db": "Variación de nivel (rango RMS)"}


def spectral_variant(measures, group, target):
    """Cambia una parte y conserva las proporciones dentro y fuera de ella."""
    measured = sum(measures[key] for key in group)
    if measured >= 100:
        return None
    variant = dict(measures)
    for key in BANDS:
        if key in group:
            fraction = measures[key] / measured if measured else 1 / len(group)
            variant[key] = target * fraction
        else:
            variant[key] = measures[key] * (100 - target) / (100 - measured)
    return variant


def candidates(measures, center):
    shares = 100 * softmax(center[:3] @ helmert(4, full=False))
    for (key, label, bands), target in zip(GROUPS, shares):
        variant = spectral_variant(measures, bands, float(target))
        if variant is not None:
            yield key, label, "pp", sum(measures[band] for band in bands), float(target), variant
    for key, target in zip(DYNAMICS, center[3:]):
        yield key, DYNAMIC_LABELS[key], "dB", measures[key], float(target), {**measures, key: float(target)}


def explain_passages(report, profile):
    """Reevalúa las entradas de cada pasaje con el mismo artefacto de inferencia."""
    threshold = float(profile["umbral_ml"])
    center = profile["escalado"].inverse_transform(profile["covarianza"].location_[None, :])[0]
    passages = {}
    for passage in report["pasajes"]:
        expected = passage["puntuacion_ml"]
        if expected is None:
            continue
        measures = passage["metricas"]
        options = list(candidates(measures, center))
        _, distances, _ = scores(profile, [measures, *(option[-1] for option in options)])
        if (not np.isfinite(distances).all()
                or not math.isclose(distances[0], expected, rel_tol=1e-8, abs_tol=1e-9)
                or bool(expected > threshold) != passage["marca_ml"]):
            raise ValueError("La explicación no reproduce la puntuación del informe")
        findings = []
        for (key, label, unit, value, target, _), distance in zip(options, distances[1:]):
            reduction = expected - float(distance)
            if reduction < max(0.10, 0.05 * expected):
                continue
            direction = "alto" if value > target else "bajo"
            listen, trial = GUIDE[key][direction]
            findings.append({"dimension": key, "etiqueta": label, "unidad_delta": unit,
                             "medido": value, "centro_modelo": target, "direccion": direction,
                             "distancia_simulada": float(distance), "reduccion": reduction,
                             "escucha": listen, "prueba": trial})
        findings.sort(key=lambda finding: finding["reduccion"], reverse=True)
        passages[passage["pasaje_id"]] = {
            "hallazgos": findings[:2] if passage["marca_ml"] else [],
            "pistas_modelo": [] if passage["marca_ml"] else findings[:1],
        }
    return {"umbral": threshold, "pasajes": passages}
