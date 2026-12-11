# MixCheck Personal

Asistente local de revisión de mezcla estéreo para productores musicales. Compara pasajes de 20 segundos con referencias propias o con un perfil de hip-hop instrumental publicado. Muestra diferencias de balance tonal, sonoridad, pico y dinámica, y propone comprobaciones que el productor puede contrastar escuchando.

## Probar la versión final

Con Python 3.13 y FFmpeg/ffprobe en el PATH, ejecuta en PowerShell desde un clon de `main`:

```powershell
Set-Location entregas/MixCheck
powershell -NoProfile -ExecutionPolicy Bypass -File .\iniciar_mvp.ps1
```

Abre [MixCheck en el navegador](http://127.0.0.1:8765). El perfil se reconstruye desde los descriptores versionados. La primera instalación de dependencias requiere conexión.

- [Guion de demo, incluido un audio sintético reproducible](entregas/MixCheck/docs/mvp/demo.md)
- [Guía del MVP, arquitectura y resolución de problemas](entregas/MixCheck/docs/mvp/README.md)
- [Evidencias de pruebas, MLOps y límites de la evaluación](entregas/MixCheck/docs/mvp/evidencias.md)
- [Documentación técnica y comandos de reproducción](entregas/MixCheck/README.md)

## Entregas y evaluación

- [01 · Propuesta inicial](entregas/01_ideas_producto.md)
- [02 · Datos y preparación](entregas/MixCheck/docs/entregas/02_datos_y_preparacion.md)
- [03 · Machine Learning](entregas/MixCheck/docs/entregas/03_machine_learning.md)
- [04 · Diseño frontal y experiencia de usuario](entregas/MixCheck/docs/entregas/04_diseno_frontal_ux.md)

El modelo usa distancia de Mahalanobis para priorizar de forma exploratoria pasajes atípicos frente al perfil aprendido. Las referencias aportadas se comparan directamente y quedan fuera del ajuste del modelo. Las recomendaciones son pruebas de escucha. La calidad artística y la utilidad de los consejos requieren una evaluación auditiva.
