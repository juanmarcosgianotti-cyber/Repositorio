# Aprendizajes de las publicaciones (se actualiza con cada medición)

## Video 1: soporte dino para celular (17,6 s)

Publicado el 6/12 a las 22:06 UTC.

### Instagram, a las ~6,5 h de publicado

| Métrica | Valor | Lectura |
|---|---|---|
| Reproducciones | 1.747 | Muy bueno para una cuenta con 0 seguidores: Instagram lo está mostrando a no seguidores |
| Cuentas alcanzadas | 1.464 | |
| Se van en los primeros 3 s | 28,1% | **El gancho funciona:** 7 de cada 10 siguen mirando |
| Tiempo medio de visionado | 9,0 s de 17,6 s (51%) | **El video es largo:** el promedio se va cerca del corte de impresora a escritorio (9,2 s) |
| Me gusta / guardados / compartidos / comentarios | 8 / 1 / 0 / 0 | **Interacción muy baja, 0,6%.** Un soporte de celular no es algo que la gente comparta |

### A las ~12,7 h (7/12, 10:47 UTC)

| Plataforma | Vistas | Me gusta | Comentarios | Lectura |
|---|---|---|---|---|
| Instagram | 1.750 (+3 desde las 6,5 h) | 8 | 0 | Saltean el 28,1%; miran 9,1 s en promedio. **Se frenó:** Instagram dejó de empujarlo tras la primera tanda. |
| YouTube Shorts | 1.367 | 7 | 1 | Sigue sumando, cerca de Instagram. |

### Decisiones para el video 2

1. **11–12 s en vez de 17,6 s**, con la explicación completa antes del segundo 6.
2. **Mismo tipo de gancho:** pregunta en pantalla desde el cuadro 0, que es lo que retuvo al 72%.
3. **Un producto que se comparte:** un juguete para perros, con imagen real de un perro usándolo.
4. **Pregunta al final para disparar comentarios:** "WOULD YOUR DOG LOVE THIS?".
5. **Llamado a la acción que funciona en las tres plataformas:** "SEARCH: HowItPrints" en pantalla, en vez de "link in bio". En los Shorts de YouTube los links no se pueden tocar, y en TikTok el link en la bio exige cuenta de empresa o 1.000 seguidores.
6. **Final que empalma con el principio:** termina con el mismo perro lamiendo que el arranque, para que el video se repita en loop.

## Video 2: juguete lamedor para perros (12,25 s)

Programado para el lunes 7/12 a las 20:00 UTC (15:00 ET, 17:00 en Argentina) en Instagram y YouTube. En TikTok lo publica el usuario a la misma hora; el dino sale en TikTok el martes a la misma hora.

Métricas a comparar con el video 1:
- porcentaje que se va en los primeros 3 s;
- porcentaje del video que se mira en promedio;
- cantidad de compartidos y de comentarios.

## Horario de publicación

Los estudios se contradicen. Para Reels, Later dice medianoche y Buffer dice jueves 9:00 o miércoles 12:00 y 18:00. Sprout dice tardes de semana, y Adobe dice sábado. En TikTok, Buffer pone el sábado y las noches; Sprout, martes a jueves de 14 a 18. En Shorts, Buffer y CoSchedule ponen el viernes de 14 a 19.

Con una cuenta casi sin seguidores, la hora pesa poco. Lo que decide el alcance es cuánto retiene el video en la primera tanda de prueba. La hora solo tiene que evitar que esa tanda caiga cuando la audiencia duerme.

Regla actual:
- Tarde de semana en EE.UU., entre las 15:00 y las 18:00 ET.
- A esa hora, Brasil y Argentina están a la tarde o a la noche y Alemania a la noche.
- Video 1: domingo, 17:06 ET.
- Video 2: lunes, 15:00 ET.

Prueba propia:
- Alternar 15:00 y 18:00 ET en los próximos videos.
- Comparar las vistas a las 24 h por franja.
- Con 6 videos, quedarse con la mejor.

## Criterios (sin cambios)

- Si al video 15 el promedio no llega a 1.000 vistas, se cambia el formato.
- Si a los 30 días no hay ventas extra en Cults (línea de base del 6/12), se frena.

