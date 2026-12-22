# Registro de fuentes — Fase 0

Última verificación general: **2026-12-21 (UTC)**, con peticiones reales desde el entorno de desarrollo.
Las respuestas crudas que respaldan cada verificación están en `docs/verification/2026-12-21/`.

Convención de estado: **operativa**, **degradada**, **caída**, **descartada**, o **pendiente** (aún no se puede verificar algo que se necesita para usarla).
La regla de `CLAUDE.md` es que solo una fuente **operativa** con licencia confirmada entra en código de producción.

---

## Resumen

| # | Fuente | Estado | Bloqueante principal |
|---|---|---|---|
| 1 | Open-Meteo Forecast API (GFS / ECMWF IFS / ICON) | operativa con límite | Cuota diaria (HTTP 429) en IP compartida; API gratuita solo para uso no comercial |
| 2 | Open-Meteo Marine API (SST) | operativa | — |
| 3 | Open-Meteo Historical Forecast API | operativa | Igual que 1 |
| 4 | Open-Meteo Historical Weather (ERA5) | **descartada para convección** | No entrega niveles de presión ni CAPE/CIN |
| 5 | ERA5 en Google Cloud (ARCO-ERA5) | operativa | Confirmar licencia Copernicus y atribución |
| 6 | DMC – Red EMA (catálogo) | operativa | — |
| 7 | DMC – datos de estaciones (`getDatosRecientesEma`, etc.) | pendiente | Requiere usuario + token (cuenta del proyecto) |
| 8 | Radiosondeo Puerto Montt 85799 (U. of Wyoming) | **caída para datos recientes** / operativa para históricos | Sin sondeos de 85799 publicados para el 19, 20 y 21 de diciembre ni el 30 de noviembre de 2026 |
| 9 | NOAA GOES-19 GLM y ABI (AWS Open Data) | operativa | — |
| 10 | SENAPRED alertas | **solo enlace** | No hay API pública documentada |
| 11 | DMC avisos/alertas/alarmas | pendiente | La URL probada respondió HTTP 500; no hay feed identificado |
| 12 | Catálogo Bastías-Curivil et al. (figshare) | operativa, **licencia no declarada** | La API de figshare devuelve `license: null` |
| 13 | Límites comunales BCN | pendiente | La descarga responde HTTP 401 (CloudFront) |
| 14 | Radar meteorológico | descartada (v1) | No existe fuente pública verificada |

---

## 1. Open-Meteo Forecast API

- **Organismo:** Open-Meteo (agregador de GFS/NOAA, ECMWF IFS, DWD ICON, entre otros).
- **Documentación:** https://open-meteo.com/en/docs · https://open-meteo.com/en/docs/gfs-api
- **Endpoint:** `https://api.open-meteo.com/v1/forecast`
- **Verificado el 2026-12-21** con el punto −41,47 / −72,94 (Puerto Montt), `forecast_days=2`:

| `models=` | Celda devuelta | Niveles de presión | `cape` | `convective_inhibition` | `lifted_index` | `boundary_layer_height` |
|---|---|---|---|---|---|---|
| `gfs_global` | −41,412 / −72,891 | 1000, 975, 950, 925, 900, 875, 850, 825, 800, 775, 750, 700, 650, 600, 550, 500, 400, 300, 250, 200 hPa (todos con datos) | ✔ | ✔ (J/kg) | ✔ | ✔ |
| `gfs_seamless` | igual que `gfs_global` | — | ✔ | ✔ | ✔ | ✔ |
| `ecmwf_ifs025` | −41,5 / −73,0 | 1000, 925, 850, 700, 600, 500, 400, 300, 250, 200 (**solo 3 niveles bajo 700 hPa**) | ✔ | ✘ (todo null) | ✘ | ✘ |
| `icon_global` | −41,458 / −72,952 | 1000, 975, 950, 925, 900, 850, 800, 700, 600, 500, 400, 300, 250, 200 | ✔ | ✘ (todo null) | ✘ | ✘ |
| `ecmwf_ifs`, `icon_seamless` | — | — | No probado: HTTP 429 | | | |

