# Metodología del motor (Fase 2) · versión `icf-v1` / `params-v1`

> **El ICF es una categoría experimental de vigilancia, no una probabilidad.** La versión `icf-v1` es una
> hipótesis inicial sin calibrar. Para afirmar algo sobre su capacidad hay que validarla contra el catálogo
> histórico (sección 6.7 del requerimiento), cosa que todavía no se ha hecho.

Código: `engine/sevt_engine/params.py` (parámetros), `icf.py` (índice), `job.py` (proceso).
Configuración versionada: `engine/config/weights_v1.yaml`. Cada versión se guarda íntegra en
`sevt.model_versions` con su hash SHA-256. Si el proceso detecta que el archivo cambió sin cambiar la
versión, se detiene.

## 1. Datos de entrada

Por punto, corrida y hora de validez:

- **Perfil vertical:** niveles de presión de Open-Meteo (`sevt.model_profiles`) con T, HR, viento y altura geopotencial.
- **Superficie:** presión en superficie, T y Td a 2 m, y viento a 10 m (`sevt.model_values`).
- **Serie de presión a nivel del mar, T2m y dirección del viento a 10 m:** se usa para la señal frontal.

Solo se usan **pasos nativos** de cada corrida. Las horas que Open-Meteo interpola (ECMWF cada 3 h) y las
que completa con corridas anteriores ya se descartan en la ingesta (ver `docs/ARCHITECTURE.md`).

## 2. Construcción del perfil

1. Se descartan los niveles con algún valor nulo (queda anotado) y los que tienen presión ≥ la de superficie.
2. **Altura del terreno del modelo.** Se calcula con la ecuación hipsométrica entre la superficie y el nivel
   de presión más bajo disponible: z_sfc = z₁ − (R_d·T̄/g)·ln(p_sfc/p₁), con R_d = 287,05 J kg⁻¹ K⁻¹,
   g = 9,80665 m s⁻² y T̄ la media de T2m y T₁. Es un cálculo declarado; no se toma la elevación del punto.
3. **Td por nivel.** Se obtiene de la HR con MetPy (HR acotada a 1–100 %) y se fuerza Td ≤ T.
4. **Resolución vertical.** Se anota cuántos niveles quedan entre 0 y 1 km sobre el terreno. Con menos de 3,
   SRH 0–500 m y la cizalladura 0–1 km se marcan con **incertidumbre alta**
   (`derived_parameters.high_uncertainty`). ECMWF en Open-Meteo tiene solo 1000, 925 y 850 hPa bajo 700 hPa,
   así que casi siempre queda en esa situación.

Si el perfil no se puede construir (por ejemplo, porque falta la presión en superficie), todos los parámetros
quedan nulos con su causa en `missing_reason` y el ICF queda como "Datos insuficientes". No se rellena nada.

## 3. Parámetros (MetPy 1.7)

| Parámetro | Definición | Unidad |
|---|---|---|
| SBCAPE/SBCIN | Parcela de superficie | J/kg |
| MLCAPE/MLCIN | Parcela mezclada en los 100 hPa inferiores | J/kg |
| MUCAPE/MUCIN | Parcela más inestable | J/kg |
| MLLCL, SBLCL | Altura del LCL sobre el terreno | m |
| LR03, LR75 | Gradiente térmico 0–3 km y 700–500 hPa (interpolación en log p) | °C/km |
| BWD01/03/06 | Diferencia vectorial del viento entre la superficie y 1, 3 y 6 km | m/s |
| Bunkers left-mover | Movimiento de tormenta (Bunkers et al. 2000), **componente izquierda** | m/s |
| SRH 0–500 m, 0–1 km, 0–3 km | Helicidad relativa a la tormenta, con el left-mover y **con signo** | m²/s² |
| EBSMU | Cizalladura de la capa efectiva MU (ver 3.1) | m/s |
| SHERBE | (EBSMU/27)·(LR03/5,2)·(LR75/5,6) | — |
| STP (Marín) | Ver 3.2 | — |

Validación hecha (`engine/tests/test_params.py`): con el sondeo real de Puerto Montt (85799,
2025-05-25 12Z, Universidad de Wyoming), el LCL de la parcela mezclada de 500 m coincide con el valor que
publica UWyo (917 hPa).

### 3.1 EBSMU [CONFIRMAR]

Siguiendo la definición de Marín et al. (2024), EBSMU es la diferencia vectorial entre el viento al nivel de
la parcela MU y el viento medio de la capa entre el 40 % y el 60 % de la altura del nivel de equilibrio (EL).
Si no hay CAPE o no hay EL, vale 0.

El paquete thundeR, con el que Marín calculó sus parámetros, no se pudo leer desde este entorno. Por eso
esta implementación no está verificada contra la de referencia.