## 7/12: TikTok y YouTube automáticos con Metricool
- Metricool (Composio `metricool_mcp`, brand 8646730) publica en TikTok en público, sin auditoría propia. Primer post: dino EN, 7/12 09:40 ART,
  https://www.tiktok.com/@how.it.prints/video/7716541146025037063. La descripción que aparece en TikTok es el campo `text` completo; `tiktokData.title` es obligatorio pero no se ve.
- Metricool copia el video a su propio servidor al programar: los archivos de `tmp_publish/` se pueden borrar apenas se programa (si Instagram ya tiene su s3key).
- Pendiente de comprobar: que YouTube no borre los Shorts subidos por Metricool (las 4 subidas directas por API del 7/12 terminaron como "Deleted video").

## Métricas al 7/12 13:15 UTC (dino EN, ~15 h publicado)
- Instagram Reel (6/12 22:08 UTC): alcance 1.466, reproducciones 1.758, 8 me gusta, 2 guardados, 0 compartidos, 0 comentarios,
  tiempo medio de visualización 9,1 s de 17,6 s (52 %). Cuenta con 1 seguidor: casi todo el alcance es de no seguidores.
- YouTube Short (6/12 22:07 UTC): 1.437 vistas, 7 me gusta, 1 comentario.
- TikTok (7/12 12:40 UTC, por Metricool): recién publicado, medir el 8/12.
- Lectura: 0 compartidos es la señal floja. Los próximos guiones tienen que dar una razón para mandárselo a alguien
  (pregunta tipo "¿a quién se lo regalarías?" / "¿quién es el asador de la familia?"), y el video tiene que ser más corto que 17 s (el perro y el cortador duran 12 s).

## 7/12: GIF del render en la publicación de Cults (experimento de conversión)
- Cortador: GIF 460×460 (uso + vuelta 360°, 5,9 MB) agregado como imagen 2 con `createIllustration`; Cults lo copia a su servidor.
- Línea de base al 7/12: 4.093 vistas, 11 descargas (0,27 %). Medir vistas/descargas el 21/12 y comparar con el ritmo previo.
- 7/12, con el OK del usuario ("hacé lo correcto"): el GIF nuevo pasó a ser la portada del cortador y se borró el GIF "Video sin título – Clipchamp"
  (manos con un cortador comercial verde y papel con acebo: video promocional ajeno). En las garras se borró la foto 1 (foto de stock de garras comerciales);
  la portada ahora es el render rojo del usuario. Copias de respaldo de lo borrado: solo en el scratchpad de la sesión del 7/12 (contenido ajeno, no va al repo).
- Ojo: el cambio de portada también cambia el clic desde las grillas de Cults, así que la comparación del 21/12 mezcla dos efectos (portada + GIF).

## Video 3 (perro, EN) publicado 7/12
- Instagram Reel: media 17992357473088328, 2026-12-07 20:00:29 UTC, https://www.instagram.com/reel/DgpPxsNptj9/
- TikTok y YouTube Short: Metricool 17:00 ART (a las 20:01 UTC seguían "Pending").
- TikTok dino EN (7716541146025037063): 0 reproducciones a las ~6 h. Cuenta TikTok creada ~15 h antes del primer post, publicado por API: sospecha de retención por cuenta nueva. Comparar con el perro.
- Corregido voseo ("Contame") en las descripciones ES de YouTube del perro, dino y cortador: la marca usa español neutro.
- Metricool tardó ~50 min en publicar el TikTok y el Short del perro (17:00 → publicados entre 17:48 y 17:56 ART), mostrando "publishing" todo ese tiempo. NO reprogramar antes de 1 h: el reintento (post 458412442) generó un Short duplicado.
  - TikTok perro EN: https://www.tiktok.com/@how.it.prints/video/7716667667561598228
  - Short perro EN: https://www.youtube.com/shorts/TYweJcLTHTk
- YouTube verificado por teléfono el 7/12 (links clicables). La API de YouTube vía Composio se quedó sin cupo diario el 7/12 (se renueva 08:00 UTC).
- 7/12 21:36 UTC: TikTok dino (9 h) y perro (1,5 h) en 0 reproducciones, 0 seguidores. Diagnóstico: la cuenta, no el contenido. Los 6 TikTok programados en Metricool pasaron a borrador (draft) hasta que el usuario revise el estado de la cuenta en la app. Short duplicado del perro: OaT3bdJ3pZM (borrar).

