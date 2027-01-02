# Lo que aprendimos, y lo que no hay que repetir

*Al 30/12/2026. Junta en un solo lugar lo que está repartido en [`LOG.md`](../LOG.md) y [`research/`](../research/).
**Se lee antes de proponer una prueba o un entrenamiento, y se completa cada vez que se aprende algo, también si salió mal.***

## Cómo estamos

- **En vivo:** el v1 (en el código, **W02**), que no cambió, y desde el 30/12 también el **v2**: la regla nueva (el v1 detecta, dos revisores deciden y la NOAA ayuda si dudan).
- **Decisión del dueño, 30/12/2026:** el v2 va a la página al lado del v1. Lo demás sigue sin ir a producción hasta que lo apruebe.
- **Control diario** de los dos contra los puntos de la NASA: rama `nasa-points`, carpeta `check/` ([`live.md`](live.md)).
- **R06** (red con los ejemplos bien mezclados): lista, sin lanzar. **Antes hay que rehacer sus etiquetas de cicatrices** (ver abajo). Se usaron 5 de las 10 versiones de la etapa 4.
- **Días bloqueados:** siguen cerrados. Se abrieron 2 veces, de 3 permitidas.

## 1. Errores que ya cometimos

### Al medir

| Qué pasó | Qué hacer |
|---|---|
| Elegimos el límite y pusimos la nota con los mismos datos: 0,42 parecía la nota y era 0,32 (11/12) | El límite se elige en unos datos y la nota se pone en otros |
| El mismo incendio quedó en entrenamiento y en prueba, y parecía que el modelo acertaba (11/12) | Puntos a menos de 50 km y 14 días son un solo incendio, y van de un solo lado |
| E13 tenía buena nota a la hora en que pasa la NASA (0,60) y en el día completo daba 136 falsas alarmas (17/12) | Medir **todas las horas**, no solo cuando pasa el satélite |
| V09 bajó mucho las falsas alarmas, pero era **ciego de 17 a 20 h**. Solo habíamos mirado totales (19/12) | Antes de elegir un modelo, mirarlo **hora por hora** |
| El primer control por hora castigaba al que avisaba antes (21/12) | Contar si el incendio ya estaba avisado a esa hora, no si la alerta empezó ahí |
| La medición arrancaba sin el día anterior y hacía fallar a un revisor que siempre dice que sí (28/12) | Control fijo: "siempre sí" tiene que dar **igual** que el detector solo |
| R03 daba 14 falsas al día. En parte era trampa: había aprendido el horario del satélite (29/12) | Si un número es demasiado bueno, buscar por qué antes de festejar |
| Un filtro previo prometía 14% menos falsas alarmas y en la medición completa fue 1,5 a 5% (30/12) | El filtro tiene que parecerse a la medición final |
| Comparábamos solo con los avisos más seguros de la NOAA, y eso nos favorecía (30/12) | Usar el panel de [`17_benchmark.md`](../research/17_benchmark.md); la NOAA es el piso |
| Una primera cuenta decía que la regla nueva perdía incendios grandes. Miraba solo las alertas "nuevas"; contando todos los puntos no perdía ninguno (30/12) | Para saber si un incendio se perdió, mirar todos los puntos avisados |
| Para ir más rápido leíamos solo la parte de Córdoba. Al lado de un hueco del mapa de tierra (el medio de Mar Chiquita) los números cambiaban: los programas rellenan los huecos con la mediana de lo que leyeron (1/1) | Comparar un día entero contra la foto completa **antes** de correr todo, y dejar afuera esos lugares |
| Una parte del trabajo en Kaggle cayó en una máquina 4 veces más lenta: iba a cortar a las 10,5 horas y dejar 250 fotos afuera sin avisar (2/1) | Mirar la velocidad de cada parte a la hora de lanzar, y repartir en partes más chicas las que vienen lentas |
| Las primeras cuatro redes murieron al minuto, sin ningún mensaje. Los archivos grandes se leían como si estuvieran en la memoria y la llenaron. La prueba con pocas fotos no lo mostró (2/1) | Antes de lanzar, una prueba corta con **todos** los datos, aunque no entrene; leer de a pedazos; dejar escrita la memoria libre |
| El plan suponía 30 horas semanales de placa de video en Kaggle, y esta semana había 6 (2/1) | Mirar las horas que quedan antes de planear. Lo que lee o baja fotos va aparte, sin placa |
| Las cicatrices de quemado estaban infladas: el programa restaba 0,1 de brillo donde el catálogo decía "sin corregir", y las fotos ya estaban bien. En los focos que no eran incendios aparecía una cicatriz en el 32%, y es el 20% (30/12) | Comprobar una nota del catálogo con los datos: la misma foto en dos recortes tiene que dar lo mismo |

