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

**Confiabilidad.** 55 eventos tienen revisión manual (ver más abajo). Los otros 5 conservan la clasificación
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

Estado al 2026-12-21: **55 de 60 eventos con revisión manual** (1 A, 36 B, 18 C). La revisión se hizo en dos
pasadas. En cada una, el asistente preparó una propuesta a partir de los enlaces del catálogo o de prensa
alternativa del mismo día, y Lorenzo Igor la validó sin cambios. Detalle por evento en
[`validation/catalog_review.csv`](validation/catalog_review.csv).

- **Prensa alternativa:** cuando el catálogo solo enlaza a redes sociales, que no se pueden leer sin iniciar
  sesión, se buscó prensa del mismo día. Ocurrió en CL0055, CL0056, CL0085, CL0086, CL0089, CL0091, CL0094 y
  CL0098. CL0088 no tenía URL y pasó de C a B al encontrarse prensa con video.
- **Pendientes (5):** CL0036, CL0044, CL0066, CL0076 y CL0090. No se encontró ninguna fuente pública legible.
  Conservan la clasificación automática.
- **Fechas corregidas** (aplicadas en el §3), cada una respaldada por la URL registrada:
  - **CL0074** (lago Villarrica): el boletín de eventos extremos 2021 de la DMC la sitúa el **2 de mayo** a las
    18:20 local (22:20 UTC), no el 3. En ERA5 el ICF pasa de 0 a 35 (régimen B, MUCAPE 87 J/kg).
  - **CL0085** (Puerto Saavedra): una nota de prensa con videos, publicada el **2023-06-27**, confirma la fecha
    que indica el identificador del tuit (13:53 UTC); el catálogo dice 2023-06-07. En ERA5 el ICF pasa de 0 a
    41 (MUCAPE 203 J/kg).
  - **CL0037** (Vilcún): según la nota de prensa ocurrió el 2016-07-10 a las 20:00 UTC, un día antes que en el
    catálogo. El ICF no cambia (75).
  - **CL0081** (Cobquecura): los testigos la sitúan cerca de las 14:30 UTC. La hora del catálogo, 17:59 UTC, es
    posterior a la publicación de la nota.
- **Por confirmar:** una lista recopilatoria de T13 (2019) data la tromba de Vegas del Itata y Lirquén (CL0026,
  CL0027) el 14 de junio de **2007**; el catálogo dice 2010. No se cambió nada.
- **Fuentes que contradicen el tipo o no lo confirman** (quedan como C):
  - CL0032: un meteorólogo lo califica de microrráfaga;
  - CL0064: ONEMI, citando a la DMC, habla de vientos arrachados;
  - CL0079: la prensa habla de ráfagas y no confirma tornado;
  - CL0092: la nota describe una nube embudo que no tocó el agua.
- **Subconjunto nuevo:** el §3 incluye "eventos A/B con revisión manual + nulos", con 37 eventos.

## 3. Resultados

<!-- Generado por `python -m sevt_engine.report docs/validation/retro_summary.json`. No editar a mano. -->

- Eventos: **60** · días sin evento: **120** · semilla 20261221 · 2 días sin evento por evento.
- Configuración: `icf-v1` / `params-v1` · ERA5 hasta 2026-09-30 (ERA5T hasta 2026-12-15) · generado 2026-12-21 23:10 UTC.
- Registros del dominio excluidos: 38 (motivos en `retro_summary.json`).
- Confiabilidad con revisión manual: 55 de 60 eventos (el resto, clasificación automática provisional).

### Subconjunto: todos

