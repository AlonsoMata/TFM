# MixCheck Personal

## Entrega 03 · Machine Learning

**Alonso Mata · Máster EVOLVE · Proceso realizado entre el 7 y el 9 de diciembre de 2026**

Esta memoria reúne todo el trabajo de la Entrega 03 siguiendo los cinco apartados del enunciado oficial. El proceso tuvo dos fases: primero se comparó un umbral con una regresión logística para detectar un refuerzo de graves aplicado por EQ; después, sus limitaciones llevaron a ampliar el corpus y desarrollar un perfil fijo de balance tonal y dinámica con detección multivariable de atipicidad. Se conservan las evidencias de ambas fases, sin presentar sus métricas como si midieran el mismo problema.

### 1. Qué problema resuelve el modelo

MixCheck Personal es un asistente de revisión de mezcla estéreo para productores musicales. Ayuda a entender qué diferencias aparecen, en qué pasaje de la canción ocurren y qué conviene escuchar antes de dar una mezcla por terminada. Su finalidad es apoyar el criterio de un ingeniero mediante balance tonal, sonoridad, dinámica y picos, no emitir un diagnóstico completo ni atribuir una diferencia a voz, bajo o bombo a partir del estéreo.

#### Primer planteamiento: clasificación de un refuerzo conocido

El primer experimento fue una **clasificación binaria** sobre fragmentos activos de 20 segundos de hip-hop instrumental. La etiqueta `refuerzo_graves_aplicado` vale 1 si se añadió un refuerzo conocido por EQ y 0 en originales y controles sin dicho refuerzo. Se quería comprobar si una señal experimental podía ayudar a decidir qué graves revisar.

La etiqueta describe una transformación, no una valoración auditiva: un original con mucho grave tiene etiqueta 0 y una variante de +1,5 dB puede tener etiqueta 1 sin sonar excesiva. Los resultados mostraron que las diferencias frente a referencias podían confundir el balance original con un refuerzo añadido. Por eso no se activaron alertas automáticas.

#### Evolución: comparación con un perfil fijo

La ampliación reformuló la tarea como **detección de combinaciones atípicas de balance tonal y dinámica** respecto al perfil «hip-hop instrumental · versiones publicadas». El usuario proporciona un único archivo y elige uno o varios pasajes de 20 segundos con nombre e inicio. Recibe un informe conjunto para decidir qué pasaje o qué métrica mirar y escuchar.

Los rangos del corpus son empíricos: no son estándares oficiales de la industria ni notas de calidad. Un arreglo, una decisión artística o la edición publicada pueden explicar una diferencia. Los originales reservados son un grupo de contraste sin etiquetas auditivas de calidad. El producto puede aspirar a una revisión más amplia de la mezcla, pero la evidencia musical de esta entrega se limita a ese estilo y estado de publicación.

El informe multipasaje ya está implementado por CLI. Los nombres de sección los introduce el usuario; no se detectan automáticamente versos o estribillos. La interfaz visual, la comparación entre exportaciones, la compatibilidad mono y las métricas por instrumento mediante stems quedan fuera de esta entrega.

### 2. Datos de entrada y salida

#### Continuidad con Gold de la Entrega 02

