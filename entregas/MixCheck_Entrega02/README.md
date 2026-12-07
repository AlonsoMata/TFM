# MixCheck Personal

Segunda entrega del TFM del Máster EVOLVE. El flujo convierte fragmentos de mezclas estéreo en variables de audio y los compara con referencias del mismo grupo, etapa y sección. La memoria de entrega está en [docs/entregas/02_datos_y_preparacion.md](docs/entregas/02_datos_y_preparacion.md).

## Reproducir la muestra pública

Necesitas Python 3.11 o superior y FFmpeg con `ffmpeg` y `ffprobe` en el PATH. El piloto se ha comprobado con FFmpeg 7.1.5.

Desde la carpeta de este README, en PowerShell, puedes instalar las dependencias y ejecutar el flujo en cuatro líneas. En macOS o Linux, usa `python3` para crear el entorno y sustituye `.\.venv\Scripts\python.exe` por `.venv/bin/python`.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ffmpeg -version
.\.venv\Scripts\python.exe scripts/preparar_datos.py --manifiesto data/muestra/manifiesto_demo.csv --audios data/raw/demo --salida data/procesado/demo --descargar
```

La descarga verifica los SHA-256 declarados en el manifiesto. Si ya tienes los archivos originales dentro de `data/raw/demo`, ejecuta el mismo comando sin `--descargar`. Los CSV de ejemplo que se reproducen con este comando están en [data/muestra/resultados](data/muestra/resultados/). Los audios de la muestra tienen procedencia y atribución en [data/muestra/FUENTES.md](data/muestra/FUENTES.md).

| Salida | Contenido |
| --- | --- |
| `bronze/inventario.csv` | Trazabilidad de los audios consultables, hash y formato original |
| `silver/validacion.csv` | Incidencias de ingesta o preparación y motivos de objetivos sin referencias |
| `gold/descriptores.csv` | Una fila por fragmento de audio que ha superado los controles |
| `gold/comparaciones.csv` | Una fila por objetivo con al menos una referencia elegible |

## Ejecutar con exportaciones de FL Studio

1. Exporta en WAV estéreo las versiones finales que quieras revisar, preferiblemente a 44,1 o 48 kHz y 24 bits. Para el piloto, reúne másteres autorizados en el mismo estilo que cada objetivo y registra la etapa como `master`. Guarda los archivos en `data/privado/audio`. Consulta el [catálogo de fuentes candidatas](data/muestra/FUENTES.md#referencias-candidatas-para-el-piloto).
2. Copia [manifiesto_plantilla.csv](data/muestra/manifiesto_plantilla.csv) a `data/privado/manifiesto.csv`. Sus filas ilustran el formato con dos estilos. Sustituye las rutas, los segundos de inicio y el resto de datos por los de tus exportaciones.
3. Elige un tramo activo de 20 segundos y anota dónde comienza. Usa etiquetas de sección coherentes, por ejemplo `estribillo`. El script compara por coincidencia exacta de `grupo`, `etapa` y `seccion`. Usa el mismo valor de `grupo` para un objetivo y sus referencias del mismo estilo. Si registras varias versiones de una canción, comparte su `tema_id` y asigna un `audio_id` distinto a cada exportación. Si hay varias versiones elegibles de una referencia, el flujo elige la primera del manifiesto para ese tema y contexto.
4. Ejecuta el flujo local y revisa `silver/validacion.csv` antes de analizar Gold.

```powershell
.\.venv\Scripts\python.exe scripts/preparar_datos.py --manifiesto data/privado/manifiesto.csv --audios data/privado/audio --salida data/privado/procesado
```

Cuando falte un objetivo previsto en `gold/comparaciones.csv`, revisa su incidencia y ajusta los datos o el manifiesto. La ejecución puede preparar los registros válidos aunque haya otros rechazados. La muestra pública comprueba el proceso técnico con músicas heterogéneas.
