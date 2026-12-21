-- Datos de referencia. Cada fila apunta a su fuente; ver docs/SOURCES.md (verificación 2026-12-21).
-- Las latencias esperadas son umbrales de vigilancia del sistema, no datos meteorológicos:
-- las marcadas "provisional" se ajustan tras observar la latencia real en producción.

insert into sevt.sources (id, name, organization, doc_url, endpoint_url, license, attribution, expected_latency, registry_status, verified_at, notes) values
('open_meteo_forecast', 'Open-Meteo Forecast API (GFS, ECMWF IFS, ICON)', 'Open-Meteo',
 'https://open-meteo.com/en/docs', 'https://api.open-meteo.com/v1/forecast',
 'CC BY 4.0 (https://open-meteo.com/en/licence); API gratuita solo uso no comercial (https://open-meteo.com/en/terms)', 'Weather data by Open-Meteo.com', interval '13 hours', 'operativa', '2026-12-21',
 'Límites API gratuita: 10.000/día, 5.000/h, 600/min, 300.000/mes. Latencia esperada = intervalo de actualización (6 h, meta.json) + disponibilidad observada (~6–7 h). HTTP 429 observado en IP compartida.'),
('open_meteo_marine', 'Open-Meteo Marine API (SST)', 'Open-Meteo',
 'https://open-meteo.com/en/docs/marine-weather-api', 'https://marine-api.open-meteo.com/v1/marine',
 'CC BY 4.0 (https://open-meteo.com/en/licence)', 'Weather data by Open-Meteo.com', interval '24 hours', 'operativa', '2026-12-21',
 'Latencia esperada provisional.'),
('open_meteo_historical_forecast', 'Open-Meteo Historical Forecast API', 'Open-Meteo',
 'https://open-meteo.com/en/docs/historical-forecast-api', 'https://historical-forecast-api.open-meteo.com/v1/forecast',
 'CC BY 4.0 (https://open-meteo.com/en/licence)', 'Weather data by Open-Meteo.com', interval '7 days', 'operativa', '2026-12-21', 'Uso en verificación; no programada en Fase 1.'),
('open_meteo_era5', 'Open-Meteo Historical Weather (ERA5)', 'Open-Meteo',
 'https://open-meteo.com/en/docs/historical-weather-api', 'https://archive-api.open-meteo.com/v1/archive',
 null, null, interval '7 days', 'descartada', '2026-12-21', 'No entrega niveles de presión ni CAPE/CIN (respuesta "undefined").'),
('era5_arco', 'ERA5 ARCO (Google Cloud Public Datasets)', 'ECMWF / Copernicus C3S; Google Research',
 'https://github.com/google-research/arco-era5', 'https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3',
 null, null, interval '90 days', 'operativa', '2026-12-21', 'Retroanálisis (Fase 3). Licencia Copernicus [CONFIRMAR].'),
('dmc_ema_catalog', 'DMC – Catálogo Red EMA', 'Dirección Meteorológica de Chile',
 'https://climatologia.meteochile.gob.cl', 'https://climatologia.meteochile.gob.cl/application/servicios/getEstacionesRedEma',
 null, 'Dirección Meteorológica de Chile', interval '30 days', 'operativa', '2026-12-21', 'Términos de uso [CONFIRMAR]: no se encontró página de términos.'),
('dmc_ema_data', 'DMC – Datos recientes EMA', 'Dirección Meteorológica de Chile',
 'https://climatologia.meteochile.gob.cl', 'https://climatologia.meteochile.gob.cl/application/servicios/getDatosRecientesEma/{codigo}',
 null, 'Dirección Meteorológica de Chile', interval '2 hours', 'pendiente', '2026-12-21', 'Requiere usuario y token (DMC_USUARIO, DMC_TOKEN).'),
