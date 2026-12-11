# MixCheck Personal

## MVP funcional

La aplicación local está en [app/](app/) y conserva el diseño de la Entrega 04 como evidencia independiente. Permite cargar un archivo estéreo, declarar su etapa, añadir o quitar pasajes de 20 segundos y consultar el informe real del analizador Python. Cambiar de pasaje actualiza el panel sin recalcular. El detalle de Mahalanobis requiere una selección experimental explícita.

Desde `entregas/MixCheck/`, con **Python 3.13 y FFmpeg/ffprobe en el PATH**, arranca en PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\iniciar_mvp.ps1
```

Abre **http://127.0.0.1:8765**. El comando crea `.venv-mvp`, instala las dependencias fijadas y reconstruye/verifica el perfil ampliado con el Gold publicado; **no necesita descargar FMA**. Los paquetes requieren conexión la primera vez. Para las pruebas de audio nuevo, usa un archivo estéreo propio de al menos 40 segundos y los pasajes A=0 y B=20. Para probar de principio a fin sin disponer de música, el [guion de demo](docs/mvp/demo.md) incluye un comando que genera un archivo sintético.

- Para comparar con tus pistas, elige el estilo y la etapa y selecciona de uno a cinco MP3 en **Referencias propias**. Arrastra la selección de 20 s sobre cada forma de onda y usa **Escuchar referencia** para comprobarla. El informe colorea las seis bandas por cercanía tonal a la referencia seleccionada o a la mediana de las válidas, y muestra cuatro métricas de contexto.
- [Prueba del perfil congelado con un segundo productor y requisitos para un perfil de reguetón vocal](resultados/segundo_productor/README.md).
- [Arranque desde clon limpio, arquitectura, versiones y diagnóstico](docs/mvp/README.md).
- [Guion breve de demo](docs/mvp/demo.md).
- [Inventario provisional de evidencias y límites de la evaluación](docs/mvp/evidencias.md).
- [Verificación automática del MVP](https://github.com/AlonsoMata/TFM/actions/workflows/mixcheck-mvp.yml).

Comandos separados, una vez preparado el entorno:

```powershell
.\.venv-mvp\Scripts\python.exe scripts/iniciar_mvp.py --comprobar
.\.venv-mvp\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv-mvp\Scripts\python.exe scripts/perfil_mvp.py verificar
```

Las secciones siguientes conservan la reproducción de las entregas anteriores y del corpus completo. El recorrido de la demo utiliza la entrada funcional anterior; el HTML de la Entrega 04 sigue siendo un mockup.

## Proyecto y entregas anteriores

Proyecto del TFM del Máster EVOLVE. **MixCheck Personal es un asistente de revisión de mezcla estéreo para productores musicales.** Ayuda a revisar el balance tonal, la sonoridad, la dinámica y los picos, comparar pasajes con referencias pertinentes y orientar la escucha antes de dar una mezcla por terminada. Su propuesta de valor es que el productor entienda qué diferencias hay frente a la referencia, en qué pasaje aparecen y qué conviene escuchar. Las medidas apoyan el criterio de un ingeniero; una diferencia en el estéreo no permite por sí sola atribuir su causa a la voz, el bajo o el bombo ni ofrecer un diagnóstico completo de la mezcla.

El preparador de E02 calcula energía en seis bandas, sonoridad integrada, pico verdadero y dinámica en fragmentos de 20 segundos y compara con referencias explícitas elegibles. La **ampliación funcional de E03** recibe un único archivo estéreo y uno o varios pasajes elegidos por el usuario, con nombre e inicio, y devuelve un solo informe frente al perfil fijo **hip-hop instrumental · versiones publicadas**. Los rangos del corpus son empíricos: no son estándares oficiales ni notas de calidad. La medición descriptiva sigue disponible cuando el contexto no encaja en el perfil. Las memorias están en [Entrega 02](docs/entregas/02_datos_y_preparacion.md) y [Entrega 03 · proceso completo](docs/entregas/03_machine_learning.md), que reúne el experimento inicial de EQ y la ampliación al perfil fijo en un único documento.

El alcance del producto es más amplio que la evidencia musical disponible. La demo pública usa tres grabaciones de librosa de estilos distintos y comprueba el flujo técnico. El **primer caso de validación de ML** estudió un refuerzo de graves aplicado por EQ sobre **24 canciones objetivo y 4 referencias** de hip-hop instrumental de FMA, de dos productores. Son versiones publicadas, con `etapa=publicada`, sin acreditar que sean mezclas sin masterizar ni másteres. [Procedencia y hashes](data/muestra/piloto/procedencia.csv). Se evaluaron un umbral y una regresión logística: F1 de test 0,750 y 0,756098, respectivamente. El umbral marcó los 22 negativos y la logística, 18. **El MVP utiliza diferencias descriptivas para guiar la escucha y mantiene las alertas desactivadas**. Esta evaluación no valida otros géneros, la revisión de una mezcla completa ni un diagnóstico de exceso de graves percibido.

## Reproducir la muestra pública

Necesitas Python 3.11 o superior y FFmpeg con `ffmpeg` y `ffprobe` en el PATH. Registra la versión de FFmpeg junto a los resultados para identificar el entorno de ejecución.

Desde la carpeta de este README, en PowerShell, puedes instalar las dependencias y ejecutar el flujo en cuatro líneas. En macOS o Linux, usa `python3` para crear el entorno y sustituye `.\.venv\Scripts\python.exe` por `.venv/bin/python`.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ffmpeg -version
.\.venv\Scripts\python.exe scripts/preparar_datos.py --manifiesto data/muestra/manifiesto_demo.csv --audios data/raw/demo --salida data/procesado/demo --descargar
```

