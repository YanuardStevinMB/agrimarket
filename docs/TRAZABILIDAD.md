# ERS consolidada y trazabilidad

## Requisitos funcionales
| RF | HU | Implementación | Comprobación |
|---|---|---|---|
| RF01 Registro | HU03 | POST /api/register, teléfono único, rol y municipio | API registro, duplicado |
| RF02 Gestión propia | HU01/HU05 | POST/PUT/DELETE /api/products, GET /api/my/products | API propiedad; UI crear/editar/retirar |
| RF03 Catálogo | HU02/HU06 | GET /api/products, búsqueda, limpiar filtros | API y navegador |
| RF04 Acceso | HU04 | login, logout, me, tokens revocables | API 401; UI acceso contextual |
| RF05 Datos oferta | HU01 | foto JPG/PNG máximo 2MB, precio, nombre, unidad, descripción | API formatos, peso y precio; UI carga |
| RF06 Municipio | HU06 | filtro manual combinado | API y UI |
| RF07 Detalle | HU07 | GET /api/products/{id}, tarjeta y ficha | API y UI |
| RF08 Solicitar | HU08 | resumen y POST /api/requests, versión e idempotencia | API cantidad, clave y versión; UI confirmación |
| RF09 Responder | HU09 | PATCH /api/requests/{id}, permisos y estado final | API aceptación, rechazo y tercero; UI aceptación |
| RF10 Seguimiento | HU10 | GET /api/my/requests por identidad | API aislamiento e historial; UI refresco tras sesión |
| RF11 WhatsApp | HU11 | preparación de mensaje y confirmación externa | API devuelve contraparte; verificación manual pendiente de enlace real, bloqueado para datos ficticios |
| RF12 Errores y duplicados | HU01/HU03/HU08 | validaciones y mensajes, guard de envío, clave única | API pruebas negativas, UI recorrido principal; confirmaciones simultáneas verificadas; auditoría exhaustiva de errores pendiente |

## Requisitos no funcionales
| RNF | Meta original | Estado verificable |
|---|---|---|
| RNF01 | 360/768/1366 sin desplazamiento horizontal | 10 vistas verificadas a 360, 768 y 1366 px; revisar pantallas adicionales |
| RNF02 | p95 ≤2s, 20 usuarios, 500 productos, 5 minutos | SQLite: 12.010 consultas. 0 errores; p95 catálogo 1.365s y solicitudes 0.406s; 20 usuarios. 500 ofertas. 300s. PostgreSQL pendiente de CI. |
| RNF03 | hash salado, rol/propiedad | Argon2 y pruebas de permisos; no auditoría integral |
| RNF04 | 4 de 5 por rol sin ayuda, botones 44px | CSS mínimo 44px para botones; sesiones pendientes |
| RNF05 | etiquetas, foco, teclado, estados con texto | HTML/CSS y foco en diálogo/Escape verificados; auditoría integral pendiente |
| RNF06 | solicitud única y fallo sin éxito | idempotencia, cambios de versión y 20 confirmaciones/20 respuestas simultáneas probados; fallo transaccional pendiente |
| RNF07 | Chrome y Firefox estables | Chromium mediante puente, Firefox pendiente |
| RNF08 | repo, config ejemplo, pruebas | Paquetes y pruebas listos; crear repositorio y PR pendientes |

## Reglas y modelo
Usuario 1:N producto; usuario 1:N sesión; producto 1:N solicitud; solicitud N:1 consumidor y N:1 productor. RN01–RN07 se conservan: solo dueño modifica, precio/cantidad positivos, disponibilidad, transición única, instantánea de precio/nombre/unidad, retiro lógico, WhatsApp sin cambio de estado. No se implementa carrito, pago, logística, calificaciones, comisiones ni geolocalización automática.

## User Flow actualizado
Consumidor: Inicio → Catálogo → filtros → Detalle → ¿sesión consumidor? no: Login contextual/Registro → recuperar producto → Solicitar → Resumen → confirmar → API valida producto y versión → Pendiente/referencia → Mis solicitudes → consultar respuesta → WhatsApp opcional. Si versión cambia: revisar detalle/resumen actualizado; si falla: error y reintento con misma clave.
Productor: Inicio → Registro/Login → Panel → Publicar (foto, datos y validaciones) → Mis productos → editar o confirmar retiro → Solicitudes recibidas → pendiente → confirmar decisión → Aceptada/Rechazada definitiva → contacto opcional. Si no existen datos, se explica cómo comenzar.

## Customer Journey Map actualizado (hipótesis de experiencia)
| Rol | Etapa | Acción y contacto | Fricción prevista | Solución implementada |
|---|---|---|---|---|
| Productor | Descubrir | Inicio | No conocer beneficio | mensaje y entrada por rol |
| Productor | Acceder | Registro/login | Campos confusos | etiquetas, rol, errores |
| Productor | Publicar | Panel/formulario | acción poco visible (H01) | CTA destacado, foto y unidad |
| Productor | Responder | Bandeja | incertidumbre estado | etiquetas, confirmación definitiva |
| Productor | Coordinar | Solicitud/WhatsApp | confundir respuesta con venta | aviso y referencia |
| Consumidor | Explorar | Catálogo | desplazamiento (E01) | municipio y búsqueda combinada |
| Consumidor | Comparar | Detalle | calidad/disponibilidad (E02–03) | foto y descripción declarada, precio/unidad |
| Consumidor | Solicitar | Login/Resumen | perder contexto o duplicar | retorno contextual, resumen e idempotencia |
| Consumidor | Seguir | Mis solicitudes | incertidumbre | estado persistente y fecha |
| Consumidor | Coordinar | WhatsApp | confundir aceptación y pago | aclaración y mensaje opcional |

Las expectativas y emociones siguen siendo hipótesis, no se inventaron sesiones ni citas.

## Backlog y retrospectiva técnica
| Incremento | HU | Evidencia | Estado |
|---|---|---|---|
| 1 Acceso y consulta | HU02/03/04/06/07 | API y UI catálogo, acceso | implementado, revisión equipo pendiente |
| 2 Oferta | HU01/05 | publicación, edición, retiro | implementado y probado |
| 3 Solicitudes | HU08/09/10/11 | flujo y estados | núcleo probado; contacto externo real pendiente |
| 4 Validación | RNF01–08 | evidencia API/UI, protocolo | parcialmente verificado |
| 5 Integración | RNF08 | PR reales, PostgreSQL, video con usuarios | pendiente equipo |

Revisión técnica de esta implementación: se detectó que React 16.0 no reconoce Fragment, se reemplazó por un contenedor con display:contents y se repitió el flujo. Se ajustaron recortes de fotografías para evitar texto de la maqueta. Se aisló el impedimento de navegación directa del navegador mediante un puente de pruebas a la API HTTP local. Lo que funcionó: integración y autorización. Lo que debe mejorar: actualizar React, repetir validación en PostgreSQL y Firefox, ejecutar sesiones reales y revisar accesibilidad. Véase HALLAZGOS_TECNICOS.md. Esta no es una retrospectiva de una reunión Scrum del equipo; registrar acuerdos, participantes y PR de la retrospectiva real al efectuarla.
