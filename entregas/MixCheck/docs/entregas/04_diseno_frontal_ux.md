# MixCheck Personal

## Entrega 04 · Diseño del frontal y experiencia de usuario

**Alonso Mata · Máster EVOLVE · 9 de diciembre de 2026**

Esta entrega diseña la pantalla de revisión y justifica cómo convertir las mediciones en una decisión de escucha. Sigue los cinco apartados del PDF oficial. Se entrega una memoria, dos capturas de la misma vista y un HTML de diseño con datos reales de la Entrega 03. **La conexión del formulario con el análisis pertenece al MVP final.**

### 1. Utilidad y valor del producto

MixCheck Personal ayuda a un productor que revisa una mezcla estéreo y necesita localizar diferencias de balance tonal, sonoridad, dinámica y picos antes de darla por terminada. Su decisión es **qué pasaje volver a escuchar y qué característica contrastar con su intención musical**. Las medidas apoyan su criterio: no identifican instrumentos a partir del estéreo ni prescriben una corrección de EQ.

El recorrido parte de un único archivo y de uno o varios pasajes de 20 segundos elegidos por el usuario. La comparación disponible utiliza un **perfil fijo de hip-hop instrumental en versiones publicadas**. No hay selector de género ni se infiere el estilo. El usuario declara la etapa; si declara una mezcla, un máster acreditado o una demo, puede consultar las mediciones, pero este perfil no ofrece una comparación equivalente.

Las funciones imprescindibles del MVP son elegir el archivo estéreo, declarar la etapa, definir los pasajes, solicitar el análisis, cambiar entre los resultados y entender las medidas y sus estados. El resultado principal muestra las seis bandas frente a la mediana y el rango observado, seguido del contexto de sonoridad, pico y dinámica. El productor puede localizar el intervalo en su DAW y escucharlo. Un reproductor integrado no es necesario para esta primera demo.

