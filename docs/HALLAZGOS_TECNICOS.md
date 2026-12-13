# Registro de hallazgos y mejoras técnicas — 8 de diciembre de 2026

Estas son observaciones de una revisión automatizada y de integración, **no sesiones de usabilidad con personas**.

| ID | Hallazgo | Mejora aplicada | Evidencia de reprueba |
|---|---|---|---|
| TEC-01 | Prototipo de Figma sin navegación verificada | Interacciones nativas y recorridos contextuales | Auditoría remota: 200 interacciones, 39 pantallas; 13 espacios de imagen completados |
| TEC-02 | Foco de teclado en diálogo debía restaurarse al cancelar | Foco inicial en Cancelar; Escape y devolución al botón que abrió el diálogo | browser-chromium-results.json: prueba de foco aprobada |
| TEC-03 | Validación de ancho solo en catálogo | Comprobaciones en diez vistas principales a 360, 768 y 1366 px | 30 verificaciones responsive incluidas en 40 comprobaciones UI |
| TEC-04 | Confirmaciones simultáneas sobre SQLite podían competir por la transacción | Inicio de escritura serializada en confirmación SQLite; clave única; validación de estado en transición | 20 confirmaciones HTTP con una única referencia y 20 respuestas con una sola modificación |
| TEC-05 | Guías y enlaces de Figma anteriores obsoletos | Actualización al archivo editable nuevo | docs/FIGMA.md y documento académico |

Los hallazgos de participantes deberán anotarse por separado, con fecha, código anónimo, tarea, evidencia autorizada y reprueba. No se han simulado resultados humanos.

## Rendimiento
SQLite: 12.010 consultas. 0 errores; p95 catálogo 1.365s y solicitudes 0.406s; 20 usuarios. 500 ofertas. 300s. PostgreSQL pendiente de CI.
No se extrapola el resultado a otro motor ni a un despliegue productivo.
