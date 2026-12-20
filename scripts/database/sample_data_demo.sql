-- Demo data: a realistic working environment in every organization.
--
-- Run after sample_data.sql and sample_data_bulk.sql (the people come from the latter).
-- Idempotent: a project is only created if its key is free in the organization, and
-- everything else is generated only for the projects created by this run, so running it
-- again inserts nothing new.
--
-- For EVERY organization in core.organizations it creates:
-- - 20 projects themed after the organization's business (see demo_catalog), created
--   up to 200 days ago by one of its admins, with the default workflow of the API
--   (Por hacer / En curso / En revisión / Hecho, every status reachable from every other).
-- - 8 to 12 project members per project (admin / member / viewer).
-- - 24 to 40 work items per project: 2-3 epics, tasks and bugs (most of them inside an epic)
--   and subtasks. Older projects have more finished work, recent ones are mostly pending.
--   Every item gets priority, estimate, due date and an assignee when it is under way.
-- - Bug details (severity, steps, environment) and, for closed bugs, their resolution:
--   those are what the bug-resolution proposals use as references.
-- - History (created + status changes), logged time, and comments on items and projects.
-- - 3 to 5 teams with 4 to 8 members each.
--
-- Dates are relative to now, so the dashboards and the time report always have data.
-- Reproducible: the random generator is seeded, so the same database gives the same data.
-- The rag worker (python -m app.worker) indexes all of this on its next run: that embeds
-- thousands of fragments with Gemini, so start it only when you want it.

BEGIN;

SELECT setseed(0.31415);

-- ---------------------------------------------------------------------------------------
-- Catalog
-- ---------------------------------------------------------------------------------------

-- The business of each organization decides its projects and the vocabulary of its tasks.
CREATE TEMP TABLE demo_theme (domain text PRIMARY KEY, theme int NOT NULL) ON COMMIT DROP;
INSERT INTO demo_theme VALUES
    ('acmesoftware.io', 1), ('fintechnexus.com', 2), ('cyberpulse.health', 3),
    ('nimbuscloud.io', 4), ('verdelogistics.com', 5), ('helixbiotech.com', 6),
    ('orbitalmedia.net', 7), ('atlasretail.co', 8), ('quantumedu.org', 9),
    ('northwindenergy.com', 10);

