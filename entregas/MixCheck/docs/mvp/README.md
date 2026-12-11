# MixCheck Personal · MVP funcional

La versión final de la aplicación está en `main` y parte del diseño de la Entrega 04. Reutiliza el [diseño](../entregas/04_diseno_frontal_ux.md), el [analizador](../../scripts/perfil_audio.py) y el [contrato versión 2](../contrato_informe_perfil.schema.json). La interfaz funcional se sirve desde [app/static/](../../app/static/); el mockup de E04 se conserva intacto.

## Arrancar desde un clon limpio

Requisitos: Git, Python **3.13** con launcher `py` en Windows y FFmpeg con **ffmpeg y ffprobe en el PATH**. El arranque comprueba paquetes y ejecutables y muestra cómo corregir su ausencia. La primera instalación de paquetes usa Internet; la reconstrucción del perfil y las pruebas no descargan FMA.

```powershell
git clone --branch main --single-branch https://github.com/AlonsoMata/TFM.git
Set-Location TFM/entregas/MixCheck
powershell -NoProfile -ExecutionPolicy Bypass -File .\iniciar_mvp.ps1
```

Abre **http://127.0.0.1:8765** y sigue el [guion de demo](demo.md). El proceso se detiene con Ctrl+C. Puedes elegir otro puerto con `-Puerto 8766`. El script crea un entorno separado `.venv-mvp`; no sustituye el entorno ni los modelos privados de E03.

Con el entorno ya preparado, para arrancar sin repetir la instalación:

```powershell
.\.venv-mvp\Scripts\python.exe scripts/iniciar_mvp.py
```

En Linux, con Python 3.13 y FFmpeg instalados:

```bash
python3.13 -m venv .venv-mvp
.venv-mvp/bin/python -m pip install -r requirements-mvp.txt
.venv-mvp/bin/python scripts/iniciar_mvp.py
```

## Recorrido implementado

El **asistente de revisión** permite cambiar entre balance de mezcla, máster y picos, y dinámica. Prioriza hasta tres comprobaciones a partir de las mediciones del pasaje. Usa la referencia personal elegida para las comparaciones de audio y, cuando hay inferencia, incorpora la intervención estadística más útil del perfil fijo. Si la distancia queda dentro del umbral, una pista del modelo aparece con prioridad inferior a una alerta. Las explicaciones se generan localmente con el perfil y reglas de escucha.

**Revisión por banda** presenta las seis zonas tonales con el valor medido y su diferencia frente a la pista, mediana propia o perfil fijo que esté seleccionado. Cada ficha distingue qué escuchar, qué prueba reversible hacer y cómo juzgar el resultado. Para el perfil fijo, la prioridad de las sugerencias descriptivas considera la distancia al rango observado además de la diferencia a la mediana. Se pueden consultar todas las fichas aunque el modelo no marque el pasaje.

Las cuatro fichas de **Contexto del pasaje** usan la misma comparación activa que el balance tonal. La sonoridad integrada calcula el pico verdadero estimado si se igualara la sonoridad solo con ganancia. Las otras fichas orientan sobre picos, relación entre ataques y cuerpo, y variación de nivel dentro del pasaje. Las frecuencias y las ganancias de prueba son puntos de partida auditivos. El análisis del estéreo mide bandas amplias y las decisiones sobre una fuente concreta se confirman en el proyecto o mediante una escucha A/B.

El [recorrido de estudio en Chromium](verificacion_estudio.json) comprueba la lista de revisión, el cambio de objetivo, la comparación A/B, la escucha en mono y el ajuste a 390 px de ancho.

Para comprobar un consejo, selecciona una referencia individual y alterna entre **Escuchar pasaje** y **Escuchar referencia**. El control de sonoridad atenúa el fragmento más alto según los LUFS medidos. **Escucha en mono** permite comprobar la traducción durante la reproducción. El archivo, los LUFS registrados y la inferencia conservan las mediciones del estéreo original. Puedes marcar comprobaciones revisadas y avanzar por el orden del modelo si está disponible.

La [evaluación del candidato diverso](../../resultados/diversidad_estudio/README.md) incorpora dos productores adicionales con igual contribución y evalúa contra la prueba histórica congelada. El candidato queda registrado como experimento. El perfil vigente mantiene una sensibilidad mayor frente a las alteraciones de EQ del ensayo.