## Reel perro EN vs dino EN (8/12 02:00 UTC)
| | Dino (15 h) | Perro (6 h) |
|---|---|---|
| Alcance | 1.480 | 181 |
| Reproducciones | 1.768 | 207 |
| Se van en los primeros 3 s | 28,1 % | 57,7 % |
| Visualización media | 9,1 s de 17,6 (52 %) | 5,2 s de 12,3 (42 %) |
- Causa principal: el gancho. El perro arranca con un primer plano oscuro (pelo negro tapando la bola) que en el celular no se entiende; el dino arranca con la boquilla imprimiendo, en movimiento y con pregunta. Regla: el primer cuadro tiene que entenderse sin sonido en 0,5 s, con buena luz y el objeto visible.
- El carrusel de presentación (18:30 UTC) tuvo alcance 0: con 1 seguidor, los carruseles casi no se reparten a no seguidores. No usarlo como medida.
- Idea tomada de un reel ajeno con 380 mil reproducciones: pedir un comentario con una palabra ("STL") y responder por mensaje privado con el link; suma comentarios (señal de alcance) y lleva a la ficha.
- 8/12 02:17 UTC: Reel del perro EN republicado con el arranque corregido (plano cuadrado completo sobre fondo desenfocado, +12 % de brillo): media 17958776424327436, https://www.instagram.com/reel/Dgq6VL1NJb-/. El original queda publicado. El perro ES de Instagram pasa al 14/12 con el arranque nuevo; el Short ES del 8/12 en Metricool también usa el video corregido. Medición a las 12:00 UTC.
- 8/12 08:15 UTC: Short perro EN (TYweJcLTHTk) 1.480 vistas, 12 me gusta, 1 comentario a las ~11 h. El duplicado OaT3bdJ3pZM ya no existe (lo borró el usuario). TikTok sigue en pausa: el usuario todavía no confirmó el estado de la cuenta.
- 8/12 12:00 UTC (~10 h): Reel perro v2 (arranque corregido): alcance 485, 650 reproducciones, se van en 3 s 29,8 % (antes 57,7 %), visualización media 8,3 s de 12,3 (68 %; antes 42 %), 2 me gusta, 1 guardado. El arranque era el problema. El Reel original ya no existe (borrado por el usuario). Short perro EN: 1.573 vistas. No se sube el v2 a YouTube: el original ya rinde ahí.

## 8/12: el formato "aviso" no escala (ver formato_valor_primero.md)
- Investigación con 325 Shorts de impresión 3D ordenados por vistas: lo que pasa los 10 M es real (objetos impresos en la mano, sonido real, ASMR, fidgets, "impreso contra real", rankings). Nada de lo que viraliza es render con voz IA.
- Ventas en Cults desde que arrancaron los videos (6/12): 0 del dino y 0 del perro, con unas 5.000 vistas. Las 2 ventas de diciembre son de diseños sin video. Hipótesis: público equivocado (dueños de perros, no gente con impresora).
- Formato nuevo: tip útil para quien imprime, con nuestro diseño como ejemplo, pedido de "guardar" y crédito chico al final. Primer prototipo (roscas paradas) descartado por básico, a pedido del usuario. Prototipo vigente: scarf seam (videos/formatos/tips/tip_seam.py, tmp_publish/tip_seam_en.mp4 y tip_seam_es.mp4).
- 8/12: el tip del scarf seam también quedó descartado ("medio malo"). Nuevo tip a pedido del usuario: multicolor sin impresora multicolor (despiece del hongo por color, se arma pieza por pieza, en loop de 9,6 s). Videos: tmp_publish/multicolor_EN.mp4 y multicolor_ES.mp4. Escena: recetas/escondite-secreto-mario-bros/use_multicolor.py. Composición: formatos/tips/multicolor_compose.py. Textos: textos_multicolor.md. Sale por IG EN hoy a las 20:00 UTC.

## 8/12 — Criterio del usuario: el objetivo es VENDER, no crecer en IG
- Métrica principal de cada publicación: ventas en Cults del diseño mostrado en los 7 días siguientes (y clics al link si se pueden medir). Alcance, guardados y comentarios son secundarios: sirven solo si después se traducen en ventas.
- Decisión: el gancho "Comenta COLOR" queda con 30% de descuento en la hucha y no con un archivo gratis. El archivo gratis traería más comentarios, pero de gente que busca cosas gratis y no un camino directo a una compra.
- Reel multicolor EN movido a las 16:00 UTC como prueba de horario. Una sola muestra no prueba nada.