CREATE TEMP TABLE demo_catalog (theme int NOT NULL, key text NOT NULL, name text NOT NULL) ON COMMIT DROP;
INSERT INTO demo_catalog VALUES
    -- 1. Software (SaaS)
    (1, 'PORT', 'Portal de clientes'), (1, 'API', 'API pública v2'), (1, 'MOB', 'App móvil iOS y Android'),
    (1, 'BILL', 'Facturación y suscripciones'), (1, 'SSO', 'Single Sign-On corporativo'),
    (1, 'ANLT', 'Analítica de producto'), (1, 'DOCS', 'Centro de documentación'),
    (1, 'INFR', 'Infraestructura como código'), (1, 'QA', 'Plataforma de pruebas automáticas'),
    (1, 'MKT', 'Automatización de marketing'), (1, 'ONB', 'Onboarding de nuevos clientes'),
    (1, 'NOTI', 'Servicio de notificaciones'), (1, 'SRCH', 'Buscador global'),
    (1, 'ADMN', 'Panel de administración'), (1, 'MIG', 'Migración a microservicios'),
    (1, 'SEC', 'Auditoría de seguridad'), (1, 'I18N', 'Internacionalización'),
    (1, 'PERF', 'Optimización de rendimiento'), (1, 'INTG', 'Marketplace de integraciones'),
    (1, 'DSGN', 'Sistema de diseño'),
    -- 2. Fintech
    (2, 'CARD', 'Emisión de tarjetas virtuales'), (2, 'KYC', 'Verificación de identidad KYC'),
    (2, 'LEND', 'Motor de préstamos'), (2, 'RISK', 'Scoring de riesgo crediticio'),
    (2, 'FRAUD', 'Detección de fraude'), (2, 'WALL', 'Monedero digital'),
    (2, 'TRNS', 'Transferencias instantáneas'), (2, 'OPEN', 'Open Banking API'),
    (2, 'AML', 'Cumplimiento antiblanqueo'), (2, 'REPT', 'Informes regulatorios'),
    (2, 'MOBI', 'Banca móvil'), (2, 'INVS', 'Plataforma de inversión'),
    (2, 'RECO', 'Conciliación contable'), (2, 'CHRG', 'Gestión de comisiones'),
    (2, 'SUPP', 'Centro de atención al cliente'), (2, 'FX', 'Cambio de divisas'),
    (2, 'BNPL', 'Compra ahora, paga después'), (2, 'DASH', 'Panel de tesorería'),
    (2, 'SCA', 'Autenticación reforzada'), (2, 'DATA', 'Data warehouse financiero'),
    -- 3. Salud digital
    (3, 'EHR', 'Historia clínica electrónica'), (3, 'TELE', 'Telemedicina'),
    (3, 'APPT', 'Gestión de citas'), (3, 'LAB', 'Integración con laboratorios'),
    (3, 'PHAR', 'Receta electrónica'), (3, 'WEAR', 'Monitorización con wearables'),
    (3, 'PTNT', 'Portal del paciente'), (3, 'IMG', 'Visor de imagen médica'),
    (3, 'BILL', 'Facturación a aseguradoras'), (3, 'TRIA', 'Triaje con IA'),
    (3, 'INVT', 'Inventario hospitalario'), (3, 'STAF', 'Planificación de turnos'),
    (3, 'HL7', 'Interoperabilidad HL7 FHIR'), (3, 'PRIV', 'Privacidad y RGPD sanitario'),
    (3, 'ALRT', 'Alertas clínicas'), (3, 'REHA', 'Seguimiento de rehabilitación'),
    (3, 'CHAT', 'Chat con el médico'), (3, 'RSCH', 'Registro de ensayos clínicos'),
    (3, 'KIOS', 'Quioscos de admisión'), (3, 'STAT', 'Cuadro de mando de salud'),
    -- 4. Cloud
    (4, 'K8S', 'Plataforma Kubernetes gestionada'), (4, 'OBS', 'Observabilidad unificada'),
    (4, 'BKUP', 'Backups y recuperación ante desastres'), (4, 'IAM', 'Gestión de identidades y accesos'),
    (4, 'NET', 'Red privada virtual'), (4, 'CDN', 'Red de distribución de contenidos'),
    (4, 'DBAAS', 'Bases de datos como servicio'), (4, 'CICD', 'Pipelines de CI/CD'),
    (4, 'COST', 'Optimización de costes cloud'), (4, 'SERV', 'Funciones serverless'),
    (4, 'STOR', 'Almacenamiento de objetos'), (4, 'LOGS', 'Centralización de logs'),
    (4, 'CONS', 'Consola de cliente'), (4, 'BILL', 'Facturación por consumo'),
    (4, 'SLA', 'Panel de SLA y estado'), (4, 'CHAOS', 'Ingeniería del caos'),
    (4, 'EDGE', 'Computación en el borde'), (4, 'MIGR', 'Herramienta de migración'),
    (4, 'GOV', 'Gobierno y cumplimiento'), (4, 'TERR', 'Módulos Terraform'),
    -- 5. Logística
    (5, 'ROUT', 'Optimización de rutas'), (5, 'WMS', 'Sistema de gestión de almacén'),
    (5, 'TRCK', 'Seguimiento de envíos en tiempo real'), (5, 'FLEE', 'Gestión de flota'),
    (5, 'LAST', 'Última milla'), (5, 'CUST', 'Aduanas y documentación'),
    (5, 'PROV', 'Portal de proveedores'), (5, 'FRIO', 'Cadena de frío'),
    (5, 'COST', 'Cálculo de costes de transporte'), (5, 'PICK', 'Picking asistido'),
    (5, 'RETN', 'Logística inversa'), (5, 'PORT', 'Portal de clientes'),
    (5, 'SENS', 'Sensores IoT en camiones'), (5, 'PLAN', 'Planificación de demanda'),
    (5, 'MAIN', 'Mantenimiento predictivo'), (5, 'GREE', 'Huella de carbono'),
    (5, 'PODS', 'Prueba de entrega digital'), (5, 'DOCK', 'Gestión de muelles'),
    (5, 'ERPI', 'Integración con ERP'), (5, 'KPIS', 'Cuadro de mando operativo'),
    -- 6. Biotecnología
    (6, 'LIMS', 'Sistema de gestión de laboratorio'), (6, 'GENO', 'Pipeline de genómica'),
    (6, 'TRIA', 'Gestión de ensayos clínicos'), (6, 'SAMP', 'Trazabilidad de muestras'),
    (6, 'ELN', 'Cuaderno de laboratorio electrónico'), (6, 'QMS', 'Sistema de calidad'),
    (6, 'PROT', 'Análisis de proteómica'), (6, 'INVN', 'Inventario de reactivos'),
    (6, 'REGU', 'Documentación regulatoria'), (6, 'BIOI', 'Plataforma de bioinformática'),
    (6, 'DRUG', 'Cribado de compuestos'), (6, 'IMGA', 'Análisis de imagen celular'),
    (6, 'EQUI', 'Gestión de equipos'), (6, 'PATH', 'Pathways y visualización'),
    (6, 'DATA', 'Lago de datos científicos'), (6, 'CSTM', 'Portal de colaboradores'),
    (6, 'SAFE', 'Farmacovigilancia'), (6, 'AUTO', 'Automatización de robots de pipeteo'),
    (6, 'STAB', 'Estudios de estabilidad'), (6, 'PUBL', 'Gestor de publicaciones'),
    -- 7. Medios
    (7, 'CMS', 'Gestor de contenidos editorial'), (7, 'VOD', 'Plataforma de vídeo bajo demanda'),
    (7, 'LIVE', 'Emisión en directo'), (7, 'ADS', 'Servidor de publicidad'),
    (7, 'PODC', 'Plataforma de pódcast'), (7, 'SUBS', 'Suscripciones y paywall'),
    (7, 'SOCI', 'Publicación en redes sociales'), (7, 'ANLY', 'Analítica de audiencias'),
    (7, 'REC', 'Recomendador de contenidos'), (7, 'TRNS', 'Transcodificación de vídeo'),
    (7, 'ARCH', 'Archivo digital'), (7, 'APPS', 'Apps de televisión conectada'),
    (7, 'NEWS', 'Newsletter semanal'), (7, 'RGHT', 'Gestión de derechos'),
    (7, 'MOBI', 'Aplicación móvil de noticias'), (7, 'COMM', 'Comunidad y comentarios'),
    (7, 'WORK', 'Flujo de producción editorial'), (7, 'SEO', 'Optimización SEO'),
    (7, 'STUD', 'Estudio de grabación virtual'), (7, 'BRND', 'Contenido de marca'),
    -- 8. Retail
    (8, 'ECOM', 'Tienda online'), (8, 'POS', 'Terminal punto de venta'),
    (8, 'INVT', 'Gestión de inventario'), (8, 'LOYL', 'Programa de fidelización'),
    (8, 'PRCE', 'Motor de precios dinámicos'), (8, 'OMNI', 'Experiencia omnicanal'),
    (8, 'SUPL', 'Reposición automática'), (8, 'MARK', 'Marketplace de terceros'),
    (8, 'CRM', 'CRM de clientes'), (8, 'PROM', 'Gestor de promociones'),
    (8, 'CHKT', 'Checkout simplificado'), (8, 'RETN', 'Devoluciones'),
    (8, 'STOR', 'Apps de tienda para empleados'), (8, 'FRCS', 'Previsión de ventas'),
    (8, 'CATL', 'Catálogo de productos'), (8, 'PAYM', 'Medios de pago'),
    (8, 'SHIP', 'Integración con transportistas'), (8, 'ANLY', 'Analítica de ventas'),
    (8, 'GIFT', 'Tarjetas regalo'), (8, 'SCAN', 'Escaneo y pago en tienda'),
    -- 9. Educación
    (9, 'LMS', 'Plataforma de aprendizaje'), (9, 'EXAM', 'Exámenes en línea'),
    (9, 'GRAD', 'Libro de calificaciones'), (9, 'LIVE', 'Aulas virtuales en directo'),
    (9, 'CONT', 'Biblioteca de contenidos'), (9, 'ADPT', 'Aprendizaje adaptativo'),
    (9, 'PLAG', 'Detección de plagio'), (9, 'MOBI', 'Aplicación para estudiantes'),
    (9, 'TUTO', 'Tutorías con IA'), (9, 'ENRL', 'Matriculación y admisiones'),
    (9, 'PARE', 'Portal de familias'), (9, 'CERT', 'Certificados digitales'),
    (9, 'GAME', 'Gamificación'), (9, 'ANLY', 'Analítica del aprendizaje'),
    (9, 'SCHD', 'Planificación de horarios'), (9, 'LABS', 'Laboratorios virtuales'),
    (9, 'FEED', 'Evaluación y feedback'), (9, 'ACCE', 'Accesibilidad'),
    (9, 'MOOC', 'Cursos abiertos masivos'), (9, 'INTG', 'Integraciones LTI'),
    -- 10. Energía
    (10, 'SCAD', 'Telemetría de plantas solares'), (10, 'GRID', 'Gestión de red eléctrica'),
    (10, 'FORE', 'Previsión de generación'), (10, 'BILL', 'Facturación de consumo'),
    (10, 'SMAR', 'Contadores inteligentes'), (10, 'WIND', 'Monitorización de parques eólicos'),
    (10, 'TRAD', 'Plataforma de trading de energía'), (10, 'MAIN', 'Mantenimiento de activos'),
    (10, 'CUST', 'Portal de clientes'), (10, 'EVCH', 'Red de carga de vehículos eléctricos'),
    (10, 'STOR', 'Gestión de baterías'), (10, 'CO2', 'Certificados de energía renovable'),
    (10, 'DEMD', 'Respuesta a la demanda'), (10, 'OUTG', 'Gestión de incidencias de suministro'),
    (10, 'REGU', 'Informes al regulador'), (10, 'FIEL', 'App de técnicos de campo'),
    (10, 'DRON', 'Inspección con drones'), (10, 'ESG', 'Informes de sostenibilidad'),
    (10, 'SIMU', 'Simulador de mercado'), (10, 'DATA', 'Plataforma de datos energéticos');

