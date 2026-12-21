# Limitaciones conocidas (al cierre de la Fase 3, 2026-12-21)

## Índice y validación
- **El ICF no es una probabilidad.** Es una categoría experimental de vigilancia (`icf-v1`). La Fase 4 (modelo
  probabilístico) no se activó porque no se cumple la condición 6.7 (`docs/PROBABILISTIC.md`).
- **Validación solo con reanálisis:** el retroanálisis usa ERA5, no los pronósticos que ve el usuario. La
  verificación de pronósticos requiere acumular corridas operativas (`docs/VALIDATION.md` §5).
- **El nivel "Vigilancia habitual" (ICF 20–39) no discrimina:** se activa casi cualquier día convectivo de la
  estación fría.
- **STP ≤ −0,3 (Marín et al. 2024) no se reproduce** con esta implementación, ni siquiera con el máximo en una
  vecindad de 0,5°. El STP no se ha comparado valor a valor con thundeR ejecutado.
- **El régimen C (trombas) no puntúa:** las trombas se evalúan con ingredientes de tornado.
- **La señal frontal es una hipótesis** con poco aporte medido.
- **Catálogo:**
  - 55 de 60 eventos tienen confiabilidad revisada a mano; 5 conservan la clasificación automática.
  - El dataset no declara licencia, así que no se redistribuye.

## Alertas
- **Modo interno:** las alertas se calculan y guardan, pero no son visibles para el público (RLS). Pasar a modo
  público requiere aprobar `VALIDATION.md` y una migración.
- **No hay envío por correo ni web push:** requiere Supabase Auth y un proveedor de correo.

## Datos
- **Puntos de vigilancia = 9 estaciones EMA de la DMC.**
  - No hay límites comunales oficiales: la descarga de BCN respondió 401.
  - Por eso no hay puntos para Llanquihue, Frutillar, Calbuco, Puerto Octay ni Castro, ni polígonos de sectores
    acuáticos.
- **No hay observaciones de superficie:** dependen del token de la DMC. Todos los valores mostrados son
  pronósticos ("Pron.").
- **Tramo pasado de las series:** son pronósticos de corridas anteriores, no observaciones ni análisis.
- **Resolución vertical:** ECMWF IFS 0,25° en Open-Meteo solo trae 3 niveles bajo 700 hPa. Esto se refleja en la
  confianza.
- **CIN, LI y LCL de ECMWF e ICON:** se calculan con MetPy desde el perfil, con el método declarado
  (`METHODOLOGY.md`).
- **Radiosondeo 85799:** UWyo no publica sondeos recientes de Puerto Montt.
- **GLM:** usa un radio fijo de 30 km. Una ventana puede venir incompleta, y eso queda registrado. La ausencia de
  rayos no reduce el índice.
- **Cuota de Open-Meteo:** el uso gratuito es no comercial, con 10.000 llamadas al día por IP. En las IP
  compartidas de GitHub Actions se observó HTTP 429.

## Interfaz
- **Móvil:** el mapa no usa todavía la hoja inferior deslizable de la §7.5.
