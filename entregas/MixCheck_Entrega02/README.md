# MixCheck Personal

Segunda entrega del TFM del Máster EVOLVE. MixCheck Personal ayuda a revisar el balance tonal de versiones finales estéreo de hip-hop instrumental antes de publicar. El flujo calcula energía en seis bandas, sonoridad, pico verdadero, dinámica e indicadores de control sobre fragmentos de 20 segundos; los compara con referencias del mismo grupo, etapa y sección. La detección de un refuerzo de graves y su evaluación quedan para la fase de modelado. La memoria de entrega está en [docs/entregas/02_datos_y_preparacion.md](docs/entregas/02_datos_y_preparacion.md).

La demo pública usa tres grabaciones de librosa de estilos distintos. El piloto final prevé reunir 20–30 canciones de hip-hop instrumental desde Free Music Archive, comprobando CC BY 4.0 en cada ficha, y 3–5 canciones adicionales como banco fijo de referencias si hay cobertura suficiente. El corpus todavía no está adquirido. La memoria recoge la [selección de fuentes y la discrepancia pendiente sobre la etapa](docs/entregas/02_datos_y_preparacion.md#2-fuentes-reales-y-viabilidad).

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

La ejecución documentada en PowerShell dio 3/3 fragmentos válidos, 1 comparación y 0 incidencias: `D001` frente a `D002|D003`, con `delta_lufs_i = 1.75` y `delta_energia_grave_pp = 47.819939`. Esta demo comprueba el flujo técnico; el piloto musical y la detección siguen pendientes.

| Salida | Contenido |
| --- | --- |
| `bronze/inventario.csv` | Trazabilidad de los audios consultables, hash y formato original |
| `silver/validacion.csv` | Incidencias de ingesta o preparación y motivos de objetivos sin referencias |
| `gold/descriptores.csv` | Una fila por fragmento de audio que ha superado los controles |
| `gold/comparaciones.csv` | Una fila por objetivo con al menos una referencia elegible |

## Preparar el piloto local

1. Reúne versiones publicadas estéreo de hip-hop instrumental con licencia comprobada y fragmentos comparables. Guarda los archivos en `data/privado/audio`. Si utilizas exportaciones propias de FL Studio, conserva WAV estéreo, preferiblemente a 44,1 o 48 kHz y 24 bits. Registra artista, título, ficha de origen, licencia, hash y modificaciones en documentación local vinculada a los identificadores.
2. Usa [manifiesto_plantilla.csv](data/muestra/manifiesto_plantilla.csv) como ejemplo de las columnas. Sus filas de dos estilos con `etapa=master` son ilustrativas y no representan el corpus final. Prepara el manifiesto local en `data/privado/manifiesto.csv` con los datos reales.
3. Resuelve la etapa antes de procesar: el código actual solo admite `mezcla`, `master` o `demo`. Para archivos publicados sin etapa acreditada habrá que adaptar el esquema y la validación en la fase siguiente. La publicación no justifica asignar `master` y `demo` corresponde a la muestra técnica.
4. Elige un tramo activo de 20 segundos y anota dónde comienza. Usa etiquetas de sección coherentes con el arreglo instrumental. El script compara por coincidencia exacta de `grupo`, `etapa` y `seccion`. Comparte `tema_id` entre versiones de una canción y asigna un `audio_id` distinto a cada archivo. Si hay varias referencias elegibles de un mismo tema, el flujo elige la primera del manifiesto para ese contexto.

Con un manifiesto cuyas etapas estén acreditadas y sean compatibles con el código, ejecuta el flujo local y revisa `silver/validacion.csv` antes de analizar Gold:

```powershell
.\.venv\Scripts\python.exe scripts/preparar_datos.py --manifiesto data/privado/manifiesto.csv --audios data/privado/audio --salida data/privado/procesado
```

Cuando falte un objetivo previsto en `gold/comparaciones.csv`, revisa su incidencia y ajusta los datos o el manifiesto. La ejecución puede preparar los registros válidos aunque haya otros rechazados. La muestra pública comprueba el proceso técnico con músicas heterogéneas.

En la fase siguiente se reutilizará Gold para comparar una regla sobre `delta_energia_grave_pp` con una regresión logística que detecte si se aplicó un refuerzo conocido de graves. Se prevén originales, variantes y, si es viable, un control con cambio de volumen, manteniendo todas las versiones y fragmentos de un `tema_id` en una única partición. Detectar esa alteración no acredita un exceso de graves percibido.