-- What the work items are about: generic (theme 0) plus the vocabulary of each business.
CREATE TEMP TABLE demo_object (theme int NOT NULL, obj text NOT NULL) ON COMMIT DROP;
INSERT INTO demo_object VALUES
    (0, 'inicio de sesión'), (0, 'registro de usuarios'), (0, 'recuperación de contraseña'),
    (0, 'perfil de usuario'), (0, 'panel de control'), (0, 'listado de resultados'),
    (0, 'buscador'), (0, 'filtros avanzados'), (0, 'exportación a CSV'), (0, 'importación masiva'),
    (0, 'notificaciones por correo'), (0, 'notificaciones push'), (0, 'permisos y roles'),
    (0, 'auditoría de cambios'), (0, 'informes mensuales'), (0, 'gráficos de evolución'),
    (0, 'configuración de la cuenta'), (0, 'gestión de equipos'), (0, 'calendario'),
    (0, 'subida de archivos'), (0, 'vista previa de documentos'), (0, 'integración con Slack'),
    (0, 'webhooks'), (0, 'API de consulta'), (0, 'caché de consultas'), (0, 'paginación'),
    (0, 'modo oscuro'), (0, 'versión móvil'), (0, 'accesibilidad del formulario'),
    (0, 'mensajes de error'), (0, 'traducciones'), (0, 'copias de seguridad'),
    (0, 'límites de uso'), (0, 'facturas en PDF'), (0, 'historial de actividad'),
    (0, 'cola de tareas'), (0, 'sincronización offline'), (0, 'tiempos de carga'),
    (0, 'onboarding guiado'), (0, 'ayuda contextual'),
    (1, 'planes y precios'), (1, 'gestión de licencias'), (1, 'portal de facturación'),
    (1, 'cuotas de API'), (1, 'claves de acceso'), (1, 'entornos de pruebas'),
    (1, 'changelog público'), (1, 'feature flags'), (1, 'encuestas NPS'), (1, 'plantillas de correo'),
    (2, 'alta de cuentas'), (2, 'límites de transferencia'), (2, 'conciliación bancaria'),
    (2, 'extracto de movimientos'), (2, 'validación de IBAN'), (2, 'alertas de fraude'),
    (2, 'tarjeta virtual'), (2, 'disputas de pagos'), (2, 'cumplimiento PSD2'), (2, 'scoring del cliente'),
    (3, 'ficha del paciente'), (3, 'agenda de consultas'), (3, 'recetas electrónicas'),
    (3, 'resultados de laboratorio'), (3, 'consentimiento informado'), (3, 'historial clínico'),
    (3, 'alertas de constantes'), (3, 'videollamada médica'), (3, 'informe de alta'), (3, 'mapa de camas'),
    (4, 'clústeres gestionados'), (4, 'balanceador de carga'), (4, 'políticas de red'),
    (4, 'cuotas de recursos'), (4, 'métricas de uso'), (4, 'escalado automático'),
    (4, 'imágenes de contenedor'), (4, 'secretos cifrados'), (4, 'regiones y zonas'),
    (4, 'alertas de disponibilidad'),
    (5, 'rutas de reparto'), (5, 'órdenes de transporte'), (5, 'ubicaciones de almacén'),
    (5, 'albaranes'), (5, 'seguimiento GPS'), (5, 'ventanas de entrega'),
    (5, 'incidencias de entrega'), (5, 'tarifas de transportista'), (5, 'asignación de conductores'),
    (5, 'inventario en tránsito'),
    (6, 'registro de muestras'), (6, 'protocolos de ensayo'), (6, 'resultados de secuenciación'),
    (6, 'lotes de reactivos'), (6, 'cadena de custodia'), (6, 'informes de calidad'),
    (6, 'calibración de equipos'), (6, 'trazabilidad de lotes'), (6, 'análisis estadístico'),
    (6, 'firmas electrónicas'),
    (7, 'parrilla de contenidos'), (7, 'flujo de aprobación'), (7, 'biblioteca multimedia'),
    (7, 'metadatos de vídeo'), (7, 'calendario editorial'), (7, 'píxeles de seguimiento'),
    (7, 'campañas publicitarias'), (7, 'listas de reproducción'), (7, 'derechos de emisión'),
    (7, 'comentarios moderados'),
    (8, 'carrito de compra'), (8, 'catálogo de productos'), (8, 'stock por tienda'),
    (8, 'precios y ofertas'), (8, 'cupones de descuento'), (8, 'devoluciones'),
    (8, 'tickets de venta'), (8, 'puntos de fidelidad'), (8, 'envíos a domicilio'),
    (8, 'reservas en tienda'),
    (9, 'aulas virtuales'), (9, 'entregas de tareas'), (9, 'calificaciones'),
    (9, 'calendario académico'), (9, 'banco de preguntas'), (9, 'rúbricas de evaluación'),
    (9, 'matrícula de alumnos'), (9, 'foros de debate'), (9, 'certificados de curso'),
    (9, 'progreso del estudiante'),
    (10, 'lecturas de contadores'), (10, 'curvas de carga'), (10, 'previsión de producción'),
    (10, 'órdenes de mantenimiento'), (10, 'alarmas de planta'), (10, 'contratos de suministro'),
    (10, 'puntos de recarga'), (10, 'balance energético'), (10, 'inspecciones de campo'),
    (10, 'tarifas horarias');