### Al entrenar

| Qué pasó | Qué hacer |
|---|---|
| A V09 le dimos 890 fotos de horas sin satélite marcadas enteras como "sin fuego": aprendió la hora, no el fuego | Nunca marcar "sin fuego" donde nadie miró. W02 lo arregló agregando los incendios de esas horas |
| En la tarde, muchos incendios quedaban marcados como falsos: el próximo satélite pasa unas 9 horas después | "Nadie lo confirmó" no es lo mismo que "falso" |
| Los ejemplos de R05 estaban **mal mezclados**: 52% reales al principio de cada vuelta y 17% al final. Arruinaba la red | Medir la parte de reales en cada décimo de la vuelta: tiene que ser pareja |
| En la última vuelta de R05 el error subió, cuando casi nada debía cambiar | Es señal de una falla en el programa. Buscarla, y no elegir a mano la vuelta que mejor dio |
| Los primeros LightGBM eran inestables: algunas hojas tenían valores absurdos | Usar `max_delta_step = 2`, como E13 y W02 |
| R01 y R02 opinaban una sola vez, cuando el foco nacía. Un "no" lo callaba: así se perdieron 355 de los 618 incendios que R02 dejó pasar | El revisor tiene que volver a mirar en cada foto |

### Al correr los programas

| Qué pasó | Qué hacer |
|---|---|
| Kaggle nos frenó una noche (error 429): le pedíamos arrancar todo cada 5 minutos | Pedir solo si hay lugar (máximo 5 a la vez) y esperar 30 y 60 minutos si se niega |
| Kaggle corta a las 12 horas y se cayeron dos corridas | Partir el trabajo en tandas de menos de 10 horas |
| Una foto con error se contaba como hecha | `images_with_errors` tiene que ser 0 |
| Antes del 3/4/2019 el satélite sacaba fotos cada 15 minutos, no cada 10 | No usar esos días |
| El reloj de GitHub no arrancaba las corridas en vivo | Las arranca un programa de Google cada 10 minutos ([`live.md`](live.md)) |
| La NASA guarda sus puntos rápidos solo 7 días | Desde el 30/12 se guardan solos dos veces por día en la rama `nasa-points` |
| La repetición de dos días para probar el v2 se cayó: recorría las fotos desordenadas (parte 0, 1, 10, 11, 2…) | Ordenar por la hora de la foto, no por la carpeta |

## 2. Caminos que ya probamos y no alcanzaron

| Camino | Resultado | Volver solo si… |
|---|---|---|
| Más datos del mismo tipo para los árboles | 4 veces más datos: +0,005 de nota | hay datos de otro tipo |
| Más días para el revisor | Cada vez que se duplican: +0,01 | sobra tiempo de cómputo |
| Cambiar el tipo de modelo con las mismas fotos | Árboles y red ordenan casi igual las alertas (0,868 y 0,861) | hay información nueva |
| Primera red (R02) y revisor simple (R01) | Lo más bajo, unas 37 falsas o dudosas al día, y ahí pierden incendios grandes | – |
| Corregir las etiquetas de la tarde (R04) | De 129 a 100 al día cumpliendo todo, en parte por suerte | – |
| Sacar del entrenamiento las falsas que nadie pudo revisar | Acepta casi todo a las horas sin satélite | – |
| Red que mira la secuencia (R05) | 58 al día contra 51 del candidato. Con la regla nueva: 37,1 contra 38,0 | hay información nueva |
| Esperar 10 o 20 minutos antes de opinar | Casi no cambia, salvo con un revisor muy estricto | – |
| Una sola exigencia para todo el día | Para salvar la tarde hay que aflojar todo el día | – |
| Dejar pasar todo lo que diga el árbol de 15 a 23 h (candidato) | Ahí están el 64% de las alertas en vivo sin confirmar | – |
| Sentinel-3 para confirmar | Pasa unas 7,5 horas después: el 99% ya no se ve | – |
| Cicatrices de quemado para confirmar **una** alerta | El 25% de las que calló el candidato también tiene una cerca | se usan como probabilidad, no como prueba |
| Fotos europeas de 1 km (Meteosat-12) | Ven Argentina demasiado de costado | – |
| Las 12 bandas que no usamos y las fotos de día de 0,5 y 1 km, a la tarde (2.000 alertas, 30/12) | 14,9% menos falsas (entre 6% y 27%). Hacía falta 20%; con menos de 10% se descartaba. Un filtro parecido de R05 dio 14% y terminó en 1,5 a 5% | el dueño decide si vale un entrenamiento grande |
| Enseñar como fuego los 3.145 "sin fuego" que la NOAA estricta marca como fuego (W04, 1/1) | Nada: 62,1 sin confirmar al día contra 62,1, y 207,9 contra 209,2 con el detector de v2. Hacía falta 10% menos. Eran el 0,65% de los ejemplos de fuego | aparecen muchas más etiquetas mal, no un puñado |

