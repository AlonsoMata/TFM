# Ensayo de diversidad del corpus

Se descargaron 16 grabaciones con ficha individual, licencia CC BY 4.0, etiqueta instrumental y una categoría de hip-hop en Free Music Archive. Las fichas declaran que las pistas no se generaron mediante IA. La licencia, los géneros declarados, la procedencia y la huella SHA-256 están en [procedencia.csv](procedencia.csv). Se usaron versiones publicadas y se verificó un tramo activo de 30–50 s por pista. La comparación musical de secciones sigue pendiente de una revisión auditiva.

Purrple Cat y Lobo Loco aportan dos catálogos con publicaciones acreditadas en FMA, principalmente de lo-fi hip-hop y hip-hop alternativo. Se incorporaron cuatro canciones por productor al ajuste y dos a la calibración. Se seleccionaron por SHA-256 de semilla e identificador antes de calcular sus resultados. Dos pistas de MOHMOHRAP quedan en reserva porque su catálogo verificado para este ensayo es insuficiente para aplicar el mismo reparto. Las restantes reservas y los siete descartes están documentados.

| Medida en la prueba congelada | Perfil vigente | Candidato diverso |
|---|---:|---:|
| Productores en ajuste | 3 | 5 |
| Canciones de ajuste | 12 | 20 |
| Canciones de calibración | 6 | 10 |
| Alteraciones de EQ marcadas | 19/42 | 2/42 |
| Sensibilidad conjunta de EQ | 45,2 % | 4,8 % |
| Originales marcados | 3/14 | 0/14 |
| Controles de ganancia uniforme marcados | 3/14 | 0/14 |
| Graves +6 dB marcados | 10/14 | 1/14 |
| Presencia +6 dB marcada | 6/14 | 1/14 |

HoliznaCC0 y Ketsa siguen exclusivamente en prueba. Se usaron los mismos 70 descriptores de esos dos productores para ambos perfiles. La prueba congelada ya se había utilizado en los experimentos históricos y esta comparación es exploratoria. Los originales carecen de etiquetas perceptivas de calidad. La mayor diversidad por productor y las menos marcas en originales vienen acompañadas de una pérdida sustancial de sensibilidad. El MVP sigue usando el perfil vigente.

Una evaluación posterior debería reservar productores adicionales y comparar subgéneros equivalentes. Las nuevas pistas amplían la representación del lo-fi y el hip-hop alternativo y pueden desplazar el tipo de variación que el candidato considera habitual. Mantener el mismo intervalo aumenta la reproducibilidad. Anotar secciones y comprobar comparabilidad al oído ayudaría a separar el efecto de diversidad del efecto de selección de pasajes.

## Reproducir

Desde `entregas/MixCheck` con el entorno del MVP, ejecuta:

```powershell
.\.venv-mvp\Scripts\python.exe scripts/evaluar_diversidad.py --solo-gold
```

El comando usa la [procedencia](procedencia.csv) y los [descriptores publicados](descriptores_nuevos.json), contrasta el perfil vigente con la evidencia original y reconstruye el candidato a un artefacto local. La [evaluación](metricas.json) documenta las particiones, los umbrales, las distancias de calibración y los resultados por productor y variante. Los audios y el artefacto del candidato quedan en `data/privado/`.