-- Text templates. %s is replaced with an object of demo_object.
CREATE TEMP TABLE demo_template (kind text NOT NULL, tpl text NOT NULL) ON COMMIT DROP;
INSERT INTO demo_template VALUES
    ('epic', 'Módulo de %s'), ('epic', 'Mejoras de %s'), ('epic', 'Nueva versión de %s'),
    ('epic', 'Rediseño de %s'), ('epic', 'Fase 1: %s'), ('epic', 'Plataforma de %s'),
    ('task', 'Implementar %s'), ('task', 'Diseñar la pantalla de %s'),
    ('task', 'Definir el modelo de datos de %s'), ('task', 'Añadir tests de %s'),
    ('task', 'Optimizar el rendimiento de %s'), ('task', 'Documentar %s'),
    ('task', 'Revisar permisos en %s'), ('task', 'Migrar %s al nuevo modelo'),
    ('task', 'Integrar %s con el servicio de notificaciones'), ('task', 'Refactorizar %s'),
    ('task', 'Crear el endpoint de %s'), ('task', 'Validar los datos de %s'),
    ('task', 'Preparar la demo de %s'), ('task', 'Analizar requisitos de %s'),
    ('task', 'Mejorar la usabilidad de %s'), ('task', 'Automatizar %s'),
    ('task', 'Configurar la monitorización de %s'), ('task', 'Añadir trazas de auditoría a %s'),
    ('task', 'Revisar el diseño de %s con negocio'), ('task', 'Estimar el alcance de %s'),
    ('task', 'Escribir la guía de usuario de %s'), ('task', 'Cubrir casos límite de %s'),
    ('task', 'Actualizar dependencias de %s'), ('task', 'Preparar el despliegue de %s'),
    ('task', 'Medir la adopción de %s'), ('task', 'Soporte a pruebas de aceptación de %s'),
    ('task', 'Reducir la deuda técnica de %s'), ('task', 'Ajustar los textos de %s'),
    ('task', 'Añadir exportación en %s'), ('task', 'Prototipo de %s'),
    ('bug', 'Error al guardar %s'), ('bug', 'Fallo intermitente en %s'),
    ('bug', '%s muestra datos duplicados'), ('bug', 'Timeout en %s con muchos datos'),
    ('bug', 'Texto cortado en %s en móvil'), ('bug', 'No se actualiza %s tras editar'),
    ('bug', 'Permisos incorrectos en %s'), ('bug', 'Error 500 en %s'),
    ('bug', 'Orden incorrecto en %s'), ('bug', 'Pérdida de datos en %s al cancelar'),
    ('subtask', 'Escribir tests unitarios de %s'), ('subtask', 'Revisión de código de %s'),
    ('subtask', 'Maquetar %s'), ('subtask', 'Conectar %s con la API'),
    ('subtask', 'Actualizar la documentación de %s'), ('subtask', 'Crear migración de base de datos para %s'),
    ('subtask', 'Validar con diseño %s'), ('subtask', 'Pruebas manuales de %s'),
    ('subtask', 'Configurar permisos de %s'), ('subtask', 'Preparar datos de prueba para %s'),
    ('subtask', 'Revisar accesibilidad de %s'), ('subtask', 'Añadir logs a %s'),
    ('subtask', 'Ajustar estilos de %s'), ('subtask', 'Desplegar %s en preproducción'),
    ('description', E'Contexto: la funcionalidad actual no cubre este caso y genera consultas repetidas al equipo de soporte.\n\nCriterios de aceptación:\n- Funciona en las últimas versiones de Chrome, Firefox y Safari.\n- Incluye pruebas automáticas.\n- Queda documentado en la wiki.'),
    ('description', E'Se necesita para la próxima entrega acordada con el cliente.\n\nNotas:\n- Revisar antes con el equipo de diseño.\n- Valorar el impacto en el rendimiento.'),
    ('description', E'Detalle pendiente de afinar en la planificación. De momento:\n- Alcance mínimo: caso principal.\n- Fuera de alcance: migración de datos históricos.'),
    ('description', E'Petición de varios usuarios en las últimas semanas. Hay que decidir si se resuelve de forma puntual o con un cambio más amplio.'),
    ('description', E'Parte del plan trimestral. Dependencias: ninguna bloqueante.\n\nDefinición de hecho: revisado, probado en preproducción y comunicado al equipo de soporte.'),
    ('description', E'Mejora interna para reducir el tiempo de desarrollo y los errores en producción. Medir antes y después.'),
    ('comment', 'Lo reviso hoy y te comento.'),
    ('comment', 'Ya tengo una primera versión en la rama, pendiente de revisión.'),
    ('comment', '¿Podemos acordar el alcance antes de seguir? Creo que se está ampliando.'),
    ('comment', 'He añadido los casos límite que faltaban.'),
    ('comment', 'Bloqueado a la espera de la respuesta del equipo de diseño.'),
    ('comment', 'Probado en preproducción, todo correcto.'),
    ('comment', 'He subido la estimación porque hay que tocar también la migración.'),
    ('comment', 'Esto afecta al informe mensual, avisad a finanzas.'),
    ('comment', 'Lo dejo en revisión. Falta actualizar la documentación.'),
    ('comment', 'Reproducido en local, adjunto los pasos en la descripción.'),
    ('comment', 'Gracias, queda resuelto con el último despliegue.'),
    ('comment', 'Propongo dividirlo en dos tareas para entregar antes la parte visible.'),
    ('comment', 'Pendiente de validar con el cliente en la reunión del jueves.'),
    ('comment', 'He pedido acceso a los datos de producción para poder verificarlo.'),
    ('comment', 'Buen trabajo, solo un comentario menor en la revisión de código.'),
    ('comment', '¿Alguien más ha visto este comportamiento? Me pasa de forma intermitente.'),
    ('comment', 'Actualizo el estado: terminado el desarrollo, falta QA.'),
    ('comment', 'Ojo con el rendimiento: con muchos registros tarda varios segundos.'),
    ('comment', 'Lo priorizamos para el próximo sprint.'),
    ('comment', 'Añado captura de pantalla con el problema.'),
    ('comment', 'Revisado con seguridad, no hay objeciones.'),
    ('comment', 'Cerrado por mi parte, que alguien confirme en producción.'),
    ('project_comment', 'Objetivo de este trimestre: cerrar la primera versión y empezar las pruebas con clientes piloto.'),
    ('project_comment', 'Reunión de seguimiento el viernes a las 10:00. Traed el estado de vuestras tareas.'),
    ('project_comment', 'Recordad actualizar las estimaciones antes de la planificación del sprint.'),
    ('project_comment', 'Hemos acordado congelar el alcance hasta la siguiente entrega.'),
    ('project_comment', 'El cliente ha pedido priorizar los informes; reordeno el backlog.'),
    ('project_comment', 'Riesgo: dependemos de un proveedor externo para la integración. Seguimiento semanal.'),
    ('project_comment', 'Retrospectiva: mejorar la revisión de código y reducir los tiempos de despliegue.'),
    ('project_comment', 'Documentación de arquitectura actualizada en el repositorio.'),
    ('project_description', 'Proyecto «%s» de %s. Seguimiento de requisitos, desarrollo y puesta en marcha.'),
    ('project_description', '«%s»: iniciativa prioritaria de %s para este año.'),
    ('project_description', 'Trabajo continuo sobre «%s». Responsable: equipo de producto de %s.'),
    ('project_description', 'Evolución y mantenimiento de «%s» en %s, con entregas quincenales.'),
    ('steps', E'1. Iniciar sesión con un usuario estándar\n2. Abrir la sección afectada\n3. Realizar la acción descrita\n\nEsperado: la operación se completa.\nActual: aparece un error y no se guarda.'),
    ('steps', E'1. Abrir la pantalla con más de 500 registros\n2. Aplicar un filtro y ordenar por fecha\n\nEsperado: el listado carga en menos de 2 s.\nActual: la página se queda cargando.'),
    ('steps', E'1. Editar un registro y cambiar dos campos\n2. Guardar y volver al listado\n\nEsperado: el listado muestra los cambios.\nActual: se ven los valores antiguos hasta recargar.'),
    ('steps', E'1. Entrar con un usuario con rol de solo lectura\n2. Intentar abrir la opción de edición\n\nEsperado: acceso denegado.\nActual: se permite editar.'),
    ('steps', E'1. Cambiar el idioma a inglés\n2. Abrir el formulario de alta\n\nEsperado: etiquetas traducidas.\nActual: algunas etiquetas salen cortadas.'),
    ('steps', E'1. Pulsar dos veces seguidas en Guardar\n\nEsperado: se crea un único registro.\nActual: se crean dos registros.'),
    ('environment', 'Chrome 131 / Windows 11'), ('environment', 'Safari 18 / macOS 15'),
    ('environment', 'Firefox 133 / Ubuntu 24.04'), ('environment', 'Android 15 / Pixel 8'),
    ('environment', 'iOS 18 / iPhone 15'), ('environment', 'Producción (eu-west-1)'),
    ('root_cause', 'Condición de carrera al guardar dos veces seguidas.'),
    ('root_cause', 'Falta una validación en el servidor para valores nulos.'),
    ('root_cause', 'Consulta sin índice que agotaba el tiempo con muchos registros.'),
    ('root_cause', 'Zona horaria mal aplicada al convertir fechas.'),
    ('root_cause', 'Caché obsoleta tras actualizar el registro.'),
    ('root_cause', 'Permiso comprobado en el cliente pero no en la API.'),
    ('root_cause', 'Codificación incorrecta de caracteres especiales.'),
    ('root_cause', 'Desbordamiento al calcular totales con decimales.'),
    ('summary', 'Se añadió la validación y una prueba de regresión.'),
    ('summary', 'Se creó un índice y se paginó la consulta.'),
    ('summary', 'Se normalizan las fechas a UTC antes de guardarlas.'),
    ('summary', 'Se invalida la caché al editar y se añade una prueba.'),
    ('summary', 'Se movió la comprobación de permisos al servidor.'),
    ('summary', 'Se corrigió la codificación y se cubrió con tests.'),
    ('summary', 'Se usan tipos decimales para los cálculos.'),
    ('summary', 'Se serializan las escrituras con un bloqueo optimista.');

