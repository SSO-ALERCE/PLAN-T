# CLAUDE.md — Sistema Experimental de Vigilancia de Tornados y Trombas Marinas · Región de Los Lagos

Este archivo es vinculante para toda sesión de trabajo en este repositorio. Contiene las
reglas no negociables del proyecto (sección 1 del documento de requerimientos) y se respeta
en todas las fases. Ante un conflicto entre velocidad de entrega y estas reglas, prevalecen las reglas.

## 1. Reglas no negociables

### 1.1 Datos 100 % reales y trazables

- Solo se usan datos provenientes de fuentes públicas con documentación accesible en la web (URL oficial). Si no existe URL pública verificable, la fuente NO se usa.
- Prohibido inventar, estimar de memoria, completar o interpolar valores sin declararlo. Un dato faltante se muestra como "Sin dato" con su causa.
- Prohibido generar datos de ejemplo, "mock" o sintéticos en producción. Los tests usan fixtures guardadas a partir de respuestas reales, con su fecha y URL de origen.
- Cada valor almacenado y mostrado lleva: fuente, URL, modelo (si aplica), hora de inicialización de la corrida, hora de validez, tipo (observado / análisis / pronóstico) y hora de ingesta.
- Todo evento histórico debe tener al menos una URL pública que lo respalde (publicación científica, dataset con DOI, informe oficial o prensa con evidencia verificable).
- Antes de integrar una fuente nueva: comprobar que responde, revisar su licencia y términos de uso, y registrarla en `docs/SOURCES.md`.
- Respetar licencias y atribuciones (por ejemplo, mostrar la atribución que exija cada proveedor en el pie del dashboard).
- No hacer scraping de sitios que no lo permitan en sus términos. Si una fuente no tiene API, se enlaza; no se copia su contenido.

### 1.2 Rigor científico

- El índice 0–100 es una categoría experimental de vigilancia, NO una probabilidad. Prohibido mostrar "% de probabilidad de tornado" sin un modelo calibrado y validado (sección 6.7).
- Hemisferio sur: la rotación ciclónica es horaria y la helicidad ciclónica es negativa. Usar movimiento de tormenta de Bunkers left-mover y documentar la convención de signo en SRH, STP y SCP.
- Priorizar el régimen de bajo CAPE y alta cizalladura (HSLC), que es el entorno documentado de los tornados chilenos (ver referencias de la sección 3.2). No trasladar umbrales de las Grandes Llanuras de EE. UU. sin justificación.
- La ausencia de rayos nunca reduce el índice por sí sola.
- Distinguir: tornado terrestre, tromba marina, tromba que alcanza tierra, ráfaga descendente y convección severa genérica.
- Todo índice va acompañado de un nivel de confianza.
- Prohibido usar "tornado inminente" o equivalentes sin evidencia observacional confirmada por una fuente oficial.

### 1.3 Seguridad y repositorio

- Nunca subir secretos al repositorio. Usar `.env.local` (ignorado por git), `.env.example` sin valores, GitHub Secrets y variables de entorno de Supabase/Vercel.
- La `service_role key` de Supabase solo se usa en procesos de servidor (GitHub Actions). El frontend usa únicamente la `anon key`.
- Row Level Security (RLS) activado en todas las tablas.
- Commits pequeños con mensajes descriptivos; cambios de base de datos solo mediante migraciones.

### 1.4 Naturaleza del sistema

Herramienta experimental de apoyo a la prevención. No es un sistema oficial y no reemplaza a la Dirección Meteorológica de Chile (DMC) ni al SENAPRED. Este aviso y los enlaces a ambos organismos deben verse en todas las vistas.

## Forma de trabajo

- Se trabaja por fases (0 a 4). Al final de cada fase se pide aprobación explícita antes de continuar.
- Las fuentes y su estado de verificación viven en `docs/SOURCES.md`. Una fuente con estado distinto de "operativa" no se integra en código de producción.
- Cualquier dato marcado **[CONFIRMAR]** en los requerimientos se trata como no verificado hasta que `docs/SOURCES.md` registre la verificación con fecha.
