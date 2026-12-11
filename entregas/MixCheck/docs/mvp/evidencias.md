# Inventario provisional de evidencias del MVP

La información visible de la rúbrica indica 82 ítems en cinco dimensiones y la fórmula `10 × ítems cumplidos / ítems aplicables`. Operación y LLMOps se evalúan cuando corresponde, y cada ítem requiere evidencia verificable.

La lista completa de ítems de `rubrica-madurez.md` y el enunciado final siguen pendientes de contraste. Este inventario reúne evidencias del MVP sin asignar una puntuación oficial.

| Área provisional | Aplicabilidad en este MVP | Estado y evidencia concreta |
| --- | --- | --- |
| Datos y continuidad Gold | Sí, sin adquirir nuevos audios | [Gold publicado](../../resultados/ampliacion03/gold/descriptores_corpus.csv), [protocolo](../../resultados/ampliacion03/protocolo.json), [verificación de perfil](../../scripts/perfil_mvp.py). SHA canónico y particiones comprobados. |
| Modelado y evaluación | Sí, conserva el cierre E03 | [Memoria E03](../entregas/03_machine_learning.md), [métricas](../../resultados/ampliacion03/metricas.json), [predicciones](../../resultados/ampliacion03/predicciones.csv). No se altera ni se mejora retrospectivamente la evaluación. |
| Versión y reproducción del modelo | Sí | [Registro verificable](../../scripts/perfil_mvp.py), [procedimiento de reconstrucción y rollback](README.md#perfil-de-la-demo-reconstrucción-y-rollback). Equivalencia antes de asociar la decisión de validación. |
| Producto de principio a fin | Sí, demo local | [Adaptador](../../app/server.py), [frontal](../../app/static/index.html), [guion](demo.md), [captura funcional con audio sintético](assets/mvp_funcional_sintetico.png). E04 se conserva. |
| Contrato y errores | Sí | [Contrato v2](../contrato_informe_perfil.schema.json), [pruebas HTTP/CLI](../../tests/test_mvp.py). Se prueban resultados parciales, ausencia/contexto del perfil y ejecución fallida. |
| Pruebas de interfaz | Sí, distintas de API | [Script de navegador](../../scripts/verificar_navegador_mvp.py), [resultado local](verificacion_navegador.json). Archivo nuevo, añadir/quitar, bloqueo, A/B sin recalcular, experimental, etapa incompatible, parcial y error simulado. |
| Automatización en GitHub | Sí | [Workflow raíz](../../../../.github/workflows/mixcheck-mvp.yml), [ejecuciones del workflow](https://github.com/AlonsoMata/TFM/actions/workflows/mixcheck-mvp.yml). La verificación local no se presenta como ejecución remota. |
| Operación | Demo local aplicable; producción sin implementar | [Arranque, límites y diagnóstico](README.md#diagnóstico-local), [JSONL sin audio ni rutas](../../app/server.py). Sin servicio público, SLO, alarmas o monitorización de producción. No se infiere su nivel oficial sin la rúbrica. |
| LLMOps | MixCheck no incorpora un LLM | No hay prompts operativos, RAG, llamadas LLM ni evaluación de generación. Usa un modelo estadístico de atipicidad. La decisión formal de aplicabilidad y su efecto en la fórmula depende de la rúbrica completa. |

## Qué prueba cada evidencia

- **Aplicación:** tests de API con FFmpeg real y prueba de navegador real. Los fallos simulados se identifican como tales. La señal sintética no se utiliza para publicar F1 musical.
- **Modelo:** reconstrucción con Gold, comprobación de particiones, umbrales, 40 puntuaciones por método y métricas frente a E03, con tolerancias explícitas. No equivale a volver a medir los originales ni cubre otros géneros o productores.
- **Automatización:** una ejecución concreta de GitHub Actions y su artefacto. El workflow puede prepararse y las pruebas pueden pasar localmente antes de que exista esa ejecución; su estado se debe consultar en el enlace remoto.

La evidencia local de navegador incluye la versión exacta del perfil. Las métricas históricas de ambos experimentos, las memorias 02–04, el contrato y sus informes se conservan como fuentes, no se reescriben para la demo.

## Verificaciones realizadas el 10 de diciembre de 2026

| Comprobación | Resultado y alcance |
| --- | --- |
| Suite local | [40 pruebas, cero fallos, cero errores ni omitidos](verificacion_local.json). Incluye las 25 anteriores, API/CLI/FFmpeg real y verificación de Gold. |
| Interfaz en Chrome | [Recorrido correcto y sin errores JavaScript](verificacion_navegador.json). Archivo sintético nuevo; las respuestas de error de interfaz se simulan explícitamente. |
| Clon limpio desde GitHub | [Arranque PowerShell y tres análisis correctos](verificacion_clon_limpio.json), desde `7a99e1b`: sin entorno ni datos privados previos, con modos descriptivo, experimental y etapa mezcla. El ajuste posterior a ese commit solo fija el sistema de CI y su documentación; el código de aplicación comprobado es el mismo. |
| CI remota | [GitHub Actions, ejecución 48562052226](https://github.com/AlonsoMata/TFM/actions/runs/48562052226), **correcta** sobre `75a90ea`: 40 tests, perfil desde Gold, interfaz Chromium y conservación de evidencias. [Resumen comprobado](verificacion_ci.json). Artefacto `mixcheck-verificacion` con JSON y captura. El commit posterior solo incorpora el cierre documental. |
| Integración de la versión final | [GitHub Actions, ejecución 48632995475](https://github.com/AlonsoMata/TFM/actions/runs/48632995475), **correcta** sobre `32d4969`: 45 tests, reconstrucción y verificación del perfil, y recorrido del asistente integrado en Chromium. Integrada en [PR #1](https://github.com/AlonsoMata/TFM/pull/1). |
