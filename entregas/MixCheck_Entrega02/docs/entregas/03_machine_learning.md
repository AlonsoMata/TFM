# MixCheck Personal

## Entrega 03 · Machine Learning

**Alonso Mata · Máster EVOLVE · 7 de diciembre de 2026**

Experimento desarrollado sobre la rama `entrega02`, con el flujo de preparación y los descriptores existentes. El enunciado oficial se ha leído completo. Se conserva su estructura de cinco apartados; el experimento se ejecuta localmente, sin desplegar un modelo ni construir el frontal.

### 1. Qué problema resuelve el modelo

MixCheck Personal ayuda a un productor a revisar el balance tonal de versiones finales estéreo de hip-hop instrumental antes de publicar. La decisión que se quiere apoyar es si merece la pena escuchar con atención los graves de un fragmento activo de 20 segundos, comparado con referencias del mismo contexto.

Se plantea una **clasificación binaria**: `refuerzo_graves_aplicado = 1` cuando se ha añadido un refuerzo conocido de graves y `0` para originales y controles sin ese refuerzo. Es una etiqueta de transformación experimental. No etiqueta una canción como defectuosa ni acredita un exceso de graves percibido. Un original con mucho grave puede tener etiqueta 0 y una variante de +1,5 dB, etiqueta 1 sin sonar excesiva.

El programa ya mide diferencias. Este experimento estudia si una regla o un modelo pueden convertirlas en una señal útil para priorizar la escucha. El resultado real no demuestra utilidad suficiente para activar alertas automáticas; el apartado 5 concreta la decisión para el MVP.

### 2. Datos de entrada y salida

