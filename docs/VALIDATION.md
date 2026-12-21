# Informe de validación del ICF · `icf-v1` (retroanálisis con ERA5)

> **Estado: informe preliminar para revisión.** Las alertas siguen en **modo interno**
> (`sevt.settings.alerts_mode = 'interna'`). Este informe **no** recomienda activarlas públicamente: ver §6.
> El ICF es una categoría experimental de vigilancia, no una probabilidad. Las métricas son **indicativas**
> por el tamaño de la muestra (sección 10 del requerimiento).

Reproducción: `python -m sevt_engine.retro --catalog <xlsx del DOI> --cache <dir>` (semilla 20261221) y
`python -m sevt_engine.report docs/validation/retro_summary.json`. Resultados por muestra en
`docs/validation/retro_samples.csv` (solo identificadores del catálogo, sin fechas ni coordenadas: el dataset no
declara licencia).

## 1. Datos

- **Reanálisis:** ERA5 vía ARCO-ERA5 (Google Research): horario, 0,25°, 37 niveles de presión. Se usa el punto de
  grilla más cercano, sin interpolar. Lector validado contra el radiosondeo real UWyo 85799 del 2025-05-25 12Z
  (diferencias ≤ 0,8 °C en temperatura y ≤ 2 m/s en viento entre 925 y 500 hPa; `engine/tests/test_retro.py`).
  *Contiene información modificada del Copernicus Climate Change Service (ERA5). Ni la Comisión Europea ni el ECMWF
  son responsables del uso que se haga de esta información.*