Se reutiliza [preparar_datos.py](../../scripts/preparar_datos.py) y la adquisición documentada en la [Entrega 02](02_datos_y_preparacion.md#2-fuentes-reales-y-viabilidad). El flujo mide seis bandas de energía —20–60, 60–250, 250–500, 500–2.000, 2.000–6.000 y 6.000–20.000 Hz—, sonoridad integrada (`lufs_i`), pico verdadero (`true_peak_dbtp`), cresta y rango RMS, además de actividad y muestras cercanas a escala completa.

En E02, `gold/descriptores.csv` contiene una fila por fragmento válido y `gold/comparaciones.csv`, una por objetivo con referencias elegibles. Los deltas son objetivo menos mediana de las referencias. Se exige coincidencia de grupo, etapa y sección, se excluye el mismo `tema_id` y se utiliza una referencia por tema. La demo pública de librosa comprueba ese flujo técnico; no se usa para evaluar ML.

`audio_id` identifica una exportación o versión y `tema_id` vincula todas las versiones de una canción. Se añadió `etapa=publicada`, manteniendo `mezcla`, `master` y `demo`, para no atribuir una masterización desconocida. Los audios de FMA se describen como versiones publicadas, sin acreditar que sean mezclas sin masterizar ni másteres.

#### Corpus inicial y primera variable objetivo

Se verificaron **28 canciones de dos catálogos**, con CC BY 4.0 documentada por pista: 24 objetivos y cuatro referencias fijas. El [registro original](../../data/muestra/piloto/procedencia.csv) conserva atribución, URLs, licencia, fecha, hashes y validación técnica. Las referencias fueron «Window», «Transmission», «Fine» y «200K», de 1000 Handz, ajenas a las canciones objetivo.

| Conjunto del primer experimento | Canciones | Versiones/fragmentos | Etiqueta 0 | Etiqueta 1 |
| --- | ---: | ---: | ---: | ---: |
| Entrenamiento · 1000 Handz | 13 | 65 | 26 | 39 |
| Prueba · JMHBM / Beat Mekanik | 11 | 55 | 22 | 33 |
| Total de objetivos | 24 | 120 | 48 | 72 |
| Banco fijo de referencias | 4 | 4 | No se etiqueta | No se etiqueta |

Los predictores de la regresión logística fueron únicamente `delta_energia_grave_pp`, `delta_energia_subgrave_pp` y `delta_energia_medio_bajo_pp`, disponibles al analizar una pista nueva con referencias. Los identificadores, artista, procedencia, etiqueta y parámetros de transformación quedaron fuera. La etiqueta se registró en una tabla separada y se unió verificando `audio_id`, `tema_id`, hashes, duplicados, valores finitos y comparaciones perdidas. [Gold inicial de descriptores](../../resultados/entrega03/gold/descriptores.csv) y [comparaciones](../../resultados/entrega03/gold/comparaciones.csv).

El contexto fue `grupo=hip_hop_instrumental`, `etapa=publicada` y `seccion=pasaje_instrumental_activo`, sin afirmar que el tramo fuese un estribillo. Se analizó el intervalo 30–50 s del original. En los WAV ya recortados, `inicio_s=0` se refiere al archivo derivado; el inicio original se conserva en procedencia y en el registro de variantes.

#### Comprobación pequeña y ampliación progresiva

Para comprobar el nuevo recorrido se utilizaron cinco pistas existentes: se releyeron sus fichas, licencias, declaración instrumental, hashes y tramos activos. Se construyó un perfil técnico con tres canciones y dos de calibración y se generó un [informe de dos pasajes](../../resultados/ampliacion03/comprobacion_tecnica.json) de un archivo distinto. Esta comprobación técnica se separa de la evaluación musical.

Después se añadieron **16 pistas de dos catálogos nuevos**, pasando de **28 canciones / 2 catálogos a 44 / 4**:

| Catálogo atribuido por FMA | Canciones | Condiciones documentadas |
| --- | ---: | --- |
| 1000 Handz | 17 | Corpus anterior, CC BY 4.0 |
| JMHBM / Beat Mekanik | 11 | Corpus anterior, CC BY 4.0 |
| Alex Morgan | 8 nuevas | CC BY 4.0; las ocho declaran generación total o parcial mediante IA |
| HoliznaCC0 | 8 nuevas | CC0 1.0; reservadas para evaluación |

Se priorizaron las candidatas CC BY 4.0 y se admitió CC0 para incorporar otro catálogo autorizado. [Condiciones CC0](https://creativecommons.org/publicdomain/zero/1.0/deed.es). Seis candidatas de Loyalty Freak Music se descartaron porque no constaba `Instrumental Yes`; no se descargaron sus audios y su hash queda vacío. Se conservan título, artista, ficha, licencia, fecha, hash de ficha y motivo. No se presentan esos descartes como canciones escuchadas o técnicamente inválidas.

El [inventario consolidado](../../resultados/ampliacion03/gold/inventario_corpus.csv), la [procedencia nueva](../../data/muestra/perfil/procedencia_nueva.csv), las [candidatas con destino prefijado](../../data/muestra/perfil/candidatas_nuevas.csv) y los [descartes](../../data/muestra/perfil/descartes.csv) permiten revisar el proceso. La selección de estilo, instrumentalidad y comparabilidad fue documental: **no se realizó escucha auditiva**. La diversidad es limitada y un catálogo nuevo declara uso de IA.

#### Datos del perfil y entrada en el momento de uso

El [Gold de originales de la ampliación](../../resultados/ampliacion03/gold/descriptores_corpus.csv) contiene una fila por canción, medida sobre su MP3 publicado entre 30 y 50 s a su nivel original. No se utilizan los LUFS de los WAV atenuados del primer experimento como si fueran niveles publicados. El [Gold de evaluación](../../resultados/ampliacion03/gold/descriptores_evaluacion.csv) tiene una fila por versión controlada, con parámetros y hashes registrados por separado.

El modelo multivariable usa **cinco variables**: tres coordenadas ILR de cuatro partes espectrales —subgrave; grave; medios bajo y central juntos; presencia y agudo juntos— y dos métricas de dinámica, `cresta_db` y `rango_rms_db`. La base ortonormal de Helmert evita introducir porcentajes redundantes que suman 100 %. Se aplica un suelo fijo de 0,0001 puntos porcentuales antes del logaritmo para tratar ceros. Las seis bandas originales se conservan para mostrar el detalle. LUFS y pico quedan como contexto, no como predictores.

En uso solo se necesitan el archivo, los nombres e inicios de los pasajes y el contexto declarado. No se conoce necesariamente un original sin alterar: por ello, el cambio antes/después se usa para verificar las intervenciones, nunca como predictor. Los MP3, fichas completas, WAV, etiquetas y modelos serializados permanecen en `data/privado/`, excluido de Git; se conservan en el repositorio las atribuciones y tablas numéricas pequeñas.

### 3. Baseline y selección de modelos

#### Primera fase: umbral frente a regresión logística

El baseline predijo refuerzo cuando `delta_energia_grave_pp > umbral`. Los once candidatos prefijados fueron −30, −20, −10, 0, 5, 10, 15, 20, 30, 50 y 101 puntos porcentuales. Se seleccionó la mayor F1 media en validación agrupada de entrenamiento; en empate, el mayor umbral.

La alternativa fue una **regresión logística regularizada L2**, con `StandardScaler` dentro de un `Pipeline`, `C` en {0,1; 1; 10}, `lbfgs`, hasta 2.000 iteraciones y corte fijo de probabilidad en 0,5. El escalado y el ajuste se hicieron solo con el entrenamiento de cada fold; en empate se prefirió el menor `C`. Frente a una sola banda, la combinación permitía estudiar si la distribución espectral próxima a los graves aportaba información.

Ambos enfoques utilizaron los mismos cinco folds agrupados por `tema_id` y semilla **2026**. Antes del test se fijó elegir logística solo si mejoraba al menos 0,03 de F1 media y ganaba en al menos el 60 % de los folds; en otro caso, conservar el baseline.

| Enfoque | Ajuste elegido | F1 media interna | F1 por fold |
| --- | --- | ---: | --- |
| Baseline | Umbral −10 pp | 0,760000 | 0,750; 0,750; 0,750; 0,750; 0,800 |
| Logística | C = 0,1 | 0,670779 | 0,818182; 0,750; 0,750; 0,750; 0,285714 |

La logística perdió 0,089221 de F1 media y solo ganó en un fold. Se seleccionó el baseline antes del test. [Protocolo](../../resultados/entrega03/protocolo.json), [folds](../../resultados/entrega03/folds.json), [búsqueda](../../resultados/entrega03/busqueda_cv.csv) y [selección previa](../../resultados/entrega03/seleccion_antes_test.json). El test se utilizó para informar del rendimiento, no para reajustar ni cambiar esa elección.

#### Segunda fase: desviaciones por métrica frente a Mahalanobis

El nuevo baseline calcula, para las seis bandas y las dos métricas de dinámica, la desviación absoluta respecto a la mediana de ajuste dividida por `1,4826 × MAD`, con suelo de escala de 0,5 en las unidades de cada métrica. La puntuación es la mayor desviación individual, y el informe identifica las métricas que más se apartan. Los percentiles P05–P95 son contexto descriptivo; no son los umbrales de esa marca ni límites de calidad.

La alternativa combina **StandardScaler y distancia de Mahalanobis con covarianza Ledoit–Wolf regularizada** sobre las cinco variables descritas. Escalado, centro y covarianza se ajustan solo con originales de ajuste. La regularización es adecuada para no depender de una covarianza empírica inestable con tan pocas canciones. No se realiza una búsqueda amplia de parámetros. La distancia no es una probabilidad de defecto. [Referencia de LedoitWolf](https://scikit-learn.org/1.8/modules/generated/sklearn.covariance.LedoitWolf.html).

Para ambos enfoques, el umbral es el cuantil 0,90 superior de puntuaciones en **originales de calibración**, sin variantes ni datos de prueba. Con cuatro o seis canciones coincide con el máximo observado; no implica controlar al 10 % una tasa poblacional. El método de calibración es el mismo en ambos perfiles, aunque aumenta su cantidad y diversidad de datos.

El [protocolo previo de la ampliación](../../resultados/ampliacion03/protocolo.json) exige para mostrar automáticamente ML: mejora de al menos 10 puntos porcentuales en proporción de alteraciones marcadas frente al baseline ampliado; como máximo 25 % de marcas en originales y controles de ganancia; no empeorar más de 10 puntos la tasa de originales marcados por productor; invariancia al volumen con tolerancia 0,0001; y **al menos dos productores nuevos de prueba**. Este criterio no se relajó al ver los resultados. Si no se cumple, la inferencia sigue disponible expresamente con `--experimental`.

### 4. Validación y evaluación

#### Primera fase: prueba de clasificación con canciones reservadas

Se ajustó con 13 canciones de 1000 Handz y se reservaron 11 de JMHBM. Todas las versiones y fragmentos de una canción permanecieron juntos. Las cuatro referencias fueron ajenas a los objetivos. No hubo canciones compartidas entre entrenamiento, prueba y banco, ni artistas compartidos entre entrenamiento y prueba o entre prueba y banco. Entrenamiento y banco sí compartieron 1000 Handz, con canciones distintas. [Particiones](../../resultados/entrega03/particiones.csv) y [auditoría](../../resultados/entrega03/auditoria.json).

Cada objetivo generó cinco versiones: original de control, ganancia uniforme +3 dB y refuerzos de +1,5, +3 y +6 dB mediante peaking a 120 Hz, Q=0,7, en ambos canales. Todas usaron el mismo tramo y referencias. Una única ganancia común a la familia dejó −6 dBFS de margen de muestra. Se exportó todo, incluidas las referencias, a WAV float32 estéreo a 48 kHz, evitando que la codificación revelase la etiqueta.

La ejecución produjo **124/124 fragmentos válidos, 120 comparaciones y 0 incidencias**. El mayor pico verdadero fue −5,61 dBTP, sin muestras cercanas al máximo digital. El incremento mínimo medido en graves fue 1,195998 pp y el máximo cambio espectral absoluto de un control, 0,000001 pp. Los efectos aumentaron con la intensidad en cada canción. [Efectos y hashes](../../resultados/entrega03/efectos.csv).

La métrica principal fue **F1 de la clase 1**, acompañada de precisión, recall y matriz de confusión sobre las 11 canciones reservadas: 55 fragmentos, 33 positivos y 22 negativos.

| Enfoque | F1 | Precisión | Recall | TN | FP | FN | TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline seleccionado | 0,750000 | 0,600000 | 1,000000 | 0 | 22 | 0 | 33 |
| Logística | 0,756098 | 0,632653 | 0,939394 | 4 | 18 | 2 | 31 |
| Diagnóstico: siempre predecir 1 | 0,750000 | 0,600000 | 1,000000 | 0 | 22 | 0 | 33 |

Las matrices, con filas de clase real 0/1 y columnas de predicción 0/1, fueron **[[0, 22], [0, 33]]** y **[[4, 18], [2, 31]]**. [Métricas](../../resultados/entrega03/metricas.json), [matrices](../../resultados/entrega03/matrices_confusion.csv), [predicciones](../../resultados/entrega03/predicciones_evaluacion.csv) y [errores](../../resultados/entrega03/errores.csv).

El umbral marcó todos los fragmentos. Su F1 de 0,75 coincide con predecir siempre la clase positiva en un experimento con 60 % de positivos: **no demostró capacidad útil para discriminar**. La logística redujo cuatro FP a costa de dos FN y mejoró F1 solo 0,006098. El bootstrap de 500 remuestreos por canción dio [0,710526; 0,804878] para la logística. El intervalo [0,75; 0,75] del baseline refleja su predicción constante y la composición de las familias, no certeza de generalización.

| Enfoque | FP en originales (11) | FP en controles de volumen (11) | FN con +1,5 dB (11) | FN con +3 dB (11) | FN con +6 dB (11) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Umbral | 11 | 11 | 0 | 0 | 0 |
| Logística | 9 | 9 | 1 | 1 | 0 |

Los errores concretos explicaron la limitación:

- **F023_original · «Requiem for a Dream».** Sin refuerzo, tenía 53,546204 % de energía grave y delta 35,052417 pp. Ambos enfoques predijeron 1; la logística puntuó 0,857379. Es un FP respecto a la transformación, no evidencia de un defecto percibido.
- **F019_original · «Heavyweights».** Con 42,412541 % de energía grave y delta 23,918754 pp, ambos predijeron 1. Un balance original diferente al banco se confundió con un refuerzo añadido.
- **F023_volumen.** Ambos conservaron la predicción 1 tras la ganancia uniforme. El error ya estaba en el original; no demuestra que el volumen cambiase el balance tonal.
- **F022_refuerzo_1p5 y F022_refuerzo_3 · «Contact».** La logística dio FN con deltas 6,648712 y 10,234991 pp y puntuaciones 0,453860 y 0,499891. Se conservó el corte de 0,5; no se reajustó con esos fallos.

La bandera `grave_original_alto_segun_train` utilizó el percentil 75 de los originales de entrenamiento solo para revisar errores, nunca como predictor. Los [resultados por transformación](../../resultados/entrega03/metricas_por_transformacion.csv) completan el desglose. La vía alternativa de validación agrupada anidada quedó implementada para corpus pequeños y con pruebas técnicas, pero estos resultados proceden del test fijo.

#### Segunda fase: comparación limpia de perfiles inicial y ampliado

Los productores destinados a evaluación se fijaron antes de descargar y ajustar. Se verificaron ocho canciones de HoliznaCC0; el segundo catálogo reservado se descartó documentalmente. Ningún tema, hash ni productor de prueba participó en ajuste o calibración.

| Perfil | Canciones de ajuste | Canciones de calibración | Catálogos en el ajuste | Prueba común |
| --- | ---: | ---: | ---: | --- |
| Inicial | 8 | 4 | 2 | 8 canciones nuevas de HoliznaCC0 |
| Ampliado | 12 | 6 | 3 | Las mismas 8 canciones |

Con semilla 2026 se ordenaron temas por SHA-256 de `semilla|tema_id`: hasta cuatro de ajuste y dos de calibración por catálogo. El ajuste ampliado tiene cuatro de 1000 Handz, cuatro de JMHBM y cuatro de Alex Morgan; ninguno domina por número de canciones. Otras 18 canciones del inventario no intervienen. El perfil describe las 12 canciones ajustadas, no todas las 44. [Particiones](../../resultados/ampliacion03/particiones.csv), [perfil inicial](../../resultados/ampliacion03/perfil_inicial.json) y [perfil ampliado](../../resultados/ampliacion03/perfil_ampliado.json).

El test de JMHBM de la primera fase ya estaba consultado y se considera material conocido de desarrollo. No se reutiliza como prueba nueva. El test de HoliznaCC0 es ajeno al corpus inicial, aunque la evaluación sigue siendo exploratoria por cubrir solo un productor y carecer de etiquetas perceptivas.

Cada canción reservada produjo cinco versiones del mismo tramo: original de control, ganancia +3 dB, EQ de graves a 120 Hz con +1,5 y +6 dB y EQ de presencia a 4 kHz con +6 dB, ambas Q=0,7. Se aplicó la misma ganancia común a cada familia y formato WAV float32 estéreo a 48 kHz. El código comprobó pico verdadero por debajo de −1 dBTP, ausencia de muestras cercanas al máximo y efecto medible de cada EQ. Hay **40 versiones de ocho canciones**, no 40 canciones independientes. [Efectos y hashes](../../resultados/ampliacion03/efectos.csv).

Se evalúan proporciones de originales y controles marcados y respuesta a alteraciones, no F1 de calidad ni defectos auditivos. Estas medidas no se comparan directamente con la F1 del clasificador anterior: cambió el problema.

| Perfil / método | Originales marcados | Ganancia +3 dB | Graves +1,5 dB | Graves +6 dB | Presencia +6 dB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Inicial / baseline | 7/8 | 7/8 | 7/8 | 7/8 | 8/8 |
| Inicial / Mahalanobis | 2/8 | 2/8 | 2/8 | 7/8 | 5/8 |
| Ampliado / baseline | 2/8 | 2/8 | 2/8 | 0/8 | 3/8 |
| Ampliado / Mahalanobis | 1/8 | 1/8 | 1/8 | 7/8 | 4/8 |

[Métricas](../../resultados/ampliacion03/metricas.json), [desglose por productor](../../resultados/ampliacion03/metricas_por_productor.csv), [predicciones](../../resultados/ampliacion03/predicciones.csv) y [casos de revisión](../../resultados/ampliacion03/casos_revision.csv). El ML ampliado marca el 50 % de las variantes alteradas frente al 20,83 % del baseline: diferencia de 29,17 puntos. Una marca en un original no se denomina FP perceptivo porque no existe esa etiqueta auditiva.

La [comparación pareada](../../resultados/ampliacion03/comparacion_pareada.csv) separa las marcas heredadas del original de las que aparecen tras una alteración:

- **N011_original · «Autumn».** El baseline ampliado marca el original por `energia_agudo_pct`: desviación 6,874080 frente a 5,206977. Mahalanobis no lo marca: distancia 1,705325 frente a 3,109185. No se ha comprobado por oído cuál interpretación sería más útil.
- **N013_original · «Fractured».** Ambos marcan el original, con puntuaciones 7,299733 y 4,450856. La mayor desviación individual es `energia_medio_pct`. La marca persiste en el control de ganancia; ya estaba antes de subir el volumen.
- **Graves +6 dB.** Mahalanobis produce seis marcas nuevas entre siete originales no marcados; una de sus siete marcas totales ya existía. El baseline pasa de dos originales marcados a cero variantes marcadas: un cambio puede acercar el audio al perfil sin que eso signifique mejorar la mezcla.
- **Graves +1,5 dB.** No aparecen marcas nuevas sobre originales no marcados. La única marca de ML y las dos del baseline son heredadas. No se ha demostrado una detección útil de este cambio leve.
- **Presencia +6 dB.** El baseline produce una marca nueva entre seis originales no marcados; ML, tres entre siete. Sus tasas totales son 3/8 y 4/8.
- **Ganancia +3 dB.** Ningún método produce marcas nuevas. El máximo cambio absoluto de puntuación es 3,787723 × 10⁻⁷. LUFS y pico cambian, pero no son predictores; las marcas persistentes no se atribuyen al volumen.

Ampliar el corpus reduce las marcas en originales del 87,5 al 25 % en el baseline y del 25 al 12,5 % en ML. También reduce las alteraciones marcadas del 91,67 al 20,83 % y del 58,33 al 50 %. **La ampliación no mejora todas las medidas.** Cambian diversidad y calibración, y entra un catálogo que declara IA; no puede atribuirse el efecto únicamente al tamaño ni afirmar representatividad de la industria.

#### Comprobaciones técnicas y límites de la evidencia

No se realizaron escuchas A/B ni revisión auditiva de comparabilidad en ninguna fase. La primera evaluación se sostiene en 11 canciones de un productor y la ampliación en ocho de otro: las versiones de cada canción no son observaciones independientes. Instrumentación, arreglo, edición, selección documental y poca diversidad pueden condicionar los resultados.

La suite pasó de 11 pruebas iniciales a 23 pruebas técnicas de la ampliación, incluyendo separación, escalado solo con ajuste, controles de ganancia, varios pasajes y conservación de mediciones sin perfil comparable. El cierre añade dos pruebas de la huella de Gold, hasta **25 pruebas técnicas**. El [verificador del perfil](../../scripts/verificar_perfil.py) reconstruye perfiles y umbrales desde sus particiones y reproduce las predicciones. [Evidencia de la ampliación](../../resultados/ampliacion03/verificacion.json).

Para que la trazabilidad sea idéntica en Git y Windows, `hash_gold` del [protocolo](../../resultados/ampliacion03/protocolo.json) es el SHA-256 de `gold/descriptores_corpus.csv` sustituyendo solo los bytes CRLF por LF. No cambia ningún otro byte ni se reserializan registros. El código de construcción y el verificador comparten esa función; las pruebas comprueban la equivalencia LF/CRLF y que un cambio de dato altera la huella. Los hashes de los MP3 originales siguen siendo los de sus bytes íntegros. Esta corrección no modifica Gold ni los resultados de los experimentos.

La demo E02 siguió dando **3/3 fragmentos válidos, 1 comparación y 0 incidencias**, con cuatro CSV idénticos: `D001` frente a `D002|D003`, `delta_lufs_i = 1.75` y `delta_energia_grave_pp = 47.819939`. [Evidencia inicial](../../resultados/entrega03/verificacion_demo02.json). Esta compatibilidad y las pruebas unitarias no sustituyen la evaluación musical.

### 5. Decisión y uso en el producto

#### Decisión tras los dos experimentos

El primer experimento dejó seleccionado el umbral por validación interna, pero su comportamiento constante no justificó activar alertas. El resultado actual permite analizar un único archivo estéreo en varios pasajes y compararlos con un perfil fijo de hip-hop instrumental de versiones publicadas. Mahalanobis mide atipicidad respecto al corpus: en el perfil ampliado marcó **7/8 variantes de graves a +6 dB frente a 0/8 del baseline**. En seis casos la marca apareció tras el refuerzo; la séptima ya estaba en el original. Marcó **1/8 originales frente a 2/8 del baseline**. Estas cifras proceden de las [métricas publicadas](../../resultados/ampliacion03/metricas.json) y la [comparación pareada](../../resultados/ampliacion03/comparacion_pareada.csv), sin equiparar marcas totales y nuevas.

Se cumplen los criterios numéricos de mejora y control de ganancia, pero el criterio previo exigía **dos productores nuevos de prueba y solo se evaluó uno**. Por ello, `mostrar_ml=false`: la salida por defecto es descriptiva; la puntuación y el orden sugerido de escucha quedan en modo `--experimental`. No se reajustaron umbrales para superar el test.

El alcance es el de **44 canciones inventariadas, 12 de ajuste, seis de calibración y ocho de prueba de un productor nuevo** en el perfil ampliado. Algunas pistas declaran generación mediante IA y la comparabilidad se revisó documentalmente, sin escucha auditiva. Los rangos son observaciones del corpus, no estándares de la industria ni diagnósticos de calidad. El MVP utiliza estas diferencias como apoyo a la escucha del productor; la evidencia no permite prometer una priorización general fiable ni atribuir defectos a instrumentos.

La **Entrega 04** partirá del [informe real de dos pasajes](../../resultados/ampliacion03/informe_dos_pasajes.json) y del [contrato JSON publicado](../contrato_informe_perfil.schema.json) para diseñar cómo presentar el resultado. La interfaz pertenece a esa entrega; el análisis por CLI y su salida ya están implementados.

#### Resultado que consumiría el frontal

El [contrato actual de informe](../contrato_informe_perfil.schema.json), versión 2, describe un único archivo con perfil y contexto declarado, canciones y productores de ajuste y calibración y una lista de pasajes. Para cada uno devuelve nombre, inicio, fin y duración; seis bandas, LUFS, pico y dinámica; mediana, P05, P95 y deltas con unidades; baseline interpretable y, cuando se habilita expresamente, distancia ML. El grupo y la etapa no se infieren del audio.

El [informe real de dos pasajes](../../resultados/ampliacion03/informe_dos_pasajes.json) analiza `N009.mp3`, «Movement», de HoliznaCC0, en 30–50 y 60–80 s. El perfil tiene 12 canciones de ajuste y seis de calibración, de tres catálogos. En el pasaje A se conservan, por ejemplo, −13,45 LUFS y +0,58 dBTP del archivo publicado: son mediciones, no notas de calidad. Los nombres A y B no acreditan que sean verso o estribillo.

| Estado del pasaje | Qué debe comunicar el frontal |
| --- | --- |
| `comparacion_valida` | Hay mediciones y comparación con el perfil. Una desviación empírica no equivale a defecto. |
| `sin_perfil_comparable` | La etapa o grupo declarados quedan fuera del perfil; se conservan las mediciones sin deltas ni puntuación. |
| `sin_perfil_disponible` | Falta un perfil utilizable; las mediciones del audio válido siguen disponibles. |
| `audio_invalido` | El archivo o tramo no cumple los controles; se muestra el motivo sin inventar mediciones. Otros pasajes válidos se conservan. |
| `audio_del_ajuste` | El archivo participó en ajuste o calibración; se advierte que no es una inferencia independiente. |

La [prueba de contexto no comparable](../../resultados/ampliacion03/informe_sin_perfil_comparable.json) declara `mezcla` sobre el mismo archivo publicado para comprobar que se conservan las mediciones; no acredita haber adquirido una mezcla sin masterizar. El [informe experimental](../../resultados/ampliacion03/informe_experimental.json) muestra distancia y orden relativo. La puntuación ML no es una probabilidad calibrada de defecto.

El [contrato inicial de graves](../contrato_revision_graves.schema.json) se conserva por compatibilidad con el primer experimento y sus [ejemplos](../../resultados/entrega03/ejemplo_producto.json). Su alerta prioritaria permanece deshabilitada. La decisión actual se expresa mediante el informe completo, sin confundir los dos contratos ni sus objetivos.

#### Código, resultados y reproducción

El código original sigue en [piloto_ml.py](../../scripts/piloto_ml.py). La ampliación se organiza en [ampliar_corpus.py](../../scripts/ampliar_corpus.py), [perfil_audio.py](../../scripts/perfil_audio.py), [evaluar_perfil.py](../../scripts/evaluar_perfil.py) y [verificar_perfil.py](../../scripts/verificar_perfil.py). Las dependencias están fijadas en [requirements.txt](../../requirements.txt); se necesita FFmpeg y ffprobe en el PATH. El entorno registrado usa Python 3.13.2, NumPy 2.3.5, SciPy 1.17.0 y scikit-learn 1.8.0. [Auditoría del entorno](../../resultados/entrega03/auditoria.json).

Desde la raíz `entregas/MixCheck_Entrega02/`, en PowerShell, la preparación de los originales y la reproducción del primer experimento pueden hacerse así. La evaluación reproducida se guarda localmente para conservar las evidencias publicadas:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Solo si faltan los originales iniciales; el registro actualizado se guarda fuera de Git.
.\.venv\Scripts\python.exe scripts/adquirir_piloto.py --candidatas data/muestra/perfil/candidatas_iniciales.csv --registro data/privado/perfil/registro_inicial_actual.csv
.\.venv\Scripts\python.exe scripts/piloto_ml.py generar
.\.venv\Scripts\python.exe scripts/piloto_ml.py evaluar --test-artista JMHBM --resultados data/privado/piloto/reproduccion_historico
```

La ampliación y los informes se reproducen con los siguientes comandos. Si los nuevos audios y fichas ya están disponibles, puede sustituirse la adquisición por `scripts/ampliar_corpus.py --sin-red`:

```powershell
.\.venv\Scripts\python.exe scripts/perfil_audio.py comprobar --salida resultados/ampliacion03/comprobacion_tecnica.json
.\.venv\Scripts\python.exe scripts/ampliar_corpus.py
.\.venv\Scripts\python.exe scripts/perfil_audio.py preparar
.\.venv\Scripts\python.exe scripts/evaluar_perfil.py construir
.\.venv\Scripts\python.exe scripts/evaluar_perfil.py evaluar
.\.venv\Scripts\python.exe scripts/perfil_audio.py analizar --audio data/privado/perfil/originales/N009.mp3 --pasaje "A:30" --pasaje "B:60" --salida resultados/ampliacion03/informe_dos_pasajes.json
.\.venv\Scripts\python.exe scripts/perfil_audio.py analizar --audio data/privado/perfil/originales/N009.mp3 --pasaje "A:30" --pasaje "B:60" --etapa mezcla --salida resultados/ampliacion03/informe_sin_perfil_comparable.json
.\.venv\Scripts\python.exe scripts/perfil_audio.py analizar --audio data/privado/perfil/originales/N009.mp3 --pasaje "A:30" --pasaje "B:60" --experimental --salida resultados/ampliacion03/informe_experimental.json
.\.venv\Scripts\python.exe scripts/preparar_datos.py --manifiesto data/muestra/manifiesto_demo.csv --audios data/raw/demo --salida data/procesado/demo_verificacion_ampliacion --descargar
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scripts/verificar_perfil.py
```

Para un archivo propio se sustituye `--audio` y se añaden uno o más `--pasaje "Nombre:inicio"`. Los resultados de la primera fase están en `resultados/entrega03/` y los de la ampliación en `resultados/ampliacion03/`. Su separación evita mezclar evaluaciones y permite revisar toda la evidencia desde esta memoria única.

Quedan pendientes la escucha de comparabilidad, más productores nuevos reservados y, para hablar de problemas percibidos, anotaciones de escucha y una evaluación nueva. Los tests ya consultados no deben reutilizarse para reajustar y volver a informar como si fueran desconocidos. La siguiente entrega deberá diseñar cómo mostrar primero el balance por bandas y después sonoridad, picos y dinámica, identificando el tramo y los estados de resultado. La medición y el informe multipasaje ya funcionan; la interfaz, el emparejamiento entre versiones, el análisis mono y la atribución mediante stems siguen previstos.