-- ---------------------------------------------------------------------------------------
-- People: who works in each organization
-- ---------------------------------------------------------------------------------------

CREATE TEMP TABLE demo_org ON COMMIT DROP AS
SELECT o.organization_id, o.name, coalesce(t.theme, 1) AS theme
FROM core.organizations o
LEFT JOIN demo_theme t ON t.domain = o.domain;

CREATE TEMP TABLE demo_member ON COMMIT DROP AS
SELECT m.organization_id, m.user_id, m.role
FROM core.memberships m
JOIN core.users u ON u.user_id = m.user_id
WHERE NOT u.disabled AND NOT u.is_superadmin;
CREATE INDEX ON demo_member (organization_id);

-- ---------------------------------------------------------------------------------------
-- Projects
-- ---------------------------------------------------------------------------------------

-- random() must be in the select list to be drawn once per row (inside a LATERAL subquery
-- that does not use the outer row it would be drawn only once).
CREATE TEMP TABLE demo_project_seed ON COMMIT DROP AS
SELECT o.organization_id, o.name AS organization_name, o.theme, c.key, c.name,
    CURRENT_TIMESTAMP - random() * INTERVAL '200 days' AS created_at,
    creator.user_id AS created_by
FROM demo_org o
JOIN demo_catalog c ON c.theme = o.theme
CROSS JOIN LATERAL (
    SELECT m.user_id FROM demo_member m
    WHERE m.organization_id = o.organization_id AND m.role = 'admin'
    ORDER BY random() + length(c.key) * 0 LIMIT 1
) creator;

CREATE TEMP TABLE demo_project ON COMMIT DROP AS
WITH inserted AS (
    INSERT INTO core.projects (organization_id, key, name, description, created_by, updated_by, created_at, updated_at)
    SELECT s.organization_id, s.key, s.name,
        format(
            (SELECT tpl FROM demo_template WHERE kind = 'project_description' ORDER BY random() + length(s.key) * 0 LIMIT 1),
            s.name, s.organization_name),
        s.created_by, s.created_by, s.created_at, s.created_at
    FROM demo_project_seed s
    ON CONFLICT DO NOTHING
    RETURNING project_id, organization_id, key, created_by, created_at
)
SELECT i.project_id, i.organization_id, i.key, i.created_by, i.created_at, s.theme,
    -- Older projects are further along
    least(1.0, greatest(0.0,
        extract(epoch FROM CURRENT_TIMESTAMP - i.created_at) / 86400 / 200 + (random() - 0.5) * 0.3)) AS maturity,
    24 + floor(random() * 17)::int AS n_items,
    2 + floor(random() * 2)::int AS n_epics,
    8 + floor(random() * 5)::int AS team_size
FROM inserted i
JOIN demo_project_seed s ON s.organization_id = i.organization_id AND s.key = i.key;
CREATE INDEX ON demo_project (project_id);