60 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 59 | 54 | 1 | 66 | 0,98 | 0,48 | 0,52 | 1,88 |
| ICF ≥ 40 | 55 | 38 | 5 | 82 | 0,92 | 0,41 | 0,56 | 1,55 |
| ICF ≥ 60 | 43 | 16 | 17 | 104 | 0,72 | 0,27 | 0,57 | 0,98 |
| Régimen B ≥ 40 | 51 | 28 | 9 | 92 | 0,85 | 0,35 | 0,58 | 1,32 |
| Régimen A ≥ 40 | 46 | 28 | 14 | 92 | 0,77 | 0,38 | 0,52 | 1,23 |
| SHERBE ≥ 1 (Marín 2024) | 15 | 2 | 45 | 118 | 0,25 | 0,12 | 0,24 | 0,28 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 60 | 119 | 0,00 | 1,00 | 0,00 | 0,02 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 180 | 0,88 | 0,83–0,93 |
| ICF régimen A | 180 | 0,82 | 0,75–0,88 |
| ICF régimen B | 180 | 0,89 | 0,84–0,94 |
| SHERBE | 180 | 0,91 | 0,86–0,95 |
| −STP Marín | 180 | 0,73 | 0,66–0,80 |
| MLCAPE | 180 | 0,84 | 0,78–0,90 |
| −SRH 0–500 m | 180 | 0,76 | 0,69–0,84 |

### Subconjunto: eventos A/B + nulos

41 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 40 | 54 | 1 | 66 | 0,98 | 0,57 | 0,42 | 2,29 |
| ICF ≥ 40 | 37 | 38 | 4 | 82 | 0,90 | 0,51 | 0,47 | 1,83 |
| ICF ≥ 60 | 28 | 16 | 13 | 104 | 0,68 | 0,36 | 0,49 | 1,07 |
| Régimen B ≥ 40 | 33 | 28 | 8 | 92 | 0,80 | 0,46 | 0,48 | 1,49 |
| Régimen A ≥ 40 | 33 | 28 | 8 | 92 | 0,80 | 0,46 | 0,48 | 1,49 |
| SHERBE ≥ 1 (Marín 2024) | 14 | 2 | 27 | 118 | 0,34 | 0,12 | 0,33 | 0,39 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 41 | 119 | 0,00 | 1,00 | 0,00 | 0,02 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 161 | 0,88 | 0,81–0,93 |
| ICF régimen A | 161 | 0,84 | 0,77–0,91 |
| ICF régimen B | 161 | 0,87 | 0,81–0,93 |
| SHERBE | 161 | 0,90 | 0,84–0,96 |
| −STP Marín | 161 | 0,76 | 0,67–0,84 |
| MLCAPE | 161 | 0,87 | 0,80–0,93 |
| −SRH 0–500 m | 161 | 0,78 | 0,70–0,85 |

### Subconjunto: eventos A/B con revisión manual + nulos

37 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 36 | 54 | 1 | 66 | 0,97 | 0,60 | 0,40 | 2,43 |
| ICF ≥ 40 | 33 | 38 | 4 | 82 | 0,89 | 0,54 | 0,44 | 1,92 |
| ICF ≥ 60 | 25 | 16 | 12 | 104 | 0,68 | 0,39 | 0,47 | 1,11 |
| Régimen B ≥ 40 | 29 | 28 | 8 | 92 | 0,78 | 0,49 | 0,45 | 1,54 |
| Régimen A ≥ 40 | 29 | 28 | 8 | 92 | 0,78 | 0,49 | 0,45 | 1,54 |
| SHERBE ≥ 1 (Marín 2024) | 13 | 2 | 24 | 118 | 0,35 | 0,13 | 0,33 | 0,41 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 37 | 119 | 0,00 | 1,00 | 0,00 | 0,03 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 157 | 0,87 | 0,80–0,93 |
| ICF régimen A | 157 | 0,83 | 0,75–0,90 |
| ICF régimen B | 157 | 0,86 | 0,79–0,93 |
| SHERBE | 157 | 0,90 | 0,82–0,96 |
| −STP Marín | 157 | 0,76 | 0,67–0,86 |
| MLCAPE | 157 | 0,86 | 0,79–0,93 |
| −SRH 0–500 m | 157 | 0,77 | 0,68–0,85 |

### Subconjunto: tornados (incl. a tierra) + nulos

