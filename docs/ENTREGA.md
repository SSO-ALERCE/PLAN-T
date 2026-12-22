# Entrega del proyecto (2026-12-21)

## 1. Estado

| Fase | Estado |
|---|---|
| 0. Verificación de fuentes y arquitectura | Aprobada |
| 1. Datos y dashboard base | Aprobada |
| 2. Motor: parámetros e índice ICF | Aprobada |
| 3. Validación retrospectiva y alertas | Aprobada. Alertas en modo interno |
| 4. Modelo probabilístico | **No se activa**: no se cumple la condición 6.7 (`PROBABILISTIC.md`) |

Verificación al cierre (2026-12-21):
- base de datos: migraciones, RLS y pruebas de integridad OK;
- ingesta: 9 pruebas;
- motor: 42 pruebas;
- web: lint, 11 pruebas y build sin errores.

El código está en la rama `claude/fase-2-motor`. Falta unirla a `main` mediante un pull request.

## 2. Puesta en marcha (lo hace la persona responsable)

Ningún secreto está en el repositorio. Estos pasos requieren tus cuentas:

1. **Unir la rama a `main`:** abre un pull request desde `claude/fase-2-motor` y revisa que pase el CI.
2. **Crear el proyecto Supabase:**
   - aplica `supabase/migrations/*` en orden y después `supabase/seed/*` (`supabase db push` o el editor SQL);
   - en *Settings → API → Exposed schemas*, agrega `sevt`.
3. **Agregar los Secrets en GitHub** (*Settings → Secrets and variables → Actions*): `SUPABASE_URL` y
   `SUPABASE_SERVICE_ROLE_KEY`. Desde ese momento los workflows programados corren solos:
   - modelos y motor cada 2 horas;
   - GLM cada 15 minutos;
   - radiosondeo a las 14:41 y 20:41 UTC.
4. **Publicar el dashboard**, por ejemplo en Vercel con raíz `apps/web`. Usa las variables
   `NEXT_PUBLIC_SUPABASE_URL` y `NEXT_PUBLIC_SUPABASE_ANON_KEY`: solo la **anon key**, nunca la service_role.
5. **Primera comprobación:** ejecuta a mano `ingest-models` (*Actions → Run workflow*) y revisa la página
   `/fuentes` del dashboard. Toda fuente debe aparecer como operativa o con su causa de degradación.

## 3. Decisiones que te corresponden

- **Pasar las alertas a modo público.** No se recomienda con `icf-v1` (`VALIDATION.md` §6). Si se decide hacerlo,
  se hace con una migración que cambie `alerts_mode` citando la versión aprobada.
- **`icf-v2`:** no se justifica por ahora. La mejora de SHERBE sobre el ICF no es significativa
  (`VALIDATION.md` §6). Se reconsiderará con más eventos.

## 4. Pendientes que dependen de terceros

| Pendiente | Qué falta | Quién |
|---|---|---|
| Observaciones de superficie DMC | Token de la API de Climatología DMC | Solicitarlo a la DMC |
| Límites comunales y sectores acuáticos | Descarga oficial (BCN respondió 401) | Fuente alternativa oficial |
| Licencia del catálogo de Bastías-Curivil et al. | El dataset en figshare no declara licencia | Consultar a los autores |
| Licencia Copernicus (ERA5) | Confirmar el PDF de licencia ([CONFIRMAR] en `SOURCES.md`) | Revisión manual |
| 5 eventos del catálogo sin fuente legible | CL0036, CL0044, CL0066, CL0076 y CL0090 (solo redes sociales) | Revisión en navegador con sesión |
| Fecha de CL0026/CL0027 | 2007 (T13) o 2010 (catálogo) | Revisión manual |
| Comparación del STP con thundeR | Compilar el paquete R | Entorno con R |
| Envío por correo o web push | Supabase Auth y proveedor de correo | Decisión y cuentas |
| Régimen C (trombas) en el ICF | Más eventos de tromba validados | Investigación |

## 5. Operación

- **Fuente degradada:** la confianza del índice baja automáticamente y la causa queda en `sevt.source_status`
  (visible en `/fuentes`).
- **Cuota de Open-Meteo (HTTP 429):** la ingesta no insiste. Registra el fallo en `source_status` y espera al
  siguiente cron. Si se repite, conviene espaciar el cron.
- **Revisión del catálogo:**
  - genera la planilla con `python -m sevt_engine.catalog_review planilla --catalog <xlsx> --out <xlsx>`;
  - impórtala con `importar --planilla <xlsx>`;
  - repite el retroanálisis (`VALIDATION.md` §1).