-- Default workflow of the API
CREATE TEMP TABLE demo_status ON COMMIT DROP AS
WITH inserted AS (
    INSERT INTO core.workflow_statuses (organization_id, project_id, name, category, position, is_initial)
    SELECT p.organization_id, p.project_id, s.name, s.category, s.position, s.position = 0
    FROM demo_project p
    CROSS JOIN (VALUES ('Por hacer', 'todo', 0), ('En curso', 'in_progress', 1),
                       ('En revisión', 'in_progress', 2), ('Hecho', 'done', 3)) AS s (name, category, position)
    RETURNING status_id, project_id, name, category, position
)
SELECT * FROM inserted;
CREATE INDEX ON demo_status (project_id, position);

INSERT INTO core.workflow_transitions (organization_id, project_id, from_status_id, to_status_id)
SELECT p.organization_id, p.project_id, a.status_id, b.status_id
FROM demo_project p
JOIN demo_status a ON a.project_id = p.project_id
JOIN demo_status b ON b.project_id = p.project_id AND b.status_id <> a.status_id;

-- Project members: the creator manages the project, a second admin sometimes, one viewer
CREATE TEMP TABLE demo_pm ON COMMIT DROP AS
WITH ranked AS (
    SELECT p.project_id, p.organization_id, p.team_size, p.created_by, m.user_id,
        row_number() OVER (
            PARTITION BY p.project_id ORDER BY (m.user_id = p.created_by) DESC, random()
        ) AS rn
    FROM demo_project p
    JOIN demo_member m ON m.organization_id = p.organization_id
), inserted AS (
    INSERT INTO core.project_members (project_id, user_id, organization_id, role, added_by, created_at, updated_at)
    SELECT r.project_id, r.user_id, r.organization_id,
        CASE
            WHEN r.rn = 1 THEN 'admin'
            WHEN r.rn = 2 AND random() < 0.35 THEN 'admin'
            WHEN r.rn = r.team_size THEN 'viewer'
            ELSE 'member'
        END,
        r.created_by, p.created_at, p.created_at
    FROM ranked r
    JOIN demo_project p ON p.project_id = r.project_id
    WHERE r.rn <= r.team_size
    RETURNING project_id, user_id, role
)
SELECT * FROM inserted;
CREATE INDEX ON demo_pm (project_id);

-- ---------------------------------------------------------------------------------------
-- Work items: plan first, then insert epics, tasks/bugs and subtasks (parents first)
-- ---------------------------------------------------------------------------------------

-- One row per work item, with its dice rolls (in the select list: one draw per row)
CREATE TEMP TABLE demo_roll ON COMMIT DROP AS
SELECT p.project_id, p.organization_id, p.theme, p.created_at AS project_created, p.maturity,
    p.n_items, p.n_epics, g.number,
    random() AS type_roll, random() AS status_roll, random() AS progress_roll,
    random() AS priority_roll, random() AS assign_roll, random() AS epic_roll,
    random() AS due_roll, random() AS detail_roll
FROM demo_project p
CROSS JOIN LATERAL generate_series(1, p.n_items) AS g (number);

-- Type and progress of every item. rank: 0 Por hacer, 1 En curso, 2 En revisión, 3 Hecho
CREATE TEMP TABLE demo_plan ON COMMIT DROP AS
SELECT r.project_id, r.organization_id, r.theme, r.project_created, r.n_items, r.number,
    CASE
        WHEN r.number <= r.n_epics THEN 'epic'
        WHEN r.number <= r.n_epics + 4 THEN 'task'          -- the first ones are never subtasks
        WHEN r.type_roll < 0.14 THEN 'bug'
        WHEN r.type_roll < 0.36 THEN 'subtask'
        ELSE 'task'
    END AS type,
    CASE
        WHEN r.number <= r.n_epics THEN
            CASE WHEN r.maturity + (r.status_roll - 0.5) * 0.3 > 0.8 THEN 3
                 WHEN r.maturity + (r.status_roll - 0.5) * 0.3 > 0.25 THEN 1
                 ELSE 0 END
        ELSE
            CASE
                WHEN r.status_roll < 0.12 + 0.62 * r.maturity THEN 3
                WHEN r.status_roll < 0.12 + 0.62 * r.maturity + (0.50 - 0.40 * r.maturity + 0.15 * r.number / r.n_items) THEN 0
                WHEN r.progress_roll < 0.6 THEN 1
                ELSE 2
            END
    END AS rank,
    r.priority_roll, r.assign_roll, r.epic_roll, r.due_roll, r.detail_roll
FROM demo_roll r;
CREATE INDEX ON demo_plan (project_id, number);

-- Everything an item needs, resolved: title, people, dates
CREATE TEMP TABLE demo_task ON COMMIT DROP AS
SELECT d.project_id, d.organization_id, d.number, d.type, d.rank, d.theme,
    d.title, d.description,
    d.priority, d.estimate_minutes, d.due_date,
    d.creator_id,
    CASE WHEN d.rank > 0 OR d.assign_roll < 0.4 THEN assignee.user_id END AS assignee_id,
    d.created_at,
    d.created_at + (CURRENT_TIMESTAMP - d.created_at)
        * CASE WHEN d.rank = 0 THEN random() * 0.3 ELSE 0.1 + random() * 0.85 END AS updated_at,
    d.epic_roll, d.detail_roll