41 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 40 | 54 | 1 | 66 | 0,98 | 0,57 | 0,42 | 2,29 |
| ICF ≥ 40 | 38 | 38 | 3 | 82 | 0,93 | 0,50 | 0,48 | 1,85 |
| ICF ≥ 60 | 31 | 16 | 10 | 104 | 0,76 | 0,34 | 0,54 | 1,15 |
| Régimen B ≥ 40 | 36 | 28 | 5 | 92 | 0,88 | 0,44 | 0,52 | 1,56 |
| Régimen A ≥ 40 | 32 | 28 | 9 | 92 | 0,78 | 0,47 | 0,46 | 1,46 |
| SHERBE ≥ 1 (Marín 2024) | 11 | 2 | 30 | 118 | 0,27 | 0,15 | 0,26 | 0,32 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 41 | 119 | 0,00 | 1,00 | 0,00 | 0,02 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 161 | 0,89 | 0,84–0,95 |
| ICF régimen A | 161 | 0,82 | 0,74–0,90 |
| ICF régimen B | 161 | 0,89 | 0,82–0,94 |
| SHERBE | 161 | 0,90 | 0,84–0,95 |
| −STP Marín | 161 | 0,77 | 0,68–0,86 |
| MLCAPE | 161 | 0,84 | 0,77–0,91 |
| −SRH 0–500 m | 161 | 0,79 | 0,71–0,87 |

### Subconjunto: trombas + nulos

14 eventos y 120 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 14 | 54 | 0 | 66 | 1,00 | 0,79 | 0,21 | 4,86 |
| ICF ≥ 40 | 12 | 38 | 2 | 82 | 0,86 | 0,76 | 0,23 | 3,57 |
| ICF ≥ 60 | 8 | 16 | 6 | 104 | 0,57 | 0,67 | 0,27 | 1,71 |
| Régimen B ≥ 40 | 10 | 28 | 4 | 92 | 0,71 | 0,74 | 0,24 | 2,71 |
| Régimen A ≥ 40 | 9 | 28 | 5 | 92 | 0,64 | 0,76 | 0,21 | 2,64 |
| SHERBE ≥ 1 (Marín 2024) | 3 | 2 | 11 | 118 | 0,21 | 0,40 | 0,19 | 0,36 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 14 | 119 | 0,00 | 1,00 | 0,00 | 0,07 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 134 | 0,85 | 0,75–0,93 |
| ICF régimen A | 134 | 0,75 | 0,62–0,88 |
| ICF régimen B | 134 | 0,87 | 0,79–0,94 |
| SHERBE | 134 | 0,92 | 0,86–0,97 |
| −STP Marín | 134 | 0,69 | 0,55–0,83 |
| MLCAPE | 134 | 0,81 | 0,66–0,93 |
| −SRH 0–500 m | 134 | 0,71 | 0,61–0,82 |

### Subconjunto: solo muestras con MUCAPE > 0

57 eventos y 47 días sin evento; 0 muestras con datos insuficientes (excluidas de las tablas por umbral).

| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |
|---|---|---|---|---|---|---|---|---|
| ICF ≥ 20 | 57 | 44 | 0 | 3 | 1,00 | 0,44 | 0,56 | 1,77 |
| ICF ≥ 40 | 54 | 30 | 3 | 17 | 0,95 | 0,36 | 0,62 | 1,47 |
| ICF ≥ 60 | 43 | 12 | 14 | 35 | 0,75 | 0,22 | 0,62 | 0,96 |
| Régimen B ≥ 40 | 51 | 28 | 6 | 19 | 0,89 | 0,35 | 0,60 | 1,39 |
| Régimen A ≥ 40 | 45 | 20 | 12 | 27 | 0,79 | 0,31 | 0,58 | 1,14 |
| SHERBE ≥ 1 (Marín 2024) | 15 | 2 | 42 | 45 | 0,26 | 0,12 | 0,25 | 0,30 |
| STP ≤ −0,3 (Marín 2024) | 0 | 1 | 57 | 46 | 0,00 | 1,00 | 0,00 | 0,02 |