La descarga verifica los SHA-256 declarados en el manifiesto. Si ya tienes los archivos originales dentro de `data/raw/demo`, ejecuta el mismo comando sin `--descargar`. Los CSV de ejemplo que se reproducen con este comando están en [data/muestra/resultados](data/muestra/resultados/). Los audios de la muestra tienen procedencia y atribución en [data/muestra/FUENTES.md](data/muestra/FUENTES.md).

La ejecución documentada en PowerShell dio 3/3 fragmentos válidos, 1 comparación y 0 incidencias: `D001` frente a `D002|D003`, con `delta_lufs_i = 1.75` y `delta_energia_grave_pp = 47.819939`. La comprobación de compatibilidad de la Entrega 03 reprodujo los cuatro CSV de muestra. Esta demo comprueba el flujo técnico y no se utiliza para evaluar el modelo.

| Salida | Contenido |
| --- | --- |
| `bronze/inventario.csv` | Trazabilidad de los audios consultables, hash y formato original |
| `silver/validacion.csv` | Incidencias de ingesta o preparación y motivos de objetivos sin referencias |
| `gold/descriptores.csv` | Una fila por fragmento de audio que ha superado los controles |
| `gold/comparaciones.csv` | Una fila por objetivo con al menos una referencia elegible |

El preparador original sigue rechazando `audio_id` repetidos y archivos idénticos ya aceptados. La ampliación reutiliza sus funciones de medición para varios cortes del mismo archivo y los reúne sin duplicar filas de aquel manifiesto ni modificar su comportamiento. Los nombres de sección los introduce el usuario; no se detectan versos o estribillos automáticamente.

## Preparación original de E02 con referencias explícitas

1. Reúne el audio estéreo que quieras revisar y referencias autorizadas y pertinentes para su estilo, etapa y sección. Guarda los archivos en `data/privado/audio`. Si utilizas exportaciones propias de FL Studio, conserva WAV estéreo, preferiblemente a 44,1 o 48 kHz y 24 bits. Registra procedencia, versión, condiciones de uso y hash. El corpus de hip-hop instrumental publicado de la Entrega 03 es un caso específico dentro de este objetivo general.
2. Usa [manifiesto_plantilla.csv](data/muestra/manifiesto_plantilla.csv) como ejemplo de las columnas. Sus filas de dos estilos con `etapa=master` son ilustrativas y no representan el corpus final. Prepara el manifiesto local en `data/privado/manifiesto.csv` con los datos reales.
3. Declara la etapa que puedas justificar: `mezcla` o `master` cuando corresponda, y `publicada` para versiones publicadas sin masterización acreditada. El piloto conserva `etapa=publicada`; publicar no justifica asignar `master`. La muestra técnica mantiene `demo`.
4. Elige un tramo activo de 20 segundos y anota dónde comienza. Usa etiquetas de sección coherentes con el arreglo instrumental. El script compara por coincidencia exacta de `grupo`, `etapa` y `seccion`. Comparte `tema_id` entre versiones de una canción y asigna un `audio_id` distinto a cada archivo. Si hay varias referencias elegibles de un mismo tema, el flujo elige la primera del manifiesto para ese contexto.

