# Fuentes y atribuciones de la muestra pública

Las tres grabaciones se descargan de la [colección de ejemplos de librosa](https://librosa.org/doc/dev/recordings.html). El manifiesto identifica cada archivo por URL y SHA-256. Las fichas del proveedor atribuyen los tres audios bajo [Creative Commons Atribución 3.0](https://creativecommons.org/licenses/by/3.0/).

| ID | Título y autor | Ficha con licencia | Fuente original indicada por librosa |
| --- | --- | --- | --- |
| D001 | Vibe Ace, Kevin MacLeod | [Ficha](https://librosa.org/data/audio/Kevin_MacLeod_-_Vibe_Ace.txt) | [Free Music Archive](https://freemusicarchive.org/music/Kevin_MacLeod/Jazz_Sampler/Vibe_Ace) |
| D002 | Let’s Go Fishin’, Karissa Hobbs | [Ficha](https://librosa.org/data/audio/Karissa_Hobbs_-_Let's_Go_Fishin'.txt) | [Free Music Archive](https://freemusicarchive.org/music/Karissa_Hobbs/Age_of_Flowers/09_Lets_Go_Fishin) |
| D003 | P. I. Tchaikovsky, Dance of the Sugar Plum Fairy, grabación de Kevin MacLeod | [Ficha](https://librosa.org/data/audio/Kevin_MacLeod_-_P_I_Tchaikovsky_Dance_of_the_Sugar_Plum_Fairy.txt) | [Free Music Archive](https://freemusicarchive.org/music/Kevin_MacLeod/Classical_Sampler/Dance_of_the_Sugar_Plum_Fairy) |

El flujo mide del segundo 10 al 30 de cada grabación. Para el análisis espectral, adapta internamente la frecuencia de muestreo a 48 kHz. El repositorio distribuye el manifiesto y los descriptores resultantes.

## Referencias candidatas para el piloto

Estas fichas sirven para seleccionar el material del piloto. Los audios candidatos todavía no forman parte del manifiesto ni de los resultados publicados en esta entrega. Para pop, rock y hip-hop/rap, el primer paso será localizar archivos autorizados con etapa confirmada. Las fuentes de reggaetón se conservan como opciones para ampliar la cobertura.

| Fuente | Qué ofrece | Uso previsto |
| --- | --- | --- |
| MTG-Jamendo | Catálogo de grabaciones completas publicadas bajo distintas licencias Creative Commons, con etiquetas de género. [Documentación](https://mtg.github.io/mtg-jamendo-dataset/) | Fuente para identificar candidatos de varios estilos. Verificaré por pista la licencia, el acceso al archivo, la etapa y el sonido por escucha. |
| Free Music Archive | Tres instrumentales etiquetados como reggaetón y publicados por 1000 Handz bajo CC BY 4.0. [Bounty](https://freemusicarchive.org/music/1000-handz/cc-by-free-to-use-tropical-vibes/bounty/) · [Bloom](https://freemusicarchive.org/music/1000-handz/cc-by-free-to-use-tropical-vibes/bloom-3/) · [Agua](https://freemusicarchive.org/music/1000-handz/cc-by-free-to-use-tropical-vibes/agua-1/) | Pruebas instrumentales de balance espectral y modificaciones controladas, con atribución. |
| Mixing Secrets | «El Marinero», de Plan Caliente, con multipista de reggaetón y previsualizaciones de mezclas en MP3. [Ficha del proyecto](https://cambridge-mt.com/ms3/mtk/#PlanCaliente) | Candidato para experimentar con niveles de voz y bajo. La biblioteca pide acordar el permiso de investigación con los colaboradores. [Condiciones](https://www.cambridge-mt.com/ms3/mtk-faq/) |
| Lanzamientos comerciales | «Lo Que Pasó, Pasó», «Dale Don Dale» y «Pa’ Que Retozen» aparecen en el catálogo español de Qobuz como pistas a la venta. [Barrio Fino](https://www.qobuz.com/es-es/album/barrio-fino-daddy-yankee/aigfwyd7peyub) · [The Last Don](https://www.qobuz.com/es-es/album/the-last-don-don-omar/0065454505872) · [El Abayarde](https://www.qobuz.com/es-es/album/el-abayarde-tego-calderon/nwq69qnhbotuc) | Referencias de escucha para elegir la estética. Qobuz exige autorización de los titulares para usos de sus archivos relacionados con IA. Para incorporarlas al dataset necesitaría una vía con permiso para el uso previsto. [Condiciones de Qobuz](https://www.qobuz.com/es-es/legal/terms) |
