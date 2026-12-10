# Guion de demo · MixCheck Personal

1. Arrancar con `iniciar_mvp.ps1` desde la raíz de MixCheck y abrir http://127.0.0.1:8765. Mostrar que esta es la aplicación funcional; el [mockup E04](../entregas/assets/mixcheck_mockup_04.html) permanece como diseño histórico.
2. Elegir un audio **nuevo**, estéreo, de al menos 44,1 kHz y más de 40 segundos, hasta 50 MiB. Declarar su etapa con honestidad. Para demostrar la comparación del perfil, usar un archivo de hip-hop instrumental publicado autorizado y declarar `publicada`; una mezcla no obtiene esa comparación.
3. Introducir A con inicio 0 s y B con inicio 20 s. Añadir y quitar una fila para mostrar el control. Pulsar Analizar; el formulario se conserva y el botón se bloquea mientras trabaja.
4. Mostrar seis bandas: valor %, mediana %, P05–P95 % y delta pp. Consultar LUFS, dBTP, cresta y rango RMS en dB. Leer «Qué escuchar», señalando el intervalo; no atribuirlo a instrumentos ni proponer una EQ desde la cifra.
5. Cambiar a B: el panel cambia sin volver a analizar. No se genera un juicio de qué sección suena mejor.
6. Activar «Incluir detalle experimental» y analizar. Abrir el detalle, distinguir distancia sin unidades, marca empírica y orden exploratorio. Recordar que se cubrió un productor nuevo de prueba y se exigían dos; el modo habitual sigue siendo descriptivo.
7. Declarar `mezcla` y volver a analizar: las medidas se conservan y no hay comparación, puntuación ni orden. Cambiar de entrada oculta el informe anterior hasta disponer de otro nuevo.
8. Mantener A válido y poner B al final del archivo para que no quepan 20 s. Analizar y alternar ambos: A sigue disponible y B explica el corte incompleto sin inventar cifras.
9. Mostrar la versión del perfil y `perfil_mvp.py verificar`: Gold, particiones y métricas se verifican sin FMA. Distinguir la evaluación musical de E03 de la prueba técnica con audio nuevo/sintético.

Pruebas, sin arrancar manualmente el servicio:

```powershell
.\.venv-mvp\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv-mvp\Scripts\python.exe scripts/verificar_navegador_mvp.py --canal chrome
```

La [captura de la aplicación funcional](assets/mvp_funcional_sintetico.png) y la [verificación de navegador](verificacion_navegador.json) usan una señal sintética estéreo nueva de 40,2 s. Sirven como prueba del recorrido, no como ejemplo de calidad musical ni como ampliación del corpus.

Con un resultado válido, **Escuchar pasaje** reproduce solo su intervalo de 20 segundos en el navegador. Cambiar de pasaje detiene la reproducción. Las ayudas de las métricas aparecen al pasar el ratón o enfocar su botón «?». Si el navegador no puede decodificar el archivo para reproducirlo, el análisis se conserva.

Las cuatro tarjetas de contexto muestran la mediana, el rango P05–P95 y la diferencia cuando hay perfil comparable. Las diferencias de sonoridad se expresan en LU y las de pico y dinámica en dB. En las etapas sin comparación se conserva el valor medido. Para probar Mahalanobis, usa una versión publicada ajena al ajuste y la calibración, marca «Incluir detalle experimental» antes de analizar y abre el detalle del pasaje.