## 3. Lo que sí funcionó

- **Comparar cada punto con sus vecinos** y con lo normal para ese lugar, mes y hora.
- **Pedir 2 de 3 fotos:** corta las falsas alarmas a la mitad.
- **Mostrarle incendios de todas las horas** (W02): sacó la ceguera de la tarde.
- **Preguntar en cada foto y promediar dos revisores** (R03 y R04).
- **Usar a la NOAA como segunda opinión.** Regla nueva contra el v1, del 23 al 29 de diciembre:
  - alertas sin confirmar por día: 53 → 22;
  - confirmadas: 120 → 110;
  - parte confirmada: 24% → 42%.
- **Escribir las reglas antes de ver el resultado** y probar en días nuevos.
- **Diagnosticar antes de entrenar:** la regla nueva salió de ahí, sin entrenar nada.

## 4. Lo que hoy sabemos del problema

- **El 80% de los incendios es de menos de 10 MW**, y en fotos de 2 km casi no se ven. Ahí está lo que nos falta.
- **El tope realista no es 100%.** Un satélite de la NASA ve el 58% de los incendios que ve otro minutos antes o después. El v1 encuentra el 30% y la regla nueva, el 40%.
- **La tarde es lo más difícil:** hay más puntos calientes y menos satélites para confirmar.
- **"Sin confirmar" no es "falsa".** De las alertas de 15 a 19 h que mandaba el candidato sin confirmar, cerca del 41% parecían incendios reales por las cicatrices (entre 22% y 61%).
- **La NOAA también baja a la tarde con nuestra medición:** se le confirma el 77% de 7 a 14 h, y el 37% de 17 a 19 h.
- **Los porcentajes en vivo y los de desarrollo no se comparan directo:** dos satélites que ayudaban a confirmar dejaron de funcionar.

- **Las etiquetas de VIIRS caen en el píxel correcto** (control del 30/12, 743 pasadas de entrenamiento y validación). De noche, el calor del GOES está centrado en el píxel marcado, con un corrimiento medio de 0,02 píxeles.
  En los Andes parece haber unos 0,3 píxeles hacia el sur, con solo 48 casos.
- **El 79% de los píxeles marcados como fuego no se destaca claramente en el GOES** (no supera al 99% de los píxeles comunes). El 95% de los que E13 pierde en validación son de esos.

- **Hay etiquetas mal, y sabemos cuáles (31/12).** El dueño miró 150 lugares y un programa midió 648; coinciden en el 85%. Los "sin fuego" que la NOAA estricta marca como fuego se queman tanto como los incendios claros (53% contra 54%; los comunes, 4%). Son 2.503, 1 por cada 100 píxeles de fuego. Los que solo están más calientes que el fuego que tocan se queman menos (27%) y quedan como están ([`18_next_steps.md`](../research/18_next_steps.md), sección 3).
- **Una muestra chica no alcanza para decidir:** con 23 a 31 lugares por grupo el resultado quedó justo en el límite. Las mismas fotos medidas por programa lo aclararon.
- **Cuánto pesa la suerte al entrenar (1/1):** la misma receta con otra semilla cambia las alertas sin confirmar hasta 3% (ajuste de v1) y 5% (detector de v2). Con un solo entrenamiento, una mejora menor que eso no dice nada.
- **Casi todos los incendios son un punto (1/1):** de 9.885 incendios en 120 fotos de validación, el 68% ocupa un solo píxel y el 91%, tres o menos. Una red que achica la foto los puede perder ([`21_network_detector.md`](../research/21_network_detector.md)).
- **Leer las fotos 5 veces más rápido (1/1):** pedirle a la NOAA solo los bloques que hacen falta, todos juntos, da los mismos números (`blocks` en `pipeline/s7_2_tiles.py`). Su archivo con todas las bandas (MCMIPF) trae las mismas temperaturas que los sueltos y llega 2 a 5 segundos después.
- **Con incendios confirmados por otro, v2 rinde (1/2):** contra el registro oficial de Córdoba (18 meses, 710 incendios), encuentra el 79% de los de 50 hectáreas o más (NOAA, 64%) y el 59% de sus alertas tiene respaldo (v1, 40%). Es una sola provincia ([`stage6`](../results/stage6/README.md)).
- **Una segunda fuente suma confirmadas (1/2):** en Córdoba, la NASA sola respalda el 51% de las alertas de v2; con el registro de la provincia, el 59%. "Sin confirmar" depende de cuántos miran.
- **Los registros oficiales también se equivocan de fecha (1/2):** de los 7 incendios grandes que v2 no encontró, 6 tampoco los vio la NASA ese día, y en dos la NASA vio arder el lugar en otra fecha.