Con un manifiesto compatible con el código, ejecuta el flujo local y revisa `silver/validacion.csv` antes de analizar Gold:

```powershell
.\.venv\Scripts\python.exe scripts/preparar_datos.py --manifiesto data/privado/manifiesto.csv --audios data/privado/audio --salida data/privado/procesado
```

Cuando falte un objetivo previsto en `gold/comparaciones.csv`, revisa su incidencia y ajusta los datos o el manifiesto. La ejecución puede preparar los registros válidos aunque haya otros rechazados. La muestra pública comprueba el proceso técnico con músicas heterogéneas.

## Perfil fijo y análisis de varios pasajes

El inventario pasa de **28 canciones / 2 catálogos** a **44 / 4**, con **16 pistas nuevas de dos catálogos**. Se añaden ocho de Alex Morgan con CC BY 4.0 y generación mediante IA declarada, y ocho de HoliznaCC0 con CC0 1.0, reservadas completas para prueba. Seis candidatas de otro catálogo se descartaron por falta de declaración instrumental. No se realizó escucha auditiva. [Inventario](resultados/ampliacion03/gold/inventario_corpus.csv), [procedencia nueva](data/muestra/perfil/procedencia_nueva.csv) y [descartes](data/muestra/perfil/descartes.csv).

El perfil ampliado ajusta 12 canciones y calibra con seis, con cuatro y dos por catálogo de desarrollo. Las ocho canciones de prueba pertenecen a un productor nuevo y quedan fuera de ambos perfiles. El ML usa tres coordenadas composicionales de balance tonal y dos de dinámica, escalado y covarianza Ledoit–Wolf regularizada. LUFS y pico son contexto, no predictores. Se compara con un baseline de desviaciones individuales en idénticas particiones.

En la prueba, el ML ampliado marca 1/8 originales frente a 2/8 del baseline, y 7/8 refuerzos fuertes de graves frente a 0/8. No genera marcas nuevas por ganancia uniforme. Solo hay un productor de prueba: no se cumple la cobertura mínima prefijada de dos, por lo que la salida principal sigue siendo descriptiva y **la puntuación ML requiere `--experimental`**. Una marca indica diferencia frente al corpus, no defecto percibido. [Métricas](resultados/ampliacion03/metricas.json), [comparación pareada](resultados/ampliacion03/comparacion_pareada.csv) y [análisis de casos](resultados/ampliacion03/analisis_errores.md).

Desde la carpeta de este README:

```powershell
# Solo si faltan los audios iniciales; el registro actualizado se guarda localmente.
.\.venv\Scripts\python.exe scripts/adquirir_piloto.py --candidatas data/muestra/perfil/candidatas_iniciales.csv --registro data/privado/perfil/registro_inicial_actual.csv
.\.venv\Scripts\python.exe scripts/perfil_audio.py comprobar --salida resultados/ampliacion03/comprobacion_tecnica.json
.\.venv\Scripts\python.exe scripts/ampliar_corpus.py
# Con las nuevas fichas y audios ya disponibles, usar --sin-red en su lugar.
.\.venv\Scripts\python.exe scripts/perfil_audio.py preparar
.\.venv\Scripts\python.exe scripts/evaluar_perfil.py construir
.\.venv\Scripts\python.exe scripts/evaluar_perfil.py evaluar
.\.venv\Scripts\python.exe scripts/perfil_audio.py analizar --audio data/privado/perfil/originales/N009.mp3 --pasaje "A:30" --pasaje "B:60" --salida resultados/ampliacion03/informe_dos_pasajes.json
# Misma medición con contexto declarado fuera del perfil; no convierte el archivo en una mezcla sin masterizar.
.\.venv\Scripts\python.exe scripts/perfil_audio.py analizar --audio data/privado/perfil/originales/N009.mp3 --pasaje "A:30" --pasaje "B:60" --etapa mezcla --salida resultados/ampliacion03/informe_sin_perfil_comparable.json
# Modo experimental explícito: distancia y orden relativo sugerido, no puntuación de calidad.
.\.venv\Scripts\python.exe scripts/perfil_audio.py analizar --audio data/privado/perfil/originales/N009.mp3 --pasaje "A:30" --pasaje "B:60" --experimental --salida resultados/ampliacion03/informe_experimental.json
.\.venv\Scripts\python.exe scripts/preparar_datos.py --manifiesto data/muestra/manifiesto_demo.csv --audios data/raw/demo --salida data/procesado/demo_verificacion_ampliacion
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scripts/verificar_perfil.py
```

