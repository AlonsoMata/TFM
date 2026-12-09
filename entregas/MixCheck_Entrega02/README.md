# MixCheck Personal

Proyecto del TFM del Máster EVOLVE. MixCheck Personal ayuda a revisar el balance tonal de versiones finales estéreo de hip-hop instrumental antes de publicar. El flujo calcula energía en seis bandas, sonoridad, pico verdadero, dinámica e indicadores de control sobre fragmentos de 20 segundos; los compara con referencias del mismo grupo, etapa y sección. Las memorias están en [Entrega 02 · Datos y preparación](docs/entregas/02_datos_y_preparacion.md) y [Entrega 03 · Machine Learning](docs/entregas/03_machine_learning.md).

La demo pública usa tres grabaciones de librosa de estilos distintos. El piloto de ML ya reúne **24 canciones objetivo y 4 referencias** de FMA, con CC BY 4.0 comprobada en cada ficha, de dos productores. [Procedencia y hashes](data/muestra/piloto/procedencia.csv). Se evaluaron un umbral y una regresión logística: F1 de test 0,750 y 0,756098, respectivamente. El umbral seleccionado marca todos los fragmentos de prueba. **El MVP mantiene la comparación descriptiva y las alertas automáticas deshabilitadas**; estas cifras no acreditan detección de un exceso de graves percibido.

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

## Preparar el piloto local

1. Reúne versiones publicadas estéreo de hip-hop instrumental con licencia comprobada y fragmentos comparables. Guarda los archivos en `data/privado/audio`. Si utilizas exportaciones propias de FL Studio, conserva WAV estéreo, preferiblemente a 44,1 o 48 kHz y 24 bits. Registra artista, título, ficha de origen, licencia, hash y modificaciones en documentación local vinculada a los identificadores.
2. Usa [manifiesto_plantilla.csv](data/muestra/manifiesto_plantilla.csv) como ejemplo de las columnas. Sus filas de dos estilos con `etapa=master` son ilustrativas y no representan el corpus final. Prepara el manifiesto local en `data/privado/manifiesto.csv` con los datos reales.
3. Usa `etapa=publicada` para versiones publicadas sin masterización acreditada. El validador también conserva `mezcla`, `master` y `demo`; publicar no justifica asignar `master`. La muestra técnica mantiene `demo`.
4. Elige un tramo activo de 20 segundos y anota dónde comienza. Usa etiquetas de sección coherentes con el arreglo instrumental. El script compara por coincidencia exacta de `grupo`, `etapa` y `seccion`. Comparte `tema_id` entre versiones de una canción y asigna un `audio_id` distinto a cada archivo. Si hay varias referencias elegibles de un mismo tema, el flujo elige la primera del manifiesto para ese contexto.

Con un manifiesto compatible con el código, ejecuta el flujo local y revisa `silver/validacion.csv` antes de analizar Gold:

```powershell
.\.venv\Scripts\python.exe scripts/preparar_datos.py --manifiesto data/privado/manifiesto.csv --audios data/privado/audio --salida data/privado/procesado
```

Cuando falte un objetivo previsto en `gold/comparaciones.csv`, revisa su incidencia y ajusta los datos o el manifiesto. La ejecución puede preparar los registros válidos aunque haya otros rechazados. La muestra pública comprueba el proceso técnico con músicas heterogéneas.

## Reproducir la Entrega 03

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

El contrato devuelve `comparacion_descriptiva` y `alerta_prioritaria=false`; una predicción experimental no dispara una alerta del MVP. Sin referencias elegibles devuelve `sin_referencias_comparables` con delta, predicción y puntuación `null`. Los contextos distintos del piloto devuelven `fuera_de_alcance` y los fragmentos inválidos se rechazan. La selección de referencias es documental; faltan revisión auditiva y más productores para validar una futura priorización de escucha.