- **Patrón de variables:** `temperature_850hPa`, `relative_humidity_850hPa`, `wind_speed_925hPa`, `geopotential_height_850hPa` (verificado). El viento sale por defecto en km/h, así que se pedirá en `wind_speed_unit=ms`.
- **Resolución:** GFS 0,25° y ECMWF IFS 0,25°, según la grilla devuelta. ICON global ≈13 km **[CONFIRMAR en la documentación]**. La resolución temporal es horaria.
- **Latencia esperada:** **[CONFIRMAR]**. La documentación de cada modelo indica su frecuencia de actualización y no se pudo leer en esta sesión.
- **Hallazgo crítico (cuota):** tras unas 8 peticiones, la API respondió `HTTP 429 – "Daily API request limit exceeded. Please try again tomorrow."`. La IP de salida de este entorno es compartida. GitHub Actions también usa IPs compartidas, así que **el plan gratuito no garantiza la ingesta programada**. Ver la pregunta abierta Q1.
- **Hallazgo científico:** solo GFS entrega CIN y LI. Con ECMWF e ICON el motor tendrá que **calcular CAPE/CIN con MetPy a partir del perfil**. Con 5 niveles entre 1000 y 500 hPa el perfil es pobre, y la cizalladura 0–1 km y la SRH 0–500 m quedan con incertidumbre alta (regla de la sección 5). GFS ofrece 6 niveles bajo ~1,5 km (1000–850 hPa).
- **Resolución temporal nativa e interpolación:** meta.json declara `temporal_resolution_seconds` = 10.800 (3 h) para ECMWF IFS 0,25°, pero la API entrega valores horarios, es decir, Open-Meteo interpola las horas intermedias. Además, `forecast_days` incluye horas anteriores a la inicialización, completadas con corridas previas. **La ingesta guarda solo pasos nativos entre `init_time` e `init_time + 72 h`** (columnas `native_step_seconds` y `max_lead_hours` en `model_runs`). Para ICON global, el paso horario hasta +78 h se toma de meta.json (3.600 s) **[CONFIRMAR con la documentación de DWD]**.
- **Fijar el modelo:** `best_match` y `*_seamless` mezclan fuentes. En producción se usarán `gfs_global`, `ecmwf_ifs025` e `icon_global` de forma explícita.
- **Licencia (leída el 2026-12-21 en https://open-meteo.com/en/licence):** "API data are offered under Attribution 4.0 International (CC BY 4.0)". **Atribución obligatoria:** "must include a link next to any location Open-Meteo data are displayed", por ejemplo `<a href="https://open-meteo.com/">Weather data by Open-Meteo.com</a>`. La misma página lista las licencias de los proveedores: DWD y ECMWF con CC-BY, y NOAA NCEP con su propia licencia.
- **Términos (https://open-meteo.com/en/terms):** la API gratuita es para uso no comercial, con menos de 10.000 llamadas al día, 5.000 por hora y 600 por minuto (la tabla de precios agrega 300.000 al mes). Uso no comercial se define como "Private or non-profit websites or apps that do not have subscriptions or advertising". Para uso comercial o cuota garantizada existen planes pagados con API key (https://open-meteo.com/en/pricing).
- **Metadatos de corrida (verificado):** `https://api.open-meteo.com/data/{ncep_gfs025|ecmwf_ifs025|dwd_icon}/static/meta.json` entrega `last_run_initialisation_time`, `last_run_availability_time` y `update_interval_seconds` (21.600 s en los tres). Disponibilidad observada para la corrida 00Z del 2026-12-21: GFS a +6,2 h, ECMWF IFS a +7,1 h e ICON a +4,2 h. Evidencia: `verification/2026-12-21/openmeteo_meta_*.json`.
- **Evidencia:** `verification/2026-12-21/openmeteo_forecast_*.json`, `openmeteo_gfs_pressure_levels.json`
- **Estado:** operativa, con límite de cuota.

## 2. Open-Meteo Marine API

- **Documentación:** https://open-meteo.com/en/docs/marine-weather-api
- **Endpoint:** `https://marine-api.open-meteo.com/v1/marine`
- **Verificado:** `hourly=sea_surface_temperature` en −41,55 / −72,95 (seno de Reloncaví). La celda devuelta es −41,5417 / −72,8750, con 24/24 valores entre 15,0 y 17,2 °C.
- **Resolución y modelo de origen:** **[CONFIRMAR en la documentación]**. La grilla devuelta sugiere ≈ 0,083°. Para el lago Llanquihue hay que confirmar si existe celda con agua; probablemente no, y en ese caso el dato es "Sin dato: punto fuera de la grilla marina".
- **Licencia:** CC BY 4.0, con la misma atribución que la fuente 1. La SST proviene de proveedores cuyas licencias lista https://open-meteo.com/en/licence.
- **Evidencia:** `verification/2026-12-21/openmeteo_marine_sst.json`
- **Estado:** operativa.

## 3. Open-Meteo Historical Forecast API

- **Documentación:** https://open-meteo.com/en/docs/historical-forecast-api
- **Endpoint:** `https://historical-forecast-api.open-meteo.com/v1/forecast`
- **Verificado:** `gfs_global`, 2025-05-25 (tornado de Puerto Varas), con `temperature_850hPa`, `cape`, `convective_inhibition` y `lifted_index` completos (24/24). CAPE máximo de 360 J/kg y LI mínimo de −1,4. Es coherente con un entorno HSLC, pero es un dato de modelo, no una validación.
- **Uso:** comparar corridas archivadas y verificar los pronósticos del propio sistema. **No reemplaza a ERA5** para el retroanálisis.
- **Estado:** operativa (misma cuota que la fuente 1).

## 4. Open-Meteo Historical Weather API (ERA5) — descartada para convección

- **Documentación:** https://open-meteo.com/en/docs/historical-weather-api
- **Verificado:** `models=era5`, 2025-05-25. `temperature_850hPa`, `wind_speed_925hPa`, `cape` y `convective_inhibition` devuelven **unidad `undefined` y todos los valores null**.
- **Conclusión:** esta API no sirve para el retroanálisis de la sección 10, porque no tiene perfiles verticales. Se resuelve el **[CONFIRMAR]** del prompt: queda **descartada** para convección y reemplazada por la fuente 5.
- **Evidencia:** `verification/2026-12-21/openmeteo_archive_era5_pressure_levels_undefined.json`

## 5. ERA5 — Analysis-Ready Cloud-Optimized (Google Cloud Public Datasets)

- **Organismo:** ECMWF / Copernicus Climate Change Service, con la versión ARCO publicada por Google Research.
- **Documentación:** https://github.com/google-research/arco-era5 (README leído el 2026-12-21 vía raw.githubusercontent.com) · https://cloud.google.com/storage/docs/public-datasets/era5 [no leída]
- **Endpoint:** `https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3` (Zarr, acceso anónimo)
- **Verificado (metadatos `.zmetadata`):** 277 variables, **37 niveles de presión**, horario y 0,25°. Incluye `temperature`, `specific_humidity`, `u_component_of_wind`, `v_component_of_wind`, `geopotential` (por nivel), `convective_available_potential_energy`, `convective_inhibition`, `boundary_layer_height`, `sea_surface_temperature`, `2m_temperature`, `2m_dewpoint_temperature` y `mean_sea_level_pressure`.
- **Cobertura temporal declarada:** `valid_time_start: 1940-01-01`, `valid_time_stop: 2026-09-30` (ERA5 final) y `valid_time_stop_era5t: 2026-12-15` (ERA5T preliminar). Última actualización: 2026-12-21 03:09 UTC.
- **Licencia y atribución (verificado 2026-12-21 en el README oficial, sección FAQ "Can I use the data for {research,commercial} purposes?"):** uso según la [licencia Copernicus](https://cds.climate.copernicus.eu/api/v2/terms/static/licence-to-use-copernicus-products.pdf), con reconocimiento al Copernicus Climate Change Service (C3S). Citas pedidas: Carver y Merose (2023), ARCO-ERA5, 22nd Conf. on AI for Env. Science, AMS; y Hersbach et al. (2017), Complete ERA5, C3S CDS. Texto de atribución que se usará: "Contiene información modificada del Copernicus Climate Change Service (ERA5). Ni la Comisión Europea ni el ECMWF son responsables del uso que se haga de esta información." El PDF de la licencia no se pudo leer desde este entorno (host no permitido) **[CONFIRMAR lectura del PDF]**.
- **Estructura verificada (`.zmetadata`, 2026-12-21):** bloques de `[1, 37, 721, 1440]` (una hora, campo global; ~85 MB comprimidos con blosc-lz4, ~3,6 s por bloque desde este entorno). Latitud de 90 a −90, longitud de 0 a 359,75, niveles de 1 a 1000 hPa. Unidades: K, kg/kg, m/s, m²/s² (geopotencial) y Pa.
- **Estado:** operativa. Fuente propuesta para el retroanálisis y la validación (sección 10).

## 6. DMC — Catálogo de la Red EMA

- **Documentación:** https://climatologia.meteochile.gob.cl (sección Servicios) **[CONFIRMAR la URL exacta de la página de documentación: `/application/index/servicios` responde 404]**
- **Endpoint:** `https://climatologia.meteochile.gob.cl/application/servicios/getEstacionesRedEma`, que **responde sin token**.
- **Verificado:** JSON con 149 estaciones (`fechaCreacion: 21-12-2026 13:10`, `timezone: UTC`). En la región 10 (Los Lagos) hay **9 EMA**:

| Código nacional | OMM | OACI | Nombre | Lat | Lon | Altura (m) |
|---|---|---|---|---|---|---|
| 400013 | 85781 | — | Juan Kalt Bode (Fundación Adolfo Matthei), Osorno | −40,5906 | −73,1122 | 53 |
| 400061 | — | — | Purranque | −40,8667 | −73,0236 | 75 |
| 410005 | 85799 | SCTE | El Tepual, Puerto Montt Ap. | −41,4475 | −73,0958 | 90 |
| 410026 | 85817 | — | Ancud Liceo Agrícola | −41,8661 | −73,8164 | 31 |
| 410027 | 85798 | — | Escuela Mirasol, Puerto Montt | −41,4794 | −72,9689 | 100 |
| 410040 | 85794 | — | Puerto Varas ESSAL | −41,3244 | −72,9767 | 70 |
| 420015 | 85829 | SCTN | Nueva Chaitén | −42,7853 | −72,8350 | 26 |
| 430001 | 85831 | SCON | Quellón Ad. | −43,1336 | −73,6328 | 13 |
| 430002 | 85832 | SCFT | Futaleufú Ad. | −43,1889 | −71,8522 | 350 |

- **Sin EMA de la DMC en esta red:** Llanquihue, Frutillar, Calbuco, Puerto Octay y Castro. Para esas comunas el dato observado será "Sin dato: sin estación DMC en la comuna" o se usará la estación más cercana declarada.
- **Calidad:** los nombres llegan con doble codificación UTF-8 ("FundaciÃ³n"). La ingesta debe corregirlo y guardar el original.
- **Evidencia:** `verification/2026-12-21/dmc_getEstacionesRedEma.json`
- **Estado:** operativa.

## 7. DMC — Datos de estaciones (con token)

- **Endpoints probados:** `/application/servicios/getDatosRecientesEma/410005` y `/application/geoservicios/getCatastroEstacionesGeo`
- **Respuesta:** HTTP 200 con `"mensaje": "En la consulta tiene que indicar el usuario y un token válido"`. Se confirma que ambos servicios exigen `usuario` y `token`.
- **Pendiente:** registro de una cuenta del proyecto, variables y unidades (el viento en nudos está **[CONFIRMAR]**), frecuencia de actualización, y términos de uso y atribución **[CONFIRMAR]**.
- **Ficha El Tepual:** https://climatologia.meteochile.gob.cl/application/informacion/fichaDeEstacion/410005 (HTTP 200). La ficha menciona productos derivados de radiosonda, como la isoterma 0 °C.
- **Estado:** pendiente.

## 8. Radiosondeo Puerto Montt (OMM 85799) — University of Wyoming

- **Documentación:** https://weather.uwyo.edu/upperair/sounding.html
- **Endpoint vigente:** `https://weather.uwyo.edu/wsgi/sounding?datetime=YYYY-MM-DD%20HH:00:00&id=85799&type=TEXT:LIST`. El endpoint antiguo `/cgi-bin/sounding` responde **404** y queda descartado.
- **Verificado:** 12 UTC del 25-05-2025, con unos 3.400 niveles (alta resolución). Columnas `PRES HGHT TEMP DWPT RELH MIXR DRCT SPED THTA THTE THTV` (viento en m/s) e índices calculados (MUCAPE, DCAPE, LCL, agua precipitable, Showalter). La página enlaza los sondeos de las 12Z del 24 y del 26 de mayo, lo que sugiere un sondeo diario a las 12 UTC **[CONFIRMAR la frecuencia con el inventario anual]**.
- **Disponibilidad reciente (2026-12-21, 13:45 UTC):** para 85799 a las 12 UTC del 19, 20 y 21 de diciembre y del 30 de noviembre de 2026, UWyo responde HTTP 400 con "Unable to retrieve the data for 85799". El 15 de diciembre de 2025 sí existe. Para las 00 UTC también responde 400. La ingesta trata 400/404 como "sin sondeo" y el estado de la fuente queda en **caída** mientras no haya datos.
- **Uso:** validar perfiles de modelo y fixtures de tests de MetPy (sección 10). Resuelve el **[CONFIRMAR]** del prompt para la fuente pública.
- **Términos de uso de UWyo:** no hay página de términos en https://weather.uwyo.edu/ ni en /upperair/ (revisado el 2026-12-21). Se consulta un sondeo por día, se atribuye a "University of Wyoming" y se enlaza la página original. Ver la pregunta abierta sobre pedir confirmación por correo.
- **Estado:** operativa.

## 9. NOAA GOES-19 (ABI y GLM)

- **Documentación:** https://registry.opendata.aws/noaa-goes/
- **Endpoint:** `https://noaa-goes19.s3.amazonaws.com` (`s3://noaa-goes19`), anónimo.
- **Verificado:**
  - `GLM-L2-LCFA/2026/355/13/…_s20263551309200_e20263551309400_c20263551309419.nc`: archivos cada 20 s, con `LastModified` 13:09:53Z frente a fin de observación 13:09:40Z (**latencia ≈ 15–30 s**). Contenido leído: `platform_ID=G19`, `orbital_slot=GOES-East`, campo de visión de 57,6° N a 57,6° S y de 139,4° W a 11,0° W, con flashes hasta 45,4° S. **Cubre Los Lagos.**
  - `ABI-L2-CMIPF` y `ABI-L1b-RadF` (Full Disk, modo 6) cada 10 min, ≈ 28 MB por banda y archivo.
- **Uso v1:** conteo de flashes GLM por comuna o sector en ventanas de 10 a 15 min, como **evidencia que suma pero que nunca resta** (regla 1.2). Para la imagen ABI se usará un recorte regional de CMIP, evaluando el costo de descargar el Full Disk.
- **Licencia (leída el 2026-12-21 en https://registry.opendata.aws/noaa-goes/):** "NOAA data disseminated through NODD are open to the public and can be used as desired. NOAA requests attribution for the use or dissemination of unaltered NOAA data. However, it is not permissible to state or imply endorsement by or affiliation with NOAA. If you modify NOAA data, you may not state or imply that it is original, unaltered NOAA data." Los conteos de flashes que calcula el sistema son datos derivados, y así se rotularán.
- **Estado:** operativa.

## 10. SENAPRED — Alertas

- **URL pública:** https://www.senapred.cl/alertas/ (aplicación React).
- **Verificado:** la aplicación consume un **endpoint GraphQL interno (AWS AppSync) autenticado con Cognito**, detectado en su JavaScript. No hay documentación pública ni términos de reutilización. `/feed/` y `/wp-json/…` devuelven la portada HTML, no un feed.
- **Decisión según la regla 1.1:** **no se consume el GraphQL interno**. El dashboard solo **enlaza** a https://www.senapred.cl/alertas/ y no copia ni reinterpreta alertas.
- **Estado:** solo enlace. Resuelve el **[CONFIRMAR]**.

## 11. DMC — Avisos, alertas y alarmas meteorológicas

- **Probado:** `https://www.meteochile.gob.cl/PortalDMC-web/pronostico/avisos.xhtml`, que respondió **HTTP 500**. El portal (`/PortalDMC-web/index.xhtml`) responde 200.
- **Pendiente:** identificar la URL vigente de avisos y si existe un feed (RSS o CAP) **[CONFIRMAR]**. Mientras tanto, solo se enlaza a https://www.meteochile.gob.cl.
- **Estado:** pendiente.

## 12. Catálogo histórico — Bastías-Curivil et al. (figshare)

- **DOI:** https://doi.org/10.6084/m9.figshare.25119566 (versión 5, publicada el 2025-07-14T20:51:51Z)
- **API:** `https://api.figshare.com/v2/articles/25119566`. Archivo: `Tornadoes and Waterspouts Chile.xlsx` (162.600 bytes), descargable en `https://ndownloader.figshare.com/files/56272544`.
- **Autores:** Bastías-Curivil, Rondanelli, Vicencio, Matus, Caballero, Muñoz, Barraza, D. Campos, Valenzuela, de la Maza, J. Campos y Trobok.
- **Licencia: la API devuelve `{"value": null, "name": null, "url": null}`**. El dataset **no declara licencia** en sus metadatos. Sin licencia explícita no se puede redistribuir, así que el xlsx **no se versiona en el repositorio**. Ver la pregunta abierta Q3.
- **Contenido verificado:** hoja `Final_Table`, 1.058 filas, de las cuales unas 101 tienen coordenadas numéricas y el resto viene vacío o como fórmula. Columnas: `UniqueID, Location, Latitude, Longitude, Year, Date (Gregorian Calendar), Hour (local), Hour (UTC), Sound, Hail, Electric Storm, Damage, Tornado, Waterspout, Register, Max. EF Rating, Analyst, Fatalities, Injured, Link to Documents, Sources, Comments, …, Region, Province, Comune…`.
- **Los Lagos (caja −44,1 a −40,25 S y −74,6 a −71,6 W): 26 eventos.** Hay 12 tornados, 7 trombas, 6 trombas que alcanzan tierra y 1 sin clasificar. EF registrado: EF0 ×7, "0*" ×6, EF1 ×8, EF2 ×2 y sin dato ×3. Por década: 1 en los 1660, 1 en los 1870, 1 en los 1920, 1 en los 1950, 2 en los 2000, **9 en los 2010 y 11 en los 2020** (sesgo de registro evidente). Por mes: feb 2, mar 2, abr 3, **may 6, jun 9**, jul 2, sep 2. 23 eventos tienen hora UTC.
- **Calidad (hallazgos para la confiabilidad A/B/C):**
  - La columna `Sources` suele ser un enlace a redes sociales (Twitter/X, Instagram, TikTok). Con la regla 9, eso es confiabilidad B como máximo y exige verificar que el enlace siga vivo.
  - `Link to Documents` a menudo es una etiqueta de texto, no una URL.
  - **Inconsistencia detectada:** el evento `CL0099` (tromba cerca de Calbuco) tiene fecha **2024-05-25**, pero su enlace de TikTok (ID 7508482795602365701) codifica un tiempo de publicación de **2025-05-25 20:28 UTC**, el mismo día del tornado de Puerto Varas. Hay que revisarlo antes de usarlo y reportarlo a los autores.
  - El EF "0*" o "EF0*" no está explicado en la descripción **[CONFIRMAR su significado con los autores o el artículo]**.
- **Evidencia:** `verification/2026-12-21/figshare_article_25119566.json`
- **Estado:** operativa. Licencia no declarada.

## 13. Límites comunales — BCN

- **Página:** https://www.bcn.cl/siit/mapas_vectoriales/index_html (HTTP 200). Enlaza `comunas_final.zip` en `https://www.bcn.cl/obtienearchivo?id=repositorio/10221/10396/5/comunas_final.zip`, además de Regiones, Provincias, **Masas_Lacustres** (útil para el lago Llanquihue) y Red_Hidrografica.
- **Descarga:** **HTTP 401** desde CloudFront, sin cuerpo. El texto de "Condiciones de uso" de la página aparece vacío en el HTML.
- **Alternativas no probadas:** IDE Chile (https://www.ide.cl) e INE. Sus hosts no están habilitados en este entorno.
- **Estado:** pendiente. Ver la pregunta abierta Q4.

## 14. Radar meteorológico

- Sin fuente pública verificada para Los Lagos. El módulo queda desactivado (fuera de alcance v1).

---

## Referencias científicas (sección 3.2 del prompt)

En esta sesión **no se abrieron** (hosts no habilitados). Se citarán en `docs/METHODOLOGY.md` solo después de leerlas:

- Vicencio et al. (2021), BAMS: https://core.ac.uk/download/480286484.pdf
- Marín et al. (2024): https://par.nsf.gov/biblio/10583710
- Caballero-Morán y Rondanelli (2025), GRL: https://doi.org/10.1029/2024GL110900
- Tesis U. de Chile (2024): https://repositorio.uchile.cl/handle/2250/202381
- CR2, tornado de Puerto Varas: https://www.cr2.cl/eng/puerto-varas-tornado-coincides-with-the-seasonal-period-when-such-phenomena-are-expected-in-chile/
- Thompson et al. (2003, 2012) y Sherburn y Parker (2014), para verificar los coeficientes de STP, SCP y SHERBE.

## 15. Mapa base — OpenStreetMap (teselas)

- **Uso:** solo fondo cartográfico del mapa (no aporta valores meteorológicos).
- **URL:** `https://tile.openstreetmap.org/{z}/{x}/{y}.png`; atribución "© colaboradores de OpenStreetMap" con enlace a https://www.openstreetmap.org/copyright (visible en el mapa y en el pie).
- **Política de uso de teselas:** https://operations.osmfoundation.org/policies/tiles/ **[CONFIRMAR la lectura; con tráfico alto conviene un proveedor de teselas propio]**.
- **Estado:** en uso en el navegador del usuario. Este sandbox de desarrollo no tiene el host habilitado, por lo que no se verificó la carga desde aquí.
