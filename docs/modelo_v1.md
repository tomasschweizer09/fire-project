# El modelo v1, explicado

*Escrito el 23/12/2026. Es la guía completa del modelo que está andando en la
[página del proyecto](https://tomasschweizer09.github.io/wildfire.html), en la solapa "Live (v1)". No hace falta saber de
satélites ni de programación.*

**Un aviso sobre los nombres.** "v1" es el nombre en la web. En el código este modelo se llama **W02**. Los anteriores fueron
E13 y V09. En los documentos más viejos, "model v1" es otra cosa: el primer modelo chiquito del 11 de diciembre.

## Contenido

1. [Lo esencial en un minuto](#1-lo-esencial-en-un-minuto)
2. [Los satélites](#2-los-satélites)
3. [Qué mira el modelo](#3-qué-mira-el-modelo)
4. [Cómo aprendió](#4-cómo-aprendió)
5. [Cómo es por dentro](#5-cómo-es-por-dentro)
6. [De un puntaje a una alerta](#6-de-un-puntaje-a-una-alerta)
7. [Qué tan bueno es](#7-qué-tan-bueno-es)
8. [Dónde falla](#8-dónde-falla)
9. [Cómo funciona en vivo](#9-cómo-funciona-en-vivo)
10. [Cómo llegamos hasta acá](#10-cómo-llegamos-hasta-acá)
11. [Las decisiones, y por qué](#11-las-decisiones-y-por-qué)
12. [Qué sigue](#12-qué-sigue)
13. [Glosario](#13-glosario)
14. [Ficha técnica y fuentes](#14-ficha-técnica-y-fuentes)

## 1. Lo esencial en un minuto

- **Qué hace:** mira cada imagen nueva del satélite GOES-19, una cada 10 minutos, y marca los puntos de Argentina donde
  parece haber un incendio. Detecta fuegos que ya empezaron; no predice dónde va a haber uno.
- **Cómo aprendió:** con imágenes de 2019 a 2023. Las respuestas correctas vinieron sobre todo de otro satélite, que ve
  con mucho más detalle pero pasa pocas veces por día.
- **Qué logra:** en las pruebas encontró 36 de los 37 incendios más grandes (97%) y el 30% de todos los incendios.
- **Su punto débil:** las falsas alarmas. Son unas 63 alertas falsas o dudosas por día, y el objetivo era 10.
- **Cuánto cuesta:** casi nada. Usa datos públicos y computadoras gratuitas.

**Es un experimento, no un servicio de emergencias.**

## 2. Los satélites

Ningún satélite sirve para todo, y de ahí sale la idea del proyecto.

| | GOES-19 | VIIRS |
|---|---|---|
| Qué es | Satélite meteorológico de Estados Unidos | Sensor que viaja en varios satélites |
| Dónde está | Quieto respecto de la Tierra, siempre mirando América | Da vueltas de polo a polo |
| Cada cuánto ve Argentina | Cada 10 minutos | Unas pocas veces por día |
| Detalle | Cada punto cubre unos 2 km de lado (más en el sur) | Cada punto cubre unos 375 metros |
| Para qué lo usamos | Es lo que mira el modelo | Es el "maestro": dice dónde había fuego |

**La idea:** el satélite detallado le enseña al rápido. El modelo mira la imagen borrosa de GOES y aprende a reconocer lo que
VIIRS vio con claridad en ese mismo momento.

**Cómo se ve un incendio desde el espacio.** El satélite mide luz infrarroja, que nuestros ojos no ven. Usamos sobre todo
dos "colores":

- **Banda 7 (3,9 micrones):** el fuego brilla muchísimo acá, aunque ocupe una parte muy chica del punto.
- **Banda 14 (11 micrones):** muestra la temperatura normal del suelo o de las nubes.

Si un punto está muy caliente en la banda 7 pero normal en la 14, probablemente haya fuego. Si está caliente en las dos,
puede ser simplemente suelo al sol.

## 3. Qué mira el modelo

El modelo no ve una foto. Para cada punto recibe **28 números**, que responden estas preguntas:

| Pregunta | Qué son | Cuántos |
|---|---|---|
| ¿Está caliente? | Temperatura en las bandas 7 y 14, la diferencia entre ellas, cuánto se destaca de los vecinos y la altura del sol | 7 |
| ¿Cambió hace poco? | Diferencia con la imagen de 10 y de 20 minutos antes, también comparada con los vecinos | 7 |
| ¿Qué dicen otras bandas? | Bandas 6 y 15, que ayudan a ver fuegos de día y a descartar nubes finas | 5 |
| ¿Qué hay alrededor? | Una zona más amplia de vecinos, y si hay nubes frías | 4 |
| ¿Es normal acá, en este mes y a esta hora? | Comparación con 288 mapas de "lo habitual": 12 meses × 24 horas | 4 |
| ¿Hay una fuente de calor conocida? | Cuántos días se vio ahí una industria o un volcán | 1 |

**Lo que más pesa** es cuánto se destaca un punto de sus vecinos y de lo normal para ese lugar. Tres de los 28 números, todos
de ese tipo, concentran cerca del 60% de la importancia.

**Lo que no le damos, a propósito:**

- **La ubicación.** Si supiera dónde está cada punto, podría memorizar los lugares que se queman seguido.
- **La hora del día.** Un modelo anterior la usó para hacer trampa (sección 10). La altura del sol sí la recibe.

## 4. Cómo aprendió

Se le muestran millones de ejemplos con la respuesta correcta, "fuego" o "no fuego", y va ajustando sus reglas.

| Imágenes de entrenamiento (2019 a 2023) | Cantidad | De dónde sale la respuesta |
|---|---|---|
| A la hora en que pasa VIIRS | 1.091 | Los puntos de fuego de VIIRS |
| A la hora en que pasaba Terra | 393 | Los puntos de fuego de MODIS, un sensor más viejo |
| A horas en que no pasa casi nadie | 890 | Los fuegos que marcó la NOAA y que otro satélite confirmó dentro de las 12 horas |
| **Total** | **2.374** | **unos 16 millones de puntos** |

**Los puntos con fuego son rarísimos.** En una imagen entera, cerca de 1 de cada 2.600 puntos lo tiene. Por eso no guardamos
todos los puntos sin fuego: nos quedamos con todos los sospechosos y con una muestra del resto.

**Los datos están separados por fecha.** El modelo aprendió con 2019 a 2023 y se evaluó con días de 2024 y 2025. Nunca lo
medimos con los mismos días que usó para aprender.

## 5. Cómo es por dentro

Está hecho con **LightGBM**, un programa gratuito que combina muchos árboles de decisión.

Un árbol de decisión es una cadena de preguntas de sí o no:

```mermaid
flowchart TD
    A{"¿Está mucho más caliente que sus vecinos?"} -- no --> B["Probablemente no es fuego"]
    A -- sí --> C{"¿Es normal en este lugar a esta hora?"}
    C -- sí --> D["Quizás es suelo caliente"]
    C -- no --> E["Sospechoso: sube el puntaje"]
```

*(Es un ejemplo inventado para entender la idea. Los árboles reales tienen hasta 127 finales posibles.)*

El modelo tiene **800 árboles**. No votan todos por igual: cada uno se construye para corregir los errores de los anteriores.
La suma de todos da el puntaje del punto.

**¿Por qué no una red neuronal?** Porque con tablas de números los árboles son muy buenos, rápidos y no necesitan una placa de
video. También nos dan un resultado para comparar: si más adelante una red neuronal no los supera, no vale la pena.

## 6. De un puntaje a una alerta

1. **Puntaje.** Cada punto recibe uno. Cuanto más alto, más se parece a un incendio. No es un porcentaje.
2. **Límite.** Si pasa de **2,0**, es sospechoso.
3. **Confirmación.** Solo cuenta si ese punto o uno pegado también fue sospechoso en alguna de las dos imágenes anteriores.
   Un reflejo dura un instante; un incendio sigue ahí.
4. **Agrupación.** Los puntos cercanos en lugar y tiempo se juntan en una sola alerta. Un incendio grande no son veinte
   alertas.

**El límite es un equilibrio.** Con el mismo modelo y una configuración más sensible (límite 0,5), encuentra el 44% de los
incendios, pero da 204 alertas falsas o dudosas por día. Con 2,0 encuentra el 30% y da 63. Elegimos la segunda.

## 7. Qué tan bueno es

Lo probamos con todas las imágenes de 30 días de 2024 y 2025, a toda hora, sobre Argentina. Lo comparamos con el detector
oficial de la NOAA (en su nivel más confiable), aplicándole **la misma regla de confirmación**.

**¿Cuántos incendios encuentra?** El tamaño se mide en megavatios (MW): la potencia del calor que larga el fuego.

| Tamaño | Incendios en la prueba | Modelo v1 | NOAA | Objetivo |
|---|---|---|---|---|
| 100 MW o más | 37 | **97%** | 73% | 90% ✅ |
| 50 a 100 MW | 80 | **94%** | 54% | 75% ✅ |
| 10 a 50 MW | 1.068 | **59%** | 19% | 40% ✅ |
| 5 a 10 MW | 1.420 | **30%** | 2% | 15% ✅ |
| Todos | 5.794 | **30%** | 5% | 30% ✅ |

**¿Cuántas falsas alarmas da?**

| | Modelo v1 | NOAA | Objetivo |
|---|---|---|---|
| Alertas nuevas falsas o dudosas por día, en temporada de incendios | 63 | 15 | 10 ❌ |
| Alertas que eran incendios confirmados | 46% | 61% | 50% ❌ |

De esas 63, unas 49 son falsas: otro satélite miró el lugar sin nubes y no vio nada. Las demás son dudosas, porque había nubes
o porque nadie miró a tiempo.

**Cómo leer estos números con honestidad:**

- **Son algo optimistas.** Con esos mismos días elegimos el modelo y su límite. Todavía no rindió un examen con días que
  nadie haya mirado.
- **La comparación con la NOAA depende de la regla.** Si a la NOAA no se le pide confirmación, encuentra el 92% de los
  incendios más grandes en vez del 73%, pero con 34 alertas falsas o dudosas por día en vez de 15. En los demás tamaños el v1
  sigue muy por encima.
- **Encontrar más tiene un precio.** El v1 encuentra muchos más incendios que la NOAA y también se equivoca más.
- **Son 37 incendios grandes.** Uno más o uno menos mueve el resultado casi 3 puntos.

**¿Avisa antes?** En este modelo no lo medimos. Los dos anteriores, E13 y V09, marcaron cerca del 70% de los incendios que
llegaban a ver antes de que pasara VIIRS. Esperamos algo parecido, pero no está comprobado.

## 8. Dónde falla

- **Falsas alarmas.** Cerca de la mitad de las alertas no son incendios confirmados. En el modelo E13, donde lo estudiamos en
  detalle, la mayoría de las falsas empezaba entre las 7 y las 17 h y más de la mitad duraba una sola imagen.
- **Incendios chicos.** De los de menos de 5 MW encuentra solo el 18%. En un punto de 2 km, un fuego chico se pierde.
- **Nubes.** Si hay una nube densa arriba, el satélite no ve el fuego.
- **El final de la tarde y la noche temprano.** Entre las 17 y las 21 h funciona, pero detecta menos que E13.
- **La respuesta correcta también se equivoca.** VIIRS pasa pocas veces y no ve todo. Alguna alerta "falsa" puede haber sido
  un incendio corto que se apagó antes de que pasara.

## 9. Cómo funciona en vivo

```mermaid
flowchart LR
    A["GOES-19 saca la imagen"] --> B["La NOAA la publica"]
    B --> C["Un reloj de Google avisa cada 10 min"]
    C --> D["GitHub corre el modelo"]
    D --> E["La página muestra las alertas"]
```

- Desde que el satélite ve Argentina hasta que el resultado está listo pasan **unos 6 minutos** (la mitad de las veces, menos).
- Todo corre en la nube y gratis. La computadora de casa puede estar apagada.
- El reloj es de Google porque el de GitHub no arrancaba.

**El primer día en vivo (22 y 23 de diciembre):** procesó 142 de 142 imágenes. De las 74 alertas que ya tenían 12 horas
cumplidas para poder revisarlas, **24 se confirmaron como incendios (32%)**.

| Duración de la alerta | Confirmadas |
|---|---|
| 3 imágenes o más | 19 de 30 |
| 1 o 2 imágenes | 5 de 44 |

Las alertas que duran son mucho más confiables. Es un solo día, así que todavía no alcanza para sacar conclusiones. Además,
"no confirmada" no siempre quiere decir falsa.

**Qué significan los números de la página**

| Número | Qué es |
|---|---|
| Alertas ahora | Las que siguen activas en la última imagen |
| Encontradas por la NOAA | Los fuegos que marca el detector oficial en esa misma imagen |
| Alertas en las últimas 24 horas | Todas las del último día |
| Última imagen | A qué hora el satélite vio Argentina |

## 10. Cómo llegamos hasta acá

Todo esto pasó entre el 9 y el 22 de diciembre de 2026.

1. **Investigar (9 al 11).** Ocho informes sobre satélites, datos y métodos antes de armar el modelo. No encontramos ningún
   estudio publicado con un modelo de este tipo entrenado o probado en Argentina.
2. **Un primer modelo chiquito (11).** Con solo 60 momentos de 2026. Al principio parecía mejor de lo que era: lo habíamos
   evaluado con demasiada generosidad.
3. **Datos en serio (13 al 16): E13.** Con 2.007 pasadas de satélite de 7 años. Aprobó 6 de los 7 objetivos del examen; falló
   el de falsas alarmas.
4. **La prueba de la vida real (17).** Hasta ahí lo habíamos probado solo a las horas en que pasa VIIRS. Al mirar todas las
   imágenes del día, aparecieron **136 falsas alarmas diarias**.
5. **El modelo que aprendió la hora (18 y 19): V09.** Le agregamos imágenes de otras horas, todas marcadas como "sin fuego".
   Las falsas alarmas bajaron mucho y parecía un éxito. Pero en el examen no dio **ninguna alerta entre las 17 y las 20 h**,
   cuando la NOAA había encontrado 95 incendios reales. No había aprendido a reconocer el fuego: había aprendido que a esa
   hora la respuesta siempre era "no". Nadie había mirado los resultados hora por hora antes de elegirlo.
6. **El arreglo (19 al 22): W02, el v1.** Pusimos incendios reales en esas horas y le sacamos los datos que delataban el
   horario. Volvió a ver a toda hora.
7. **En vivo (22).** Empezó a correr solo.

## 11. Las decisiones, y por qué

| Decisión | Por qué |
|---|---|
| Usar GOES | Es el único que mira toda Argentina cada 10 minutos |
| Usar VIIRS como maestro | No existe una lista pública de incendios con lugar y hora exactos |
| Árboles antes que redes neuronales | Más simple y barato, y deja un resultado a superar |
| Escribir los objetivos antes de ver los resultados | Para no acomodarlos después |
| Guardar un examen bajo llave | Un examen que se mira muchas veces deja de servir. Se usó dos veces y queda una |
| Elegir la configuración equilibrada | La sensible daba 204 alertas falsas o dudosas por día |
| Publicar también lo que salió mal | Explica por qué el modelo es como es |

## 12. Qué sigue

La **v2** va a sumar una red neuronal que revise las alertas de este modelo. El v1 señala todo lo sospechoso, y la red mira la
imagen de alrededor durante la última hora y descarta lo que no parece un incendio.

**El objetivo:** 20 alertas falsas o dudosas por día o menos, sin perder incendios.

## 13. Glosario

- **Alerta:** uno o más puntos sospechosos, cercanos y confirmados, que el modelo considera un posible incendio.
- **Banda:** un "color" de luz que mide el satélite. Muchas son invisibles para nosotros.
- **Falsa alarma:** una alerta donde otro satélite miró sin nubes y no vio fuego.
- **Infrarrojo:** luz que emiten las cosas calientes y que nuestros ojos no ven.
- **LightGBM:** el programa que arma los árboles de decisión.
- **MW (megavatio):** mide la potencia del calor de un incendio.
- **NOAA:** la agencia de Estados Unidos que maneja los satélites GOES y publica su propio detector de incendios.
- **Píxel o punto:** cada cuadradito de la imagen.
- **VIIRS y MODIS:** sensores que ven con más detalle que GOES, pero pasan pocas veces por día.

## 14. Ficha técnica y fuentes

| | |
|---|---|
| Modelo | LightGBM, 800 árboles, 127 hojas, 28 variables |
| Archivo | `W02.lgb.txt`, SHA-256 `f96ca9d3f27340a4a14a672e47856a62fc9d5c9b6f6ed9bc8e021726a95cd92b` |
| Regla de alerta | Puntaje mayor a 2,0 en 2 de 3 imágenes |
| Entrenamiento | Kaggle, unos 16 millones de filas |
| Zona de entrenamiento | Sur de Sudamérica (15° a 55° S, 44° a 75° O) |
| Zona de las alertas | Argentina |

**Datos:** imágenes GOES y detector de incendios de la NOAA (archivo público); puntos de fuego VIIRS y MODIS de NASA FIRMS, y
del INPE de Brasil para 2026. Los links están en [`research/02_data_sources.md`](../research/02_data_sources.md).

**De dónde sale cada cosa de este documento:**

- Resultados: [`MODEL_CARD.md`](../results/stage3/MODEL_CARD.md), [`tree_final.json`](../results/stage3/tree_final.json) y
  [`e13_dev_arg.json`](../results/stage3/e13_dev/e13_dev_arg.json) (NOAA con y sin confirmación)
- El modelo que aprendió la hora: [`test_v3/README.md`](../results/stage3/test_v3/README.md)
- Funcionamiento en vivo: [`live.md`](live.md) y [`trial_check.json`](../results/stage5/trial_check.json)
- Día por día: [`LOG.md`](../LOG.md)
- Código: [`features2.py`](../src/fires/features2.py) y [`features3.py`](../src/fires/features3.py) (los 28 números),
  [`s3_5_train.py`](../pipeline/s3_5_train.py) (entrenamiento), [`alerts.py`](../src/fires/alerts.py) (alertas)