('dmc_avisos', 'DMC – Avisos, alertas y alarmas', 'Dirección Meteorológica de Chile',
 'https://www.meteochile.gob.cl', null, null, null, interval '1 hour', 'pendiente', '2026-12-21', 'URL de avisos respondió HTTP 500; solo enlace.'),
('uwyo_sounding', 'Radiosondeo Puerto Montt (OMM 85799)', 'University of Wyoming, Dept. of Atmospheric Science',
 'https://weather.uwyo.edu/upperair/sounding.html', 'https://weather.uwyo.edu/wsgi/sounding',
 null, 'University of Wyoming', interval '36 hours', 'operativa', '2026-12-21', 'Sin términos de uso publicados en weather.uwyo.edu (revisado 2026-12-21); se enlaza y atribuye. Frecuencia 12 UTC [CONFIRMAR]. Latencia esperada provisional.'),
('goes19_glm', 'NOAA GOES-19 GLM L2 LCFA', 'NOAA',
 'https://registry.opendata.aws/noaa-goes/', 'https://noaa-goes19.s3.amazonaws.com/GLM-L2-LCFA/',
 'Datos abiertos NOAA NODD (https://registry.opendata.aws/noaa-goes/): uso libre; atribución solicitada; sin implicar respaldo de NOAA', 'Datos: NOAA GOES-19 (procesados por este sistema; no son datos NOAA inalterados)', interval '30 minutes', 'operativa', '2026-12-21', 'Latencia medida ~20 s por archivo; umbral considera cron de 15 min.'),
('goes19_abi', 'NOAA GOES-19 ABI L2 CMIP Full Disk', 'NOAA',
 'https://registry.opendata.aws/noaa-goes/', 'https://noaa-goes19.s3.amazonaws.com/ABI-L2-CMIPF/',
 'Datos abiertos NOAA NODD (https://registry.opendata.aws/noaa-goes/): uso libre; atribución solicitada; sin implicar respaldo de NOAA', 'Datos: NOAA GOES-19 (procesados por este sistema; no son datos NOAA inalterados)', interval '30 minutes', 'operativa', '2026-12-21', 'Imagen: se integra en Fase 2.'),
('senapred_alertas', 'SENAPRED – Alertas', 'Servicio Nacional de Prevención y Respuesta ante Desastres',
 'https://www.senapred.cl/alertas/', null, null, null, interval '1 hour', 'solo_enlace', '2026-12-21', 'Sin API pública documentada: solo enlace.'),
('tornado_catalog_figshare', 'Tornadoes and Waterspouts in Chile (v5)', 'Bastías-Curivil et al. (figshare)',
 'https://doi.org/10.6084/m9.figshare.25119566', 'https://api.figshare.com/v2/articles/25119566',
 null, 'Bastías-Curivil et al. (2024), doi:10.6084/m9.figshare.25119566.v5', interval '365 days', 'operativa', '2026-12-21', 'Licencia no declarada (API: null). No se redistribuye.'),
('bcn_dpa', 'BCN – Mapas vectoriales (límites comunales)', 'Biblioteca del Congreso Nacional de Chile',
 'https://www.bcn.cl/siit/mapas_vectoriales/index_html', null, null, 'Biblioteca del Congreso Nacional de Chile', interval '365 days', 'pendiente', '2026-12-21', 'Descarga HTTP 401.');

insert into sevt.regions (code, name, source_url) values
('CL-LL', 'Región de Los Lagos', 'https://www.iso.org/obp/ui/#iso:code:3166:CL');

