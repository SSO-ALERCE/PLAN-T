# Limitaciones conocidas (Fase 1)

- **Sin ICF:** el índice, su régimen y su confianza llegan en la Fase 2. El dashboard no muestra ningún nivel hasta entonces.
- **Puntos de vigilancia = estaciones EMA de la DMC (9).** Sin límites comunales oficiales (la descarga de BCN respondió 401), no hay puntos para Llanquihue, Frutillar, Calbuco, Puerto Octay ni Castro, ni polígonos de sectores acuáticos. Las estaciones Juan Kalt Bode, Purranque y Futaleufú no tienen comuna asignada.
- **Observaciones de superficie:** pendientes del token de la DMC. Toda tarjeta dice "Pron." porque todos los valores mostrados son pronósticos.
- **Tramo pasado de las series:** son pronósticos de corridas anteriores, no observaciones ni análisis.
- **Resolución vertical:** ECMWF IFS 0,25° en Open-Meteo solo trae 3 niveles bajo 700 hPa (1000, 925, 850). La cizalladura 0–1 km y la SRH 0–500 m tendrán incertidumbre alta con ese modelo.
- **ECMWF e ICON no entregan CIN, LI ni altura de capa límite en Open-Meteo:** se muestran como "Sin dato" con su causa. En la Fase 2 se calcularán con MetPy desde el perfil, declarando el método.
- **Resolución temporal:** ECMWF IFS es trihorario y solo se guardan sus pasos nativos.
- **Radiosondeo 85799:** UWyo no publica sondeos recientes para Puerto Montt (verificado el 2026-12-21).
- **GLM:** el conteo usa un radio fijo de 30 km alrededor de cada punto, y alguna ventana puede venir incompleta (por ejemplo, 43 de 45 archivos), lo que queda registrado. Los cron de GitHub Actions pueden atrasarse varios minutos.
- **Cuota de Open-Meteo:** la API gratuita es para uso no comercial, con un límite de 10.000 llamadas al día por IP. En IPs compartidas (como las de GitHub Actions) se observó HTTP 429.
- **Móvil:** el mapa no usa todavía la hoja inferior deslizable de la §7.5.