| Puntaje | n | AUC | IC 95 % (bootstrap) |
|---|---|---|---|
| ICF (máx. regímenes) | 104 | 0,78 | 0,69–0,87 |
| ICF régimen A | 104 | 0,75 | 0,65–0,84 |
| ICF régimen B | 104 | 0,79 | 0,69–0,87 |
| SHERBE | 104 | 0,84 | 0,76–0,91 |
| −STP Marín | 104 | 0,71 | 0,62–0,79 |
| MLCAPE | 104 | 0,76 | 0,66–0,86 |
| −SRH 0–500 m | 104 | 0,70 | 0,59–0,80 |

\* FAR depende de la proporción eventos/días sin evento fijada en la muestra (1:2); no es la tasa de falsas alarmas operativa.


## 4. Lectura de los resultados

1. **Contra días sin evento al azar, la discriminación es alta** (AUC del ICF 0,88; IC 0,83–0,93). Pero esa
   comparación es fácil: la mitad de los días sin evento no tiene inestabilidad (MLCAPE mediana 0). La MLCAPE sola
   ya alcanza un AUC de 0,84.
2. **La comparación exigente es la de muestras con MUCAPE > 0** (57 eventos y 47 días convectivos sin evento):
   - AUC del ICF: 0,78 (IC 0,69–0,87).
   - **ICF ≥ 20 no discrimina:** marca 44 de 47 días convectivos sin evento. El nivel "Vigilancia habitual"
     (20–39) se activaría casi cada día convectivo de la estación fría.
   - **ICF ≥ 60:** POD 0,75 y FAR muestral 0,22.
   - **El régimen B (HSLC) supera al A** (AUC 0,79 contra 0,75), coherente con el entorno chileno documentado.
   - **El SHERBE continuo es el mejor puntaje individual** (AUC 0,84).
3. **Discrepancia con Marín et al. (2024).** Con este código, STP ≤ −0,3 casi nunca se cumple (0 de 60 eventos) y
   SHERBE ≥ 1 solo en el 25 % de los eventos. En los eventos:
   - la MLCAPE mediana es 41 J/kg, frente a 275 J/kg de MUCAPE;
   - la EBSMU mediana es 13,6 m/s, apenas sobre el piso de 12,5 m/s del término de cizalladura del STP.
   Lo más probable es que la parcela mezclada (aquí 100 hPa) y/o la EBSMU (marcada [CONFIRMAR]) no sean
   equivalentes a las del paquete thundeR que usó Marín. **No se ajustó nada para acercar los resultados.** El §4 bis
   muestra que la diferencia de SHERBE se debe sobre todo al muestreo, no a la de STP.
4. **Trombas** (14 eventos): la discriminación es menor (AUC 0,85; IC 0,75–0,93) y el FAR muestral es alto. Era
   esperable, porque el régimen C no puntúa en `icf-v1` y las trombas se evalúan con ingredientes de tornado.
5. **Fallos del ICF (eventos con ICF < 40):** CL0022, CL0047, CL0074, CL0079 y CL0091.
   - CL0085 dejó de ser un fallo al corregir su fecha. CL0074 subió de 0 a 35.
   - CL0022 y CL0047 tienen MUCAPE 0 en ERA5 a la hora redondeada.
   - CL0079 quedó como C: la prensa no confirma un tornado.
   - El resto es compatible con la resolución de 0,25°, el desfase de hora o la ubicación del evento. No permite
     concluir nada sobre el índice.
   - **Con revisión manual** (37 eventos A/B): AUC 0,87 (IC 0,80–0,93), similar a la muestra completa.
   - **Lección:** dos de los seis fallos originales se debían a errores de fecha del catálogo. La revisión de fuentes
     mejora la validación más que cualquier ajuste del índice.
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
| AUC del ICF | 0,88 (0,83–0,93) | 0,90 (0,85–0,94) |
| AUC del SHERBE | 0,91 (0,86–0,95) | 0,92 (0,87–0,96) |
| AUC de −STP | 0,73 (0,66–0,80) | 0,81 (0,74–0,87) |
| ICF ≥ 20: días sin evento marcados | 54 / 120 | 67 / 120 |
| ICF ≥ 60: POD / FAR muestral | 0,72 / 0,27 | 0,82 / 0,34 |
| Mediana en eventos: EBSMU · MLCAPE | 13,6 m/s · 41 J/kg | 16,2 m/s · 76 J/kg |
| Mediana del ICF en días sin evento | 0 | 32,8 |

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
3. **El máximo espacial infla los dos grupos.** El ICF mediano de los días sin evento pasa de 0 a 32,8, y ICF ≥ 20
   marca más de la mitad de ellos. Un índice operativo que usara el máximo de vecindad necesitaría umbrales
   propios. No se adoptan aquí: sería ajustar sobre la misma muestra.