-- Comunas de la cobertura v1 (configuración del proyecto). La geometría y el código CUT
-- se completan cuando exista la descarga oficial (fuente bcn_dpa u otra verificada).
insert into sevt.communes (slug, name, region_code, province, environment) values
('puerto-montt', 'Puerto Montt', 'CL-LL', 'Llanquihue', 'Costero (seno de Reloncaví)'),
('puerto-varas', 'Puerto Varas', 'CL-LL', 'Llanquihue', 'Lacustre (lago Llanquihue)'),
('llanquihue',   'Llanquihue',   'CL-LL', 'Llanquihue', 'Lacustre (lago Llanquihue)'),
('frutillar',    'Frutillar',    'CL-LL', 'Llanquihue', 'Lacustre (lago Llanquihue)'),
('calbuco',      'Calbuco',      'CL-LL', 'Llanquihue', 'Insular y costero'),
('osorno',       'Osorno',       'CL-LL', 'Osorno',     'Interior'),
('puerto-octay', 'Puerto Octay', 'CL-LL', 'Osorno',     'Lacustre (lago Llanquihue)'),
('ancud',        'Ancud',        'CL-LL', 'Chiloé',     'Costero (canal de Chacao y Pacífico)'),
('castro',       'Castro',       'CL-LL', 'Chiloé',     'Costero (mar interior)'),
('quellon',      'Quellón',      'CL-LL', 'Chiloé',     'Costero (golfo Corcovado)'),
('chaiten',      'Chaitén',      'CL-LL', 'Palena',     'Costero cordillerano');

insert into sevt.water_sectors (slug, name, region_code) values
('seno-reloncavi', 'Seno de Reloncaví', 'CL-LL'),
('golfo-ancud', 'Golfo de Ancud', 'CL-LL'),
('canal-chacao', 'Canal de Chacao', 'CL-LL'),
('mar-interior-chiloe', 'Mar interior de Chiloé', 'CL-LL'),
('golfo-corcovado', 'Golfo Corcovado', 'CL-LL'),
('lago-llanquihue', 'Lago Llanquihue', 'CL-LL');

insert into sevt.variables (name, unit, label_es, explanation_es) values
('temperature_2m', '°C', 'Temperatura', 'Temperatura del aire a 2 m del suelo.'),
('dew_point_2m', '°C', 'Punto de rocío', 'Temperatura a la que el aire se satura; cuanto más cerca de la temperatura, más húmedo.'),
('relative_humidity_2m', '%', 'Humedad relativa', 'Porcentaje de saturación del aire a 2 m.'),
('pressure_msl', 'hPa', 'Presión a nivel del mar', 'Presión reducida al nivel del mar. Su tendencia es complementaria, nunca un indicador aislado.'),
('wind_speed_10m', 'm/s', 'Viento', 'Velocidad media del viento a 10 m.'),
('wind_direction_10m', '°', 'Dirección del viento', 'Dirección desde la que sopla el viento a 10 m.'),
('wind_gusts_10m', 'm/s', 'Ráfagas', 'Ráfaga máxima del viento a 10 m.'),
('precipitation', 'mm', 'Precipitación', 'Precipitación acumulada en la hora.'),
('cape', 'J/kg', 'CAPE', 'Energía disponible para que una parcela de aire ascienda. En Chile los tornados suelen ocurrir con CAPE bajo.'),
('convective_inhibition', 'J/kg', 'CIN', 'Energía que frena el inicio de la convección.'),
('lifted_index', '°C', 'Lifted Index', 'Diferencia de temperatura en 500 hPa entre el ambiente y una parcela elevada; negativo = inestable.'),
('boundary_layer_height', 'm', 'Altura de capa límite', 'Espesor de la capa de mezcla cercana a la superficie.'),
('sea_surface_temperature', '°C', 'Temperatura del mar', 'Temperatura superficial del mar; su contraste con el aire en altura favorece trombas.'),
('temperature', '°C', 'Temperatura en nivel', 'Temperatura en un nivel de presión.'),
('relative_humidity', '%', 'Humedad relativa en nivel', 'Humedad relativa en un nivel de presión.'),
('wind_speed', 'm/s', 'Viento en nivel', 'Velocidad del viento en un nivel de presión.'),
('wind_direction', '°', 'Dirección en nivel', 'Dirección del viento en un nivel de presión.'),
('geopotential_height', 'm', 'Altura geopotencial', 'Altura del nivel de presión.');