### Reel multicolor EN — publicado 8/12 16:02 UTC (PRUEBA DE HORARIO: 16:00 UTC en vez de 20:00)
- media id: 18101885039691889 · https://www.instagram.com/reel/DgsYuymBn_O/
- Primer comentario propio: 18086654015549201 ("Comment COLOR 👇 ...").
- El descuento de Cults está activo: 30%, €0,96, vence el 16/12 03:59 CET.
- Al medir: el horario y el formato (primer tip, no aviso) cambiaron juntos, así que no se puede separar el efecto de cada uno. La métrica principal son las ventas de la hucha hasta el 15/12.
- YouTube Short multicolor EN: Metricool post 459535941, programado 8/12 13:15 ART. La descripción lleva el link directo https://cults3d.com/:1892947 en lugar de "Comment COLOR", porque en YouTube no hay respuestas automáticas. TikTok no se subió: sigue en pausa hasta que el usuario revise la cuenta (0 reproducciones en los primeros posts).
- Comenta COLOR, resumen 8/12: 0 comentarios COLOR y 0 respuestas (Reel EN, ~8,5 h publicado; solo está el comentario propio).
- 9/12 02:10 UTC (~10 h), Reel multicolor EN publicado a las 16:00 UTC:
  - Instagram: alcance 113, 136 reproducciones, 2 me gusta (1,8 % del alcance), 0 guardados, 0 envíos, 0 COLOR. Visualización media 5,2 s de 9,6 (54 %).
  - Comparación con el perro v2 a las ~10 h (20:00 UTC): alcance 490, visualización media 68 %.
  - Ventas de la hucha: 0. La última venta de la tienda fue el 4/12; la última de la hucha, el 25/10.
  - Short de YouTube: publicado (https://www.youtube.com/shorts/q134DpJ9jTA). No pude ver las vistas porque la cuota de la API de YouTube estaba agotada.
  - Lectura: alcance 4 veces menor y visualización media más baja. Horario y formato cambiaron juntos, así que no se puede saber cuál de los dos lo explica. Con 113 cuentas, el porcentaje de me gusta no significa nada. El tip no cumplió ninguno de los objetivos de la sección 5 (guardados, envíos, visualización).

## 9-10/12 — Cortador de papel v2 (pedido del usuario: "virales no se están volviendo")
- Diagnóstico del v1: el primer cuadro era un primer plano confuso, la mitad del video (3-9 s) era impresión + vuelta del producto (aviso) y el resultado del corte casi no se veía.
- v2 (8 s): el corte se abre a lo largo de todo el rollo desde el segundo 0, después un primer plano de la hoja y cierra con el borde recto entero. Sin impresión ni vuelta. Gancho "WRAPPING PAPER HACK / DEAD STRAIGHT IN 2 S".
- Reel EN v2 publicado 10/12 00:42 UTC (con 40 min de demora por reinicios de la sesión que cortaron el render): media 18040869287914340 · https://www.instagram.com/reel/Dgv5Dn2z1RW/
- El Short EN de YouTube salió a las 17:00 ART con el v1 (q9OybsiZCFc). El Short ES del 10/12 ya tiene el v2 (Metricool 461710019).
- Problema técnico: desde el 9/12 las llamadas al workbench de Composio quedan esperando una aprobación y la sesión se reinicia. Se publica por COMPOSIO_MULTI_EXECUTE_TOOL con video_url (raw de GitHub); funciona. Las tareas programadas ya quedaron actualizadas.
- Comenta COLOR: 0 comentarios a las ~33 h.
- Corrida automática del 9/12 (garras): no se hizo. Según el análisis del 9/12, el catálogo viejo no vende con videos; se priorizó el cortador.
- 10/12 12:41 UTC (~12 h): Reel cortador v2 EN: alcance 495, 639 reproducciones, visualización media 5,3 s de 8 (66 %), 0 me gusta, 0 guardados, 0 envíos. Alcance como el perro y 4 veces el del multicolor. Retiene, pero nadie interactúa. COLOR del multicolor: 0.
- 10/12 23:02 UTC: Reel cortador v2 ES publicado: media 18119792399123980 · https://www.instagram.com/reel/DgySaEivuz1/. Short ES de YouTube (Metricool 461710019) en estado "publishing" a las 20:00 ART.
- 10/12 23:00 UTC (~22 h): Reel cortador v2 EN: alcance 858, 1.088 reproducciones, visualización media 5,1 s de 8 (64 %), 1 me gusta, 0 guardados, 1 envío. Multicolor a las ~31 h: alcance 121, 145 reproducciones, 5,3 s de 9,6 (55 %), 2 me gusta, 0 guardados, 0 envíos. El v2 tiene 7 veces el alcance del multicolor y supera al perro v2 (490 a las ~10 h). Interacción prácticamente nula (0,1 % me gusta, 0 guardados). El formato "resultado primero" sirve para distribución, no para generar intención de compra. La venta se mide en el veredicto del 20/12.
- 11/12 12:41 UTC: Comenta COLOR (multicolor EN): 0 comentarios de otras cuentas, 0 respuestas.

## 11/12 — Reel galletas EN
- Publicado 20:01 UTC: media 18057690926599134 · https://www.instagram.com/reel/Dg0ibY2BeLK/ · primer comentario con cults3d.com/:5390521 (18029127590928232).
- Short EN de YouTube (Metricool 460300998, 17:00 ART): a las 20:00 UTC seguía PENDING, 3 h tarde. Metricool no lo publicó.
- Short ES del cortador v2 publicado: https://www.youtube.com/shorts/xlAzCiKM5Mw

## 12/12 — Galletas EN a ~16 h y cambio de apertura
- Comenta COLOR 12/12: 0 comentarios de otras cuentas, 0 respuestas.
- Short EN galletas publicado (con ~3 h de demora de Metricool): https://www.youtube.com/shorts/oWja82vW8Ns
- Reel galletas EN a ~16 h: alcance 112, 116 reproducciones, **visualización media 1,5 s de 11,6 (13 %)**, 0 me gusta, 0 guardados, 0 envíos. Es la peor retención de todos los videos (el resto tuvo 54-68 %). Diagnóstico: abría con una foto fija con zoom lento durante 2,2 s y parece un post estático, así que la gente pasa de largo.
- Cambio para el ES (v2): los primeros 2,2 s pasan a ser 4 cortes rápidos de fotos reales (0,55 s cada uno, con zoom), con el gancho fijo encima. Del 2,2 en adelante no cambia nada. Archivos tmp_publish/galletas_v2_EN/ES.mp4, QA sin fallas. Solo cambia la apertura, así que la comparación EN v1 contra ES v2 mide eso (idioma y día también cambian).
- 12/12 23:01 UTC: Reel galletas ES v2 publicado: media 18102002651673648 · https://www.instagram.com/reel/Dg3b09XKa93/ · primer comentario 18112900520362916.
- Reel galletas EN a ~27 h: igual que a las 16 h (alcance 112, 116 reproducciones, 1,5 s de media, 0 interacciones). Instagram dejó de mostrarlo después de la prueba inicial.
- Short ES de YouTube (Metricool 460300997): todavía pendiente a la hora de publicarse, igual que el EN, que salió con 3 h de demora.
- Ventas del cortador de galletas: quedan para el veredicto del 20/12.
- 13/12 12:41 UTC: Comenta COLOR: 0 comentarios de otras cuentas, 0 respuestas.
- Reel galletas ES v2 a ~14 h: alcance 101, 103 reproducciones, visualización media 2,1 s de 11,6 (18 %), 0 interacciones. Contra el EN v1 (1,5 s) mejora un poco, pero sigue muy lejos del 5 s de los otros videos. Los cortes rápidos no lo salvaron: el problema es el video (fotos de galletas, que se leen como un producto quieto), no solo los primeros 2 s. Los que retuvieron (cortador v2, perro) muestran movimiento o una acción con resultado desde el segundo 0.

## 13/12 — Reel dino ES y foto completa de Instagram
- Reel dino ES publicado 22:56 UTC: media 18120062945608370 · https://www.instagram.com/reel/Dg6AFEZsVg9/ (video_url fijado al commit 735cde1). Short ES de YouTube (Metricool 458347512): pendiente, como siempre sale con demora. TikTok: borrador, sigue en pausa.
- Short ES galletas publicado: https://www.youtube.com/shorts/TKePXZtWp1k
- Todos los Reels a hoy (alcance · reproducciones · visualización media · guardados · envíos):
  - Dino EN (6/12): 1491 · 1781 · 9,1 s · 2 · 0  ← el mejor por lejos
  - Cortador v2 EN (10/12): 866 · 1101 · 5,1 s de 8 · 0 · 1
  - Perro EN (8/12): 492 · 662 · 8,3 s · 1 · 0
  - Cortador v2 ES (10/12): 132 · 174 · 5,6 s de 8 · 0 · 0
  - Multicolor EN (8/12): 122 · 146 · 5,3 s · 0 · 0
  - Galletas EN v1 (11/12): 112 · 116 · 1,5 s · 0 · 0
  - Galletas ES v2 (12/12): 102 · 104 · 2,1 s · 0 · 0
- ES contra EN: el mismo video del cortador, con la misma retención, alcanzó 132 en ES contra 866 en EN (6,5 veces menos). Con las galletas dan parecido porque las dos fallaron. Lectura: con esta cuenta, el español no consigue distribución. Si se vuelve a publicar algo, solo en inglés.
- Ningún Reel pasó de 1.500 cuentas ni de 2 guardados. Ventas atribuibles: 0 hasta ahora (el veredicto de las galletas es el 20/12).
- 14/12 12:41 UTC: Comenta COLOR: 0 (6 días seguidos en 0, el Reel quedó en 122 de alcance). Desactivé la tarea "Comenta COLOR" 2 días antes de lo previsto: no tiene sentido seguir revisando un Reel que ya no se muestra, y el descuento vence el 15/12.

## 14/12 — Reel perro ES + corrección
- Reel perro ES v2 publicado 22:56 UTC: media 18119609192029769 · https://www.instagram.com/reel/Dg8k6qFhnJm/ (video_url fijado al commit 094d6c0).
- **Corrección a lo del 13/12:** el dino ES a ~24 h llegó a alcance 1366, 1709 reproducciones, 9,2 s de media, 3 guardados y **25,6 % que se va en los primeros 3 s**, casi igual que el dino EN (1491). O sea que el español SÍ consigue distribución cuando el video retiene. Mi conclusión de ayer ("con esta cuenta el español no consigue distribución") salió de un solo par (cortador) y estaba mal.
- % que se va en los primeros 3 s: dino ES 25,6 · cortador ES 38,5 · cortador EN 44,8 · galletas ES v2 85,6 · galletas EN 93,7.
- Lectura: el dino es el único diseño que rinde en los dos idiomas (unas 1.400 cuentas, más de 9 s de media, guardados). Las galletas pierden casi a todos en los primeros 3 s. El cortador queda en el medio, con un alcance muy distinto entre idiomas que no tiene una explicación clara (puede ser simple varianza de la prueba inicial).
- Pendiente para el 20/12: ventas del dino en Cults desde el 6/12. Si alguna vez hubo un video que pudo vender, es ese.

## 15/12 — Reel hongo EN
- Publicado 20:01 UTC: media 18236003275333606 · https://www.instagram.com/reel/Dg-1m3ghb1V/ (video_url fijado al commit e7cf1ba). Short EN de YouTube (Metricool 460284889): pendiente a la hora de publicarse (sale con demora, como los anteriores). TikTok: borrador.
- Short ES del dino publicado: https://www.youtube.com/shorts/CxNUUZ3gONs
- Reel perro ES v2 a ~21 h: alcance 1601, 2224 reproducciones, 8,9 s de media, 26,8 % se va en los primeros 3 s, 0 guardados, 0 envíos. Es el Reel con más alcance de la cuenta. Confirma el patrón: cuando se va menos del 30 % en los primeros 3 s, el Reel llega a unas 1.400-1.600 cuentas, sin importar el idioma. Las interacciones siguen en cero.

## 16/12 — Reel hongo ES (último programado)
- Publicado 23:01 UTC: media 18106284146450718 · https://www.instagram.com/reel/DhBvASlhocH/. Short ES de YouTube (Metricool 460284902): pendiente a la hora de publicarse. TikTok: borrador.
- Short EN del hongo publicado: https://www.youtube.com/shorts/yav1Wv-SCW8
- Reel hongo EN a ~27 h: alcance 143, 178 reproducciones, 5,4 s de media, 40,8 % se va en los primeros 3 s, 0 guardados, 0 envíos. Entra en el patrón: más del 35 % de abandono en 3 s y se queda cerca de 100-150 cuentas.
- No quedan más Reels programados. Lo próximo es el veredicto de ventas del 20/12.
