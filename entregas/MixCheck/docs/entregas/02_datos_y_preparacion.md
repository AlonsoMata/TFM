# MixCheck Personal
## Entrega 02 · Datos y preparación

**Alonso Mata · Máster EVOLVE**

Esta memoria describe el cierre de la Entrega 02. La [Entrega 03](03_machine_learning.md) documenta la adquisición posterior de 24 canciones objetivo y 4 referencias, la adaptación de `etapa` y el experimento ejecutado; los planes de esta memoria deben leerse en ese contexto temporal. El [objetivo actual del producto](../../README.md) es apoyar la revisión de una mezcla estéreo mediante balance tonal, sonoridad, dinámica y picos, con revisión por secciones como evolución prevista. El piloto de hip-hop instrumental y el caso de EQ en graves delimitan la evidencia disponible, no el alcance general del producto.

MixCheck Personal ayuda a revisar el **balance tonal de versiones finales estéreo de hip-hop instrumental** antes de publicar. Compara fragmentos con referencias elegidas por el productor y muestra diferencias que merece la pena escuchar. El programa ya calcula energía por bandas, sonoridad, pico verdadero, dinámica e indicadores de control del fragmento. La detección de un refuerzo de graves aplicado de forma controlada queda para la fase de modelado; todavía no está validada.

### 1. Qué datos necesita el producto

La unidad de observación es **un fragmento estéreo de 20 segundos de una versión de una canción**. Cada archivo o exportación recibe un `audio_id` y todas las versiones de una misma canción comparten `tema_id`. El inicio del fragmento se anota a mano. Para comparar, el flujo necesita un objetivo y al menos una referencia de otro tema con los mismos valores de `grupo`, `etapa` y `seccion`.

Acotar el piloto a hip-hop instrumental facilita seleccionar referencias con una estética e instrumentación próximas. Dentro del estilo buscaré diversidad de productores, arreglos y balances de graves, evitando que el conjunto dependa de un único catálogo. La etiqueta de género será un primer filtro: la comparabilidad de cada fragmento se revisará también por escucha.

- **Imprescindibles:** audio estéreo con al menos 44,1 kHz y un tramo completo con suficiente actividad; identificación de canción y versión; rol de objetivo o referencia; contexto comparable; procedencia y condiciones de uso. El manifiesto exige `audio_id`, `tema_id`, `version`, `rol`, `grupo`, `etapa`, `seccion`, `inicio_s`, `archivo`, `fuente` y `permiso`.
- **Deseables:** información de la edición y de la producción, tempo, descripción del arreglo y notas de escucha. Ayudarán a seleccionar referencias e interpretar diferencias; actualmente no son columnas analíticas del flujo.

El histórico de versiones permitirá relacionar el original, las variantes y sus modificaciones. Cada versión se analizará como un fragmento independiente: no hace falta una serie temporal de publicaciones para calcular sus métricas. Conservar el vínculo mediante `tema_id` será imprescindible para comparar cambios sobre una misma canción y evitar fugas entre entrenamiento y prueba.

Llamaré a los archivos externos **versiones publicadas**. Solo los identificaré como másteres cuando pueda acreditar esa etapa; una diferencia en el estéreo final puede deberse al arreglo, a la mezcla o a la masterización.

### 2. Fuentes reales y viabilidad