4. **Conclusión de la sensibilidad:**
   - las conclusiones del §4 se mantienen (discriminación indicativa, régimen B mejor que A, SHERBE el mejor
     puntaje individual);
   - el umbral SHERBE ≥ 1 de Marín es reproducible **si se muestrea como ellos**;
   - el umbral STP ≤ −0,3 sigue sin reproducirse.

   `icf-v1` y la base operativa (punto más cercano) **no cambian**.

## 5. Limitaciones

- **Muestra pequeña:** 60 eventos (14 trombas); 5 conservan la confiabilidad automática. Los intervalos de confianza son amplios.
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

- El ICF `icf-v1` muestra capacidad de discriminación **indicativa** en ERA5. Es mejor en el régimen HSLC y algo
  menor en trombas.
- **No se recomienda activar las alertas públicas con `icf-v1` tal como está**, por tres motivos:
  - el nivel "Vigilancia habitual" (ICF ≥ 20) no discrimina entre días convectivos;
  - el umbral STP ≤ −0,3 no se reproduce, ni con la vecindad de Marín ni con las definiciones de thundeR (§4 bis);
  - 55 de 60 eventos tienen confiabilidad revisada, pero solo 37 son A/B: pocos para fijar umbrales con validación
    cruzada.
- Pasos propuestos antes de reconsiderarlo:
  - comparar el STP valor a valor con thundeR ejecutado (requiere compilarlo) y probar la ventana temporal;
  - revisar los 5 eventos pendientes y confirmar la fecha de CL0026/CL0027;
  - **`icf-v2` no se justifica por ahora.** Se comparó SHERBE contra el ICF con un bootstrap pareado (2000
    remuestreos, semilla 20261221; diferencia de AUC SHERBE − ICF):

    | Muestra | Diferencia de AUC | IC 95 % |
    |---|---|---|
    | Todos (60 eventos) | +0,02 | −0,01 a +0,06 |
    | A/B revisados (37 eventos) | +0,03 | −0,03 a +0,08 |
    | MUCAPE > 0 (57 eventos) | +0,06 | −0,01 a +0,13 |

    Los tres intervalos incluyen el 0. Dar más peso a SHERBE sería ajustar el índice a esta muestra. Se
    reconsiderará cuando haya más eventos A/B, por ejemplo al acumular temporadas operativas.
- La decisión de pasar las alertas a modo público corresponde a quienes aprueben este informe, y requiere una
  migración que cambie `alerts_mode` citando la versión aprobada.

## Referencias

- Bastías-Curivil et al. (2024). *Tornadoes and Waterspouts in Chile*. figshare, doi:10.6084/m9.figshare.25119566 (v5).
- Marín, J. C., et al. (2024). *Monthly Weather Review* 152(8), 1803–1819. doi:10.1175/MWR-D-23-0249.1
- Carver, R. W., y A. Merose (2023). ARCO-ERA5: An Analysis-Ready Cloud-Optimized Reanalysis Dataset. 22nd Conf. on AI for Env. Science, AMS.
- Hersbach, H., et al. (2017). Complete ERA5: Fifth generation of ECMWF atmospheric reanalyses of the global climate. C3S CDS.
