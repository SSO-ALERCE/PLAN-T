# Fase 4 · Modelo probabilístico — evaluación de la condición de la sección 6.7

> **Decisión (2026-12-21): la Fase 4 no se activa.** No se cumple la condición de la sección 6.7 del
> requerimiento. Por la regla §1.2 de CLAUDE.md, el sistema **no muestra ninguna probabilidad de tornado**. El ICF
> sigue siendo una categoría experimental de vigilancia.

## 1. Condición 6.7 punto por punto

| Requisito 6.7 | Estado | Evidencia |
|---|---|---|
| Catálogo verificado suficiente: decenas de eventos con confiabilidad A/B | **No cumple todavía** | Al 2026-12-21, 43 de 60 eventos tienen revisión manual y **28 son A/B revisados**. Los 17 restantes solo tienen enlaces a redes sociales o a sitios no verificados, y CL0085 tiene la fecha en duda (`VALIDATION.md` §2). Son pocos para entrenar y validar por año un modelo con varios predictores. |
| Licencia que permita usar y conservar el catálogo | **No cumple** | El dataset figshare no declara licencia (`SOURCES.md` §12, pregunta abierta Q3). |
| Umbral justificado estadísticamente | Parcial | Hay curvas ROC indicativas (`VALIDATION.md` §3), con IC 95 % amplios. Los umbrales chilenos de STP y SHERBE dependen de cómo se muestrea (§2). |
| Regresión logística o gradient boosting sobre ERA5, validación cruzada por año | No iniciado | Exige primero los dos requisitos anteriores. |
| Diagrama de fiabilidad y Brier mejor que la climatología | **No es posible con la muestra actual** | El retroanálisis usa una muestra de casos y controles (1 evento : 2 días sin evento) y no la frecuencia climatológica. Una probabilidad entrenada así no estaría calibrada. Además, la "climatología" de reportes está sesgada por el sub-registro (el catálogo crece mucho desde 2010). |
| Probabilidad para zona y ventana definidas | Diseño pendiente | Ver §3. |

## 2. Hallazgo sobre los umbrales de Marín et al. (2024)

Los umbrales SHERBE ≥ 1 y STP ≤ −0,3 se derivaron del **máximo en un dominio de 0,5° × 0,5°** alrededor del
punto de grilla más cercano a cada tornado. El texto del artículo lo dice explícitamente.

Revisé el código fuente de thundeR v1.1.5 (https://github.com/bczernecki/thundeR, `src/main.cpp`), solo
leyéndolo:

- La EBS se toma al 50 % de la altura del EL virtual (`emubs`).
- La parcela ML por defecto es de 0–500 m (`meanlayer_bottom_top = c(0, 500)`).
- El `STPeff_LM` usa la EBS de la parcela ML (`emlbs`).

En cambio, el artículo define MLCAPE con una capa de 100 hPa y EBSMU hasta el 40–60 % del EL, que es lo que
implementa `params-v1`.

Prueba de sensibilidad sobre los 180 perfiles ERA5 del retroanálisis (punto más cercano):

- EBS al 50 % frente a la media 40–60 %: mediana idéntica en los eventos (13,6 m/s).
- Parcela ML de 0–500 m: la MLCAPE mediana en los eventos sube de 41 a 78 J/kg, pero STP ≤ −0,3 solo pasa de 0 a
  3 eventos de 60.

Conclusión: las diferencias de implementación no explican la discrepancia. La diferencia principal es el muestreo
(punto y hora frente a máximo en el dominio). La evaluación con vecindad 3 × 3 (`VALIDATION.md` §4 bis)
lo confirma para SHERBE: SHERBE ≥ 1 pasa de 15 a 27 de 60 eventos, con 3 de 120 días sin evento. Para STP no
lo confirma: STP ≤ −0,3 solo llega a 4 de 60. El umbral de STP sigue sin reproducirse.

No pude ejecutar thundeR para comparar valor a valor: compilarlo en este entorno no fue autorizado.

## 3. Qué haría falta para reconsiderar la Fase 4

1. **Catálogo:**
   - permiso o licencia de los autores (Q3);
   - revisar los 17 eventos pendientes y ampliar el número de eventos A/B (por ejemplo, con los registros sin hora UTC exacta);
   - corrección de CL0099.
2. **Diseño muestral climatológico:**
   - todos los días (o todas las horas sinópticas) de la estación fría en una grilla de zonas fija, no casos y controles;
   - el objetivo sería "al menos un reporte A/B en la zona Z y la ventana W";
   - el modelado debe tratar explícitamente el sub-registro (por ejemplo, limitarse a 2010–2026 o incluir la tendencia de reporte).
3. **Modelo y verificación** (sección 6.7):
   - regresión logística como línea base;
   - validación cruzada por año;
   - diagrama de fiabilidad;
   - Brier y Brier skill score frente a la climatología de la misma muestra;
   - publicar solo si el BSS es positivo con su intervalo.
4. **Revisión y aprobación** del informe antes de mostrar cualquier probabilidad. Hasta entonces, el dashboard y
   las alertas no muestran porcentajes.