| Fuente | Acceso y cobertura | Estabilidad, actualización y alternativa |
| --- | --- | --- |
| Colección de ejemplos de librosa · demo ejecutada | Descarga directa de tres grabaciones Ogg estéreo a 44,1 kHz mediante el [manifiesto público](../../data/muestra/manifiesto_demo.csv). Son grabaciones de estilos distintos para reproducir el proceso técnico. | Lote fijo con SHA-256. Los originales y los CSV están disponibles localmente. Si falla un enlace, se pueden usar copias con los mismos hashes; cualquier sustitución requerirá verificar su licencia y registrar un nuevo archivo y hash. |
| Free Music Archive · fuente seleccionada para el piloto | Selección manual de hip-hop instrumental y acceso al archivo desde la ficha de cada pista. Solo se incorporarán pistas cuya ficha documente **CC BY 4.0**, y se comprobarán formato, actividad y comparabilidad. La cobertura útil dependerá de esos controles y de la diversidad de productores. | Se trabajará con un lote identificado por versión, fecha de consulta y hash, sin depender de actualizaciones continuas. Los enlaces o archivos pueden cambiar. Si falla una descarga, se buscará otra copia autorizada del mismo archivo o una pista comparable con licencia comprobada, registrando la sustitución. |
| Exportaciones propias o archivos facilitados por productores · alternativa | Audio estéreo de hip-hop instrumental con permiso para análisis y modificaciones. Se documentará la versión y su etapa cuando se conozca. | Incorporación manual. Si FMA no aporta suficientes pistas elegibles, se recurrirá a esta vía o se reducirá el tamaño del experimento, dejando constancia de la cobertura alcanzada. |