Un archivo estéreo, de al menos 44,1 kHz y hasta 50 MiB, en WAV, MP3, FLAC, OGG, M4A, AAC o AIFF. Entre uno y doce pasajes de 20 segundos, con nombres únicos e inicio entre 0 y 86.400 s. El usuario declara el estilo y la etapa. El perfil fijo se aplica a hip-hop instrumental publicado.

El usuario puede elegir hasta cinco MP3 de referencia, de 25 MiB cada uno, estéreo de al menos 44,1 kHz. Límite conjunto de 150 MiB. **Pasajes de referencia** muestra una forma de onda por pista. Arrastra la región fija de 20 segundos, usa el deslizador con el teclado o escribe el inicio en segundos. **Escuchar referencia** reproduce únicamente esa región desde el navegador. El formulario envía el mismo inicio que muestra el editor. Selecciona secciones equivalentes, por ejemplo, estribillo con estribillo.

El informe conserva las mediciones cuando una referencia falla y explica el motivo. El selector del balance tonal muestra cada referencia válida y, con dos o más, su mediana por métrica. El color de cada una de las seis bandas se asigna con la distancia `100 × |medido − referencia| / max(referencia, 1 pp)`, donde ambos valores de energía se expresan como porcentajes. El mínimo del denominador evita exagerar diferencias pequeñas en bandas con poca energía. Morado hasta el 5 %, verde hasta el 15 %, naranja hasta el 35 % y rojo por encima. Son umbrales visuales elegidos para orientar la escucha. El delta con signo sigue expresándose en puntos porcentuales.

Al usar el perfil fijo, la misma escala de colores toma como referencia la mediana de cada banda. La columna P05–P95 y los avisos sobre el rango observado se muestran por separado.

La comparación funciona también en reguetón y en cualquier otra etapa o estilo declarado. Las subidas se usan en la sesión de análisis. El perfil fijo conserva su propio cálculo y no incorpora las subidas.

La ampliación pasó 42 pruebas. El [recorrido en Chromium](verificacion_ondas_y_balance.json) usa dos MP3 sintéticos y comprueba el dibujo de la onda, el arrastre, el teclado, la escucha del intervalo, la mediana y la actualización de los colores al cambiar de referencia.

El formulario queda bloqueado mientras se analiza y se conserva después. El servidor rechaza otro análisis simultáneo. Cada cambio de entrada retira el informe anterior y exige analizar de nuevo. Cambiar de pasaje dentro del informe ya calculado no hace otra petición. «Qué escuchar» utiliza la lista real `metricas_a_escuchar`, sus medidas, deltas e intervalo; no fija medios bajos ni otra banda. Las fichas y la lista de revisión proponen pruebas de escucha reversibles. La medición del estéreo por sí sola no identifica el instrumento responsable.

La vista distingue `comparacion_valida`, `audio_invalido`, `sin_perfil_disponible`, `sin_perfil_comparable` y `audio_del_ajuste`. Un corte incompleto no borra los válidos. Sin perfil o con etapa no comparable se mantienen las medidas, sin medianas, P05–P95, deltas ni ML. Un audio de ajuste/calibración conserva su comparación descriptiva y advierte que no es inferencia independiente. Un fallo de ejecución devuelve un error y no deja resultados antiguos a la vista.

El modo por defecto es **descriptivo**. La casilla experimental solicita `--experimental`. Solo se muestra distancia y orden cuando el JSON los devuelve. `mostrar_ml=false` sigue siendo el estado del perfil publicado. La [evaluación complementaria](../../resultados/segundo_productor/README.md) añade Ketsa a la prueba externa con HoliznaCC0. En 14 canciones, Mahalanobis marcó el 45,2 % de las variantes de EQ frente al 23,8 % de la regla simple. La mejora se concentró en el refuerzo fuerte de graves. Se conserva el uso exploratorio mientras falta validación perceptiva. Los rangos del corpus y las marcas describen atipicidad, y la validación con audio sintético comprueba la integración.

### Explicación del modelo en el asistente

Las tarjetas de prioridad identifican si proceden de una referencia personal, del perfil fijo, del modelo o de una medición directa. Cuando el modelo y la comparación destacan la misma medida en el mismo sentido, comparten tarjeta. La ficha de banda o contexto enlaza a su recomendación si ya aparece entre las prioridades.

