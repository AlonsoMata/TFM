# MixCheck Personal
## Entrega 02 · Datos y preparación

**Alonso Mata · Máster EVOLVE**

Cuando llevo varias horas trabajando en una mezcla, me cuesta distinguir una decisión artística de una diferencia que merece una última escucha. MixCheck Personal compara un tramo del audio con referencias elegidas por el productor y devuelve diferencias medibles. El primer piloto evalúa el sonido de versiones finales masterizadas de varios estilos. En esta entrega preparo los datos para estudiar qué diferencias son suficientemente informativas como para orientar esa revisión.

### 1. Qué datos necesita el producto

La unidad de observación es **un fragmento estéreo de 20 segundos de una versión de un tema**. Cada exportación recibe un `audio_id` y todas las versiones de una misma canción comparten `tema_id`. Para comparar, necesito un audio objetivo y al menos una referencia de otro tema, con el mismo grupo musical, etapa de producción y tipo de sección. El punto de inicio se anota a mano. Así puedo comparar estribillos activos de másteres de pop con otras referencias de pop de producción y arreglo similares.

También son imprescindibles la procedencia y las condiciones de uso. Propongo empezar por **pop, rock y hip-hop/rap**, tres de los géneros preferidos en la encuesta internacional de IFPI de 2023. El reggaetón queda como incorporación posible si consigo suficientes archivos autorizados y comparables. Para cada estilo buscaré **tres a cinco referencias masterizadas y al menos un tema distinto como objetivo**, propios o externos según disponibilidad. Esta muestra permite probar el método con distintas producciones y su procedencia. Un productor elegirá las referencias por cercanía de arreglo y estética y registrará la edición y el fragmento empleados. [IFPI Engaging with Music 2023](https://www.ifpi.org/wp-content/uploads/2023/12/IFPI-Engaging-With-Music-2023_full-report.pdf)

Con **máster frente a máster** puedo analizar el balance espectral, la sonoridad y la dinámica de las versiones finales. Si aparece una diferencia, el estéreo final por sí solo deja abierta su causa: arreglo, mezcla o masterización. Para desarrollar una evaluación cuantitativa previa al máster usaría mezclas sin masterizar como objetivos y referencias. Durante la mezcla también puedo usar un máster como referencia auditiva, igualando la sonoridad para escuchar el balance y el timbre. Los objetivos de sonoridad y dinámica dependerán de la etapa. [iZotope sobre el uso de referencias al mezclar](https://www.izotope.com/en/learn/13-tips-for-using-references-while-mixing)

### 2. Fuentes reales y viabilidad

| Fuente | Acceso y cobertura | Actualización y alternativa |
| --- | --- | --- |
| Referencias externas autorizadas | Buscaré archivos WAV o FLAC obtenidos del artista o del productor, con etapa confirmada y permiso de análisis para el TFM. El catálogo muestra ejemplos de lanzamientos comerciales y material educativo con condiciones distintas. [Fuentes candidatas](../../data/muestra/FUENTES.md) | Selección manual y registro de la edición exacta. Si un estilo carece de referencias elegibles, priorizaré un estilo con cobertura suficiente o limitaré ese estilo a cambios controlados sobre audio autorizado. |
| Exportaciones propias | WAV estéreo local, preferiblemente a 44,1 o 48 kHz y 24 bits. Funcionan como objetivos reales y permiten probar dos versiones de una canción. | Incorporación manual al registrar cada versión. Si no puedo utilizar un tema propio, probaré con otro del mismo perfil cuyos permisos estén claros. |
| Instrumentales CC BY de Free Music Archive | Las fichas de «Bounty», «Bloom» y «Agua», de 1000 Handz, identifican las piezas como instrumentales, las etiquetan como reggaetón e indican CC BY 4.0. Son candidatas para ensayos de balance espectral de bases. [Fuentes candidatas](../../data/muestra/FUENTES.md) | Registraré la versión, la licencia y el hash de cada archivo si finalmente lo incorporo. Una muestra instrumental requiere sus propios objetivos instrumentales. |
| Colección de ejemplos de librosa | Descarga directa de tres grabaciones Ogg estéreo a 44,1 kHz mediante el [manifiesto público](../../data/muestra/manifiesto_demo.csv). Es una muestra real de estilos distintos para reproducir el proceso técnico. | Lote fijo, verificado por SHA-256. Si falla un enlace, se pueden usar copias locales con esos mismos hashes o repetir el proceso con nuevas grabaciones de licencia verificable y actualizar el manifiesto. |
| MUSDB18-HQ, fuente opcional | El registro de Zenodo publica 150 canciones de distintos estilos y documenta las mezclas estéreo y las pistas separadas. El archivo completo ocupa 22,7 GB. Podría servir más adelante para pruebas con pistas separadas. | Versión 1.0.0, de 2019. El piloto funciona sin descargarla. Si no resulta viable, usaré pistas separadas de proyectos propios cuando estén disponibles. [Registro y condiciones en Zenodo](https://doi.org/10.5281/zenodo.3338373) |

La prueba técnica incluida se ha ejecutado con los tres audios de librosa. Para el piloto musical queda pendiente adquirir los másteres autorizados de cada estilo y verificar qué versiones son comparables. [Catálogo de ejemplos de librosa](https://librosa.org/doc/dev/recordings.html) · [Atribuciones de la muestra](../../data/muestra/FUENTES.md)

### 3. Uso, privacidad y datos personales

La muestra pública usa tres grabaciones atribuidas bajo **CC BY 3.0**, con autoría, fuente y enlace a la licencia en el repositorio. Antes de incorporar una referencia externa comprobaré las condiciones concretas para análisis, generación de variantes y eventual uso en la fase de aprendizaje automático. Registraré su procedencia y dejaré los audios de terceros fuera del repositorio. MUSDB18-HQ se reserva para un posible uso educativo conforme a las condiciones de su registro y de cada pista. Para los temas propios con colaboradores o samples de terceros, comprobaré los permisos de análisis antes de incorporarlos. [Licencia CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) · [Condiciones de MUSDB18-HQ](https://zenodo.org/records/3338373)

Para medir una mezcla vocal necesito procesar la señal. Puede contener una voz identificable, así que los audios privados se analizarán localmente y quedarán fuera del repositorio junto con sus manifiestos y resultados. Usaré identificadores internos. La tabla analítica prescinde de nombres de colaboradores, correos y letras transcritas.

### 4. Del dato bruto al dato utilizable

| Capa | Preparación y salida |
| --- | --- |
| **Bronze · Adquisición** | Conservo los archivos tal como llegan. El CSV de entrada recoge `archivo`, `fuente`, `permiso`, `rol`, `grupo`, `etapa`, `seccion` e `inicio_s`. El inventario registra el SHA-256 observado, el códec, los canales y la frecuencia de muestreo del audio disponible. La muestra pública puede descargarse de nuevo y comprueba el hash registrado. |
| **Silver · Validación y corte** | Compruebo metadatos obligatorios, identificadores repetidos, hashes duplicados, estéreo de al menos 44,1 kHz y muestras finitas. Recorto 20 segundos a partir del índice de muestra más cercano a `inicio_s`. Divido el tramo en bloques de 400 ms y exijo al menos 25 activos. Marco un bloque como activo si su RMS supera tanto −70 dBFS como el RMS del bloque más fuerte menos 40 dB. Registro cada exclusión y su motivo en `validacion.csv`. |
| **Gold · Descriptores y comparación** | `descriptores.csv` tiene una fila por fragmento válido. `comparaciones.csv` tiene una fila por objetivo con referencias elegibles y contiene su diferencia frente a la mediana de cada métrica. La comparación exige el mismo grupo, etapa y sección. Utiliza una referencia por tema y descarta referencias del mismo tema que el objetivo. Conserva los identificadores y el número de referencias que intervienen. |

| Variables de Gold | Qué aportan al análisis |
| --- | --- |
| `lufs_i`, `true_peak_dbtp` | Sonoridad integrada en LUFS y pico verdadero en dBTP, medidos sobre el fragmento decodificado antes de cualquier adaptación de nivel. Una diferencia de sonoridad se expresa en LU. Estos valores corresponden a los 20 segundos analizados. |
| `cresta_db`, `rango_rms_db` | Relación pico/RMS y diferencia P90–P10 del RMS de los bloques activos, ambas en dB. Describen aspectos distintos de la dinámica local. |
| `energia_*_pct` | Reparto entre seis bandas fijas de 20 Hz a 20 kHz. Estimo la densidad espectral con Welch a 48 kHz, promedio la potencia de ambos canales y divido la energía de cada banda entre la energía total medida. Las diferencias se expresan en puntos porcentuales. |
| `bloques_activos_pct`, `muestras_cerca_fs_pct` | Indicadores de control del fragmento. El segundo mide el porcentaje de muestras con amplitud absoluta de al menos 0,999 respecto a escala completa. |
| `n_referencias`, `referencia_ids`, `delta_*` | Documentan el conjunto de referencia y cuantifican en qué dirección se aleja el objetivo. Con una sola referencia, la comparación describe una diferencia entre dos pistas. |

La sonoridad y el pico verdadero se obtienen de las medidas de entrada de `loudnorm`. El reparto de energía usa porcentajes, de modo que una ganancia uniforme sin saturación apenas debería moverlo. Para juzgar las alertas por oído, la escucha A/B se hará a nivel igualado y conservará las medidas originales en Gold. [UIT-R BS.1770](https://www.itu.int/rec/R-REC-BS.1770-5-202311-I/en) · [Documentación de loudnorm](https://ffmpeg.org/ffmpeg-filters.html#loudnorm)

**Resultado comprobado.** El script procesó 3 de 3 fragmentos públicos y generó una comparación con dos referencias, sin incidencias. El fragmento objetivo D001 obtuvo −16,66 LUFS frente a una mediana de −18,41 LUFS (+1,75 LU). En la banda de 60 a 250 Hz registró un 76,22 % de la energía analizada frente al 28,40 % de la mediana (+47,82 puntos porcentuales). Las grabaciones tienen arreglos y estilos distintos. La diferencia demuestra qué devuelve el cálculo y explica por qué la elección de las referencias importa. [CSV de la prueba](../../data/muestra/resultados/)

El siguiente experimento partirá de una regla simple de desviación respecto a las referencias. Sobre un tema que permita modificaciones generaré una variante con un refuerzo conocido en graves y compararé cómo cambia su alerta respecto al original, manteniendo las mismas referencias. Después haré una escucha A/B a volumen igualado para comprobar si la alerta ayuda a localizar qué revisar. Las versiones y modificaciones de un mismo tema compartirán `tema_id` y permanecerán en la misma partición si después evalúo un modelo. El objetivo de esa fase será priorizar revisiones, utilizando las notas de escucha como evidencia.

### 5. Riesgos y limitaciones

Con la mezcla estéreo puedo detectar diferencias espectrales, pero atribuirlas a la voz, al bajo o al arreglo requiere pistas separadas o una revisión auditiva.  
El timbre, la instrumentación y el máster condicionan las métricas. Formaré grupos por estilo, etapa y sección, y revisaré la comparabilidad por escucha. Tres a cinco referencias ofrecen una base exploratoria y su representatividad deberá comprobarse con más temas.  
Un tramo de 20 segundos describe una sección. Revisaré más secciones en la fase siguiente si las notas de escucha lo justifican.  
Si pierdo acceso a una fuente principal, buscaré otra que cumpla los mismos criterios. Si no la encuentro, acotaré qué puedo validar con el audio autorizado disponible.