Se parte del [Gold de la Entrega 02](../../data/muestra/resultados/comparaciones.csv) y se reutiliza [preparar_datos.py](../../scripts/preparar_datos.py) para el piloto. La adquisición y sus condiciones se explican en la [Entrega 02](02_datos_y_preparacion.md#2-fuentes-reales-y-viabilidad); el inventario real está en [procedencia.csv](../../data/muestra/piloto/procedencia.csv). Se verificaron 28 canciones de FMA bajo CC BY 4.0 en sus fichas individuales, de dos productores: 1000 Handz y JMHBM, también identificado en varias fichas como Beat Mekanik. Son versiones **publicadas**, sin acreditar que sean másteres. Otras diez candidatas se descartaron por metadatos de instrumentalidad o género, con [motivos registrados](../../data/muestra/piloto/incidencias_adquisicion.csv).

| Conjunto | Canciones independientes | Fragmentos/versiones | Clase 0 | Clase 1 |
| --- | ---: | ---: | ---: | ---: |
| Entrenamiento · 1000 Handz | 13 | 65 | 26 | 39 |
| Prueba reservada · JMHBM | 11 | 55 | 22 | 33 |
| Total de objetivos | 24 | 120 | 48 | 72 |
| Banco fijo · 1000 Handz | 4 | 4 | No se etiqueta | No se etiqueta |

Hay **28 canciones y 124 fragmentos válidos**, no 124 canciones independientes. Las referencias son «Window», «Transmission», «Fine» y «200K»: se fijaron antes de generar variantes y evaluar, atendiendo a las fichas de hip-hop instrumental. No comparten `tema_id` ni hash de original con los objetivos. La comparabilidad es documental; no se ha realizado escucha para acreditar proximidad de arreglo, timbre o sección musical. El banco de un único productor y las etiquetas de estilo amplias limitan la validez musical.

Las entradas del clasificador son exclusivamente `delta_energia_grave_pp`, `delta_energia_subgrave_pp` y `delta_energia_medio_bajo_pp`, de [gold/comparaciones.csv del piloto](../../resultados/entrega03/gold/comparaciones.csv). Son diferencias, en puntos porcentuales, entre el objetivo y la mediana de las cuatro referencias en 60–250, 20–60 y 250–500 Hz. Están disponibles al analizar una pista nueva con referencias. Los demás descriptores se conservan en [gold/descriptores.csv](../../resultados/entrega03/gold/descriptores.csv), pero LUFS, pico, dinámica e indicadores de actividad o proximidad a escala completa no entran como predictores.

Cada fila de descriptores corresponde a un fragmento válido, objetivo o referencia; cada fila de comparaciones, a una versión objetivo con referencias elegibles. La etiqueta y los parámetros se guardan por separado en `data/privado/piloto/variantes.csv`. La unión exige coincidencia por `audio_id` y `tema_id`, correspondencia completa, etiquetas coherentes, valores finitos y hashes consistentes. Los identificadores, artista, procedencia, etiqueta, intensidad y ganancias quedan fuera de las variables de entrada. El cambio entre original y variante se usa para verificar la intervención, nunca como predictor: al utilizar el producto no se conoce necesariamente un original sin alterar.

El contexto es `grupo=hip_hop_instrumental`, `etapa=publicada`, `seccion=pasaje_instrumental_activo`. `publicada` es la adaptación mínima añadida al validador: describe el estado de publicación y mantiene las categorías anteriores y la comparación exacta por contexto. La sección identifica un pasaje activo, sin afirmar que sea un estribillo. Las muestras se toman del segundo 30 al 50 de cada original.

La adquisición conservó los MP3 originales, sus fichas, URLs, licencia y SHA-256. Audios, WAV derivados, etiquetas y modelo serializado permanecen en `data/privado/piloto/`, excluido de Git. Se publican atribuciones, tablas numéricas y resultados pequeños. El formato común de todas las versiones, la separación por canción y el ajuste dentro de entrenamiento controlan fugas; no eliminan el sesgo del banco, del productor ni del diseño artificial de las etiquetas.

### 3. Baseline y selección de modelos

El **baseline** predice 1 cuando `delta_energia_grave_pp > umbral`. Es una referencia interpretable porque el experimento modifica esa banda. Los once umbrales prefijados son −30, −20, −10, 0, 5, 10, 15, 20, 30, 50 y 101 puntos porcentuales. Se elige el de mayor F1 media en validación agrupada del entrenamiento; en empate se prefiere el mayor umbral. No se usa el test para seleccionarlo.

La alternativa es una **regresión logística regularizada L2**, con `StandardScaler` dentro de un `Pipeline` de scikit-learn y `C` en {0,1; 1; 10}. El escalado y la regresión se ajustan solo con el entrenamiento de cada fold. Se utilizan los tres deltas indicados, `lbfgs`, hasta 2.000 iteraciones y corte de probabilidad fijo en 0,5. En empate se prefiere el menor `C`. La combinación de bandas permite estudiar si la distribución alrededor de los graves aporta información adicional al porcentaje de una sola banda. [Documentación de LogisticRegression 1.8](https://scikit-learn.org/1.8/modules/generated/sklearn.linear_model.LogisticRegression.html).

Ambos enfoques usan los mismos cinco folds agrupados por `tema_id`, con semilla **2026**. Antes de predecir el test se fija el criterio: elegir logística solo si mejora la F1 media interna al menos 0,03 y gana en al menos el 60 % de los folds; en otro caso, conservar el baseline. [protocolo.json](../../resultados/entrega03/protocolo.json), [folds.json](../../resultados/entrega03/folds.json) y [busqueda_cv.csv](../../resultados/entrega03/busqueda_cv.csv) conservan el diseño y los ajustes.

| Enfoque | Ajuste elegido en entrenamiento | F1 media interna | F1 por fold |
| --- | --- | ---: | --- |
| Baseline | Umbral −10 pp | 0,760000 | 0,750; 0,750; 0,750; 0,750; 0,800 |
| Logística | C = 0,1 | 0,670779 | 0,818182; 0,750; 0,750; 0,750; 0,285714 |

La logística pierde 0,089221 de F1 media y solo gana en un fold. Se selecciona **baseline antes del test**, como registra [seleccion_antes_test.json](../../resultados/entrega03/seleccion_antes_test.json). La comparación final informa del rendimiento; no cambia esa elección ni reajusta parámetros.

### 4. Validación y evaluación

Se reservan los 11 temas de JMHBM y se ajusta con los 13 de 1000 Handz. Todas las versiones de cada canción permanecen juntas. [particiones.csv](../../resultados/entrega03/particiones.csv) guarda la asignación; la [auditoría](../../resultados/entrega03/auditoria.json) comprueba ausencia de solapamiento de canciones entre entrenamiento, prueba y banco. Tampoco hay artistas compartidos entre entrenamiento y prueba ni entre prueba y banco; entrenamiento y banco sí comparten 1000 Handz, con canciones distintas. Solo se dispone de un productor para entrenar y uno para probar: no equivale a validar sobre una población amplia de productores.

Para cada objetivo se generan cinco versiones: original de control, control de volumen de +3 dB y refuerzos de +1,5, +3 y +6 dB con un filtro peaking a 120 Hz y Q = 0,7, aplicado a ambos canales. Todas parten del mismo tramo. Se aplica una única ganancia común a la familia, calculada sobre su mayor pico para dejar −6 dBFS de margen de muestra. Se exportan todas, incluidas las referencias, a WAV float32 estéreo a 48 kHz, sin codificaciones distintas según etiqueta. Se reutiliza Bronze → Silver → Gold y el mismo banco para cada versión.

La ejecución produjo **124/124 fragmentos válidos, 120 comparaciones y 0 incidencias**. El mayor pico verdadero fue −5,61 dBTP y ninguna muestra se acercó al máximo digital. El incremento mínimo medido en graves fue 1,195998 pp; el máximo cambio espectral absoluto de un control fue 0,000001 pp, atribuible al redondeo numérico. Los efectos aumentan con la intensidad en cada canción; [efectos.csv](../../resultados/entrega03/efectos.csv) permite comprobarlos.

La métrica principal es **F1 de la clase 1**. Se añaden precisión, recall y errores sobre las canciones reservadas, sin reentrenar con ellas:

| Enfoque | F1 | Precisión | Recall | TN | FP | FN | TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline seleccionado | 0,750000 | 0,600000 | 1,000000 | 0 | 22 | 0 | 33 |
| Logística | 0,756098 | 0,632653 | 0,939394 | 4 | 18 | 2 | 31 |
| Diagnóstico: siempre predecir 1 | 0,750000 | 0,600000 | 1,000000 | 0 | 22 | 0 | 33 |

Las matrices, con filas de clase real 0/1 y columnas de predicción 0/1, son **[[0, 22], [0, 33]]** para el baseline y **[[4, 18], [2, 31]]** para la logística. [metricas.json](../../resultados/entrega03/metricas.json), [matrices_confusion.csv](../../resultados/entrega03/matrices_confusion.csv) y [predicciones_evaluacion.csv](../../resultados/entrega03/predicciones_evaluacion.csv) contienen los valores completos y los identificadores.

El baseline marca todos los fragmentos. Su F1 de 0,75 coincide con predecir siempre refuerzo porque el experimento contiene un 60 % de positivos. **No ha demostrado capacidad útil para discriminar.** La logística gana solo 0,006098 de F1 en test, reduciendo cuatro FP a costa de dos FN. Un bootstrap de 500 remuestreos por canción da un intervalo percentil del 95 % de [0,710526; 0,804878] para la logística. El intervalo [0,75; 0,75] del baseline refleja su predicción constante y la composición idéntica de cada familia, no certeza de generalización.

El [análisis de errores](../../resultados/entrega03/analisis_errores.md) revisa casos concretos. `F023_original`, sin refuerzo, tiene 53,546204 % de energía grave y delta 35,052417 pp: ambos enfoques lo marcan. Su control de volumen también da FP, manteniendo el balance. En `F022_refuerzo_1p5` y `F022_refuerzo_3`, la logística da FN con puntuaciones 0,453860 y 0,499891. Se conserva el corte de 0,5 y no se reajusta a partir de esos fallos. **No se ha realizado escucha A/B** ni se atribuyen defectos percibidos a estos ejemplos.

Los resultados se sustentan en **11 canciones independientes de prueba**. La instrumentación y el balance original pueden confundirse con la intervención; además, las versiones artificiales no cubren todas las decisiones reales de mezcla. La selección documental de referencias y la falta de escucha quedan como limitaciones explícitas. El código contempla validación agrupada anidada cuando no hay al menos ocho canciones de entrenamiento y cinco de test, y rechaza evaluar con menos de seis canciones objetivo. Esa vía tiene pruebas técnicas; los resultados publicados aquí proceden del test reservado.

La demo de librosa es una comprobación técnica separada. Se volvió a ejecutar y reprodujo los cuatro CSV de muestra: **3/3 fragmentos, 1 comparación y 0 incidencias**, `D001` frente a `D002|D003`, `delta_lufs_i = 1.75` y `delta_energia_grave_pp = 47.819939`. [Evidencia de compatibilidad](../../resultados/entrega03/verificacion_demo02.json). No interviene en el entrenamiento ni en la evaluación musical.

Desde la raíz del proyecto `entregas/MixCheck_Entrega02/`, en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
# Descarga y comprueba el corpus declarado; los hashes publicados detectan sustituciones.
.\.venv\Scripts\python.exe .\scripts\adquirir_piloto.py
# Si ya existen los originales y fichas locales, puede sustituirse por:
.\.venv\Scripts\python.exe .\scripts\adquirir_piloto.py --sin-red
.\.venv\Scripts\python.exe .\scripts\piloto_ml.py generar
.\.venv\Scripts\python.exe .\scripts\piloto_ml.py evaluar --test-artista JMHBM
.\.venv\Scripts\python.exe -B -m unittest discover -s .\tests -v
.\.venv\Scripts\python.exe .\scripts\preparar_datos.py --manifiesto .\data\muestra\manifiesto_demo.csv --audios .\data\raw\demo --salida .\data\procesado\demo_verificacion03
.\.venv\Scripts\python.exe .\scripts\verificar_entrega03.py
```

Las versiones verificadas de Python, NumPy, SciPy, scikit-learn y FFmpeg están en la auditoría. Los resultados tabulares se guardan en `resultados/entrega03/`; el modelo ajustado queda en `data/privado/piloto/modelo.joblib`. Se repitió la evaluación con la misma semilla: diez archivos de resultados fueron idénticos, sin cambiar los ajustes. El [verificador ejecutable](../../scripts/verificar_entrega03.py) recalcula las métricas, comprueba los grupos, reproduce las predicciones desde el artefacto y revisa enlaces, contrato y continuidad de E02. [Resultado de verificación](../../resultados/entrega03/verificacion.json). Las once pruebas unitarias son controles técnicos, separados de las métricas del piloto.

### 5. Decisión y uso en el producto

Se conserva el **baseline como solución experimental seleccionada**, frente a una logística sin mejora interna estable. El test tampoco aporta una mejora material que justifique cambiar la selección. Ninguno ha demostrado utilidad suficiente para priorizar alertas del MVP: la tasa de FP del baseline es 100 % y la de la logística, 81,82 %. El MVP utilizará las diferencias descriptivas y la escucha del productor, con **alertas prioritarias deshabilitadas**. No se reajusta el detector con este test.

El [contrato JSON](../contrato_revision_graves.schema.json) permite consumir la comparación sin presentar la predicción experimental como diagnóstico. Este [ejemplo real](../../resultados/entrega03/ejemplo_producto.json) corresponde al original de «Way Up», no a una variante:

```json
{
  "schema_version": 1,
  "audio_id": "F002_original",
  "tema_id": "F002",
  "estado_revision_graves": "comparacion_descriptiva",
  "delta_energia_grave_pp": 5.10434,
  "n_referencias": 4,
  "enfoque": "baseline",
  "puntuacion_refuerzo_experimental": null,
  "prediccion_refuerzo_experimental": 1,
  "alerta_prioritaria": false,
  "significado": "Comparación descriptiva para escuchar. El detector experimental no ha demostrado utilidad para priorizar alertas ni acredita exceso de graves percibido."
}
```

El frontal puede mostrar «Graves: +5,10 puntos porcentuales respecto a 4 referencias; comparación orientativa para escuchar». La predicción 1 es un falso positivo conocido en este ejemplo y no debe activar una alerta prioritaria. Si se usa logística, su puntuación estima la etiqueta experimental de refuerzo aplicado; no es una probabilidad calibrada de exceso percibido. El baseline no devuelve una probabilidad.

Sin referencias elegibles para un fragmento válido, el estado será `sin_referencias_comparables`, `n_referencias = 0`, delta, predicción y puntuación serán `null`, y se pedirá añadir referencias del mismo grupo, etapa y sección. [Ejemplo sin referencias](../../resultados/entrega03/ejemplo_sin_referencias.json). Un fragmento inválido se rechaza; no se confunde con ausencia de referencias. Un contexto distinto devuelve `fuera_de_alcance`.

La inferencia reutiliza Gold y el artefacto local:

```powershell
.\.venv\Scripts\python.exe .\scripts\piloto_ml.py predecir --audio-id F002_original --descriptores .\data\privado\piloto\preparado\gold\descriptores.csv --comparaciones .\data\privado\piloto\preparado\gold\comparaciones.csv --salida .\data\privado\piloto\salida_producto.json
```

La entrega deja el experimento ejecutado y reproducible y un contrato verificable. Para validar una futura priorización de escucha faltan referencias revisadas auditivamente, más productores, etiquetas perceptivas y una evaluación nueva con canciones reservadas. Ese trabajo no se presenta como realizado.