La tarjeta del modelo incluye el desplegable **Por qué lo ha destacado el modelo**. Muestra el corpus usado, la distancia, el umbral, el orden exploratorio y las simulaciones calculadas para el pasaje. Si el pasaje tiene puntuación pero el modelo queda fuera de las prioridades, el asistente permite consultar la puntuación y su justificación. La simulación se lee en el desplegable y la prueba de escucha queda en la tarjeta de prioridad.

El [recorrido en Chromium](verificacion_estudio.json) comprueba la explicación integrada, los orígenes, la reproducción del intervalo y el cambio de pasaje sin otra petición. Las pruebas verifican también el cierre al 100 % de las simulaciones tonales y la conservación del informe si falla la explicación.

[El explicador](../../scripts/explicar_perfil.py) usa el artefacto verificado y reproduce la distancia original antes de interpretar el resultado. Prueba acercar al centro del modelo una de las seis dimensiones interpretables por vez. Las cuatro partes del balance son subgrave, grave, medios y presencia/agudos. Las otras dos dimensiones son el factor de cresta y el rango RMS. Al sustituir una parte tonal reescala las restantes de forma proporcional para preservar su suma del 100 %. Después reevalúa con el cálculo original y ordena por la reducción de distancia. El filtro visual exige una reducción de al menos 0,10 unidades y 5 % de la distancia original. Ese filtro regula cuánta evidencia se muestra.

Los valores simulados describen cambios en los descriptores y corresponden al centro del perfil fijo. Su diferencia en dB o pp no equivale a la ganancia que se aplicaría con un ecualizador. Los hallazgos se evalúan de uno en uno. La reducción de sus distancias no se suma, y las sugerencias son reglas auditivas que se muestran según la dimensión y el sentido que destacó el modelo. La evaluación musical de E03 midió sensibilidad a alteraciones controladas. La utilidad de los consejos en sesiones de mezcla queda pendiente de una evaluación con productores.

## Adaptador local

[app/server.py](../../app/server.py) utiliza HTTP local, enlazado exclusivamente a `127.0.0.1`. Sirve una lista fija de recursos. El cuerpo contiene los bytes del archivo principal seguidos por los de cada referencia, en el orden y con los tamaños declarados en la configuración. Se comprueban límites, origen y Host local antes de procesar. Las referencias usan el mismo extractor de métricas de E03 y validan el códec MP3. Los archivos con los mismos bytes que el objetivo u otra referencia válida se descartan.

Cada petición usa un `TemporaryDirectory` independiente. El adaptador invoca el CLI con una lista de argumentos, `shell=False` y límite de 180 s. El perfil procede del registro local verificado. El audio principal, las referencias y el JSON temporal se eliminan al terminar, también si se produce un error. El envoltorio HTTP devuelve `perfil_version` e `informe` validado contra el esquema de E03. Si hay una explicación calculada, añade `detalle_experimental` con el umbral y los hallazgos por `pasaje_id`. Si el cálculo de la explicación falla, el informe y su puntuación siguen disponibles. Cuando se adjuntan referencias, añade `referencias_usuario` con los intervalos, las métricas válidas, los motivos de descarte y la mediana por métrica.

La aplicación es una demo local de un usuario. Incluye reproducción del pasaje seleccionado del archivo principal. La estructura musical se indica manualmente mediante los inicios de los pasajes.

## Perfil de la demo, reconstrucción y rollback

La demo usa el **perfil ampliado evaluado de E03**: 12 canciones de ajuste, seis de calibración y ocho de prueba de HoliznaCC0, sobre 44 inventariadas. Algunas pistas de desarrollo declaran IA; comparabilidad documental, sin escucha auditiva. Se reconstruye numéricamente con [perfil_mvp.py](../../scripts/perfil_mvp.py), que reutiliza `build_profile`, las particiones y la función de huella canónica de Gold.

Antes de asociar la evaluación al perfil reconstruido se comprueban:

1. SHA-256 de Gold con solo CRLF → LF y la regla de particiones publicada; separación por canción, hash y productor de prueba.
2. Metadatos, rangos, escalado, covarianza regularizada y los dos umbrales frente al perfil publicado/reconstruido.
3. Las **40 puntuaciones y marcas por método** del perfil ampliado sobre el Gold de evaluación y sus métricas agregadas publicadas. Se usan tolerancias explícitas `atol=1e-9`, `rtol=1e-8` para valores numéricos; marcas e identificadores deben coincidir exactamente.
4. La decisión publicada y su coherencia con el criterio previo. Solo entonces se reemplaza el metadato técnico `pendiente_evaluacion` por el de la evaluación equivalente y se conserva `mostrar_ml=false`.

No se vuelven a descargar, decodificar ni medir los MP3 originales en esta comprobación. La reproducción completa de adquisición y medición sigue documentada en el [README del proyecto](../../README.md#experimento-histórico-de-eq-compatibilidad) y la memoria E03. Los hashes de audio siguen siendo SHA-256 de bytes íntegros.

```powershell
# Comprobar la equivalencia, sin guardar un modelo ni necesitar FMA:
.\.venv-mvp\Scripts\python.exe scripts/perfil_mvp.py verificar
# Preparar o reutilizar la versión verificable de la demo:
.\.venv-mvp\Scripts\python.exe scripts/perfil_mvp.py preparar
# Ver los identificadores locales existentes:
.\.venv-mvp\Scripts\python.exe scripts/perfil_mvp.py listar
```

Los artefactos quedan en `data/privado/mvp/perfiles/ampliado-<16 caracteres>/`, fuera de Git. El identificador se deriva de fuentes textuales, configuración y dependencias; sus huellas normalizan únicamente CRLF → LF. `manifest.json` vincula protocolo, Gold, particiones, contrato versión 2, código de cálculo, requisitos, evaluación y SHA-256 íntegro del `perfil.joblib`. El manifiesto registra los resultados de verificación. La versión concreta aparece en el informe de la aplicación, en el diagnóstico y en la [evidencia de navegador](verificacion_navegador.json).

La prueba local de la demo utiliza **`ampliado-77c6fe7350c3af2f`**, reconstruido con los requisitos fijados. El identificador expresa una configuración y unas fuentes; no promete que los bytes del pickle sean idénticos entre plataformas. Cada manifiesto identifica sus bytes locales y se exige equivalencia numérica con tolerancias. Las versiones no se sobrescriben. El servidor comprueba la huella del artefacto antes de utilizarlo.

Para volver a una versión anterior **ya verificada y compatible con la evaluación actual**, usa su identificador, no una ruta:

```powershell
.\.venv-mvp\Scripts\python.exe scripts/iniciar_mvp.py --perfil-version ampliado-IDENTIFICADOR
```

Sustituye `ampliado-IDENTIFICADOR` por un valor real de `listar`. La carga comprueba huella, contrato y equivalencia con la evidencia; una versión incompatible o manipulada se rechaza. Si cambió la evaluación o el código de cálculo de forma incompatible, vuelve también a la revisión correspondiente del repositorio. Para regenerar un artefacto dañado sin tocar su carpeta, se puede preparar un registro separado con `--registro data/privado/mvp/recuperacion`. Guarda la carpeta dañada aparte para diagnosticarla y copia la carpeta de versión recuperada, con su manifiesto, al registro por defecto antes de arrancar: la carga volverá a verificarla. No se conserva un pickle sin su manifiesto.

## Pruebas y automatización

```powershell
.\.venv-mvp\Scripts\python.exe scripts/iniciar_mvp.py --comprobar
.\.venv-mvp\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv-mvp\Scripts\python.exe scripts/perfil_mvp.py verificar
```

La suite incluye los 25 tests anteriores y las pruebas nuevas de modelo, contrato y **API real HTTP → CLI → FFmpeg** con audio sintético generado en el test. Cubre dos pasajes válidos, resultado parcial, etapa incompatible, perfil ausente, modo experimental, audio conocido en ajuste, audio inválido, entradas incorrectas, petición duplicada, error de ejecución, timeout, salida incompatible y limpieza temporal. Ningún audio sintético se presenta como validación musical.

La prueba de interfaz es independiente de las pruebas de API:

```powershell
.\.venv-mvp\Scripts\python.exe -m pip install -r requirements-browser.txt
# Con Chrome ya instalado:
.\.venv-mvp\Scripts\python.exe scripts/verificar_navegador_mvp.py --canal chrome
# Alternativa con el Chromium de Playwright:
.\.venv-mvp\Scripts\python.exe -m playwright install chromium
.\.venv-mvp\Scripts\python.exe scripts/verificar_navegador_mvp.py
```

La prueba carga un archivo nuevo con el control de archivo, añade y quita filas, analiza, verifica el bloqueo del botón, cambia A/B sin otra petición, activa ML, cambia etapa y consulta un corte inválido junto a uno válido. Simula además una respuesta de error para comprobar que no quedan resultados anteriores. Usa [acciones de Playwright](https://playwright.dev/python/docs/input) y [Chrome/Chromium](https://playwright.dev/python/docs/browsers); los cálculos siguen ejecutándose en Python.

El [workflow en la raíz](../../../../.github/workflows/mixcheck-mvp.yml) instala Python 3.13, los requisitos, FFmpeg y Chromium en **Ubuntu 24.04**, fijado para mantener la compatibilidad con la versión de Playwright del proyecto. Ejecuta preflight, suite, reconstrucción en `$RUNNER_TEMP`, comprobación del perfil e interfaz. Publica JSON de verificación y captura como artefacto `mixcheck-verificacion`. **No necesita originales de FMA.** El flujo se ejecuta al actualizar `main`, en PR con cambios de MixCheck y de forma manual. El filtro en actualizaciones de rama deja fuera los cambios limitados a la guía del MVP y su README.

Una ejecución local no acredita CI. El cierre cuenta con [40 pruebas locales correctas](verificacion_local.json), [interfaz en Chrome](verificacion_navegador.json), [arranque real desde clon HTTPS limpio](verificacion_clon_limpio.json) y [CI remota correcta sobre 75a90ea](https://github.com/AlonsoMata/TFM/actions/runs/48562052226), con su [resumen verificable](verificacion_ci.json). El commit de cierre posterior solo documenta estas evidencias y no cambia el código de aplicación probado. La [verificación de la integración final](https://github.com/AlonsoMata/TFM/actions/runs/48632995475) pasó 45 pruebas y el recorrido completo en Chromium. Las siguientes ejecuciones se consultan en [Actions del proyecto](https://github.com/AlonsoMata/TFM/actions/workflows/mixcheck-mvp.yml).

## Diagnóstico local

`data/privado/mvp/logs/diagnostico.jsonl` registra fecha UTC, identificador de petición, duración, resultado, estado de cada pasaje por índice y versión del perfil. En errores registra el tipo de excepción. No guarda audio, nombre del archivo, nombres de pasajes, hash del audio, rutas privadas ni stderr. Los archivos temporales se eliminan; el archivo que el usuario eligió en su equipo no se modifica.

| Situación | Cómo comprobar y actuar |
| --- | --- |
| Falta Python o un paquete | Ejecutar `scripts/iniciar_mvp.py --comprobar` con el entorno fijado; reinstalar `requirements-mvp.txt` si lo indica. |
| Falta FFmpeg/ffprobe | Instalar ambos, comprobar `ffmpeg -version` y `ffprobe -version`, revisar PATH y abrir otra terminal. |
| Perfil ausente | La salida conserva medidas. Verificar Gold y reconstruir con `perfil_mvp.py preparar`. Para probar esta degradación de forma explícita, arrancar con `scripts/iniciar_mvp.py --sin-perfil`. |
| Perfil cambiado o evaluación inconsistente | No se asocia una versión sin comprobarla. Revisar la huella y `perfil_mvp.py verificar`; recuperar una versión local compatible. |
| Pasaje incompleto o audio inválido | Leer el motivo por pasaje, corregir el inicio o elegir otro audio estéreo; los demás cortes válidos permanecen. |
| Fallo de ejecución o análisis lento | Consultar duración, tipo de error y estados en el JSONL, comprobar dependencias y repetir con menos pasajes o un archivo menor. El límite es 180 s. |
| Cambio de distribución musical | La distancia no demuestra un defecto. Revisar comparabilidad y escuchar; se necesitan nuevos productores y anotaciones perceptivas para ampliar la validación. |

Son registros de una demo local, **no monitorización de producción**, alertas de deriva automáticas ni garantía de rendimiento. No se añade infraestructura externa.