### 3.2 STP de Marín et al. (2024, Ec. 2)

STP = (MLCAPE/1500) · [(2000 − MLLCL)/1000] · (SRH500/75) · (EBSMU/20) · [(200 + MLCIN)/150]

- **Término LCL:** vale 1 si MLLCL < 1000 m y 0 si MLLCL > 2000 m.
- **Término CIN:** vale 1 si MLCIN > −50 J/kg y 0 si MLCIN < −200 J/kg.
- **Término EBSMU:** vale 0 si EBSMU < 12,5 m/s y se acota en 1,5 si EBSMU > 30 m/s.
- **SRH500:** se calcula con el left-mover y conserva su signo.

## 4. Convención de signo (hemisferio sur)

- En el hemisferio sur la rotación ciclónica es **horaria** y la helicidad ciclónica es **negativa**.
- Se usa el movimiento **Bunkers left-mover**.
- **SRH:** se guarda con su signo físico. En el ICF entra como **−SRH**, por lo que la helicidad ciclónica suma
  y la anticiclónica (positiva) aporta 0. **No** se usa |SRH|, porque así la helicidad anticiclónica también
  sumaría.
- **STP:** conserva el signo, así que en el hemisferio sur un ambiente favorable da un STP negativo. Marín et
  al. (2024) usan el umbral STP ≤ −0,3.
- **SCP:** no se calcula en `params-v1`. Si se agrega, seguirá la misma convención (con signo y left-mover).
- La prueba de regresión exige SRH500 < 0 durante todo el día del caso de Puerto Varas.

## 5. Índice ICF

ICF_r = 100 · G_r · Σᵢ w_r,i · f_r,i(xᵢ)   ICF = máx_r ICF_r (solo entre los regímenes con datos suficientes)

- **f:** es lineal por tramos y está acotada a [0, 1]. Los tramos y la fuente de cada uno están en `weights_v1.yaml`.
- **G_r (compuerta):** vale 1 si se cumplen todas las condiciones y 0 si no. Con la compuerta cerrada el ICF del
  régimen es 0 y todos sus puntos cuentan como "perdidos" en la explicación.
- **Datos insuficientes:** si falta un ingrediente con peso ≥ 0,20, o el dato que exige la compuerta, el régimen
  queda como "Datos insuficientes". Los pesos no se renormalizan. Un ingrediente faltante de menor peso aporta 0
  y baja la confianza.
- **Contribución:** cada ingrediente guarda su valor, f, los puntos que aporta (100·w·f), los que pierde
  (100·w·(1−f)) y su fuente. Con eso el frontend muestra los 3 que más suben y los 3 que más bajan el índice.
- **Rayos:** la ausencia de rayos no forma parte del índice y nunca lo reduce.

### 5.1 Regímenes

| Régimen | Compuerta | Ingredientes (peso) | Origen de los tramos |
|---|---|---|---|
| A Supercelular | MLCAPE > 0 y MLCIN > −200 | MLCAPE (0,25), −SRH01 (0,25), BWD06 (0,20), MLLCL (0,15), señal frontal (0,15) | STP/SCP del SPC (Thompson et al. 2003). **Umbrales de origen estadounidense, sin calibrar para Chile.** |
| B HSLC | MUCAPE > 0 | −SRH500 (0,35), SHERBE (0,25), señal frontal (0,25), MLLCL (0,15) | Marín et al. (2024): normalización SRH500/75 y umbral SHERBE ≥ 1 para Chile |
| C Trombas | SST disponible | SST−T850, profundidad convectiva, líneas de convergencia, viento débil | **Sin tramos**: los umbrales (Szilagyi) no están verificados. El régimen nunca puntúa en `icf-v1`. |

### 5.2 Señal frontal (hipótesis, no validada)

Con datos puntuales no se pueden calcular gradientes horizontales, así que el forzamiento se aproxima con la
serie del mismo punto y la misma corrida, en una ventana de ±3 h:

1. La tendencia de 3 h de la presión a nivel del mar cambia de negativa a positiva (paso de vaguada).
2. T2m baja al menos 1 °C entre t−3 h y t+3 h.
3. El viento a 10 m gira al menos 45° y termina en el sector 200–290° (componente W/SW posfrontal).

La señal es la fracción de criterios cumplidos (0, ⅓, ⅔ o 1). Si falta t−3 h o t+3 h dentro de la corrida,
es "sin dato". Por eso las primeras y las últimas 3 h de cada corrida dejan el régimen B como "Datos
insuficientes" (peso 0,25).

En el caso de Puerto Varas (abajo), el detector **no** encontró el paso frontal: el viento de GFS se mantuvo
del norte. Por eso la señal es un ingrediente y no una compuerta.