Para un archivo propio, sustituye `--audio` por su ruta y añade uno o más `--pasaje "Nombre:inicio"`. El usuario declara grupo y etapa; el código no los infiere. Con `--etapa mezcla`, otro `--grupo` o un perfil ausente, conserva las mediciones y explica por qué no compara. Los pasajes inválidos incluyen su motivo sin perder los válidos. El [contrato nuevo](docs/contrato_informe_perfil.schema.json) expone perfil, etapa, número de canciones y productores, tramo, seis bandas, sonoridad, pico y dinámica, con rangos y deltas cuando hay un perfil comparable. [Informe real de dos pasajes](resultados/ampliacion03/informe_dos_pasajes.json) y [verificación](resultados/ampliacion03/verificacion.json).

Los audios, fichas completas, transformaciones y modelos quedan en `data/privado/`. Gold y resultados de esta ampliación se guardan en `resultados/ampliacion03/`, separados del primer experimento. La [memoria única de la Entrega 03](docs/entregas/03_machine_learning.md) explica ambas fases, sus decisiones, métricas, errores y continuidad hacia el MVP dentro de los cinco apartados oficiales.

La huella `hash_gold` del [protocolo de la ampliación](resultados/ampliacion03/protocolo.json) es el SHA-256 de los bytes de `resultados/ampliacion03/gold/descriptores_corpus.csv`, sustituyendo únicamente CRLF por LF. Se conservan todos los demás bytes, incluidos codificación, BOM, espacios y orden de registros; no se parsea ni reserializa el CSV. Así coincide en Git y en una copia de trabajo de Windows. Esta normalización solo se aplica a esa huella de Gold: los hashes de MP3, WAV y fichas siguen calculándose sobre los bytes íntegros de cada archivo. El [verificador](scripts/verificar_perfil.py) utiliza la misma función que genera el protocolo para comprobarla.

## Experimento histórico de EQ: compatibilidad

Desde la carpeta de este README, con FFmpeg en el PATH y las dependencias instaladas:

```powershell
# Primera prueba de descarga en un registro local separado (opcional).
.\.venv\Scripts\python.exe .\scripts\adquirir_piloto.py --limite 3 --raiz .\data\privado\prueba_descarga --registro .\data\privado\prueba_descarga\procedencia.csv
# Corpus declarado: comprueba las fichas y los hashes ya publicados.
.\.venv\Scripts\python.exe .\scripts\adquirir_piloto.py
# Si ya existen los originales y fichas locales, usa --sin-red en su lugar.
.\.venv\Scripts\python.exe .\scripts\piloto_ml.py generar
.\.venv\Scripts\python.exe .\scripts\piloto_ml.py evaluar --test-artista JMHBM
.\.venv\Scripts\python.exe -B -m unittest discover -s .\tests -v
.\.venv\Scripts\python.exe .\scripts\verificar_entrega03.py
```

Los originales, WAV, manifiestos de variantes y modelo ajustado se guardan en `data/privado/piloto/`, fuera de Git. Las [candidatas](data/muestra/piloto/candidatas.csv) fijan las cuatro referencias antes de evaluar; las [incidencias de adquisición](data/muestra/piloto/incidencias_adquisicion.csv) justifican diez descartes. `generar` exporta original, control de volumen y tres refuerzos por canción, verifica margen de pico y efecto espectral, y llama al flujo de la Entrega 02. `evaluar` comprueba la unión por identificadores y separa por canción y productor: 13 temas de entrenamiento, 11 de test y 4 referencias ajenas a ambos conjuntos. No se usa librosa para evaluar ML.