El alcance de la evidencia condiciona el lenguaje: hay **44 canciones inventariadas**, pero el perfil ampliado se ajustó con **12**, se calibró con **seis** y se evaluó con **ocho de un solo productor nuevo**. Algunas pistas de desarrollo declaran generación mediante IA. La comparabilidad se revisó documentalmente, sin escucha auditiva. Los rangos describen ese corpus, no estándares de la industria ni una mezcla ideal. La [memoria de la Entrega 03](03_machine_learning.md#5-decisión-y-uso-en-el-producto) recoge la decisión y sus límites.

La distancia de Mahalanobis mide atipicidad respecto al corpus. El criterio previo exigía dos productores nuevos de prueba y solo se cubrió uno; por eso la puntuación y el orden sugerido de escucha permanecen **experimentales**, fuera de la jerarquía principal y ocultos por defecto. No se convierten en una nota sobre 10, un semáforo de calidad ni una probabilidad de defecto.

### 2. Flujo de usuario

1. **Elegir el audio.** El usuario selecciona un archivo en su equipo. La pantalla identifica nombre, formato, canales y frecuencia de muestreo cuando estén disponibles. El MVP propuesto ejecutará el CLI en el entorno local de la demo. Este mockup no sube ni analiza archivos.
2. **Declarar la etapa.** El selector ofrece versión publicada, mezcla, máster acreditado y demo, correspondientes a `publicada`, `mezcla`, `master` y `demo`. No deduce la etapa ni fuerza a declarar `publicada` para obtener una comparación. El perfil fijo permanece visible.
3. **Añadir pasajes.** Cada fila tiene nombre e inicio en segundos; la duración es fija de 20 s y se muestra el fin. Los nombres deben ser únicos y no vacíos; los inicios, finitos y no negativos. El CLI confirma si existe un tramo completo y válido. Se pueden usar nombres propios como «Verso», pero no se reconoce automáticamente la estructura musical. El ejemplo conserva A y B.
4. **Analizar.** Una acción común procesa todos los pasajes. La interfaz final conservará la configuración durante la espera y mostrará «Analizando pasajes…», sin inventar un porcentaje de progreso. Cambiar archivo, etapa o cortes requerirá analizar de nuevo para evitar mezclar resultados de solicitudes distintas.
5. **Consultar el resultado.** Se abre el primer pasaje válido, manteniendo el orden introducido. Cada selector identifica nombre, intervalo y, cuando corresponda, una incidencia. Si un pasaje falla y otro es válido, se conserva el informe del válido: no se descarta todo el archivo por un corte fallido. Si ninguno es válido, se abre el primero con su motivo y sin gráficas de valores inventados.
6. **Cambiar de pasaje.** Seleccionar A o B cambia conjuntamente las seis bandas, las tarjetas de contexto y la explicación, sin volver a ejecutar el análisis. No se genera una conclusión automática sobre «qué sección suena mejor» ni un delta A–B que el contrato no proporciona.
7. **Decidir qué escuchar.** El productor observa las diferencias y localiza el intervalo en su sesión. Puede mantener su intención de mezcla, revisar ese tramo o elegir otro corte y volver a analizar. El diseño no prescribe mover un control de EQ.

Si falta el perfil, se mantienen las mediciones y se explica que no hay comparación disponible. Si el perfil existe pero la etapa declarada no es comparable, se conservan también las mediciones; se ocultan medianas, rangos, deltas y puntuaciones. Un audio presente en ajuste o calibración conserva la comparación descriptiva y muestra la advertencia de que no es una inferencia independiente. El apartado 4 concreta los mensajes y acciones.

En el HTML entregado, los controles de preparación son ilustrativos y están desactivados; **sí se pueden alternar A/B, abrir el detalle experimental guardado y consultar el ejemplo real sin comparación**. Son cambios de presentación de informes existentes, no una integración con el CLI.

### 3. Diseño del frontal

#### Pantalla principal: ejemplo con datos reales de la Entrega 03

![Mockup de MixCheck Personal: preparación de N009.mp3 y revisión descriptiva del pasaje A, de 30 a 50 segundos, con seis bandas, mediana, P05–P95, deltas y contexto de nivel y dinámica.](assets/mixcheck_mockup_04.png)

**Figura 1.** Vista de escritorio en español, con A seleccionado y B disponible. La fuente es el [informe real de dos pasajes](../../resultados/ampliacion03/informe_dos_pasajes.json), versión 2 del [contrato JSON](../contrato_informe_perfil.schema.json). `N009.mp3` corresponde a «Movement», de HoliznaCC0. A abarca 30–50 s y B, 60–80 s. Los nombres no acreditan que sean verso o estribillo. La imagen se entrega a 1.280 × 1.200 píxeles; puede abrirse a tamaño original para revisar las cifras.

El [HTML autónomo del mockup](assets/mixcheck_mockup_04.html) funciona al abrirlo en un navegador con JavaScript, sin servidor ni recursos externos. Incluye instantáneas completas de los tres informes publicados, sin alterar sus campos o precisión. Los cambios A/B usan esas instantáneas. El [script de captura](assets/capturar_mockup_04.py) permite regenerar ambas imágenes con Chrome o Edge instalado.

La vista tiene dos áreas:

- **Preparación, a la izquierda.** Archivo, etapa declarada, nombre e inicio de los pasajes, fin de cada corte y acción «Analizar pasajes». El perfil fijo permanece visible con sus 12 canciones y tres catálogos de ajuste y seis canciones de calibración. No hay selector de género ni carga de referencias por parte del usuario.
- **Informe, a la derecha.** Selectores A/B e intervalo, estado de comparación, balance tonal, contexto y explicación de escucha. El detalle experimental aparece plegado al final. No hay una nota global, una forma de onda inventada ni un reproductor que parezca implementado.

La tabla representa **subgrave (20–60 Hz), grave (60–250 Hz), medios bajos (250–500 Hz), medios (500–2.000 Hz), presencia (2.000–6.000 Hz) y agudo (6.000–20.000 Hz)**. Cada fila muestra el porcentaje medido, la mediana del perfil, P05–P95 y el delta medido menos mediana en puntos porcentuales. Todas las minigráficas usan una escala lineal común de 0 a 100 %; un punto representa la medición, una línea la mediana y una franja el rango observado.

En A, por ejemplo, los medios bajos tienen **19,61 %**, frente a una mediana de **3,90 %** y un P05–P95 de **0,60–7,93 %**: **+15,71 pp**. La fila dice «Sobre P95 observado»; no dice «mezcla incorrecta». Los graves presentan **+27,66 pp**, pero su valor medido, **51,59 %**, está dentro del rango observado **5,18–65,19 %**. Esto evita confundir la magnitud del delta con estar fuera del rango o con superar un umbral del modelo.

La información de contexto procede del mismo pasaje, con estas cifras redondeadas solo para presentación:

| Pasaje | Intervalo | Sonoridad integrada | Pico verdadero | Factor de cresta | Rango RMS |
| --- | --- | ---: | ---: | ---: | ---: |
| A | 30–50 s | −13,45 LUFS | +0,58 dBTP | 14,98 dB | 11,50 dB |
| B | 60–80 s | −12,88 LUFS | +0,44 dBTP | 14,80 dB | 9,98 dB |

El pico positivo se conserva como medición del archivo publicado, sin convertirlo en un diagnóstico de saturación audible. No se confunde el rango RMS con una medición de loudness range (LRA). Las cifras del JSON se mantienen completas; en pantalla se muestran dos decimales, coma decimal y signo en los deltas.

El bloque «Qué escuchar» sitúa la observación: «Los medios bajos (250–500 Hz) reúnen 19,61 % de energía: +15,71 pp respecto a la mediana. Escucha este tramo y valora si ese balance encaja con tu intención». Se refiere a A, 30–50 s. No atribuye el resultado al bajo, bombo o voz ni recomienda una corrección técnica.

Al abrir el detalle opcional se muestran los datos del [informe experimental](../../resultados/ampliacion03/informe_experimental.json): distancias 1,85 para A y 1,64 para B, sin unidades, con orden A → B y sin marca empírica en ambos. El texto explica que se trata de atipicidad y de un orden exploratorio, no de cuál pasaje suena mejor. En el HTML se consulta una salida ya guardada; en el MVP requerirá una petición explícita en modo experimental.

#### La misma vista cuando no hay comparación pertinente

![La misma pantalla con etapa declarada Mezcla: las seis bandas y el contexto conservan sus mediciones, mientras mediana, rango y delta aparecen como no disponibles y se explica el motivo.](assets/mixcheck_mockup_04_sin_comparacion.png)

**Figura 2.** Caso del [informe sin perfil comparable](../../resultados/ampliacion03/informe_sin_perfil_comparable.json). Declara `mezcla` sobre el mismo archivo publicado para comprobar el estado de interfaz; **no acredita disponer de una mezcla sin masterizar**. Se conservan las mediciones y el punto medido. Las celdas de comparación muestran «—», desaparecen las franjas y la línea de mediana, y un mensaje explica por qué no se compara. La puntuación y el orden no aparecen.

### 4. Experiencia de usuario

#### Jerarquía y lectura de las diferencias

La selección del tramo precede a las cifras para que siempre se sepa **dónde ocurre lo medido**. El balance tonal ocupa el área principal; las tarjetas de nivel y dinámica aportan contexto después. La explicación traduce la diferencia a una acción de escucha. El detalle experimental queda plegado y no compite con las medidas.

Se usan filas por banda y una escala común para hacer comparables las posiciones. Las franjas muestran amplitud y variabilidad del corpus; las cifras a su lado permiten leer el resultado aunque una diferencia pequeña apenas se aprecie en el gráfico. No se apilan las medianas de las seis bandas como si fueran una pista de referencia: son estadísticas marginales y no tienen por qué sumar 100 %. P05–P95 tampoco representa el umbral calibrado del baseline o de Mahalanobis.

Los valores absolutos usan **%** y los deltas, **pp**; son cambios de proporción de energía, no dB de ganancia. Sonoridad usa LUFS, pico dBTP y cresta y rango RMS dB. El frontal conservará las unidades del contrato para cada delta: `pp`, `LU` o `dB`. Una ausencia se muestra como «—» con explicación, nunca como cero.

El verde oscuro identifica la medición y el control activo; no significa «mezcla aprobada». El rango tiene una franja, la mediana una línea y el valor un punto, con leyenda y tabla numérica. El texto «Sobre P95 observado», los signos y las unidades hacen que la lectura no dependa del color. La paleta usa fondos claros, texto oscuro y foco de teclado visible. Los selectores A/B tienen nombre, intervalo y estado activo accesible; el cambio de resultado se anuncia mediante una región de actualización. El HTML se ha revisado en escritorio; no se presenta como una validación de accesibilidad con usuarios.

#### Errores, resultados parciales e incertidumbre

| Estado del contrato | Mensaje y representación previstos | Acción del usuario |
| --- | --- | --- |
| `comparacion_valida` | «Comparación disponible». Mediciones, mediana, rangos y deltas. Un resultado válido no equivale a una mezcla de buena calidad. | Cambiar de pasaje o localizar el intervalo para escucharlo. |
| `audio_invalido` | «No se pudo analizar este archivo o pasaje», seguido de `motivo`. No se muestran mediciones, gráficos ni puntuaciones de ese pasaje. Los otros resultados válidos se conservan. | Corregir el inicio o elegir otro archivo estéreo; reanalizar sin perder la configuración. |
| `sin_perfil_disponible` | «Mediciones disponibles; falta un perfil utilizable». Se mantienen las medidas; mediana, rangos y deltas muestran «—». No hay baseline, puntuación ni orden. El motivo técnico puede consultarse sin ocupar toda la pantalla. | Continuar con las medidas o volver a analizar cuando el perfil esté disponible. No se pide entrenar desde el frontal. |
| `sin_perfil_comparable` | «La etapa declarada no es comparable con este perfil». Conserva las medidas y oculta las comparaciones, como en la figura 2. Se explica el contexto del perfil sin forzar otra declaración. | Consultar las medidas o corregir una declaración realmente equivocada y reanalizar. |
| `audio_del_ajuste` | «Audio presente en ajuste o calibración: comparación descriptiva, sin inferencia independiente». Conserva medidas, diferencias y baseline disponibles; no muestra puntuación ML ni incluye el corte en el orden experimental. | Usar la descripción con esa cautela o elegir un archivo independiente para explorar el modelo. |

Los estados se gestionan **por pasaje** mediante `estado` y `motivo`, no por el éxito aparente del proceso completo. Un CLI que termina correctamente puede entregar un pasaje inválido. Si falla la ejecución o no se obtiene un JSON válido, la interfaz final explicará que el análisis no está disponible, conservará los datos del formulario y ofrecerá reintentar; no reutilizará silenciosamente un informe anterior.

La incertidumbre musical se comunica junto al perfil y al detalle experimental: las referencias son observaciones de un corpus reducido, con comparabilidad documental y sin etiquetas perceptivas de calidad. La pantalla ayuda a revisar una intención de mezcla; el juicio sigue siendo del productor.

### 5. Continuidad hacia el MVP final

#### Correspondencia con la salida existente

La fuente es el [contrato de informe versión 2](../contrato_informe_perfil.schema.json). No se cambia su esquema ni el análisis de la Entrega 03.

| Componente de la pantalla | Campos reales o entrada al CLI | Uso previsto |
| --- | --- | --- |
| Identificación del archivo | `archivo`, `codec`, `sample_rate_hz`, `canales`; `sha256` para trazabilidad | Nombre y formato visibles; la huella no es una nota ni un dato destacado del producto. |
| Etapa declarada | Entrada `--etapa`; salida `etapa_declarada` | Etiqueta elegida por el usuario, sin inferencia automática. |
| Perfil fijo | `perfil.nombre`, `perfil.etapa`, `perfil.grupo`, `canciones_ajuste`, `productores_ajuste`, `canciones_calibracion` | Explicar con qué se compara. El adaptador fija `--grupo hip_hop_instrumental`; no hay selector de género. |
| Filas de preparación | Entrada repetida `--pasaje Nombre:inicio` | Nombre único e inicio; el CLI calcula siempre 20 s. |
| Selección A/B e intervalo | `pasajes[].pasaje_id`, `nombre`, `inicio_s`, `fin_s`, `duracion_s` | Vincular cada resultado con su corte y cambiar sin otro análisis. |
| Estado y explicación | `pasajes[].estado`, `motivo`; si existe, `perfil.motivo_no_disponible` | Conservar resultados parciales y distinguir las causas de ausencia. |
| Seis bandas medidas | `pasajes[].metricas.energia_*_pct` | Punto y valor absoluto en %. |
| Referencia descriptiva | `pasajes[].diferencias[metrica].mediana_perfil`, `p05_perfil`, `p95_perfil` | Línea, franja y cifras observadas, solo cuando existen. |
| Diferencia frente al perfil | `pasajes[].diferencias[metrica].delta`, `unidad_delta` | Signo y unidad; no recalcular desde cifras redondeadas. |
| Tarjetas de contexto | `metricas.lufs_i`, `true_peak_dbtp`, `cresta_db`, `rango_rms_db` | LUFS, dBTP y dB del mismo pasaje. |
| Texto «Qué escuchar» | `metricas_a_escuchar`, medidas, diferencias e intervalo | En el caso real, la primera métrica es medios bajos. Explicar una observación sin atribuir instrumento ni prescribir EQ. |
| Baseline disponible | `baseline.desviacion_maxima`, `umbral_calibrado`, `marca_empirica` | Datos disponibles para un detalle técnico posterior; no se usa como alerta principal ni se confunde con superar P95. |
| Detalle ML opcional | `modo`, `perfil.mostrar_ml`, `puntuacion_ml`, `marca_ml` | Solo petición experimental explícita en este cierre. Un `null` significa no disponible, nunca distancia cero. |
| Orden experimental | `orden_escucha_sugerido` y correspondencia con `pasaje_id` | Traducir identificadores a nombres e intervalos. Si es `null`, no inventar una prioridad. |

#### Conexión propuesta para la demo final

El formulario enviará archivo local, etapa y lista de pasajes a un adaptador local. Este llamará a [perfil_audio.py](../../scripts/perfil_audio.py) con una lista de argumentos, leerá el JSON de salida, comprobará el contrato y actualizará la pantalla. La adaptación reutilizará la medición de la Entrega 02 y el perfil ya ajustado de la [Entrega 03](03_machine_learning.md); no entrenará desde el frontal ni cambiará particiones o umbrales.

El siguiente comando expresa la petición que produciría el caso del mockup, desde `entregas/MixCheck/`, con los originales y el perfil local ya preparados según el README:

```powershell
.\.venv\Scripts\python.exe scripts/perfil_audio.py analizar --audio data/privado/perfil/originales/N009.mp3 --etapa publicada --grupo hip_hop_instrumental --pasaje "A:30" --pasaje "B:60" --salida data/privado/perfil/demo04/informe.json
```

Para el detalle experimental, una acción explícita solicitará `--experimental`; la salida por defecto continuará siendo descriptiva. El adaptador distinguirá fallo de ejecución, fallo de lectura del contrato y estados válidos con incidencias por pasaje. Mantendrá mediciones sin comparación cuando así lo indique el JSON. No se añade esa integración durante esta entrega: el HTML solo presenta los informes publicados.

| Para implementar en el MVP final | Mejoras posteriores |
| --- | --- |
| Selección local del archivo, etapa y pasajes; validación del formulario y estado de espera. | Reproductor con posicionamiento en el intervalo y edición visual de los cortes. |
| Adaptador al CLI y lectura del contrato versión 2; gestión de todos los estados. | Comparación entre exportaciones con pasajes musicalmente equivalentes. |
| Cambio de pasaje, seis bandas, mediana, P05–P95, deltas, contexto y explicación. | Diseño móvil, evaluación de usabilidad con productores y mejoras de accesibilidad contrastadas con usuarios. |
| Detalle experimental bajo petición, con sus límites y sin desplazar el informe descriptivo. | Priorización validada con etiquetas de escucha y nuevos productores de prueba; mono o stems requieren desarrollo y evidencia propios. |

La entrega permite revisar el diseño sin audios ni modelos privados: basta abrir las imágenes o el HTML. Para regenerar las capturas con Python y Chrome o Edge instalado, desde la raíz de MixCheck:

```powershell
python docs/entregas/assets/capturar_mockup_04.py
```

El script solo renderiza el HTML local, con un perfil de navegador separado, y escribe las dos imágenes del diseño. No ejecuta el análisis ni modifica sus evidencias. La comprobación de cierre revisa los cinco apartados, los enlaces, la correspondencia de las cifras con los tres JSON reales, la lectura de las imágenes y la conservación de los archivos de la Entrega 03.
