# Guion de demo · MixCheck Personal

## Preparar el audio

Para una demo musical, usa un archivo estéreo autorizado de al menos 44,1 kHz y 40 segundos, y uno o dos MP3 comparables. Para demostrar el perfil fijo con música, elige hip-hop instrumental publicado ajeno a ajuste y calibración. Declara el estilo y la etapa reales.

También puedes usar este audio sintético desde la raíz de MixCheck. El WAV y el MP3 se guardan en la carpeta temporal del sistema.

```powershell
ffmpeg -v error -f lavfi -i "aevalsrc=0.25*sin(2*PI*80*t)|0.22*sin(2*PI*80*t)+0.04*sin(2*PI*1700*t):s=44100:d=45" -y "$env:TEMP\mixcheck-demo.wav"
ffmpeg -v error -i "$env:TEMP\mixcheck-demo.wav" -af "volume=-6dB,bass=g=9:f=85" -codec:a libmp3lame -y "$env:TEMP\mixcheck-referencia.mp3"
```

La señal sintética prueba la integración. Para ejercitar la ruta del modelo con ella, selecciona hip-hop instrumental y versión publicada como contexto simulado.

## Mostrar el MVP

1. Arranca la [aplicación local](README.md#arrancar-desde-un-clon-limpio). Carga el WAV o tu archivo estéreo. Crea A con inicio 0 s y B con inicio 20 s y analiza.
2. Cambia de A a B y pulsa **Escuchar pasaje**. El reproductor se limita al intervalo elegido. Señala las seis bandas tonales y las cuatro métricas de contexto. Usa el botón «?» con el ratón o el teclado.
3. Activa **Incluir detalle experimental** y vuelve a analizar. En el asistente, abre **Por qué lo ha destacado el modelo** o consulta la evidencia del modelo disponible para ese pasaje. Explica la distancia sin unidades, el umbral y el orden exploratorio. Si se muestra una simulación, indica qué descriptor se movió hacia el centro y cuánto cambió la puntuación.
4. Añade el MP3 en **Referencias propias**. Arrastra la ventana de 20 s, escucha la selección y vuelve a analizar. Selecciona la referencia en el informe y muestra los cambios de color, los deltas y una recomendación de banda o contexto. Prueba la escucha A/B con sonoridad igualada.
5. Con la referencia personal cargada, declara la etapa **Mezcla** y analiza de nuevo. Se conservan las mediciones y la comparación personal. La comparación con el perfil fijo y su puntuación dejan de aplicar.
6. Si necesitas demostrar manejo de errores, pon el inicio de B a menos de 20 s del final. El informe conserva A y muestra el motivo por el que B quedó incompleto.

## Explicar la aportación del modelo

Mahalanobis estima qué combinación de medidas es poco habitual frente al perfil fijo. La comparación con el MP3 personal utiliza sus medidas directamente. Las tarjetas identifican el origen de cada sugerencia y proponen una comprobación auditiva.

En [la prueba externa combinada](../../resultados/segundo_productor/README.md), el modelo marcó 19 de 42 alteraciones de EQ frente a 10 de 42 de la regla simple. La evaluación cubre 14 canciones de dos productores externos y la mejora se concentra en los refuerzos fuertes de graves. La marcación es exploratoria. Falta validar la utilidad perceptiva de las sugerencias con productores.

Para cerrar la demo técnica, ejecuta `scripts/perfil_mvp.py verificar` con el entorno del MVP y muestra cómo se reconstruye el perfil desde Gold y se contrasta con las predicciones publicadas. El [recorrido automatizado en Chromium](verificacion_estudio.json) cubre el asistente integrado, el cambio de pasaje y la reproducción.
