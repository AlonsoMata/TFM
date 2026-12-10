# Prueba externa de Ketsa con el perfil congelado

Se descargaron seis versiones publicadas de Ketsa desde Free Music Archive. Las fichas declaran Hip-Hop Beats, instrumental y licencia individual CC BY 4.0. Se verificaron MP3 estéreo, frecuencia de muestreo, SHA-256 y actividad en el pasaje 30–50 s según el extractor de MixCheck. El [registro de procedencia](procedencia.csv) atribuye cada canción a Ketsa y enlaza su ficha y licencia. El audio, las fichas descargadas y las variantes quedan en el directorio privado local. La comparabilidad es documental y técnica. Queda pendiente la escucha comparativa.

Ketsa está fuera de todas las particiones históricas. Se evaluaron las mismas cinco versiones por canción y se combinaron las 30 predicciones nuevas con las 40 de HoliznaCC0. Se usaron el perfil ampliado verificado, los umbrales existentes y el criterio previo completo. El [detalle de métricas](metricas.json) incluye el resultado por productor y las huellas del perfil, la procedencia y las predicciones anteriores.

| Resultado sobre 14 canciones de dos productores externos | Baseline | Mahalanobis |
| --- | ---: | ---: |
| Originales marcados | 4/14 | 3/14 |
| Ganancia uniforme +3 dB | 4/14 | 3/14 |
| Graves +1,5 dB | 3/14 | 3/14 |
| Graves +6 dB | 1/14 | 10/14 |
| Presencia +6 dB | 6/14 | 6/14 |
| Sensibilidad conjunta en las tres variantes de EQ | 23,8 % | 45,2 % |

El ensayo cumple los seis criterios del protocolo. La mejora de 21,4 puntos porcentuales en sensibilidad se concentra en el refuerzo fuerte de graves. Los originales carecen de etiquetas perceptivas. Una marca indica que el pasaje supera el umbral estadístico. El modelo publicado conserva su uso exploratorio. La evidencia complementaria no cambia su versión, sus particiones ni sus parámetros.

## Reproducir

Desde `entregas/MixCheck`, con los requisitos del MVP y FFmpeg, descarga a un registro privado y evalúa contra la procedencia publicada. Los bytes descargados deben coincidir con los SHA-256 registrados.

```powershell
.\.venv-mvp\Scripts\python.exe scripts/ampliar_corpus.py --candidatas data/muestra/perfil/segundo_productor.csv --registro data/privado/segundo_productor/descarga.csv --raiz data/privado/segundo_productor
.\.venv-mvp\Scripts\python.exe scripts/evaluar_segundo_productor.py --salida data/privado/segundo_productor/reproduccion
```

La [evaluación complementaria](../../scripts/evaluar_segundo_productor.py) genera Gold, efectos de las transformaciones y predicciones. Se aplicó la misma ganancia común de seguridad a todas las versiones de cada canción antes de medirlas, siguiendo el protocolo de E03. El SHA-256 del artefacto reconstruido identifica los bytes locales. La equivalencia numérica con la evaluación congelada se verifica antes de puntuar las nuevas canciones.

## Reguetón vocal

El selector **Reguetón** permite analizar una canción completa por pasajes y compararla con referencias elegidas por el usuario. La comparación ofrece seis proporciones de energía y cuatro métricas de sonoridad, pico y dinámica. El entrenamiento de un perfil para canciones con voz requiere un corpus separado y versionado.

El perfil candidato debería usar canciones completas de reguetón con voz, ficha o autorización archivada que cubra el uso en el proyecto, artistas y productores identificados, una etiqueta de etapa comprobable y pasajes equivalentes anotados. Si se desconoce el proceso técnico, registra `publicada`. Separa productores completos para prueba y calibración desde el inicio. Mantén juntos los pasajes y variantes de cada canción. Evalúa el perfil frente al baseline y documenta cualquier diferencia entre catalogar atipicidad y juzgar defectos audibles.

No se integraron grabaciones de Daddy Yankee ni Quevedo. Se localizaron ediciones comerciales y no se verificó un permiso para incorporarlas a un corpus reproducible. Una fuente adecuada para el primer piloto son canciones propias o de colaboradores que puedan acreditar el permiso sobre la grabación y los elementos utilizados.