## 5. Lo que todavía no sabemos

- Si la regla nueva conserva de verdad el 90% de las confirmadas. Dio 92%, pero con 7 días puede estar entre 79% y 104%.
- Cómo anda en otra época del año: se probó en una sola semana de verano.
- Cuántos incendios se pierden en vivo. Solo medimos las alertas que salen.
- **Su precio:** entre las 15 y las 16 h manda menos incendios chicos que la NOAA no ve (84 contra 112 del v1, en 30 días).
- Cómo llegar al 50% de alertas confirmadas, que es el objetivo.
- Si el modelo publicado en EE.UU. anda mejor que el nuestro en los mismos días de Argentina.

- Cuánto cambiaba R05 con las cicatrices bien medidas. En una muestra, 1 de cada 4 de las que usó no existía.
- Cuánto pesa enseñar "sin fuego" bajo nubes: el 29% de los píxeles comunes tiene la marca de nube de la NOAA, y ahí VIIRS pudo no ver.

**Ideas sin probar:**
- Marcar como fuego el píxel más caliente de los 3 × 3, como el trabajo publicado (`research/05_datasets.md` §4.2). Hoy, 6.517 píxeles "sin fuego" están más calientes que el fuego que tocan (por cada 100 de fuego, 2,6).
- Sacar del entrenamiento a los vecinos calientes de un fuego, con la receta de E13. Con la receta anterior ayudó (E12 0,680, E14 0,709); con la de E13 no se probó.
- Sumar los puntos de la NASA a la página.
- Que la red busque incendios en la foto entera, en vez de solo revisar alertas.

## 6. Antes de lanzar algo

1. ¿Ya está en la sección 2? Entonces, ¿qué cambió?
2. ¿Tiene **información nueva**, o es otro modelo con las mismas fotos?
3. ¿Están escritos y subidos el criterio para aprobar y los límites, **antes** de ver resultados?
4. ¿Se puede contestar sin entrenar, con lo que ya está guardado?
5. ¿Los ejemplos están bien mezclados y las etiquetas no dependen del horario del satélite?
6. ¿Se va a mirar por hora y por tamaño, y no solo el total?
7. ¿"Siempre sí" da igual que el detector solo?
8. ¿Se eligió algo en estos mismos días? Entonces hay que confirmarlo en días nuevos.
9. ¿El dueño lo aprobó? **Nada va a producción sin su permiso.**

## Dónde está el detalle

| Tema | Archivo |
|---|---|
| Diagnóstico, regla nueva y su prueba | [`research/16_path_to_live.md`](../research/16_path_to_live.md) |
| Qué limita a los revisores | [`research/15_reviewer_next.md`](../research/15_reviewer_next.md) |
| Reglas y resultado de cada versión | [`research/14_stage4_plan.md`](../research/14_stage4_plan.md), [`results/stage4/README.md`](../results/stage4/README.md) |
| Con quién compararnos | [`research/17_benchmark.md`](../research/17_benchmark.md) |
| Los cuatro pasos del 30/12: puntos de la NASA, v2 en vivo, 150 etiquetas, bandas nuevas | [`research/18_next_steps.md`](../research/18_next_steps.md) |
| El v1 explicado, y sus límites | [`modelo_v1.md`](modelo_v1.md), [`MODEL_CARD.md`](../results/stage3/MODEL_CARD.md) |
| Programas de los análisis | [`research/code/`](../research/code/README.md) |
| Día por día | [`LOG.md`](../LOG.md) |