| Resultado | Archivo |
| --- | --- |
| Métricas y matrices | [metricas.json](resultados/entrega03/metricas.json), [matrices_confusion.csv](resultados/entrega03/matrices_confusion.csv) |
| Protocolo y selección antes del test | [protocolo.json](resultados/entrega03/protocolo.json), [seleccion_antes_test.json](resultados/entrega03/seleccion_antes_test.json) |
| Particiones y validación interna | [particiones.csv](resultados/entrega03/particiones.csv), [folds.json](resultados/entrega03/folds.json), [busqueda_cv.csv](resultados/entrega03/busqueda_cv.csv) |
| Predicciones y errores | [predicciones_evaluacion.csv](resultados/entrega03/predicciones_evaluacion.csv), [analisis_errores.md](resultados/entrega03/analisis_errores.md) |
| Gold del piloto y controles | [Gold](resultados/entrega03/gold/), [auditoria.json](resultados/entrega03/auditoria.json), [efectos.csv](resultados/entrega03/efectos.csv) |
| Contrato para el frontal | [Esquema JSON](docs/contrato_revision_graves.schema.json), [ejemplo real](resultados/entrega03/ejemplo_producto.json), [sin referencias](resultados/entrega03/ejemplo_sin_referencias.json) |
| Verificación de resultados | [verificacion.json](resultados/entrega03/verificacion.json), [script](scripts/verificar_entrega03.py) |

La inferencia consume Gold y el modelo local generado por `evaluar`:

```powershell
.\.venv\Scripts\python.exe .\scripts\piloto_ml.py predecir --audio-id F002_original --descriptores .\data\privado\piloto\preparado\gold\descriptores.csv --comparaciones .\data\privado\piloto\preparado\gold\comparaciones.csv --salida .\data\privado\piloto\salida_producto.json
```

El contrato experimental devuelve `comparacion_descriptiva` y `alerta_prioritaria=false`; una predicción no dispara una alerta del MVP. Sin referencias elegibles devuelve `sin_referencias_comparables` con delta, predicción y puntuación `null`. Los contextos distintos del piloto devuelven `fuera_de_alcance` en esa inferencia, aunque puedan ser válidos para la preparación descriptiva de la Entrega 02. Un fragmento inválido se rechaza. La selección de referencias del experimento es documental; faltan revisión auditiva y más productores para validar una futura priorización de escucha.

## Continuidad hacia el frontal y la revisión por secciones

La [Entrega 04 · Diseño del frontal y experiencia de usuario](docs/entregas/04_diseno_frontal_ux.md) documenta los cinco apartados oficiales y presenta un [mockup de escritorio con datos reales de E03](docs/entregas/assets/mixcheck_mockup_04.png), la [misma vista sin comparación pertinente](docs/entregas/assets/mixcheck_mockup_04_sin_comparacion.png) y el [HTML de diseño](docs/entregas/assets/mixcheck_mockup_04.html). El recorrido es **elegir un archivo, declarar su etapa y definir pasajes → analizar con el perfil fijo → ver primero las seis bandas → consultar sonoridad, pico y dinámica → decidir qué escuchar**. El HTML permite revisar A/B y el detalle experimental de informes ya guardados; sus controles de análisis son ilustrativos. La integración con el CLI corresponde al MVP final.

El [apartado 5 de la Entrega 03](docs/entregas/03_machine_learning.md#5-decisión-y-uso-en-el-producto) y el contrato nuevo documentan métricas, tramos y estados. El contrato histórico de graves se mantiene sin cambios y no limita el informe nuevo. Las marcas empíricas y distancias no son diagnósticos; la priorización ML queda experimental.

| Ampliación prevista | Decisión que ayudaría a tomar | Evidencia necesaria para validarla |
| --- | --- | --- |
| Comparación entre versiones y secciones musicales equivalentes | Qué cambió entre exportaciones en verso o estribillo | El informe ya reúne pasajes de un archivo. Faltan emparejamiento entre versiones, criterios de secciones equivalentes y revisión de productores; no se detecta automáticamente la estructura musical. |
| Compatibilidad estéreo/mono | Si conviene revisar el balance al escuchar la mezcla en mono | Definir la suma a mono y el nivel de comparación, contrastar las medidas y realizar escuchas. El flujo actual exige entrada estéreo. |
| Métricas por instrumento mediante stems | Qué pista o instrumento merece una revisión específica | Stems autorizados y sincronizados, relación documentada con la mezcla y contraste auditivo. Las métricas actuales del estéreo no permiten esa atribución. |
| Priorización mediante ML con etiquetas de escucha | Qué pasajes revisar primero según problemas percibidos | Etiquetas perceptivas definidas con productores y evaluación nueva con canciones y productores separados. La etiqueta de EQ aplicada del primer experimento no sustituye esas anotaciones. |