Como comprobación inicial de viabilidad, las fichas indexadas de [«Window», de 1000 Handz](https://freemusicarchive.org/music/1000-handz/cc-by-free-to-use-melodic-rap-instrumentals/window-1/), y [«Way Up», de JMHBM](https://freemusicarchive.org/music/beat-mekanik/single/way-up/), consultadas el 7 de diciembre de 2026, indican carácter instrumental, género hip-hop o hip-hop beats y licencia Attribution 4.0 International. Son ejemplos de dos productores, pendientes de descarga y escucha; no constituyen un corpus adquirido ni acreditan la etapa de máster. Antes de incorporar cada pista se volverá a comprobar y registrar su ficha y licencia.

El **objetivo orientativo** es reunir **20–30 canciones distintas para el experimento** y, si hay suficientes pistas comparables, **3–5 canciones adicionales como banco fijo de referencias**. Estas últimas serán ajenas a las canciones de entrenamiento y prueba. El workspace contiene la demo de librosa y una plantilla de manifiesto; todavía no contiene el corpus del piloto. [FUENTES.md](../../data/muestra/FUENTES.md) conserva las atribuciones de la demo y un catálogo previo de candidatos que no equivale a esta selección final.

**Discrepancia identificada en esta entrega:** el validador original solo admitía `mezcla`, `master` o `demo` en `etapa`, y la [plantilla](../../data/muestra/manifiesto_plantilla.csv) usa `master` y ejemplos de dos estilos. Una versión publicada de FMA no acredita por sí sola que sea un máster. La [Entrega 03](03_machine_learning.md#2-datos-de-entrada-y-salida) resuelve la discrepancia añadiendo `publicada` al validador, conservando las categorías anteriores y los manifiestos de muestra. Esta categoría describe el estado de publicación.

### 3. Uso, privacidad y datos personales

La demo tiene documentadas tres grabaciones bajo **CC BY 3.0**, con autoría, título y enlaces en [FUENTES.md](../../data/muestra/FUENTES.md). Esta documentación corresponde a esos tres archivos. Para el nuevo corpus se comprobará **CC BY 4.0 por pista**, sin extender la licencia de un álbum o del catálogo a todos sus archivos. La atribución y la indicación de cambios se conservarán conforme a los términos de [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es).

Para cada incorporación registraré artista, título, URL de la ficha de origen, URL de descarga cuando exista, licencia y su enlace, fecha de comprobación y SHA-256 del archivo. Cada variante conservará el vínculo con su original y un registro del tipo de modificación, sus parámetros y su propio hash. El manifiesto ya contiene `fuente`, `permiso`, `url` y `sha256_esperado`; Bronze añade el `sha256` observado. `url` se usa para la descarga y no sustituye a la ficha de origen. El lector actual no conserva columnas adicionales, por lo que la ficha de procedencia y el registro de modificaciones se mantendrán como documentación local vinculada por `audio_id` y `tema_id`, pendiente de crear en la fase siguiente.

Los audios y sus variantes se procesarán localmente en `data/privado/`, junto con sus manifiestos y resultados. El [.gitignore](../../.gitignore) excluye `.venv/`, `__pycache__/`, `data/privado/`, `data/raw/` y `data/procesado/`; las muestras documentales de `data/muestra/` sí están en el repositorio. Artista y título se conservarán para atribución en el registro de procedencia; Gold usa identificadores internos. El piloto no necesita correos, nombres de colaboradores ni letras transcritas. Se comprobará por escucha el carácter instrumental y cualquier voz identificable que pudiera aparecer.

### 4. Del dato bruto al dato utilizable

El flujo está implementado en [scripts/preparar_datos.py](../../scripts/preparar_datos.py). Las rutas de salida de la tabla son relativas al directorio indicado mediante `--salida`.

| Capa | Preparación y salida |
| --- | --- |
| **Bronze · Originales e inventario** | Conservo los archivos tal como llegan. El manifiesto aporta identificadores, versión, contexto, fragmento y procedencia. `bronze/inventario.csv` conserva esos campos y añade el SHA-256 observado, el códec, los canales y la frecuencia de muestreo de los archivos que superan los controles previos al corte. La descarga opcional exige HTTPS y hash esperado; también se comprueba el hash de un archivo local cuando se declara. |
| **Silver · Validación y corte** | Compruebo columnas y valores obligatorios, rol y etapa admitidos, `inicio_s` finito y no negativo, `audio_id` repetidos y archivos idénticos a otro ya aceptado. Exijo estéreo de al menos 44,1 kHz. Recorto 20 segundos desde la muestra más cercana a `inicio_s` y compruebo longitud y muestras finitas. Divido el tramo en 50 bloques de 400 ms y exijo al menos 25 activos: su RMS debe superar tanto −70 dBFS como el RMS del bloque más fuerte menos 40 dB. `silver/validacion.csv` registra incidencias; el fragmento se procesa en memoria, sin guardar un audio Silver. |
| **Gold · Descriptores y comparación** | `gold/descriptores.csv` tiene una fila por fragmento válido, tanto objetivo como referencia, con identificación, contexto, inicio, duración y métricas. `gold/comparaciones.csv` tiene una fila por objetivo con al menos una referencia elegible. Exige coincidencia exacta de `grupo`, `etapa` y `seccion`, excluye el mismo `tema_id` del objetivo y toma la primera referencia elegible de cada tema en el orden del manifiesto. Si no hay referencias, registra una incidencia y omite esa comparación. |

| Variables de Gold | Qué aportan al análisis |
| --- | --- |
| `lufs_i`, `true_peak_dbtp` | Sonoridad integrada en LUFS y pico verdadero en dBTP, medidos sobre el fragmento decodificado antes de cualquier adaptación de nivel. Una diferencia de sonoridad se expresa en LU. Estos valores corresponden a los 20 segundos analizados. |
| `cresta_db`, `rango_rms_db` | Relación pico/RMS sobre los bloques activos y diferencia P90–P10 de su RMS en dB. Describen aspectos de la dinámica local. |
| `energia_*_pct` | Porcentajes de energía en seis bandas: subgrave (20–60 Hz), grave (60–250 Hz), medio bajo (250–500 Hz), medio (500–2.000 Hz), presencia (2.000–6.000 Hz) y agudo (6.000–20.000 Hz). Welch se calcula a 48 kHz, adaptando la frecuencia si hace falta; se promedia la potencia de ambos canales y se divide la energía de cada banda entre el total de esas seis bandas. |
| `bloques_activos_pct`, `muestras_cerca_fs_pct` | Indicadores de control, sin deltas frente a las referencias. El primero describe la actividad y sustenta el rechazo de fragmentos insuficientemente activos. El segundo cuenta muestras con amplitud absoluta de al menos 0,999; se registra para revisión, sin umbral de rechazo ni diagnóstico automático de clipping. |
| `n_referencias`, `referencia_ids`, `delta_*` | La comparación conserva el número y los `audio_id` de las referencias. Para cada métrica comparada calcula **objetivo menos mediana de las referencias**; con una sola referencia describe una diferencia entre dos pistas. |

Se comparan `lufs_i`, `true_peak_dbtp`, `cresta_db`, `rango_rms_db` y los seis porcentajes de energía. Sus diferencias son `delta_lufs_i` (LU), `delta_true_peak_dbtp`, `delta_cresta_db` y `delta_rango_rms_db` (dB), y `delta_energia_*_pp` (puntos porcentuales). En particular, `delta_energia_grave_pp` corresponde a **60–250 Hz**; la banda subgrave tiene su propio descriptor. El programa produce diferencias numéricas y todavía no aplica una regla de detección ni un modelo.

La sonoridad y el pico verdadero proceden de `input_i` e `input_tp` de `loudnorm`, sobre el fragmento a su nivel original. Las demás métricas se calculan sobre ese fragmento, con la adaptación a 48 kHz reservada al análisis espectral. El reparto porcentual de energía debería permanecer estable ante una ganancia uniforme sin saturación. La escucha A/B a nivel igualado será una comprobación posterior, sin sustituir las medidas originales de Gold.

**Evidencia de la demo ejecutada en PowerShell.** El flujo dio **3/3 fragmentos válidos, 1 comparación y 0 incidencias**. El objetivo `D001` se comparó con `D002|D003` y devolvió `delta_lufs_i = 1.75` y `delta_energia_grave_pp = 47.819939`, conservados en el [CSV de comparaciones](../../data/muestra/resultados/comparaciones.csv). Los cuatro CSV de ejemplo coinciden con los de `data/procesado/demo/`. Son evidencias de la ejecución y reproducibilidad del flujo técnico con grabaciones de estilos distintos; no validan la detección de alteraciones ni la comparabilidad musical del futuro piloto.

**Trabajo previsto para la fase de modelado.** Tras adquirir y verificar el corpus y resolver la etapa del manifiesto, generaré variantes con refuerzos conocidos de graves. Procesaré el original y las variantes con el mismo tramo y las mismas referencias, conservando parámetros y hashes. Si es viable, añadiré un control con cambio uniforme de volumen sin saturación para comprobar si la detección responde al cambio tonal. La etiqueta indicará **si se aplicó el refuerzo de graves**: 1 en las variantes con refuerzo y 0 en los originales y controles sin él.

Gold se reutilizará como tabla de variables, unida al registro previsto de modificaciones y etiquetas mediante `audio_id` y `tema_id`. Compararé una regla con umbral sobre `delta_energia_grave_pp` con una **regresión logística** a partir de variables de Gold. Los predictores, el umbral y los ajustes se elegirán con datos de entrenamiento; la evaluación usará canciones separadas por `tema_id`, manteniendo todas las versiones y fragmentos de una canción en una única partición. Si se reúne el banco fijo adicional, sus canciones quedarán fuera de entrenamiento y prueba y sus referencias serán las mismas para originales, variantes y controles. Si no se reúne, se revisará el diseño antes de entrenar, sin usar las canciones de prueba para elegir referencias. La generación de variantes, las etiquetas, la partición, el entrenamiento y la evaluación todavía están pendientes.

### 5. Riesgos y limitaciones

Falta reunir y verificar las 20–30 canciones y el posible banco de 3–5 referencias, incluidos permisos, formato, comparabilidad y representación de la etapa.\
El piloto cubre un solo estilo; sus resultados no se generalizarán automáticamente a música vocal u otros géneros.\
El arreglo y la instrumentación pueden cambiar las métricas; 20 segundos describen una sección y una diferencia no identifica por sí sola su causa.\
Si una fuente deja de estar disponible, usaré copias autorizadas o pistas equivalentes verificadas y documentaré la sustitución; si no hay cobertura, reduciré el experimento.\
Detectar un refuerzo aplicado de forma controlada no demuestra que una canción tenga un exceso de graves percibido; esa interpretación requiere escucha.