### 5.3 Niveles

| Rango | Nivel | Color |
|---|---|---|
| 0–19 | Condiciones poco favorables | #64748B |
| 20–39 | Vigilancia meteorológica | #4D7C0F |
| 40–59 | Condiciones potencialmente favorables | #CA8A04 |
| 60–79 | Condiciones altamente favorables | #C2410C |
| 80–100 | Condiciones excepcionalmente favorables | #9F1239 |

## 6. Confianza

Se parte de un puntaje de 3 y se resta 1 por cada una de estas condiciones:

- plazo de pronóstico > 48 h;
- falta un ingrediente de peso < 0,20 en el régimen dominante;
- hay menos de 3 niveles bajo 1 km;
- la dispersión del ICF entre GFS, ECMWF e ICON en el mismo punto y hora de validez supera 20 puntos, o solo un modelo tiene resultado;
- la fuente de pronóstico tiene un estado distinto de "operativa" en `sevt.source_status` (corrida más antigua que 2× la latencia esperada, o fuente caída).

El puntaje se traduce así: 3 = alta, 2 = media, ≤ 1 = baja.

Mientras no haya observaciones integradas al índice, todo es pronóstico y la confianza máxima es **media**.
Un resultado con "Datos insuficientes" tiene siempre confianza baja. Los motivos se guardan en
`index_results.confidence_reasons` para mostrarlos tal cual.

## 7. Caso de estudio (regresión, no validación)

Tornado de Puerto Varas, 2025-05-25 a las 19:05 UTC (evento CL0098 del catálogo). Se usó GFS de la Historical
Forecast API de Open-Meteo en la estación DMC 410040; la fixture tiene URL y fecha en su `.source.json`.

| Hora UTC | MLCAPE | SRH500 | SHERBE | ICF | Régimen |
|---|---|---|---|---|---|
| 00–15 | 0 | < 0 | 0 | 0 | — |
| 18–20 | 84–108 J/kg | −149 a −245 m²/s² | ≥ 1 | 75 | B (HSLC) |

Esto demuestra que el caso no pasa inadvertido. **No** demuestra ninguna capacidad de discriminación: un
solo caso positivo no dice nada sobre las falsas alarmas.

Algo más se ve en el caso: entre las 16 y las 23 UTC, el régimen A marca 60–65 con MLCAPE de ~100 J/kg. Es
el efecto de sus pesos, dominados por la cizalladura, y queda señalado para la validación.

## 8. Limitaciones conocidas de `icf-v1`

El retroanálisis con ERA5 (60 eventos) está en [`docs/VALIDATION.md`](VALIDATION.md). Allí se detectó que, en el
punto más cercano, STP ≤ −0,3 y SHERBE ≥ 1 casi no se alcanzan. La sensibilidad (§4 bis) explica lo de SHERBE: Marín
usa el máximo en 0,5° × 0,5°. Lo de STP sigue sin explicarse: no lo resuelven las definiciones de thundeR (EBS al 50 %,
parcela ML de 0–500 m). Evaluación de la Fase 4: [`docs/PROBABILISTIC.md`](PROBABILISTIC.md).

- Sin calibrar ni validar. No se puede presentar como probabilidad.
- STP no verificado valor a valor contra thundeR ejecutado (solo se comparó el código fuente).
- La señal frontal es una hipótesis.
- El régimen C no puntúa.
- La resolución vertical de ECMWF es pobre bajo 700 hPa.
- Los umbrales del régimen A son de las Grandes Llanuras de EE. UU.
- Open-Meteo entrega el punto de grilla más cercano (las coordenadas se guardan en `model_values.grid_lat/lon`), no el valor exacto en la estación.

## Referencias

- Marín, J. C., et al. (2024). *Monthly Weather Review* 152(8), 1803–1819. doi:10.1175/MWR-D-23-0249.1 — texto completo: https://par.nsf.gov/servlets/purl/10583710
- Thompson, R. L., et al. (2003). *Weather and Forecasting*. [CONFIRMAR volumen y páginas] Fórmulas leídas en la ayuda de SPC Mesoanalysis: https://www.spc.noaa.gov/exper/mesoanalysis/help/
- Sherburn, K. D., y M. D. Parker (2014). *Weather and Forecasting* (SHERBE). [CONFIRMAR volumen y páginas; fórmula tomada de Marín et al. 2024 y de la ayuda del SPC]
- Bunkers, M. J., et al. (2000). *Weather and Forecasting* (movimiento de tormenta). [CONFIRMAR volumen y páginas; implementación de MetPy `bunkers_storm_motion`]
- May, R. M., et al. MetPy: https://unidata.github.io/MetPy/
