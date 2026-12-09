# Errores de la evaluación reservada

La prueba usa 11 canciones de JMHBM, con cinco versiones por canción: 55 fragmentos, 33 positivos y 22 negativos. Los identificadores y las predicciones completas están en [predicciones_evaluacion.csv](predicciones_evaluacion.csv); [errores.csv](errores.csv) recoge solo FP y FN. No se ha realizado escucha A/B.

| Enfoque | FP en originales (11) | FP en controles de volumen (11) | FN con +1,5 dB (11) | FN con +3 dB (11) | FN con +6 dB (11) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Umbral | 11 | 11 | 0 | 0 | 0 |
| Logística | 9 | 9 | 1 | 1 | 0 |

El umbral seleccionado con entrenamiento es −10 puntos porcentuales. En este test todas las diferencias lo superan: equivale a predecir siempre la clase positiva. Su F1 de 0,750 procede de la composición del experimento, con tres refuerzos por cada dos controles. No demuestra capacidad para discriminar; su tasa de falsos positivos es del 100 %. La logística reduce cuatro FP a costa de dos FN, y mejora F1 solo 0,00610.

## Casos reales

- **F023_original · «Requiem for a Dream», JMHBM.** Sin refuerzo aplicado, presenta 53,546204 % de energía en graves y `delta_energia_grave_pp = 35.052417`. Ambos enfoques predicen 1; la logística da 0,857379. Es un falso positivo respecto a la transformación experimental. La energía original elevada no acredita un defecto percibido.
- **F019_original · «Heavyweights», JMHBM.** El original alcanza 42,412541 % de energía en graves y un delta de 23,918754 puntos. Ambos predicen 1. Ilustra la confusión entre un balance original diferente al banco y un refuerzo añadido.
- **F023_volumen.** El control solo añade +3 dB de ganancia uniforme respecto al original de control, con margen de pico y sin saturación. Ambos enfoques vuelven a predecir 1. El reparto espectral se conserva: el error ya estaba en el original; no demuestra que la ganancia uniforme haya cambiado el balance tonal.
- **F022_refuerzo_1p5 · «Contact», JMHBM.** Refuerzo real de +1,5 dB, delta de graves 6,648712 puntos. La logística predice 0, con puntuación 0,453860: FN leve. El umbral predice 1.
- **F022_refuerzo_3.** Con +3 dB, el delta sube a 10,234991 puntos, pero la puntuación logística queda en 0,499891 y la predicción sigue siendo 0. Se conserva el corte prefijado de 0,5: este resultado no se usa para reajustarlo.

La bandera `grave_original_alto_segun_train` se calcula con el percentil 75 de la energía grave de los originales de entrenamiento. Solo sirve para revisar errores, no entra en el modelo. No equivale a una etiqueta auditiva de exceso de graves. Los resultados desglosados están en [metricas_por_transformacion.csv](metricas_por_transformacion.csv).

## Implicación

La selección previa al test fue el baseline: F1 interna media 0,760 frente a 0,670779 de la logística, que solo ganó en uno de cinco folds. El test no cambia esa selección. El MVP mantendrá la comparación descriptiva y las alertas prioritarias deshabilitadas. Una futura mejora requiere más productores, referencias revisadas por escucha y una evaluación nueva; este test queda consumido para informar del rendimiento actual.