FROM (
    SELECT x.*,
        -- Reporter: someone who can write in the project
        creator.user_id AS creator_id
    FROM (
        SELECT pl.*,
            upper(left(titled.title, 1)) || substr(titled.title, 2) AS title,
            CASE WHEN pl.type <> 'subtask' AND pl.detail_roll < 0.6
                THEN (SELECT tpl FROM demo_template WHERE kind = 'description' ORDER BY random() + pl.number * 0 LIMIT 1) END AS description,
            CASE
                WHEN pl.priority_roll < CASE WHEN pl.type = 'bug' THEN 0.05 ELSE 0.18 END THEN 'low'
                WHEN pl.priority_roll < CASE WHEN pl.type = 'bug' THEN 0.40 ELSE 0.70 END THEN 'medium'
                WHEN pl.priority_roll < CASE WHEN pl.type = 'bug' THEN 0.80 ELSE 0.93 END THEN 'high'
                ELSE 'urgent'
            END AS priority,
            CASE WHEN pl.type IN ('task', 'bug')
                THEN (ARRAY[60, 120, 180, 240, 360, 480, 720, 960, 1440])[1 + floor(random() * 9)::int] END AS estimate_minutes,
            CASE WHEN pl.type <> 'epic' AND pl.rank < 3 AND pl.due_roll < 0.4
                THEN CURRENT_DATE + (floor(random() * 70) - 10)::int END AS due_date,
            pl.project_created + (CURRENT_TIMESTAMP - pl.project_created)
                * (0.02 + 0.88 * pl.number::numeric / pl.n_items) AS created_at
        FROM demo_plan pl
        CROSS JOIN LATERAL (
            SELECT format(t.tpl, o.obj) AS title
            FROM (SELECT tpl FROM demo_template WHERE kind = pl.type ORDER BY random() + pl.number * 0 LIMIT 1) t,
                 (SELECT obj FROM demo_object WHERE theme IN (0, pl.theme) ORDER BY random() + pl.number * 0 LIMIT 1) o
        ) titled
    ) x
    CROSS JOIN LATERAL (
        SELECT pm.user_id FROM demo_pm pm
        WHERE pm.project_id = x.project_id AND pm.role <> 'viewer'
        ORDER BY random() + x.number * 0 LIMIT 1
    ) creator
) d
LEFT JOIN LATERAL (
    SELECT pm.user_id FROM demo_pm pm
    WHERE pm.project_id = d.project_id AND pm.role <> 'viewer'
    ORDER BY random() + d.number * 0 LIMIT 1
) assignee ON true;
CREATE INDEX ON demo_task (project_id, number);

-- 1. Epics
INSERT INTO core.tasks (
    organization_id, project_id, number, type, parent_id, title, description, status_id, priority,
    assignee_id, due_date, created_by, updated_by, created_at, updated_at, estimate_minutes
)
SELECT t.organization_id, t.project_id, t.number, t.type, NULL, t.title, t.description, s.status_id, t.priority,
    t.assignee_id, t.due_date, t.creator_id, coalesce(t.assignee_id, t.creator_id), t.created_at, t.updated_at, t.estimate_minutes
FROM demo_task t
JOIN demo_status s ON s.project_id = t.project_id AND s.position = t.rank
WHERE t.type = 'epic';

-- 2. Tasks and bugs: 85% inside an epic of their project
INSERT INTO core.tasks (
    organization_id, project_id, number, type, parent_id, title, description, status_id, priority,
    assignee_id, due_date, created_by, updated_by, created_at, updated_at, estimate_minutes
)
SELECT t.organization_id, t.project_id, t.number, t.type, epic.task_id, t.title, t.description, s.status_id, t.priority,
    t.assignee_id, t.due_date, t.creator_id, coalesce(t.assignee_id, t.creator_id), t.created_at, t.updated_at, t.estimate_minutes
FROM demo_task t
JOIN demo_status s ON s.project_id = t.project_id AND s.position = t.rank
LEFT JOIN LATERAL (
    SELECT e.task_id FROM core.tasks e
    WHERE t.epic_roll < 0.85 AND e.project_id = t.project_id AND e.type = 'epic'
    ORDER BY random() + t.number * 0 LIMIT 1
) epic ON true
WHERE t.type IN ('task', 'bug');

-- 3. Subtasks: always under an earlier task of the same project
INSERT INTO core.tasks (
    organization_id, project_id, number, type, parent_id, title, description, status_id, priority,
    assignee_id, due_date, created_by, updated_by, created_at, updated_at, estimate_minutes
)
SELECT t.organization_id, t.project_id, t.number, t.type, parent.task_id, t.title, t.description, s.status_id, t.priority,
    t.assignee_id, t.due_date, t.creator_id, coalesce(t.assignee_id, t.creator_id), t.created_at, t.updated_at, t.estimate_minutes
FROM demo_task t
JOIN demo_status s ON s.project_id = t.project_id AND s.position = t.rank
CROSS JOIN LATERAL (
    SELECT p.task_id FROM core.tasks p
    WHERE p.project_id = t.project_id AND p.type = 'task' AND p.number < t.number
    ORDER BY random() + t.number * 0 LIMIT 1
) parent
WHERE t.type = 'subtask';

UPDATE core.projects p
SET task_counter = (SELECT max(number) FROM core.tasks t WHERE t.project_id = p.project_id)
WHERE p.project_id IN (SELECT project_id FROM demo_project);

CREATE TEMP TABLE demo_item ON COMMIT DROP AS
SELECT t.*, k.task_id
FROM demo_task t
JOIN core.tasks k ON k.project_id = t.project_id AND k.number = t.number;
CREATE INDEX ON demo_item (project_id);

-- ---------------------------------------------------------------------------------------
-- Bugs: details and, when closed, how they were resolved
-- ---------------------------------------------------------------------------------------

INSERT INTO core.bug_details (
    task_id, organization_id, severity, steps_to_reproduce, environment, affected_version,
    resolution, root_cause, resolution_summary, fixed_in_version, created_at, updated_at
)
SELECT i.task_id, i.organization_id,
    (ARRAY['blocker', 'critical', 'major', 'major', 'minor', 'minor', 'trivial'])[1 + floor(random() * 7)::int],
    (SELECT tpl FROM demo_template WHERE kind = 'steps' ORDER BY random() + i.number * 0 LIMIT 1),
    (SELECT tpl FROM demo_template WHERE kind = 'environment' ORDER BY random() + i.number * 0 LIMIT 1),
    format('%s.%s.%s', floor(random() * 3), floor(random() * 10), floor(random() * 10)),
    r.resolution,
    CASE WHEN r.resolution = 'fixed'
        THEN (SELECT tpl FROM demo_template WHERE kind = 'root_cause' ORDER BY random() + i.number * 0 LIMIT 1) END,
    CASE WHEN r.resolution = 'fixed'
        THEN (SELECT tpl FROM demo_template WHERE kind = 'summary' ORDER BY random() + i.number * 0 LIMIT 1) END,
    CASE WHEN r.resolution = 'fixed'
        THEN format('%s.%s.%s', floor(random() * 3), 1 + floor(random() * 10), floor(random() * 10)) END,
    i.created_at, i.updated_at
FROM demo_item i
CROSS JOIN LATERAL (
    SELECT CASE
        WHEN i.rank < 3 THEN NULL
        WHEN i.detail_roll < 0.80 THEN 'fixed'
        WHEN i.detail_roll < 0.86 THEN 'duplicate'
        WHEN i.detail_roll < 0.92 THEN 'cannot_reproduce'
        WHEN i.detail_roll < 0.96 THEN 'wont_fix'
        ELSE 'works_as_designed'
    END AS resolution
) r
WHERE i.type = 'bug';

-- ---------------------------------------------------------------------------------------
-- History: creation and every status change on the way to the current status
-- ---------------------------------------------------------------------------------------