- **Eventos:** catálogo Bastías-Curivil et al. (2024), [doi:10.6084/m9.figshare.25119566](https://doi.org/10.6084/m9.figshare.25119566), v5.
- **Motor:** el mismo código de producción (`params-v1`, `icf-v1`). Los parámetros se calculan desde el perfil ERA5
  (HR obtenida de la humedad específica con MetPy) y la señal frontal desde la superficie ERA5 en t−3 h, t y t+3 h.

## 2. Selección de la muestra

**Eventos:**

- Registros del centro-sur (latitud −44,5° a −32°) con coordenadas numéricas, desde 1980 y con hora UTC exacta.
  1980 es una decisión del proyecto: corresponde al período con asimilación satelital en ERA5.
- Se excluye CL0099 por la inconsistencia de fecha documentada en `SOURCES.md` §12.
- La hora ERA5 es la hora UTC del evento redondeada a la hora más cercana.
- Si la hora local es mayor que la UTC, se suma un día a la fecha (el evento cruzó la medianoche UTC).
- Resultado: **60 eventos**. Hay 38 registros del dominio excluidos:
  - 20 anteriores a 1980;
  - 15 sin hora UTC exacta (rangos o "-");
  - 2 sin coordenadas;
  - 1 por inconsistencia (CL0099).

**Días sin evento** (2 por evento, semilla fija). Cada uno usa el mismo punto y la misma hora UTC del evento, en
otro año entre 1980 y 2026, dentro de ±15 días del mismo día del año, y a más de 3 días de cualquier registro del
catálogo completo. Hay **120 días sin evento**.

**Confiabilidad.** 43 eventos tienen revisión manual (ver más abajo). Los otros 17 conservan la clasificación
**provisional y automática**, a partir de los dominios citados:

- A: fuente oficial o científica.
- B: prensa o registro audiovisual enlazado.
- C: el resto.

Falta la revisión manual que exige la sección 9 (por ejemplo, comprobar que el video exista y sea coherente).

**Procedimiento de revisión manual** (`sevt_engine.catalog_review`):

1. `python -m sevt_engine.catalog_review planilla --catalog <xlsx> --out revision.xlsx` genera una planilla
   local con los 60 eventos, sus enlaces y los criterios (hoja `criterios`). No se versiona, porque contiene datos
   del catálogo.
2. Quien revisa abre los enlaces y asigna A, B, C o R (rechazado). También puede corregir el tipo, incluido
   "ráfaga descendente" o "convección genérica", que excluyen el evento. Para A y B registra la URL comprobada, y
   en todos los casos la fecha, su nombre o alias y el motivo con palabras propias.
3. `python -m sevt_engine.catalog_review importar --planilla revision.xlsx` valida todo y escribe
   [`validation/catalog_review.csv`](validation/catalog_review.csv). Si alguna fila es inválida, no escribe nada.
4. El retroanálisis aplica las revisiones y declara en el resumen cuántos eventos tienen revisión manual.

Estado al 2026-12-21: **43 de 60 eventos con revisión manual** (1 A, 27 B, 15 C). El asistente preparó una
propuesta a partir de los enlaces del catálogo, y Lorenzo Igor la validó sin cambios. Detalle por evento en
[`validation/catalog_review.csv`](validation/catalog_review.csv).

- **Pendientes (17):** solo tienen enlaces a redes sociales (Facebook, X/Twitter, Instagram) o a sitios que no se
  pudieron abrir. Conservan la clasificación automática.
- **Fechas corregidas** (aplicadas en el §3), cada una respaldada por la URL registrada:
  - **CL0074** (lago Villarrica): el boletín de eventos extremos 2021 de la DMC la sitúa el **2 de mayo** a las
    18:20 local (22:20 UTC), no el 3. En ERA5 el ICF pasa de 0 a 35 (régimen B, MUCAPE 87 J/kg).
  - **CL0037** (Vilcún): según la nota de prensa ocurrió el 2016-07-10 a las 20:00 UTC, un día antes que en el
    catálogo. El ICF no cambia (75).
  - **CL0081** (Cobquecura): los testigos la sitúan cerca de las 14:30 UTC. La hora del catálogo, 17:59 UTC, es
    posterior a la publicación de la nota.
- **Sin corregir aún: CL0085** (Puerto Saavedra). El identificador del tuit enlazado corresponde al
  **2023-06-27** 13:53 UTC: la misma hora del catálogo, pero 20 días después de su fecha. Hay que confirmarlo
  viendo el tuit.
- **Fuentes que contradicen el tipo** (quedan como C): CL0032 (un meteorólogo lo califica de microrráfaga) y
  CL0064 (ONEMI, citando a la DMC, habla de vientos arrachados).
- **Subconjunto nuevo:** el §3 incluye "eventos A/B con revisión manual + nulos", con 28 eventos. El subconjunto
  "eventos A/B" mezcla revisión manual y automática.

## 3. Resultados

<!-- Generado por `python -m sevt_engine.report docs/validation/retro_summary.json`. No editar a mano. -->

- Eventos: **60** · días sin evento: **120** · semilla 20261221 · 2 días sin evento por evento.
- Configuración: `icf-v1` / `params-v1` · ERA5 hasta 2026-09-30 (ERA5T hasta 2026-12-15) · generado 2026-12-21 22:33 UTC.
- Registros del dominio excluidos: 38 (motivos en `retro_summary.json`).
- Confiabilidad con revisión manual: 43 de 60 eventos (el resto, clasificación automática provisional).

### Subconjunto: todos

60 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 58 | 55 | 2 | 65 | 0,97 | 0,49 | 0,50 | 1,88 |
| ICF ≥ 40 | 54 | 40 | 6 | 80 | 0,90 | 0,43 | 0,54 | 1,57 |
| ICF ≥ 60 | 43 | 17 | 17 | 103 | 0,72 | 0,28 | 0,56 | 1,00 |
| Régimen B ≥ 40 | 51 | 30 | 9 | 90 | 0,85 | 0,37 | 0,57 | 1,35 |
| Régimen A ≥ 40 | 45 | 29 | 15 | 91 | 0,75 | 0,39 | 0,51 | 1,23 |
| SHERBE ≥ 1 (Marín 2024) | 15 | 2 | 45 | 118 | 0,25 | 0,12 | 0,24 | 0,28 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 60 | 119 | 0,00 | 1,00 | 0,00 | 0,02 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 180 | 0,87 | 0,82–0,92 |
| ICF régimen A | 180 | 0,80 | 0,74–0,87 |
| ICF régimen B | 180 | 0,87 | 0,82–0,93 |
| SHERBE | 180 | 0,90 | 0,84–0,94 |
| −STP Marín | 180 | 0,73 | 0,66–0,80 |
| MLCAPE | 180 | 0,83 | 0,77–0,89 |
| −SRH 0–500 m | 180 | 0,76 | 0,69–0,83 |

### Subconjunto: eventos A/B + nulos

44 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 42 | 55 | 2 | 65 | 0,95 | 0,57 | 0,42 | 2,20 |
| ICF ≥ 40 | 38 | 40 | 6 | 80 | 0,86 | 0,51 | 0,45 | 1,77 |
| ICF ≥ 60 | 29 | 17 | 15 | 103 | 0,66 | 0,37 | 0,48 | 1,05 |
| Régimen B ≥ 40 | 35 | 30 | 9 | 90 | 0,80 | 0,46 | 0,47 | 1,48 |
| Régimen A ≥ 40 | 34 | 29 | 10 | 91 | 0,77 | 0,46 | 0,47 | 1,43 |
| SHERBE ≥ 1 (Marín 2024) | 15 | 2 | 29 | 118 | 0,34 | 0,12 | 0,33 | 0,39 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 44 | 119 | 0,00 | 1,00 | 0,00 | 0,02 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 164 | 0,86 | 0,79–0,92 |
| ICF régimen A | 164 | 0,82 | 0,74–0,89 |
| ICF régimen B | 164 | 0,86 | 0,78–0,92 |
| SHERBE | 164 | 0,89 | 0,82–0,94 |
| −STP Marín | 164 | 0,76 | 0,69–0,84 |
| MLCAPE | 164 | 0,85 | 0,77–0,91 |
| −SRH 0–500 m | 164 | 0,75 | 0,67–0,83 |

### Subconjunto: eventos A/B con revisión manual + nulos

28 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 27 | 55 | 1 | 65 | 0,96 | 0,67 | 0,33 | 2,93 |
| ICF ≥ 40 | 25 | 40 | 3 | 80 | 0,89 | 0,62 | 0,37 | 2,32 |
| ICF ≥ 60 | 18 | 17 | 10 | 103 | 0,64 | 0,49 | 0,40 | 1,25 |
| Régimen B ≥ 40 | 22 | 30 | 6 | 90 | 0,79 | 0,58 | 0,38 | 1,86 |
| Régimen A ≥ 40 | 22 | 29 | 6 | 91 | 0,79 | 0,57 | 0,39 | 1,82 |
| SHERBE ≥ 1 (Marín 2024) | 7 | 2 | 21 | 118 | 0,25 | 0,22 | 0,23 | 0,32 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 28 | 119 | 0,00 | 1,00 | 0,00 | 0,04 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 148 | 0,85 | 0,77–0,92 |
| ICF régimen A | 148 | 0,82 | 0,73–0,89 |
| ICF régimen B | 148 | 0,84 | 0,74–0,92 |
| SHERBE | 148 | 0,87 | 0,78–0,96 |
| −STP Marín | 148 | 0,75 | 0,64–0,85 |
| MLCAPE | 148 | 0,86 | 0,77–0,93 |
| −SRH 0–500 m | 148 | 0,74 | 0,64–0,83 |

### Subconjunto: tornados (incl. a tierra) + nulos

41 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 40 | 55 | 1 | 65 | 0,98 | 0,58 | 0,42 | 2,32 |
| ICF ≥ 40 | 38 | 40 | 3 | 80 | 0,93 | 0,51 | 0,47 | 1,90 |
| ICF ≥ 60 | 31 | 17 | 10 | 103 | 0,76 | 0,35 | 0,53 | 1,17 |
| Régimen B ≥ 40 | 36 | 30 | 5 | 90 | 0,88 | 0,45 | 0,51 | 1,61 |
| Régimen A ≥ 40 | 32 | 29 | 9 | 91 | 0,78 | 0,48 | 0,46 | 1,49 |
| SHERBE ≥ 1 (Marín 2024) | 11 | 2 | 30 | 118 | 0,27 | 0,15 | 0,26 | 0,32 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 41 | 119 | 0,00 | 1,00 | 0,00 | 0,02 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 161 | 0,89 | 0,83–0,94 |
| ICF régimen A | 161 | 0,82 | 0,74–0,89 |
| ICF régimen B | 161 | 0,88 | 0,82–0,94 |
| SHERBE | 161 | 0,90 | 0,84–0,95 |
| −STP Marín | 161 | 0,77 | 0,68–0,86 |
| MLCAPE | 161 | 0,84 | 0,77–0,91 |
| −SRH 0–500 m | 161 | 0,78 | 0,70–0,86 |

### Subconjunto: trombas + nulos

14 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 13 | 55 | 1 | 65 | 0,93 | 0,81 | 0,19 | 4,86 |
| ICF ≥ 40 | 11 | 40 | 3 | 80 | 0,79 | 0,78 | 0,20 | 3,64 |
| ICF ≥ 60 | 8 | 17 | 6 | 103 | 0,57 | 0,68 | 0,26 | 1,79 |
| Régimen B ≥ 40 | 10 | 30 | 4 | 90 | 0,71 | 0,75 | 0,23 | 2,86 |
| Régimen A ≥ 40 | 8 | 29 | 6 | 91 | 0,57 | 0,78 | 0,19 | 2,64 |
| SHERBE ≥ 1 (Marín 2024) | 3 | 2 | 11 | 118 | 0,21 | 0,40 | 0,19 | 0,36 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 14 | 119 | 0,00 | 1,00 | 0,00 | 0,07 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 134 | 0,81 | 0,67–0,92 |
| ICF régimen A | 134 | 0,72 | 0,58–0,85 |
| ICF régimen B | 134 | 0,83 | 0,70–0,93 |
| SHERBE | 134 | 0,87 | 0,74–0,96 |
| −STP Marín | 134 | 0,69 | 0,55–0,83 |
| MLCAPE | 134 | 0,76 | 0,61–0,90 |
| −SRH 0–500 m | 134 | 0,72 | 0,61–0,82 |

### Subconjunto: solo muestras con MUCAPE > 0

56 eventos y 48 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 56 | 45 | 0 | 3 | 1,00 | 0,45 | 0,55 | 1,80 |
| ICF ≥ 40 | 53 | 32 | 3 | 16 | 0,95 | 0,38 | 0,60 | 1,52 |
| ICF ≥ 60 | 43 | 13 | 13 | 35 | 0,77 | 0,23 | 0,62 | 1,00 |
| Régimen B ≥ 40 | 51 | 30 | 5 | 18 | 0,91 | 0,37 | 0,59 | 1,45 |
| Régimen A ≥ 40 | 44 | 21 | 12 | 27 | 0,79 | 0,32 | 0,57 | 1,16 |
| SHERBE ≥ 1 (Marín 2024) | 15 | 2 | 41 | 46 | 0,27 | 0,12 | 0,26 | 0,30 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 56 | 47 | 0,00 | 1,00 | 0,00 | 0,02 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 104 | 0,79 | 0,69–0,87 |
| ICF régimen A | 104 | 0,74 | 0,64–0,83 |
| ICF régimen B | 104 | 0,79 | 0,70–0,87 |
| SHERBE | 104 | 0,84 | 0,76–0,92 |
| −STP Marín | 104 | 0,71 | 0,63–0,80 |
| MLCAPE | 104 | 0,76 | 0,66–0,85 |
| −SRH 0–500 m | 104 | 0,69 | 0,57–0,79 |

\* FAR depende de la proporción eventos/días sin evento fijada en la muestra (1:2); no es la tasa de falsas alarmas operativa.


## 4. Lectura de los resultados

1. **Contra días sin evento al azar, la discriminación es alta** (AUC del ICF 0,87; IC 0,82–0,92). Pero esa
   comparación es fácil: la mitad de los días sin evento no tiene inestabilidad (MLCAPE mediana 0). La MLCAPE sola
   ya alcanza un AUC de 0,83.
2. **La comparación exigente es la de muestras con MUCAPE > 0** (56 eventos y 48 días convectivos sin evento):
   - AUC del ICF: 0,79 (IC 0,69–0,87).
   - **ICF ≥ 20 no discrimina:** marca 45 de 48 días convectivos sin evento. El nivel "Vigilancia habitual"
     (20–39) se activaría casi cada día convectivo de la estación fría.
   - **ICF ≥ 60:** POD 0,77 y FAR muestral 0,23.
   - **El régimen B (HSLC) supera al A** (AUC 0,79 contra 0,74), coherente con el entorno chileno documentado.
   - **El SHERBE continuo es el mejor puntaje individual** (AUC 0,84).
3. **Discrepancia con Marín et al. (2024).** Con este código, STP ≤ −0,3 casi nunca se cumple (0 de 60 eventos) y
   SHERBE ≥ 1 solo en el 25 % de los eventos. En los eventos:
   - la MLCAPE mediana es 41 J/kg, frente a 275 J/kg de MUCAPE;
   - la EBSMU mediana es 13,6 m/s, apenas sobre el piso de 12,5 m/s del término de cizalladura del STP.
   Lo más probable es que la parcela mezclada (aquí 100 hPa) y/o la EBSMU (marcada [CONFIRMAR]) no sean
   equivalentes a las del paquete thundeR que usó Marín. **No se ajustó nada para acercar los resultados.** El §4 bis
   muestra que la diferencia de SHERBE se debe sobre todo al muestreo, no a la de STP.
4. **Trombas** (14 eventos): la discriminación es menor (AUC 0,81; IC 0,67–0,92) y el FAR muestral alto. Era
   esperable, porque el régimen C no puntúa en `icf-v1` y las trombas se evalúan con ingredientes de tornado.
5. **Fallos del ICF (eventos con ICF < 40):** CL0022, CL0047, CL0074, CL0079, CL0085 y CL0091.
   - Tres tienen MUCAPE 0 en ERA5 a la hora redondeada (CL0022, CL0047 y CL0085). En CL0085 la fecha del catálogo
     probablemente está errada (§2).
   - CL0074 tenía MUCAPE 0 con la fecha del catálogo; con la fecha de la DMC sube a ICF 35.
   - Lo demás es compatible con la resolución de 0,25°, el desfase de hora o la ubicación del evento. No permite
     concluir nada sobre el índice.
   - **Con revisión manual** (28 eventos A/B): AUC 0,85 (IC 0,77–0,92), similar a la muestra completa.
6. **Puerto Varas 2025-05-25 (CL0098):** ICF 83 en el régimen B, con SHERBE 1,23 y SRH500 −201 m²/s². Es coherente
   con el análisis previo hecho con GFS (`METHODOLOGY.md` §7).

## 4 bis. Sensibilidad: vecindad de 0,5° y definiciones de thundeR

Marín et al. (2024) no usan el punto de grilla más cercano. Usan el **máximo de cada parámetro en un dominio de
0,5° × 0,5°** centrado en ese punto, y también máximos en el tiempo. Para comparar se repitió el retroanálisis con
la misma muestra (mismos UID y días sin evento, misma semilla) tomando una vecindad de 3 × 3 puntos ERA5:

- máximo de ICF, SHERBE, CAPE y cizalladuras;
- mínimo de SRH, STP y LCL;
- cada parámetro se agrega por separado.

La ventana temporal no se aplicó: se sigue usando la hora redondeada.

Resultados completos: `docs/validation/retro_summary_vecindad.json` y `retro_samples_vecindad.csv`. Se generaron
con `python -m sevt_engine.retro … --neighborhood 1`. La tabla corresponde a la muestra con la revisión del
catálogo aplicada (2026-12-21).

| Subconjunto todos (60 eventos / 120 días sin evento) | Punto más cercano | Vecindad 3 × 3 |
|---|---|---|
| SHERBE ≥ 1: eventos que lo cumplen / días sin evento que lo cumplen | 15 / 2 | **27 / 3** |
| STP ≤ −0,3: eventos / días sin evento | 0 / 1 | 4 / 1 |
| AUC del ICF | 0,87 (0,82–0,92) | 0,89 (0,84–0,93) |
| AUC del SHERBE | 0,90 (0,84–0,94) | 0,91 (0,86–0,95) |
| AUC de −STP | 0,73 (0,66–0,80) | 0,80 (0,74–0,87) |
| ICF ≥ 20: días sin evento marcados | 55 / 120 | 68 / 120 |
| ICF ≥ 60: POD / FAR muestral | 0,72 / 0,28 | 0,80 / 0,36 |
| Mediana en eventos: EBSMU · MLCAPE | 13,6 m/s · 41 J/kg | 16,2 m/s · 75 J/kg |
| Mediana del ICF en días sin evento | 0 | 34,5 |

Lectura:

1. **El muestreo explica buena parte de la discrepancia en SHERBE.** Con el máximo en el dominio, SHERBE ≥ 1 se
   cumple en el 45 % de los eventos y solo en 3 de 120 días sin evento. Es el criterio con menor FAR muestral de
   todos los evaluados.
2. **No explica la discrepancia en STP:** ≤ −0,3 sigue cumpliéndose solo en 4 de 60 eventos. La MLCAPE de los
   eventos sigue siendo muy baja, y el término de CAPE del STP (MLCAPE/1500) la aplasta. Tampoco la explican las
   definiciones de thundeR:
   - EBS al 50 % del EL: mediana igual;
   - parcela ML de 0–500 m: 3 de 60 eventos.

   Otras causas posibles, que no se han verificado:
   - el máximo temporal que usaron los autores;
   - otra combinación de factores del `STPeff_LM`;
   - diferencias en la interpolación vertical de los niveles de presión.
3. **El máximo espacial infla los dos grupos.** El ICF mediano de los días sin evento pasa de 0 a 34,5, y ICF ≥ 20
   marca más de la mitad de ellos. Un índice operativo que usara el máximo de vecindad necesitaría umbrales
   propios. No se adoptan aquí: sería ajustar sobre la misma muestra.
4. **Conclusión de la sensibilidad:**
   - las conclusiones del §4 se mantienen (discriminación indicativa, régimen B mejor que A, SHERBE el mejor
     puntaje individual);
   - el umbral SHERBE ≥ 1 de Marín es reproducible **si se muestrea como ellos**;
   - el umbral STP ≤ −0,3 sigue sin reproducirse.

   `icf-v1` y la base operativa (punto más cercano) **no cambian**.

## 5. Limitaciones

- **Muestra pequeña:** 60 eventos (14 trombas); 17 conservan la confiabilidad automática. Los intervalos de confianza son amplios.
- **FAR muestral:** depende de la proporción 1:2 elegida. No estima la tasa de falsas alarmas operativa, que
  depende de la climatología (los eventos son raros).
- **Sub-registro:** el catálogo crece mucho desde 2010 por las redes sociales. Los días "sin evento" pueden haber
  tenido eventos no registrados, lo que eleva el FAR aparente.
- **Representatividad:** la base usa el punto de grilla más cercano y la hora redondeada. La vecindad espacial se
  evaluó como sensibilidad (§4 bis); la ventana temporal no se ha evaluado.
- **Circularidad parcial:** los umbrales del régimen B (Marín et al. 2024) se derivaron con ERA5 sobre tornados
  notables que probablemente están en esta muestra.
- **Reanálisis frente a pronóstico:** ERA5 no es el pronóstico que verá el usuario. La validación de pronósticos
  (GFS, ECMWF e ICON a 24–72 h) queda pendiente y requiere acumular corridas operativas.
- **Señal frontal:** la heurística (hipótesis) aporta poco: su mediana en los eventos es 0,33 y su p90 en los
  días sin evento es 0,67.

## 6. Conclusión y recomendación

- El ICF `icf-v1` muestra capacidad de discriminación **indicativa** en ERA5. Es mejor en el régimen HSLC y peor
  en trombas.
- **No se recomienda activar las alertas públicas con `icf-v1` tal como está**, por tres motivos:
  - el nivel "Vigilancia habitual" (ICF ≥ 20) no discrimina entre días convectivos;
  - el umbral STP ≤ −0,3 no se reproduce, ni con la vecindad de Marín ni con las definiciones de thundeR (§4 bis);
  - solo 43 de 60 eventos tienen confiabilidad revisada, y 28 de ellos son A/B.
- Pasos propuestos antes de reconsiderarlo:
  - comparar el STP valor a valor con thundeR ejecutado (requiere compilarlo) y probar la ventana temporal;
  - revisar los 17 eventos pendientes y confirmar la fecha de CL0085;
  - evaluar una `icf-v2` con más peso de SHERBE y umbrales de alerta basados en esta curva ROC. Sería una nueva
    versión con validación cruzada, no un ajuste sobre esta misma muestra.
- La decisión de pasar las alertas a modo público corresponde a quienes aprueben este informe, y requiere una
  migración que cambie `alerts_mode` citando la versión aprobada.

## Referencias

- Bastías-Curivil et al. (2024). *Tornadoes and Waterspouts in Chile*. figshare, doi:10.6084/m9.figshare.25119566 (v5).
- Marín, J. C., et al. (2024). *Monthly Weather Review* 152(8), 1803–1819. doi:10.1175/MWR-D-23-0249.1
- Carver, R. W., y A. Merose (2023). ARCO-ERA5: An Analysis-Ready Cloud-Optimized Reanalysis Dataset. 22nd Conf. on AI for Env. Science, AMS.
- Hersbach, H., et al. (2017). Complete ERA5: Fifth generation of ECMWF atmospheric reanalyses of the global climate. C3S CDS.