INSERT INTO core.task_events (organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT i.organization_id, i.project_id, i.task_id, i.creator_id, 'created',
    jsonb_build_object('type', i.type, 'title', i.title), i.created_at
FROM demo_item i;

INSERT INTO core.task_events (organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT i.organization_id, i.project_id, i.task_id, coalesce(i.assignee_id, i.creator_id), 'field_changed',
    jsonb_build_object(
        'field', 'status',
        'from', jsonb_build_object('status_id', sf.status_id, 'name', sf.name, 'category', sf.category),
        'to', jsonb_build_object('status_id', st.status_id, 'name', st.name, 'category', st.category)
    ),
    i.created_at + (i.updated_at - i.created_at) * step.n / i.rank
FROM demo_item i
CROSS JOIN LATERAL generate_series(1, i.rank) AS step (n)
JOIN demo_status sf ON sf.project_id = i.project_id AND sf.position = step.n - 1
JOIN demo_status st ON st.project_id = i.project_id AND st.position = step.n
WHERE i.rank > 0;

-- ---------------------------------------------------------------------------------------
-- Logged time: whoever works on an item logs hours on it
-- ---------------------------------------------------------------------------------------

INSERT INTO core.time_entries (
    organization_id, project_id, task_id, task_type, user_id, work_date, minutes, comment, created_by, created_at, updated_at
)
SELECT i.organization_id, i.project_id, i.task_id, i.type, i.assignee_id,
    i.created_at::date + floor(random() * (CURRENT_DATE - i.created_at::date + 1))::int,
    (ARRAY[30, 60, 90, 120, 180, 240, 300, 360, 480])[1 + floor(random() * 9)::int],
    CASE WHEN random() < 0.4 THEN (ARRAY['Desarrollo', 'Revisión', 'Pruebas', 'Reunión con negocio', 'Corrección tras revisión', 'Análisis'])[1 + floor(random() * 6)::int] END,
    i.assignee_id, i.updated_at, i.updated_at
FROM demo_item i
CROSS JOIN LATERAL generate_series(
    1,
    CASE i.rank WHEN 1 THEN 1 + floor(random() * 2)::int
                WHEN 2 THEN 2 + floor(random() * 2)::int
                ELSE 2 + floor(random() * 3)::int END
) AS n
WHERE i.type <> 'epic' AND i.rank > 0 AND i.assignee_id IS NOT NULL;

-- ---------------------------------------------------------------------------------------
-- Comments: on about a third of the items, and a couple on every project
-- ---------------------------------------------------------------------------------------

-- One row per comment, with its moment drawn in the select list (once per comment)
CREATE TEMP TABLE demo_comment ON COMMIT DROP AS
SELECT i.organization_id, i.project_id, i.task_id, i.number, n,
    i.created_at + (CURRENT_TIMESTAMP - i.created_at) * random() AS ts
FROM demo_item i
CROSS JOIN LATERAL generate_series(1, 1 + floor(random() * 3)::int) AS n
WHERE i.detail_roll > 0.65;

INSERT INTO core.comments (organization_id, project_id, task_id, author_id, body, created_at, updated_at)
SELECT c.organization_id, c.project_id, c.task_id, author.user_id,
    (SELECT tpl FROM demo_template WHERE kind = 'comment' ORDER BY random() + c.n * 0 + c.number * 0 LIMIT 1),
    c.ts, c.ts
FROM demo_comment c
CROSS JOIN LATERAL (
    SELECT pm.user_id FROM demo_pm pm
    WHERE pm.project_id = c.project_id ORDER BY random() + c.n * 0 + c.number * 0 LIMIT 1
) author;

CREATE TEMP TABLE demo_project_comment ON COMMIT DROP AS
SELECT p.organization_id, p.project_id, p.key, n,
    p.created_at + (CURRENT_TIMESTAMP - p.created_at) * random() AS ts
FROM demo_project p
CROSS JOIN LATERAL generate_series(1, 1 + floor(random() * 2)::int) AS n;

INSERT INTO core.comments (organization_id, project_id, task_id, author_id, body, created_at, updated_at)
SELECT c.organization_id, c.project_id, NULL, author.user_id,
    (SELECT tpl FROM demo_template WHERE kind = 'project_comment' ORDER BY random() + c.n * 0 + length(c.key) * 0 LIMIT 1),
    c.ts, c.ts
FROM demo_project_comment c
CROSS JOIN LATERAL (
    SELECT pm.user_id FROM demo_pm pm
    WHERE pm.project_id = c.project_id AND pm.role = 'admin' ORDER BY random() + c.n * 0 LIMIT 1
) author;

-- ---------------------------------------------------------------------------------------
-- Teams: 3 to 5 per organization, 4 to 8 members each
-- ---------------------------------------------------------------------------------------

CREATE TEMP TABLE demo_team ON COMMIT DROP AS
WITH inserted AS (
    INSERT INTO core.teams (organization_id, name, description, created_by, updated_by)
    SELECT o.organization_id, t.name, t.description, admin.user_id, admin.user_id
    FROM demo_org o
    CROSS JOIN LATERAL (
        SELECT * FROM (VALUES
            ('Backend', 'APIs, base de datos e integraciones'),
            ('Frontend', 'Aplicación web y sistema de diseño'),
            ('Diseño', 'Producto, UX e interfaz'),
            ('QA', 'Pruebas manuales y automáticas'),
            ('Datos', 'Analítica, informes y modelos'),
            ('Operaciones', 'Despliegues, infraestructura y soporte')
        ) AS v (name, description)
        ORDER BY random() + length(o.name) * 0
        LIMIT 3 + floor(random() * 3)::int
    ) t
    CROSS JOIN LATERAL (
        SELECT m.user_id FROM demo_member m
        WHERE m.organization_id = o.organization_id AND m.role = 'admin'
        ORDER BY random() + length(t.name) * 0 LIMIT 1
    ) admin
    ON CONFLICT DO NOTHING
    RETURNING team_id, organization_id, created_by
)
SELECT inserted.*, 4 + floor(random() * 5)::int AS size FROM inserted;

INSERT INTO core.team_members (team_id, user_id, organization_id, added_by)
SELECT ranked.team_id, ranked.user_id, ranked.organization_id, ranked.created_by
FROM (
    SELECT t.team_id, t.organization_id, t.created_by, m.user_id,
        row_number() OVER (PARTITION BY t.team_id ORDER BY random()) AS rn,
        t.size
    FROM demo_team t
    JOIN demo_member m ON m.organization_id = t.organization_id
) ranked
WHERE ranked.rn <= ranked.size
ON CONFLICT DO NOTHING;

COMMIT;
