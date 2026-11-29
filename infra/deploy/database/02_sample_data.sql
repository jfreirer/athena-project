-- ============================================================
-- ATHENA - datos de prueba (02_sample_data.sql)
--
-- Rellena una base de datos recién creada con 01_schema.sql:
--   - 5 organizaciones: áreas tecnológicas de la compañía
--   - 100 usuarios: 99 generados más un superadministrador sin membresías.
--     Cada usuario tiene una organización principal y, en torno a un 40%,
--     una segunda. Los roles de organización (admin, member, contributor) y
--     de proyecto (admin, member, viewer) están mezclados; 3 usuarios
--     están deshabilitados
--   - 4 equipos por organización, con sus miembros
--   - 20 proyectos por organización (100 en total), con sus miembros
--   - entre 120 y 199 elementos de trabajo por proyecto (épicas, tareas, bugs y
--     subtareas), con detalles de bug, historial, tiempo registrado y comentarios
--     repartidos entre los miembros de cada proyecto
--   - rag.app_settings: su fila la crea 01_schema.sql y aquí se asigna al
--     superadministrador; el resto de tablas de rag quedan vacías (los cursores del
--     sondeo también los crea 01_schema.sql)
--
-- Títulos, descripciones, bugs, comentarios y tiempo se generan con los documentos de
-- cada tipo de proyecto (infra/deploy/database/<organización>/), así que los datos
-- de un proyecto son coherentes con su ficha y su runbook.
--
-- Contraseña de todos los usuarios: tfguocjuliofr (correos @athenatfg.dev)
-- Reproducible: la generación aleatoria usa una semilla fija.
-- Requiere la base vacía de datos: ejecutar 01_schema.sql antes. Si ya hay
-- datos, falla por duplicados y no cambia nada (todo va en una transacción).
--
-- Uso:
--   psql "host=<host> dbname=athenadb user=<usuario> sslmode=require" -f 02_sample_data.sql
-- ============================================================

BEGIN;

SELECT setseed(0.42);

-- ---------------------------------------------------------------------------
-- Catálogos de texto (solo para generar datos; no se guardan)
-- ---------------------------------------------------------------------------

CREATE TEMP TABLE text_template (kind text NOT NULL, body text NOT NULL) ON COMMIT DROP;
INSERT INTO text_template (kind, body) VALUES
    ('description', 'Contexto: el comportamiento actual genera consultas repetidas al equipo de soporte.'),
    ('description', 'Se necesita para la próxima entrega acordada con el cliente. Revisar antes con diseño.'),
    ('description', 'Alcance mínimo: el caso principal. Fuera de alcance: la migración de datos históricos.'),
    ('description', 'Petición de varios usuarios en las últimas semanas. Hay que decidir si se resuelve de forma puntual o con un cambio más amplio.'),
    ('description', 'Parte del plan trimestral. Criterio de hecho: probado en preproducción y comunicado al equipo de soporte.'),
    ('description', 'Problema observado por operaciones durante el último cierre de mes; afecta a varios equipos.'),
    ('description', 'Hay que mantener la compatibilidad con la versión anterior de la API durante dos ciclos.'),
    ('description', 'Requisito del cliente piloto: la exportación debe respetar el formato del informe corporativo.'),
    ('description', 'Deuda técnica acumulada: se aprovecha para limpiar el módulo antes de tocarlo.'),
    ('description', 'Pendiente desde la revisión de seguridad del trimestre; prioridad alta para el equipo.'),
    ('description', 'Duplicado parcial de una petición anterior; conviene revisar lo ya entregado.'),
    ('description', 'Medir antes y después con los datos del entorno de preproducción.'),
    ('description', 'Impacta en el tiempo de respuesta del panel de control para usuarios con muchos proyectos.'),
    ('comment', 'Lo reviso hoy y te comento.'),
    ('comment', 'Ya tengo una primera versión en la rama, pendiente de revisión.'),
    ('comment', '¿Podemos acordar el alcance antes de seguir? Creo que se está ampliando.'),
    ('comment', 'He añadido los casos límite que faltaban.'),
    ('comment', 'Bloqueado a la espera de la respuesta del equipo de negocio.'),
    ('comment', 'Probado en preproducción, todo correcto.'),
    ('comment', 'He subido la estimación porque hay que tocar también la migración.'),
    ('comment', 'Esto afecta al informe mensual, avisad a finanzas.'),
    ('comment', 'Reproducido en local, adjunto los pasos en la descripción.'),
    ('comment', 'Gracias, queda resuelto con el último despliegue.'),
    ('comment', 'Propongo dividirlo en dos tareas para entregar antes la parte visible.'),
    ('comment', 'Buen trabajo, solo un comentario menor en la revisión de código.'),
    ('comment', '¿Alguien más ha visto este comportamiento? Me pasa de forma intermitente.'),
    ('comment', 'Ojo con el rendimiento: con muchos registros tarda varios segundos.'),
    ('comment', 'Cerrado por mi parte, que alguien confirme en producción.'),
    ('comment', 'Me bloquea para seguir: necesito un ejemplo de datos reales para validarlo.'),
    ('comment', 'Hablado con soporte: el caso se repite cuando el usuario cambia de organización.'),
    ('comment', '¿Esto ya estaba en la versión anterior o es nuevo?'),
    ('comment', 'Revisé el diff: falta la prueba de los casos vacíos.'),
    ('comment', 'Pasado a revisión; hay que confirmar con el equipo de datos antes de cerrar.'),
    ('comment', 'Con el cambio de la semana pasada debería funcionar; pendiente de comprobar en staging.'),
    ('comment', 'Coordinado con plataforma: comparten el mismo problema en el balanceador.'),
    ('comment', 'La métrica no cuadra con el informe de cierre; reviso la fuente de datos.'),
    ('comment', 'Abro un bug aparte para los permisos; esta tarea cubre solo la interfaz.'),
    ('comment', 'Estimación ajustada tras ver el historial: el primer intento subestimó la integración.'),
    ('comment', 'Necesito confirmación de si el valor por defecto debe ser el anterior.'),
    ('comment', 'En producción desde el martes sin incidencias reportadas.'),
    ('comment', 'Falla solo con archivos grandes; el límite del proxy está en 10 MB.'),
    ('comment', 'Documentación actualizada en el runbook, enlazada en la descripción.'),
    ('comment', 'Pendiente de la aprobación de seguridad para la rotación de claves.'),
    ('comment', 'No hay capacidad esta semana; lo retomo la siguiente.'),
    ('comment', 'Revisado con accesibilidad: falta el texto alternativo en dos pantallas.'),
    ('comment', 'Los tiempos de respuesta mejoran un 30 % con la caché nueva; adjunto la medición.'),
    ('comment', 'Propongo cerrar esta parte y abrir otra tarea para la exportación a PDF.'),
    ('comment', 'Queda una duda sobre la zona horaria de los informes diarios; lo miro mañana.'),
    ('comment', 'El cliente piloto confirma que el flujo es correcto; solo pide cambiar un texto.'),
    ('comment', 'Hay que avisar a finanzas antes de cambiar la fórmula del cálculo mensual.'),
    ('comment', 'Se repite el fallo en el entorno de pruebas de la semana pasada.'),
    ('comment', 'He dejado el plan de pruebas en la wiki del equipo.'),
    ('comment', 'No lo cierro hasta que el índice nuevo esté en producción.'),
    ('comment', 'Con los datos de octubre el resultado cambia; conviene revisarlo antes del informe.'),
    ('comment', 'Aplico los cambios de la revisión y vuelvo a pedirla.'),
    ('comment', '¿Lo puede revisar alguien de datos? Afecta a las tablas que consume el cuadro de mando.'),
    ('comment', 'Primera versión desplegada en preproducción; faltan las pruebas de carga.'),
    ('comment', 'El error desaparece al reiniciar el servicio: probablemente es una fuga de memoria.'),
    ('comment', 'Depende de la integración de facturación; no empezamos hasta que esté cerrada.'),
    ('comment', 'Pasa en Safari y en Chrome con zoom al 125 %; adjunto captura.'),
    ('comment', 'Se puede reutilizar lo que hizo el equipo de la otra organización: mirad la tarea relacionada.'),
    ('comment', 'Sacamos esta funcionalidad del alcance del trimestre y la movemos al siguiente.'),
    ('project_comment', 'Objetivo de este trimestre: cerrar la primera versión y empezar las pruebas con clientes piloto.'),
    ('project_comment', 'Reunión de seguimiento el viernes a las 10:00. Traed el estado de vuestras tareas.'),
    ('project_comment', 'Recordad actualizar las estimaciones antes de la planificación del siguiente ciclo.'),
    ('project_comment', 'Hemos acordado congelar el alcance hasta la siguiente entrega.'),
    ('project_comment', 'Riesgo: dependemos de un proveedor externo. Seguimiento semanal.'),
    ('steps', E'1. Iniciar sesión con un usuario estándar\n2. Abrir la sección afectada\n3. Realizar la acción descrita\n\nEsperado: la operación se completa.\nActual: aparece un error y no se guarda.'),
    ('steps', E'1. Abrir la pantalla con más de 500 registros\n2. Aplicar un filtro y ordenar por fecha\n\nEsperado: el listado carga en menos de 2 segundos.\nActual: la página se queda cargando.'),
    ('steps', E'1. Editar un registro y cambiar dos campos\n2. Guardar y volver al listado\n\nEsperado: el listado muestra los cambios.\nActual: se ven los valores antiguos hasta recargar.'),
    ('environment', 'Chrome 131 / Windows 11'),
    ('environment', 'Safari 18 / macOS 15'),
    ('environment', 'Firefox 133 / Ubuntu 24.04'),
    ('environment', 'Android 15 / Pixel 8'),
    ('environment', 'iOS 18 / iPhone 15'),
    ('environment', 'Producción (eu-west-1)'),
    ('root_cause', 'Condición de carrera al guardar dos veces seguidas.'),
    ('root_cause', 'Falta una validación en el servidor para valores nulos.'),
    ('root_cause', 'Consulta sin índice que agotaba el tiempo con muchos registros.'),
    ('root_cause', 'Zona horaria mal aplicada al convertir fechas.'),
    ('root_cause', 'Caché obsoleta tras actualizar el registro.'),
    ('summary', 'Se añadió la validación y una prueba de regresión.'),
    ('summary', 'Se creó un índice y se paginó la consulta.'),
    ('summary', 'Se normalizan las fechas a UTC antes de guardarlas.'),
    ('summary', 'Se invalida la caché al editar y se añade una prueba.'),
    ('time_comment', 'Desarrollo'),
    ('time_comment', 'Revisión'),
    ('time_comment', 'Pruebas'),
    ('time_comment', 'Reunión con negocio'),
    ('time_comment', 'Corrección tras revisión'),
    ('time_comment', 'Análisis');

-- Perfiles de proyecto y pasos de cada tipo (generados a partir de los documentos)
CREATE TEMP TABLE project_profile (key text NOT NULL, type_slug text NOT NULL, type_name text NOT NULL,
    description text NOT NULL, purpose text NOT NULL, dependency text NOT NULL, metric text NOT NULL,
    risk text NOT NULL, code text) ON COMMIT DROP;
INSERT INTO project_profile (key, type_slug, type_name, description, purpose, dependency, metric, risk, code) VALUES
    ('DASH', 'cuadro-mando', 'Cuadro de mando e informes', 'Tipo de proyecto: Cuadro de mando e informes. Objetivo: Mostrar a la dirección los KPI principales en un panel único. Dependencias: Data warehouse de Plataforma de Datos y catálogo de KPI. Métrica de éxito: Tiempo de carga inferior a 3 segundos en el 95% de las consultas.', 'Mostrar a la dirección los KPI principales en un panel único', 'Data warehouse de Plataforma de Datos y catálogo de KPI', 'Tiempo de carga inferior a 3 segundos en el 95% de las consultas', 'Métricas duplicadas entre áreas con definiciones distintas', 'ANA'),
    ('CHURN', 'modelo-predictivo', 'Modelo predictivo', 'Tipo de proyecto: Modelo predictivo. Objetivo: Predecir qué clientes abandonarán en los próximos 30 días. Dependencias: Datos de facturación y de uso de Plataforma de Datos. Métrica de éxito: AUC de al menos 0,80 en el conjunto de validación.', 'Predecir qué clientes abandonarán en los próximos 30 días', 'Datos de facturación y de uso de Plataforma de Datos', 'AUC de al menos 0,80 en el conjunto de validación', 'Deriva de datos tras cambios en el producto', 'ANA'),
    ('FCST', 'modelo-predictivo', 'Modelo predictivo', 'Tipo de proyecto: Modelo predictivo. Objetivo: Prever las ventas mensuales por región y canal. Dependencias: Histórico de pedidos del data warehouse. Métrica de éxito: Error medio porcentual inferior al 8% a tres meses.', 'Prever las ventas mensuales por región y canal', 'Histórico de pedidos del data warehouse', 'Error medio porcentual inferior al 8% a tres meses', 'Estacionalidad de campañas no reflejada en el modelo', 'ANA'),
    ('MKTG', 'experimentacion', 'Experimentación y análisis de producto', 'Tipo de proyecto: Experimentación y análisis de producto. Objetivo: Repartir el mérito de cada conversión entre los canales de marketing. Dependencias: Eventos de campañas y analítica web. Métrica de éxito: Al menos el 95% de las conversiones atribuidas.', 'Repartir el mérito de cada conversión entre los canales de marketing', 'Eventos de campañas y analítica web', 'Al menos el 95% de las conversiones atribuidas', 'Datos de cookies sin consentimiento', 'ANA'),
    ('COHRT', 'experimentacion', 'Experimentación y análisis de producto', 'Tipo de proyecto: Experimentación y análisis de producto. Objetivo: Calcular la retención de clientes por cohorte mensual. Dependencias: Tabla de altas y bajas del data warehouse. Métrica de éxito: Refresco diario antes de las 08:00.', 'Calcular la retención de clientes por cohorte mensual', 'Tabla de altas y bajas del data warehouse', 'Refresco diario antes de las 08:00', 'Cambios retroactivos en las fechas de alta', 'ANA'),
    ('NPS', 'experimentacion', 'Experimentación y análisis de producto', 'Tipo de proyecto: Experimentación y análisis de producto. Objetivo: Medir trimestralmente la satisfacción de los clientes. Dependencias: Encuestas del proveedor externo de encuestas. Métrica de éxito: Tasa de respuesta de al menos el 25%.', 'Medir trimestralmente la satisfacción de los clientes', 'Encuestas del proveedor externo de encuestas', 'Tasa de respuesta de al menos el 25%', 'Sesgo de muestra en clientes corporativos', 'ANA'),
    ('ABTST', 'experimentacion', 'Experimentación y análisis de producto', 'Tipo de proyecto: Experimentación y análisis de producto. Objetivo: Diseñar y analizar experimentos A/B de producto. Dependencias: Feature flags gestionados por Ingeniería de Software. Métrica de éxito: Potencia estadística de al menos el 80% antes de decidir.', 'Diseñar y analizar experimentos A/B de producto', 'Feature flags gestionados por Ingeniería de Software', 'Potencia estadística de al menos el 80% antes de decidir', 'Detener experimentos antes de tiempo', 'ANA'),
    ('REPRT', 'cuadro-mando', 'Cuadro de mando e informes', 'Tipo de proyecto: Cuadro de mando e informes. Objetivo: Enviar cada mes el informe ejecutivo a la dirección. Dependencias: Cuadros de mando y tablas publicadas por Plataforma de Datos. Métrica de éxito: Entrega sin errores el tercer día hábil.', 'Enviar cada mes el informe ejecutivo a la dirección', 'Cuadros de mando y tablas publicadas por Plataforma de Datos', 'Entrega sin errores el tercer día hábil', 'Cambios de formato sin aviso previo', 'ANA'),
    ('SEGM', 'modelo-predictivo', 'Modelo predictivo', 'Tipo de proyecto: Modelo predictivo. Objetivo: Crear segmentos de comportamiento para el equipo de CRM. Dependencias: Eventos de uso y datos del CRM. Métrica de éxito: Estabilidad de los segmentos superior al 85% mes a mes.', 'Crear segmentos de comportamiento para el equipo de CRM', 'Eventos de uso y datos del CRM', 'Estabilidad de los segmentos superior al 85% mes a mes', 'Sesgo geográfico en algunos segmentos', 'ANA'),
    ('PRICE', 'modelo-predictivo', 'Modelo predictivo', 'Tipo de proyecto: Modelo predictivo. Objetivo: Estimar la elasticidad de precio por producto. Dependencias: Histórico de precios y de ventas. Métrica de éxito: Intervalos de confianza publicados con cada estimación.', 'Estimar la elasticidad de precio por producto', 'Histórico de precios y de ventas', 'Intervalos de confianza publicados con cada estimación', 'Confundir estacionalidad con efecto del precio', 'ANA'),
    ('KPIS', 'catalogo-analisis', 'Catálogo y análisis de datos de negocio', 'Tipo de proyecto: Catálogo y análisis de datos de negocio. Objetivo: Mantener el catálogo oficial de KPI corporativos. Dependencias: Propietarios de cada área. Métrica de éxito: El 100% de los KPI con propietario y definición.', 'Mantener el catálogo oficial de KPI corporativos', 'Propietarios de cada área', 'El 100% de los KPI con propietario y definición', 'Definiciones paralelas en hojas de cálculo', 'ANA'),
    ('HRANL', 'catalogo-analisis', 'Catálogo y análisis de datos de negocio', 'Tipo de proyecto: Catálogo y análisis de datos de negocio. Objetivo: Ofrecer indicadores agregados de la plantilla. Dependencias: Datos de RRHH anonimizados. Métrica de éxito: Ningún indicador calculado sobre grupos menores de 5 personas.', 'Ofrecer indicadores agregados de la plantilla', 'Datos de RRHH anonimizados', 'Ningún indicador calculado sobre grupos menores de 5 personas', 'Reidentificación por cruce de variables', 'ANA'),
    ('FINAN', 'analisis-financiero', 'Análisis financiero y de escenarios', 'Tipo de proyecto: Análisis financiero y de escenarios. Objetivo: Preparar el reporting financiero mensual. Dependencias: Contabilidad y data warehouse. Métrica de éxito: Diferencia cero con contabilidad al cierre.', 'Preparar el reporting financiero mensual', 'Contabilidad y data warehouse', 'Diferencia cero con contabilidad al cierre', 'Cambios tardíos en el plan contable', 'ANA'),
    ('SUPP', 'catalogo-analisis', 'Catálogo y análisis de datos de negocio', 'Tipo de proyecto: Catálogo y análisis de datos de negocio. Objetivo: Medir tiempos de respuesta y resolución del soporte. Dependencias: Herramienta de tickets del área de Soporte. Métrica de éxito: SLA de primera respuesta medido por hora.', 'Medir tiempos de respuesta y resolución del soporte', 'Herramienta de tickets del área de Soporte', 'SLA de primera respuesta medido por hora', 'Tickets reabiertos contados como nuevos', 'ANA'),
    ('TEXT', 'catalogo-analisis', 'Catálogo y análisis de datos de negocio', 'Tipo de proyecto: Catálogo y análisis de datos de negocio. Objetivo: Clasificar automáticamente los comentarios de encuestas. Dependencias: Comentarios de NPS y de tickets de soporte. Métrica de éxito: Precisión de al menos el 85% sobre una muestra revisada a mano.', 'Clasificar automáticamente los comentarios de encuestas', 'Comentarios de NPS y de tickets de soporte', 'Precisión de al menos el 85% sobre una muestra revisada a mano', 'Datos personales en comentarios de texto libre', 'ANA'),
    ('CAMP', 'analisis-financiero', 'Análisis financiero y de escenarios', 'Tipo de proyecto: Análisis financiero y de escenarios. Objetivo: Calcular el coste por adquisición y el retorno publicitario semanal. Dependencias: Plataformas publicitarias conectadas. Métrica de éxito: Costes cargados antes de las 10:00 cada día.', 'Calcular el coste por adquisición y el retorno publicitario semanal', 'Plataformas publicitarias conectadas', 'Costes cargados antes de las 10:00 cada día', 'Diferencias de moneda y de zona horaria', 'ANA'),
    ('UNIT', 'analisis-financiero', 'Análisis financiero y de escenarios', 'Tipo de proyecto: Análisis financiero y de escenarios. Objetivo: Calcular LTV, CAC y margen por cliente. Dependencias: Facturación y tabla de costes. Métrica de éxito: Recalcular LTV y CAC cada mes.', 'Calcular LTV, CAC y margen por cliente', 'Facturación y tabla de costes', 'Recalcular LTV y CAC cada mes', 'Costes imputados de forma incorrecta entre productos', 'ANA'),
    ('ALERT', 'cuadro-mando', 'Cuadro de mando e informes', 'Tipo de proyecto: Cuadro de mando e informes. Objetivo: Avisar cuando un KPI sale de su rango esperado. Dependencias: Catálogo de KPI y cuadro de mando DASH. Métrica de éxito: Alerta publicada en menos de 15 minutos tras la carga.', 'Avisar cuando un KPI sale de su rango esperado', 'Catálogo de KPI y cuadro de mando DASH', 'Alerta publicada en menos de 15 minutos tras la carga', 'Exceso de alertas falsas', 'ANA'),
    ('SIMUL', 'analisis-financiero', 'Análisis financiero y de escenarios', 'Tipo de proyecto: Análisis financiero y de escenarios. Objetivo: Construir escenarios de presupuesto a 12 meses. Dependencias: Previsión de ventas y de costes. Métrica de éxito: Tres escenarios publicados por trimestre.', 'Construir escenarios de presupuesto a 12 meses', 'Previsión de ventas y de costes', 'Tres escenarios publicados por trimestre', 'Supuestos no documentados', 'ANA'),
    ('OKR', 'cuadro-mando', 'Cuadro de mando e informes', 'Tipo de proyecto: Cuadro de mando e informes. Objetivo: Seguir el avance de los objetivos trimestrales por equipo. Dependencias: Herramienta de objetivos y cuadro DASH. Métrica de éxito: Actualización semanal de todos los OKR.', 'Seguir el avance de los objetivos trimestrales por equipo', 'Herramienta de objetivos y cuadro DASH', 'Actualización semanal de todos los OKR', 'Objetivos sin métrica medible', 'ANA'),
    ('LAKE', 'plataforma-servicios', 'Plataforma y servicios de datos', 'Tipo de proyecto: Plataforma y servicios de datos. Objetivo: Almacenar los datos brutos de todas las fuentes corporativas. Dependencias: Fuentes de Ingeniería de Software y de Soporte. Métrica de éxito: Ningún dato bruto sin catalogar en 24 horas.', 'Almacenar los datos brutos de todas las fuentes corporativas', 'Fuentes de Ingeniería de Software y de Soporte', 'Ningún dato bruto sin catalogar en 24 horas', 'Crecimiento de costes por duplicados', 'PLA'),
    ('ETL', 'pipeline-batch', 'Pipeline de ingesta por lotes', 'Tipo de proyecto: Pipeline de ingesta por lotes. Objetivo: Cargar por lotes los datos de los sistemas de gestión cada noche. Dependencias: Lago de datos LAKE. Métrica de éxito: El 99% de las cargas terminadas antes de las 06:00.', 'Cargar por lotes los datos de los sistemas de gestión cada noche', 'Lago de datos LAKE', 'El 99% de las cargas terminadas antes de las 06:00', 'Cambios de esquema en los sistemas de origen', 'PLA'),
    ('STRM', 'ingesta-streaming', 'Ingesta en tiempo real', 'Tipo de proyecto: Ingesta en tiempo real. Objetivo: Ingerir eventos de negocio en tiempo real con Kafka. Dependencias: Bus de eventos y servicios de Ingeniería. Métrica de éxito: Retraso máximo de 60 segundos en el 99% de los eventos.', 'Ingerir eventos de negocio en tiempo real con Kafka', 'Bus de eventos y servicios de Ingeniería', 'Retraso máximo de 60 segundos en el 99% de los eventos', 'Picos de tráfico y reintentos duplicados', 'PLA'),
    ('DWH', 'modelado-dwh', 'Modelado del data warehouse', 'Tipo de proyecto: Modelado del data warehouse. Objetivo: Publicar el modelo analítico central del data warehouse. Dependencias: ETL y STRM. Métrica de éxito: Refresco completo antes de las 07:00.', 'Publicar el modelo analítico central del data warehouse', 'ETL y STRM', 'Refresco completo antes de las 07:00', 'Tablas de hechos sin particionar que ralentizan las consultas', 'PLA'),
    ('CAT', 'gobierno-calidad', 'Gobierno y calidad de datos', 'Tipo de proyecto: Gobierno y calidad de datos. Objetivo: Documentar el catálogo de datos y el linaje. Dependencias: Metadatos de todos los pipelines. Métrica de éxito: El 90% de las tablas del DWH con propietario y descripción.', 'Documentar el catálogo de datos y el linaje', 'Metadatos de todos los pipelines', 'El 90% de las tablas del DWH con propietario y descripción', 'Metadatos desactualizados tras cambios', 'PLA'),
    ('DQ', 'gobierno-calidad', 'Gobierno y calidad de datos', 'Tipo de proyecto: Gobierno y calidad de datos. Objetivo: Vigilar la calidad de los datos del data warehouse. Dependencias: Reglas definidas con Analytics. Métrica de éxito: Reglas críticas ejecutadas en cada carga.', 'Vigilar la calidad de los datos del data warehouse', 'Reglas definidas con Analytics', 'Reglas críticas ejecutadas en cada carga', 'Falsos positivos que bloquean cargas', 'PLA'),
    ('GOV', 'gobierno-calidad', 'Gobierno y calidad de datos', 'Tipo de proyecto: Gobierno y calidad de datos. Objetivo: Clasificar los datos por nivel de sensibilidad. Dependencias: Política de clasificación transversal. Métrica de éxito: El 100% de las tablas con nivel de sensibilidad asignado.', 'Clasificar los datos por nivel de sensibilidad', 'Política de clasificación transversal', 'El 100% de las tablas con nivel de sensibilidad asignado', 'Clasificaciones inconsistentes entre equipos', 'PLA'),
    ('MDM', 'modelado-dwh', 'Modelado del data warehouse', 'Tipo de proyecto: Modelado del data warehouse. Objetivo: Mantener los datos maestros de clientes y productos. Dependencias: Sistemas comerciales y el CRM. Métrica de éxito: Un único identificador de cliente en todos los sistemas.', 'Mantener los datos maestros de clientes y productos', 'Sistemas comerciales y el CRM', 'Un único identificador de cliente en todos los sistemas', 'Duplicados por altas manuales', 'PLA'),
    ('FEAT', 'modelado-dwh', 'Modelado del data warehouse', 'Tipo de proyecto: Modelado del data warehouse. Objetivo: Ofrecer un almacén de variables para modelos de aprendizaje automático. Dependencias: DWH y datos de uso. Métrica de éxito: Latencia de lectura inferior a 50 ms.', 'Ofrecer un almacén de variables para modelos de aprendizaje automático', 'DWH y datos de uso', 'Latencia de lectura inferior a 50 ms', 'Variables con fuga de información del futuro', 'PLA'),
    ('APIS', 'plataforma-servicios', 'Plataforma y servicios de datos', 'Tipo de proyecto: Plataforma y servicios de datos. Objetivo: Exponer los datos del DWH a otros equipos mediante API. Dependencias: DWH y autenticación corporativa. Métrica de éxito: Disponibilidad del 99,5% mensual.', 'Exponer los datos del DWH a otros equipos mediante API', 'DWH y autenticación corporativa', 'Disponibilidad del 99,5% mensual', 'Consultas no acotadas que saturan la base de datos', 'PLA'),
    ('ORCH', 'pipeline-batch', 'Pipeline de ingesta por lotes', 'Tipo de proyecto: Pipeline de ingesta por lotes. Objetivo: Orquestar los flujos de carga con Airflow. Dependencias: Servidor de Airflow y colas de ejecución. Métrica de éxito: Ningún DAG sin propietario ni alerta de fallo.', 'Orquestar los flujos de carga con Airflow', 'Servidor de Airflow y colas de ejecución', 'Ningún DAG sin propietario ni alerta de fallo', 'DAG con dependencias circulares', 'PLA'),
    ('MIGR', 'pipeline-batch', 'Pipeline de ingesta por lotes', 'Tipo de proyecto: Pipeline de ingesta por lotes. Objetivo: Trasladar los datos de los sistemas heredados al lago. Dependencias: Sistemas heredados del área de Operaciones. Métrica de éxito: Verificación de totales de registros al 100% en cada lote.', 'Trasladar los datos de los sistemas heredados al lago', 'Sistemas heredados del área de Operaciones', 'Verificación de totales de registros al 100% en cada lote', 'Formatos heredados sin documentación', 'PLA'),
    ('PRIV', 'gobierno-calidad', 'Gobierno y calidad de datos', 'Tipo de proyecto: Gobierno y calidad de datos. Objetivo: Anonimizar los datos personales antes de compartirlos. Dependencias: Política de anonimización transversal. Métrica de éxito: Ningún dato personal en los entornos de desarrollo.', 'Anonimizar los datos personales antes de compartirlos', 'Política de anonimización transversal', 'Ningún dato personal en los entornos de desarrollo', 'Reidentificación por cruce de datasets', 'PLA'),
    ('COST', 'ingesta-streaming', 'Ingesta en tiempo real', 'Tipo de proyecto: Ingesta en tiempo real. Objetivo: Reducir el coste mensual de almacenamiento y cómputo. Dependencias: Facturación cloud de Infraestructura Cloud. Métrica de éxito: Reducción del 10% del coste por terabyte.', 'Reducir el coste mensual de almacenamiento y cómputo', 'Facturación cloud de Infraestructura Cloud', 'Reducción del 10% del coste por terabyte', 'Consultas lanzadas sin límite de recursos', 'PLA'),
    ('BKUP', 'plataforma-servicios', 'Plataforma y servicios de datos', 'Tipo de proyecto: Plataforma y servicios de datos. Objetivo: Gestionar la retención y las copias de los datos analíticos. Dependencias: Servicio de copias de Infraestructura Cloud. Métrica de éxito: Restauración de prueba mensual completada.', 'Gestionar la retención y las copias de los datos analíticos', 'Servicio de copias de Infraestructura Cloud', 'Restauración de prueba mensual completada', 'Copias sin verificar durante meses', 'PLA'),
    ('SCHM', 'pipeline-batch', 'Pipeline de ingesta por lotes', 'Tipo de proyecto: Pipeline de ingesta por lotes. Objetivo: Registrar y versionar los esquemas de todos los datasets. Dependencias: Catálogo de datos CAT. Métrica de éxito: Todo cambio de esquema registrado antes de desplegarse.', 'Registrar y versionar los esquemas de todos los datasets', 'Catálogo de datos CAT', 'Todo cambio de esquema registrado antes de desplegarse', 'Cambios incompatibles sin aviso a los consumidores', 'PLA'),
    ('REPL', 'ingesta-streaming', 'Ingesta en tiempo real', 'Tipo de proyecto: Ingesta en tiempo real. Objetivo: Replicar los datos críticos entre eu-west-1 y eu-central-1. Dependencias: Infraestructura cloud y recuperación ante desastres. Métrica de éxito: Retraso de replicación inferior a 15 minutos.', 'Replicar los datos críticos entre eu-west-1 y eu-central-1', 'Infraestructura cloud y recuperación ante desastres', 'Retraso de replicación inferior a 15 minutos', 'Divergencia de datos tras fallos parciales', 'PLA'),
    ('OBS', 'ingesta-streaming', 'Ingesta en tiempo real', 'Tipo de proyecto: Ingesta en tiempo real. Objetivo: Vigilar la salud y los tiempos de los pipelines. Dependencias: Métricas de ORCH y de los servicios. Métrica de éxito: Alerta en menos de 5 minutos ante un fallo.', 'Vigilar la salud y los tiempos de los pipelines', 'Métricas de ORCH y de los servicios', 'Alerta en menos de 5 minutos ante un fallo', 'Alertas sin responsable asignado', 'PLA'),
    ('SQLG', 'modelado-dwh', 'Modelado del data warehouse', 'Tipo de proyecto: Modelado del data warehouse. Objetivo: Ofrecer una capa semántica de métricas en SQL. Dependencias: DWH y catálogo de KPI. Métrica de éxito: Las métricas de DASH calculadas solo desde la capa semántica.', 'Ofrecer una capa semántica de métricas en SQL', 'DWH y catálogo de KPI', 'Las métricas de DASH calculadas solo desde la capa semántica', 'Lógica de negocio duplicada en consultas', 'PLA'),
    ('DEVX', 'plataforma-servicios', 'Plataforma y servicios de datos', 'Tipo de proyecto: Plataforma y servicios de datos. Objetivo: Ofrecer entornos de desarrollo de datos con datos anonimizados. Dependencias: PRIV y entornos de Infraestructura Cloud. Métrica de éxito: Entorno disponible en menos de 30 minutos para cada desarrollador.', 'Ofrecer entornos de desarrollo de datos con datos anonimizados', 'PRIV y entornos de Infraestructura Cloud', 'Entorno disponible en menos de 30 minutos para cada desarrollador', 'Datos de desarrollo desactualizados', 'PLA'),
    ('WEBAPP', 'aplicacion', 'Aplicación web o móvil', 'Tipo de proyecto: Aplicación web o móvil. Objetivo: Entregar la aplicación web para clientes con sus flujos principales. Dependencias: API pública, AUTH y SRCH. Métrica de éxito: Carga inicial inferior a 2,5 segundos en móvil.', 'Entregar la aplicación web para clientes con sus flujos principales', 'API pública, AUTH y SRCH', 'Carga inicial inferior a 2,5 segundos en móvil', 'Regresiones en los flujos de facturación', 'ING'),
    ('APIG', 'api-servicio', 'API y servicio backend', 'Tipo de proyecto: API y servicio backend. Objetivo: Publicar la API pública v2 con su documentación. Dependencias: Servicios de BILL y AUTH. Métrica de éxito: Ninguna ruta sin documentación ni pruebas de contrato.', 'Publicar la API pública v2 con su documentación', 'Servicios de BILL y AUTH', 'Ninguna ruta sin documentación ni pruebas de contrato', 'Cambios incompatibles para los integradores', 'ING'),
    ('MOBA', 'aplicacion', 'Aplicación web o móvil', 'Tipo de proyecto: Aplicación web o móvil. Objetivo: Mantener la aplicación móvil para Android. Dependencias: APIG y NOTIF. Métrica de éxito: Fallos fatales por debajo del 0,5% de las sesiones.', 'Mantener la aplicación móvil para Android', 'APIG y NOTIF', 'Fallos fatales por debajo del 0,5% de las sesiones', 'Fragmentación de dispositivos Android', 'ING'),
    ('MOBI', 'aplicacion', 'Aplicación web o móvil', 'Tipo de proyecto: Aplicación web o móvil. Objetivo: Mantener la aplicación móvil para iOS. Dependencias: APIG y NOTIF. Métrica de éxito: Fallos fatales por debajo del 0,5% de las sesiones.', 'Mantener la aplicación móvil para iOS', 'APIG y NOTIF', 'Fallos fatales por debajo del 0,5% de las sesiones', 'Cambios de políticas de la tienda de aplicaciones', 'ING'),
    ('AUTH', 'seguridad-acceso', 'Seguridad, identidad y acceso', 'Tipo de proyecto: Seguridad, identidad y acceso. Objetivo: Gestionar el inicio de sesión único corporativo. Dependencias: Proveedor de identidad y IAM de Infraestructura Cloud. Métrica de éxito: Ningún acceso interno sin MFA.', 'Gestionar el inicio de sesión único corporativo', 'Proveedor de identidad y IAM de Infraestructura Cloud', 'Ningún acceso interno sin MFA', 'Sesiones que no caducan tras una baja', 'ING'),
    ('PAYM', 'integracion', 'Integración con terceros', 'Tipo de proyecto: Integración con terceros. Objetivo: Integrar las pasarelas de pago de la plataforma. Dependencias: Proveedor de pagos externo. Métrica de éxito: Tasa de pagos fallidos por debajo del 1,5%.', 'Integrar las pasarelas de pago de la plataforma', 'Proveedor de pagos externo', 'Tasa de pagos fallidos por debajo del 1,5%', 'Reintentos de cobro duplicados', 'ING'),
    ('NOTIF', 'integracion', 'Integración con terceros', 'Tipo de proyecto: Integración con terceros. Objetivo: Enviar notificaciones por correo y push. Dependencias: Proveedores de correo y de push. Métrica de éxito: El 99% de las notificaciones entregadas en 60 segundos.', 'Enviar notificaciones por correo y push', 'Proveedores de correo y de push', 'El 99% de las notificaciones entregadas en 60 segundos', 'Límites de envío de los proveedores', 'ING'),
    ('SRCH', 'seguridad-acceso', 'Seguridad, identidad y acceso', 'Tipo de proyecto: Seguridad, identidad y acceso. Objetivo: Ofrecer un buscador global sobre el contenido de la aplicación. Dependencias: Índice de búsqueda y caché distribuida. Métrica de éxito: Resultados en menos de 300 ms en el 95% de las consultas.', 'Ofrecer un buscador global sobre el contenido de la aplicación', 'Índice de búsqueda y caché distribuida', 'Resultados en menos de 300 ms en el 95% de las consultas', 'Índices desactualizados tras cambios masivos', 'ING'),
    ('BILL', 'integracion', 'Integración con terceros', 'Tipo de proyecto: Integración con terceros. Objetivo: Gestionar las suscripciones y la facturación recurrente. Dependencias: PAYM y el servicio de notificaciones. Métrica de éxito: Ningún cobro duplicado en el mes.', 'Gestionar las suscripciones y la facturación recurrente', 'PAYM y el servicio de notificaciones', 'Ningún cobro duplicado en el mes', 'Prorrateos incorrectos en cambios de plan', 'ING'),
    ('MICRO', 'api-servicio', 'API y servicio backend', 'Tipo de proyecto: API y servicio backend. Objetivo: Dividir el monolito en microservicios por dominios. Dependencias: Todos los servicios de la plataforma. Métrica de éxito: Ningún servicio nuevo sin contrato ni monitorización.', 'Dividir el monolito en microservicios por dominios', 'Todos los servicios de la plataforma', 'Ningún servicio nuevo sin contrato ni monitorización', 'Dependencias cruzadas entre dominios', 'ING'),
    ('CI', 'plataforma-desarrollo', 'Plataforma de desarrollo y calidad', 'Tipo de proyecto: Plataforma de desarrollo y calidad. Objetivo: Ejecutar las pruebas y la construcción de cada cambio. Dependencias: Repositorios y runners de Infraestructura Cloud. Métrica de éxito: Tiempo total del pipeline inferior a 12 minutos.', 'Ejecutar las pruebas y la construcción de cada cambio', 'Repositorios y runners de Infraestructura Cloud', 'Tiempo total del pipeline inferior a 12 minutos', 'Pruebas inestables que bloquean las entregas', 'ING'),
    ('TESTS', 'plataforma-desarrollo', 'Plataforma de desarrollo y calidad', 'Tipo de proyecto: Plataforma de desarrollo y calidad. Objetivo: Automatizar las pruebas de extremo a extremo. Dependencias: WEBAPP y MOBA en preproducción. Métrica de éxito: Ejecución completa en menos de 20 minutos.', 'Automatizar las pruebas de extremo a extremo', 'WEBAPP y MOBA en preproducción', 'Ejecución completa en menos de 20 minutos', 'Datos de prueba compartidos entre ejecuciones', 'ING'),
    ('PERF', 'api-servicio', 'API y servicio backend', 'Tipo de proyecto: API y servicio backend. Objetivo: Mejorar el rendimiento de los endpoints críticos. Dependencias: Métricas de OBSV de Infraestructura Cloud. Métrica de éxito: Latencia p95 inferior a 200 ms en los endpoints de facturación.', 'Mejorar el rendimiento de los endpoints críticos', 'Métricas de OBSV de Infraestructura Cloud', 'Latencia p95 inferior a 200 ms en los endpoints de facturación', 'Optimizaciones que empeoran la legibilidad', 'ING'),
    ('SDK', 'seguridad-acceso', 'Seguridad, identidad y acceso', 'Tipo de proyecto: Seguridad, identidad y acceso. Objetivo: Ofrecer un SDK para integradores en varios lenguajes. Dependencias: APIG. Métrica de éxito: Versiones del SDK compatibles con la API durante 12 meses.', 'Ofrecer un SDK para integradores en varios lenguajes', 'APIG', 'Versiones del SDK compatibles con la API durante 12 meses', 'Versiones antiguas sin mantenimiento', 'ING'),
    ('WEBH', 'integracion', 'Integración con terceros', 'Tipo de proyecto: Integración con terceros. Objetivo: Enviar eventos a los sistemas de los clientes. Dependencias: APIG y NOTIF. Métrica de éxito: Entrega con reintentos durante 24 horas.', 'Enviar eventos a los sistemas de los clientes', 'APIG y NOTIF', 'Entrega con reintentos durante 24 horas', 'Destinos caídos que saturan la cola', 'ING'),
    ('CACHE', 'api-servicio', 'API y servicio backend', 'Tipo de proyecto: API y servicio backend. Objetivo: Reducir la carga sobre la base de datos con caché distribuida. Dependencias: Servicio de caché del área de Infraestructura Cloud. Métrica de éxito: Tasa de aciertos de caché superior al 80%.', 'Reducir la carga sobre la base de datos con caché distribuida', 'Servicio de caché del área de Infraestructura Cloud', 'Tasa de aciertos de caché superior al 80%', 'Datos obsoletos tras actualizaciones', 'ING'),
    ('DEPS', 'plataforma-desarrollo', 'Plataforma de desarrollo y calidad', 'Tipo de proyecto: Plataforma de desarrollo y calidad. Objetivo: Mantener actualizadas las dependencias de los servicios. Dependencias: CI y SEC. Métrica de éxito: Ninguna dependencia crítica con vulnerabilidades abiertas más de 14 días.', 'Mantener actualizadas las dependencias de los servicios', 'CI y SEC', 'Ninguna dependencia crítica con vulnerabilidades abiertas más de 14 días', 'Actualizaciones que rompen la compatibilidad', 'ING'),
    ('DOCS', 'plataforma-desarrollo', 'Plataforma de desarrollo y calidad', 'Tipo de proyecto: Plataforma de desarrollo y calidad. Objetivo: Mantener el portal de documentación técnica. Dependencias: APIG y SDK. Métrica de éxito: Cada API publicada con documentación en 48 horas.', 'Mantener el portal de documentación técnica', 'APIG y SDK', 'Cada API publicada con documentación en 48 horas', 'Documentación que no coincide con el código', 'ING'),
    ('ADMN', 'aplicacion', 'Aplicación web o móvil', 'Tipo de proyecto: Aplicación web o móvil. Objetivo: Ofrecer el panel de administración de la plataforma. Dependencias: AUTH y APIG. Métrica de éxito: Acciones administrativas registradas en auditoría al 100%.', 'Ofrecer el panel de administración de la plataforma', 'AUTH y APIG', 'Acciones administrativas registradas en auditoría al 100%', 'Permisos excesivos para los roles de soporte', 'ING'),
    ('SEC', 'seguridad-acceso', 'Seguridad, identidad y acceso', 'Tipo de proyecto: Seguridad, identidad y acceso. Objetivo: Revisar la seguridad de las aplicaciones antes de cada entrega. Dependencias: CI y herramientas de análisis estático. Métrica de éxito: Ningún hallazgo crítico abierto en producción.', 'Revisar la seguridad de las aplicaciones antes de cada entrega', 'CI y herramientas de análisis estático', 'Ningún hallazgo crítico abierto en producción', 'Hallazgos aceptados sin fecha de revisión', 'ING'),
    ('K8S', 'contenedores', 'Plataforma de contenedores', 'Tipo de proyecto: Plataforma de contenedores. Objetivo: Operar los clústeres Kubernetes gestionados para todas las aplicaciones. Dependencias: Red de la VPC y almacenamiento. Métrica de éxito: Disponibilidad del clúster del 99,9% mensual.', 'Operar los clústeres Kubernetes gestionados para todas las aplicaciones', 'Red de la VPC y almacenamiento', 'Disponibilidad del clúster del 99,9% mensual', 'Cuotas de recursos agotadas en picos', 'CLO'),
    ('IAC', 'infraestructura-codigo', 'Infraestructura como código', 'Tipo de proyecto: Infraestructura como código. Objetivo: Definir la infraestructura con código Terraform revisado. Dependencias: Repositorios de módulos y CI. Métrica de éxito: Ningún cambio manual fuera de Terraform.', 'Definir la infraestructura con código Terraform revisado', 'Repositorios de módulos y CI', 'Ningún cambio manual fuera de Terraform', 'Estados de Terraform bloqueados por errores', 'CLO'),
    ('OBSV', 'observabilidad', 'Observabilidad y operación', 'Tipo de proyecto: Observabilidad y operación. Objetivo: Centralizar métricas, trazas y alertas. Dependencias: Agentes en todos los clústeres. Métrica de éxito: Alerta crítica en menos de 3 minutos.', 'Centralizar métricas, trazas y alertas', 'Agentes en todos los clústeres', 'Alerta crítica en menos de 3 minutos', 'Alertas ruidosas que se silencian', 'CLO'),
    ('BKP', 'continuidad', 'Continuidad, copias y recuperación', 'Tipo de proyecto: Continuidad, copias y recuperación. Objetivo: Gestionar las copias de seguridad y la recuperación. Dependencias: Almacenamiento de objetos y bases de datos. Métrica de éxito: RPO de una hora y RTO de cuatro horas.', 'Gestionar las copias de seguridad y la recuperación', 'Almacenamiento de objetos y bases de datos', 'RPO de una hora y RTO de cuatro horas', 'Copias sin pruebas de restauración', 'CLO'),
    ('NET', 'continuidad', 'Continuidad, copias y recuperación', 'Tipo de proyecto: Continuidad, copias y recuperación. Objetivo: Mantener la red privada virtual y las conexiones de sedes. Dependencias: Proveedor de conectividad y VPN corporativa. Métrica de éxito: Disponibilidad de la VPN del 99,95%.', 'Mantener la red privada virtual y las conexiones de sedes', 'Proveedor de conectividad y VPN corporativa', 'Disponibilidad de la VPN del 99,95%', 'Rutas solapadas entre organizaciones', 'CLO'),
    ('CDN', 'seguridad-accesos', 'Seguridad perimetral y accesos', 'Tipo de proyecto: Seguridad perimetral y accesos. Objetivo: Servir el contenido estático con baja latencia. Dependencias: Almacenamiento de objetos y WEBAPP. Métrica de éxito: Caché del 90% de las peticiones estáticas.', 'Servir el contenido estático con baja latencia', 'Almacenamiento de objetos y WEBAPP', 'Caché del 90% de las peticiones estáticas', 'Certificados caducados', 'CLO'),
    ('DBAAS', 'infraestructura-codigo', 'Infraestructura como código', 'Tipo de proyecto: Infraestructura como código. Objetivo: Ofrecer bases de datos gestionadas a los equipos. Dependencias: IAC y copias de seguridad. Métrica de éxito: Ninguna base de datos sin copia diaria.', 'Ofrecer bases de datos gestionadas a los equipos', 'IAC y copias de seguridad', 'Ninguna base de datos sin copia diaria', 'Versiones de motor sin soporte', 'CLO'),
    ('CICD', 'contenedores', 'Plataforma de contenedores', 'Tipo de proyecto: Plataforma de contenedores. Objetivo: Desplegar los servicios en preproducción y producción. Dependencias: Pipelines de CI e IAC. Métrica de éxito: Despliegue completo en menos de 15 minutos.', 'Desplegar los servicios en preproducción y producción', 'Pipelines de CI e IAC', 'Despliegue completo en menos de 15 minutos', 'Despliegues sin plan de vuelta atrás', 'CLO'),
    ('FINOPS', 'infraestructura-codigo', 'Infraestructura como código', 'Tipo de proyecto: Infraestructura como código. Objetivo: Controlar y reducir el coste cloud por equipo. Dependencias: Facturación del proveedor cloud. Métrica de éxito: Ningún equipo por encima de su presupuesto mensual.', 'Controlar y reducir el coste cloud por equipo', 'Facturación del proveedor cloud', 'Ningún equipo por encima de su presupuesto mensual', 'Recursos huérfanos sin etiqueta de propietario', 'CLO'),
    ('SERVL', 'contenedores', 'Plataforma de contenedores', 'Tipo de proyecto: Plataforma de contenedores. Objetivo: Ejecutar funciones serverless para tareas puntuales. Dependencias: Colas y eventos del bus. Métrica de éxito: Latencia de arranque inferior a 300 ms.', 'Ejecutar funciones serverless para tareas puntuales', 'Colas y eventos del bus', 'Latencia de arranque inferior a 300 ms', 'Dependencias de funciones sin versionar', 'CLO'),
    ('STOR', 'infraestructura-codigo', 'Infraestructura como código', 'Tipo de proyecto: Infraestructura como código. Objetivo: Almacenar objetos y documentos de todas las aplicaciones. Dependencias: Cifrado y políticas de acceso. Métrica de éxito: Ningún bucket público sin aprobación.', 'Almacenar objetos y documentos de todas las aplicaciones', 'Cifrado y políticas de acceso', 'Ningún bucket público sin aprobación', 'Acceso con claves compartidas', 'CLO'),
    ('LOGS', 'observabilidad', 'Observabilidad y operación', 'Tipo de proyecto: Observabilidad y operación. Objetivo: Centralizar y retener los logs de todos los servicios. Dependencias: Agentes de OBSV. Métrica de éxito: Retención de 90 días en el almacenamiento caliente.', 'Centralizar y retener los logs de todos los servicios', 'Agentes de OBSV', 'Retención de 90 días en el almacenamiento caliente', 'Volumen de logs que dispara los costes', 'CLO'),
    ('IAM', 'seguridad-accesos', 'Seguridad perimetral y accesos', 'Tipo de proyecto: Seguridad perimetral y accesos. Objetivo: Gestionar identidades, roles y accesos a la infraestructura. Dependencias: Proveedor de identidad y AUTH. Métrica de éxito: MFA obligatorio en el 100% de las cuentas privilegiadas.', 'Gestionar identidades, roles y accesos a la infraestructura', 'Proveedor de identidad y AUTH', 'MFA obligatorio en el 100% de las cuentas privilegiadas', 'Roles con permisos excesivos', 'CLO'),
    ('SECOP', 'seguridad-accesos', 'Seguridad perimetral y accesos', 'Tipo de proyecto: Seguridad perimetral y accesos. Objetivo: Detectar y responder a incidentes de seguridad. Dependencias: LOGS y herramientas de detección. Métrica de éxito: Respuesta inicial a incidentes críticos en 30 minutos.', 'Detectar y responder a incidentes de seguridad', 'LOGS y herramientas de detección', 'Respuesta inicial a incidentes críticos en 30 minutos', 'Falsos positivos sin revisar', 'CLO'),
    ('DR', 'continuidad', 'Continuidad, copias y recuperación', 'Tipo de proyecto: Continuidad, copias y recuperación. Objetivo: Mantener el plan de recuperación ante desastres. Dependencias: Región de respaldo eu-central-1. Métrica de éxito: Simulacro completo cada seis meses.', 'Mantener el plan de recuperación ante desastres', 'Región de respaldo eu-central-1', 'Simulacro completo cada seis meses', 'Plan desactualizado respecto a la infraestructura', 'CLO'),
    ('PATCH', 'seguridad-accesos', 'Seguridad perimetral y accesos', 'Tipo de proyecto: Seguridad perimetral y accesos. Objetivo: Aplicar parches de sistema operativo y de dependencias. Dependencias: Inventario de activos. Métrica de éxito: Parches críticos aplicados en 72 horas.', 'Aplicar parches de sistema operativo y de dependencias', 'Inventario de activos', 'Parches críticos aplicados en 72 horas', 'Reinicios no planificados', 'CLO'),
    ('EDGE', 'contenedores', 'Plataforma de contenedores', 'Tipo de proyecto: Plataforma de contenedores. Objetivo: Ejecutar servicios en el borde para baja latencia. Dependencias: K8S y CDN. Métrica de éxito: Latencia en el borde inferior a 50 ms en Europa.', 'Ejecutar servicios en el borde para baja latencia', 'K8S y CDN', 'Latencia en el borde inferior a 50 ms en Europa', 'Divergencia de versiones entre nodos', 'CLO'),
    ('CHAOS', 'observabilidad', 'Observabilidad y operación', 'Tipo de proyecto: Observabilidad y operación. Objetivo: Probar la resiliencia inyectando fallos controlados. Dependencias: OBSV y K8S en preproducción. Métrica de éxito: Ningún experimento en producción sin aprobación.', 'Probar la resiliencia inyectando fallos controlados', 'OBSV y K8S en preproducción', 'Ningún experimento en producción sin aprobación', 'Experimentos sin hipótesis escrita', 'CLO'),
    ('SLA', 'observabilidad', 'Observabilidad y operación', 'Tipo de proyecto: Observabilidad y operación. Objetivo: Publicar el estado de disponibilidad de los servicios. Dependencias: OBSV y el catálogo de servicios. Métrica de éxito: Página de estado actualizada en menos de 5 minutos.', 'Publicar el estado de disponibilidad de los servicios', 'OBSV y el catálogo de servicios', 'Página de estado actualizada en menos de 5 minutos', 'Métricas de disponibilidad mal calculadas', 'CLO'),
    ('MIGR', 'continuidad', 'Continuidad, copias y recuperación', 'Tipo de proyecto: Continuidad, copias y recuperación. Objetivo: Trasladar las cargas de trabajo locales al cloud. Dependencias: Inventario de aplicaciones y NET. Métrica de éxito: Ninguna carga migrada sin prueba de restauración.', 'Trasladar las cargas de trabajo locales al cloud', 'Inventario de aplicaciones y NET', 'Ninguna carga migrada sin prueba de restauración', 'Dependencias ocultas entre aplicaciones', 'CLO'),
    ('DSYS', 'sistema-diseno', 'Sistema de diseño y componentes', 'Tipo de proyecto: Sistema de diseño y componentes. Objetivo: Mantener el sistema de diseño y sus componentes. Dependencias: Tokens de marca y WEBAPP. Métrica de éxito: Ningún componente sin documentación ni prueba visual.', 'Mantener el sistema de diseño y sus componentes', 'Tokens de marca y WEBAPP', 'Ningún componente sin documentación ni prueba visual', 'Componentes duplicados por equipos', 'EXP'),
    ('UXR', 'investigacion-usuarios', 'Investigación de usuarios', 'Tipo de proyecto: Investigación de usuarios. Objetivo: Investigar las necesidades de los usuarios. Dependencias: Clientes piloto y el equipo de Producto. Métrica de éxito: Cinco entrevistas por ronda de investigación.', 'Investigar las necesidades de los usuarios', 'Clientes piloto y el equipo de Producto', 'Cinco entrevistas por ronda de investigación', 'Conclusiones sin muestra representativa', 'EXP'),
    ('PROTO', 'diseno-producto', 'Diseño de producto y flujos', 'Tipo de proyecto: Diseño de producto y flujos. Objetivo: Prototipar los flujos antes de desarrollarlos. Dependencias: DSYS y UXR. Métrica de éxito: Prototipo validado antes de cada épica.', 'Prototipar los flujos antes de desarrollarlos', 'DSYS y UXR', 'Prototipo validado antes de cada épica', 'Prototipos que no pasan a desarrollo', 'EXP'),
    ('A11Y', 'accesibilidad-i18n', 'Accesibilidad e internacionalización', 'Tipo de proyecto: Accesibilidad e internacionalización. Objetivo: Garantizar la accesibilidad de la plataforma. Dependencias: DSYS y pruebas automáticas. Métrica de éxito: Ningún fallo crítico de accesibilidad en producción.', 'Garantizar la accesibilidad de la plataforma', 'DSYS y pruebas automáticas', 'Ningún fallo crítico de accesibilidad en producción', 'Pruebas manuales insuficientes', 'EXP'),
    ('ONB', 'diseno-producto', 'Diseño de producto y flujos', 'Tipo de proyecto: Diseño de producto y flujos. Objetivo: Guiar a los clientes nuevos en sus primeros pasos. Dependencias: WEBAPP y NOTIF. Métrica de éxito: Activación en menos de 10 minutos en el 60% de los clientes.', 'Guiar a los clientes nuevos en sus primeros pasos', 'WEBAPP y NOTIF', 'Activación en menos de 10 minutos en el 60% de los clientes', 'Pasos del recorrido que dejan de existir', 'EXP'),
    ('DARK', 'sistema-diseno', 'Sistema de diseño y componentes', 'Tipo de proyecto: Sistema de diseño y componentes. Objetivo: Ofrecer modo oscuro y temas en toda la aplicación. Dependencias: DSYS. Métrica de éxito: Contraste de al menos 4,5:1 en ambos temas.', 'Ofrecer modo oscuro y temas en toda la aplicación', 'DSYS', 'Contraste de al menos 4,5:1 en ambos temas', 'Colores fijados fuera de los tokens', 'EXP'),
    ('I18N', 'accesibilidad-i18n', 'Accesibilidad e internacionalización', 'Tipo de proyecto: Accesibilidad e internacionalización. Objetivo: Traducir la aplicación a los idiomas de los mercados. Dependencias: Gestor de traducciones y DSYS. Métrica de éxito: Cobertura de traducción del 100% antes de publicar.', 'Traducir la aplicación a los idiomas de los mercados', 'Gestor de traducciones y DSYS', 'Cobertura de traducción del 100% antes de publicar', 'Textos que no caben en el diseño', 'EXP'),
    ('MOBX', 'investigacion-usuarios', 'Investigación de usuarios', 'Tipo de proyecto: Investigación de usuarios. Objetivo: Adaptar la experiencia de la aplicación a móviles. Dependencias: MOBA, MOBI y DSYS. Métrica de éxito: Puntuación de usabilidad móvil de al menos 80.', 'Adaptar la experiencia de la aplicación a móviles', 'MOBA, MOBI y DSYS', 'Puntuación de usabilidad móvil de al menos 80', 'Diferencias visuales entre plataformas', 'EXP'),
    ('CONT', 'contenidos-comunicacion', 'Contenidos y comunicación digital', 'Tipo de proyecto: Contenidos y comunicación digital. Objetivo: Gestionar los contenidos de ayuda y de producto. Dependencias: CMS corporativo y SRCH. Métrica de éxito: Contenido revisado cada seis meses.', 'Gestionar los contenidos de ayuda y de producto', 'CMS corporativo y SRCH', 'Contenido revisado cada seis meses', 'Contenidos duplicados entre idiomas', 'EXP'),
    ('FORM', 'diseno-producto', 'Diseño de producto y flujos', 'Tipo de proyecto: Diseño de producto y flujos. Objetivo: Diseñar formularios que reduzcan los errores de entrada. Dependencias: DSYS y validaciones de la API. Métrica de éxito: Tasa de errores de formulario inferior al 5%.', 'Diseñar formularios que reduzcan los errores de entrada', 'DSYS y validaciones de la API', 'Tasa de errores de formulario inferior al 5%', 'Validaciones distintas en cliente y servidor', 'EXP'),
    ('ICON', 'sistema-diseno', 'Sistema de diseño y componentes', 'Tipo de proyecto: Sistema de diseño y componentes. Objetivo: Mantener la biblioteca de iconografía. Dependencias: DSYS. Métrica de éxito: Todos los iconos con versión SVG y nombre semántico.', 'Mantener la biblioteca de iconografía', 'DSYS', 'Todos los iconos con versión SVG y nombre semántico', 'Iconos sin texto alternativo', 'EXP'),
    ('ANIM', 'sistema-diseno', 'Sistema de diseño y componentes', 'Tipo de proyecto: Sistema de diseño y componentes. Objetivo: Definir las microinteracciones de la aplicación. Dependencias: DSYS y pruebas de rendimiento. Métrica de éxito: Animaciones que no superan los 300 ms.', 'Definir las microinteracciones de la aplicación', 'DSYS y pruebas de rendimiento', 'Animaciones que no superan los 300 ms', 'Animaciones que afectan al rendimiento en móviles', 'EXP'),
    ('TOUR', 'diseno-producto', 'Diseño de producto y flujos', 'Tipo de proyecto: Diseño de producto y flujos. Objetivo: Crear recorridos guiados para funciones nuevas. Dependencias: ONB y CONT. Métrica de éxito: Recorrido completado por el 40% de los usuarios nuevos.', 'Crear recorridos guiados para funciones nuevas', 'ONB y CONT', 'Recorrido completado por el 40% de los usuarios nuevos', 'Recorridos que tapan contenido importante', 'EXP'),
    ('RESE', 'investigacion-usuarios', 'Investigación de usuarios', 'Tipo de proyecto: Investigación de usuarios. Objetivo: Organizar pruebas de usabilidad periódicas. Dependencias: UXR y clientes piloto. Métrica de éxito: Una ronda de pruebas por trimestre.', 'Organizar pruebas de usabilidad periódicas', 'UXR y clientes piloto', 'Una ronda de pruebas por trimestre', 'Resultados que no llegan a desarrollo', 'EXP'),
    ('BRAND', 'contenidos-comunicacion', 'Contenidos y comunicación digital', 'Tipo de proyecto: Contenidos y comunicación digital. Objetivo: Mantener la guía de marca digital. Dependencias: Equipo de comunicación corporativa. Métrica de éxito: Ninguna pieza digital fuera de la guía.', 'Mantener la guía de marca digital', 'Equipo de comunicación corporativa', 'Ninguna pieza digital fuera de la guía', 'Versiones antiguas del logotipo en uso', 'EXP'),
    ('EMAILT', 'contenidos-comunicacion', 'Contenidos y comunicación digital', 'Tipo de proyecto: Contenidos y comunicación digital. Objetivo: Diseñar las plantillas de correo transaccional. Dependencias: NOTIF y DSYS. Métrica de éxito: Plantillas probadas en los cuatro clientes de correo principales.', 'Diseñar las plantillas de correo transaccional', 'NOTIF y DSYS', 'Plantillas probadas en los cuatro clientes de correo principales', 'Plantillas que se rompen en clientes antiguos', 'EXP'),
    ('PERSO', 'investigacion-usuarios', 'Investigación de usuarios', 'Tipo de proyecto: Investigación de usuarios. Objetivo: Personalizar la experiencia según el perfil del usuario. Dependencias: Datos de uso y MDM de Plataforma de Datos. Métrica de éxito: Activación de la personalización en el 30% de los usuarios.', 'Personalizar la experiencia según el perfil del usuario', 'Datos de uso y MDM de Plataforma de Datos', 'Activación de la personalización en el 30% de los usuarios', 'Personalización sin consentimiento', 'EXP'),
    ('PAGES', 'contenidos-comunicacion', 'Contenidos y comunicación digital', 'Tipo de proyecto: Contenidos y comunicación digital. Objetivo: Diseñar las páginas públicas de marketing. Dependencias: CONT y CDN. Métrica de éxito: Puntuación de rendimiento superior a 90.', 'Diseñar las páginas públicas de marketing', 'CONT y CDN', 'Puntuación de rendimiento superior a 90', 'Páginas sin revisar tras cambios de marca', 'EXP'),
    ('WIDG', 'accesibilidad-i18n', 'Accesibilidad e internacionalización', 'Tipo de proyecto: Accesibilidad e internacionalización. Objetivo: Ofrecer widgets que se pueden embeber en sitios de clientes. Dependencias: APIG y DSYS. Métrica de éxito: Widgets con menos de 100 KB de peso.', 'Ofrecer widgets que se pueden embeber en sitios de clientes', 'APIG y DSYS', 'Widgets con menos de 100 KB de peso', 'Conflictos de estilos con sitios externos', 'EXP'),
    ('HELP', 'accesibilidad-i18n', 'Accesibilidad e internacionalización', 'Tipo de proyecto: Accesibilidad e internacionalización. Objetivo: Mantener el centro de ayuda de los clientes. Dependencias: CONT y SRCH. Métrica de éxito: Artículos resueltos sin contactar a soporte en el 70% de los casos.', 'Mantener el centro de ayuda de los clientes', 'CONT y SRCH', 'Artículos resueltos sin contactar a soporte en el 70% de los casos', 'Artículos obsoletos tras cambios de producto', 'EXP');

CREATE TEMP TABLE type_step (type_slug text NOT NULL, kind text NOT NULL, pos int NOT NULL, body text NOT NULL) ON COMMIT DROP;
INSERT INTO type_step (type_slug, kind, pos, body) VALUES
    ('cuadro-mando', 'entregable', 1, 'Entregable: Panel o informe publicado con sus filtros documentados'),
    ('cuadro-mando', 'entregable', 2, 'Entregable: Ficha de cada KPI con su propietario y su definición oficial'),
    ('cuadro-mando', 'entregable', 3, 'Entregable: Registro de las validaciones frente a la fuente de referencia'),
    ('cuadro-mando', 'operacion', 1, 'Programar la actualización después de la carga diaria, para tener datos antes de las 08:00'),
    ('cuadro-mando', 'operacion', 2, 'Revisar cada mes las consultas que superan los 3 segundos de carga'),
    ('cuadro-mando', 'operacion', 3, 'Comprobar tras cada cambio de esquema en Plataforma de Datos que el panel sigue siendo correcto'),
    ('cuadro-mando', 'operacion', 4, 'Archivar la versión anterior del panel cuando se publique una nueva'),
    ('cuadro-mando', 'construccion', 1, 'Definir la audiencia, las preguntas de negocio y el propietario de cada KPI'),
    ('cuadro-mando', 'construccion', 2, 'Confirmar en el catálogo oficial la definición de cada métrica antes de diseñar nada'),
    ('cuadro-mando', 'construccion', 3, 'Localizar las tablas Gold necesarias en el data warehouse y pedir el acceso'),
    ('cuadro-mando', 'construccion', 4, 'Diseñar el panel o el informe con los filtros acordados y el tiempo de carga objetivo'),
    ('cuadro-mando', 'construccion', 5, 'Validar las cifras con la fuente de referencia durante dos cierres consecutivos'),
    ('cuadro-mando', 'construccion', 6, 'Publicar con el nivel de acceso que indica la política de acceso a datos analíticos'),
    ('cuadro-mando', 'riesgo', 1, 'Definiciones de KPI distintas entre áreas'),
    ('cuadro-mando', 'riesgo', 2, 'Carga tardía del data warehouse que deja el panel sin datos'),
    ('cuadro-mando', 'riesgo', 3, 'Filtros que cambian el significado de la cifra'),
    ('cuadro-mando', 'checklist', 1, 'Cada KPI tiene definición oficial en el catálogo'),
    ('cuadro-mando', 'checklist', 2, 'Las cifras se han validado en dos cierres'),
    ('cuadro-mando', 'checklist', 3, 'El acceso se ha revisado según la política'),
    ('cuadro-mando', 'checklist', 4, 'El tiempo de carga se ha medido en condiciones reales'),
    ('cuadro-mando', 'metrica', 1, 'Tiempo de carga inferior a 3 segundos en el 95% de las consultas'),
    ('cuadro-mando', 'metrica', 2, 'Cero diferencias con la fuente de referencia tras cada publicación'),
    ('cuadro-mando', 'metrica', 3, 'Uso mensual por la audiencia prevista'),
    ('cuadro-mando', 'descripcion', 1, 'Paneles de dirección, cuadros de mando operativos e informes periódicos que consumen tablas Gold de Plataforma de Datos. Cuando la pregunta de negocio se responde con un panel que se actualiza solo o con un informe que se envía en una fecha fija.'),
    ('cuadro-mando', 'doc', 1, 'Tipo de proyecto: Cuadro de mando e informes'),
    ('cuadro-mando', 'doc', 2, 'Catálogo oficial de KPI'),
    ('cuadro-mando', 'doc', 3, 'Política de publicación de informes'),
    ('cuadro-mando', 'doc', 4, 'Guía de incidencias en cuadros de mando'),
    ('modelo-predictivo', 'entregable', 1, 'Entregable: Modelo versionado con su ficha técnica'),
    ('modelo-predictivo', 'entregable', 2, 'Entregable: Informe de validación con las métricas y los subgrupos revisados'),
    ('modelo-predictivo', 'entregable', 3, 'Entregable: Tabla de predicciones publicada y documentada'),
    ('modelo-predictivo', 'operacion', 1, 'Reentrenar cada mes, o antes si la deriva de los datos supera el 5%'),
    ('modelo-predictivo', 'operacion', 2, 'Vigilar cada semana la distribución de las variables de entrada'),
    ('modelo-predictivo', 'operacion', 3, 'Mantener la versión anterior durante dos meses por si hay que volver atrás'),
    ('modelo-predictivo', 'operacion', 4, 'Publicar las predicciones con la fecha de generación y la versión del modelo'),
    ('modelo-predictivo', 'construccion', 1, 'Formular la pregunta de negocio y la métrica objetivo en la ficha del proyecto'),
    ('modelo-predictivo', 'construccion', 2, 'Preparar el conjunto de entrenamiento desde las capas Silver o Gold'),
    ('modelo-predictivo', 'construccion', 3, 'Separar un conjunto de validación fijo que no cambie entre versiones'),
    ('modelo-predictivo', 'construccion', 4, 'Entrenar primero una línea base sencilla y después el modelo candidato'),
    ('modelo-predictivo', 'construccion', 5, 'Comparar con la métrica mínima acordada y documentar el resultado'),
    ('modelo-predictivo', 'construccion', 6, 'Revisar con Plataforma de Datos antes de publicar las predicciones'),
    ('modelo-predictivo', 'riesgo', 1, 'Deriva de datos tras cambios en el producto'),
    ('modelo-predictivo', 'riesgo', 2, 'Fuga de información del futuro en las variables de entrada'),
    ('modelo-predictivo', 'riesgo', 3, 'Sesgo en subgrupos de clientes poco representados'),
    ('modelo-predictivo', 'checklist', 1, 'La métrica mínima se alcanza en validación'),
    ('modelo-predictivo', 'checklist', 2, 'El conjunto de validación está fijo y documentado'),
    ('modelo-predictivo', 'checklist', 3, 'Plataforma de Datos ha revisado el modelo'),
    ('modelo-predictivo', 'checklist', 4, 'Existe un plan de reentrenamiento con responsable'),
    ('modelo-predictivo', 'metrica', 1, 'Métrica de validación igual o superior a la acordada'),
    ('modelo-predictivo', 'metrica', 2, 'Deriva inferior al 5%'),
    ('modelo-predictivo', 'metrica', 3, 'Predicciones entregadas dentro de la fecha prevista'),
    ('modelo-predictivo', 'descripcion', 1, 'Modelos de clasificación, previsión o segmentación que estiman un resultado futuro a partir de datos históricos. Cuando una decisión de negocio necesita una estimación por cliente, por región o por producto, y no solo una cifra del pasado.'),
    ('modelo-predictivo', 'doc', 1, 'Tipo de proyecto: Modelo predictivo'),
    ('modelo-predictivo', 'doc', 2, 'Estándares para modelos predictivos'),
    ('modelo-predictivo', 'doc', 3, 'Política de validación de métricas'),
    ('experimentacion', 'entregable', 1, 'Entregable: Plan de experimento con hipótesis y métricas'),
    ('experimentacion', 'entregable', 2, 'Entregable: Informe de resultados con intervalos de confianza'),
    ('experimentacion', 'entregable', 3, 'Entregable: Decisión registrada con su justificación'),
    ('experimentacion', 'operacion', 1, 'Revisar cada semana la salud del experimento: asignación y calidad de datos'),
    ('experimentacion', 'operacion', 2, 'Detectar experimentos que afecten a la misma pantalla al mismo tiempo'),
    ('experimentacion', 'operacion', 3, 'Cerrar los experimentos terminados y pedir la retirada de sus flags'),
    ('experimentacion', 'operacion', 4, 'Archivar el análisis en el catálogo de experimentos'),
    ('experimentacion', 'construccion', 1, 'Definir la hipótesis, la métrica principal y las métricas de control'),
    ('experimentacion', 'construccion', 2, 'Calcular el tamaño de muestra y la duración mínima del experimento'),
    ('experimentacion', 'construccion', 3, 'Coordinar la activación con los feature flags de Ingeniería de Software'),
    ('experimentacion', 'construccion', 4, 'Recoger los datos sin detener el experimento antes de tiempo'),
    ('experimentacion', 'construccion', 5, 'Analizar con el método acordado y registrar el resultado'),
    ('experimentacion', 'construccion', 6, 'Decidir y comunicar: adoptar, revertir o repetir'),
    ('experimentacion', 'riesgo', 1, 'Parar el experimento antes de tiempo por impaciencia'),
    ('experimentacion', 'riesgo', 2, 'Cambios simultáneos en el producto que contaminan el resultado'),
    ('experimentacion', 'riesgo', 3, 'Asignación desequilibrada entre variantes'),
    ('experimentacion', 'checklist', 1, 'Hipótesis y métrica principal escritas antes de empezar'),
    ('experimentacion', 'checklist', 2, 'Tamaño de muestra calculado'),
    ('experimentacion', 'checklist', 3, 'Métricas de control definidas'),
    ('experimentacion', 'checklist', 4, 'Flag retirado al cerrar el experimento'),
    ('experimentacion', 'metrica', 1, 'Potencia estadística de al menos el 80% antes de decidir'),
    ('experimentacion', 'metrica', 2, 'Decisión tomada en la fecha prevista'),
    ('experimentacion', 'metrica', 3, 'Ningún experimento cerrado con su flag activo'),
    ('experimentacion', 'descripcion', 1, 'Experimentos A/B y análisis de comportamiento de los usuarios para decidir qué cambios de producto se mantienen. Cuando se quiere saber si un cambio de producto mejora una métrica antes de extenderlo a todos los usuarios.'),
    ('experimentacion', 'doc', 1, 'Tipo de proyecto: Experimentación y análisis de producto'),
    ('experimentacion', 'doc', 2, 'Catálogo oficial de KPI'),
    ('experimentacion', 'doc', 3, 'Política de validación de métricas'),
    ('analisis-financiero', 'entregable', 1, 'Entregable: Modelo de escenarios con su tabla de supuestos'),
    ('analisis-financiero', 'entregable', 2, 'Entregable: Conciliación firmada con contabilidad'),
    ('analisis-financiero', 'entregable', 3, 'Entregable: Informe ejecutivo con los tres escenarios'),
    ('analisis-financiero', 'operacion', 1, 'Actualizar los escenarios cada trimestre con los datos reales'),
    ('analisis-financiero', 'operacion', 2, 'Registrar cada cambio de supuesto con su fecha y su responsable'),
    ('analisis-financiero', 'operacion', 3, 'Conciliar cada mes con contabilidad'),
    ('analisis-financiero', 'operacion', 4, 'Archivar cada versión de escenario aprobada'),
    ('analisis-financiero', 'construccion', 1, 'Acordar con Finanzas el perímetro, el calendario de cierre y la versión del plan contable'),
    ('analisis-financiero', 'construccion', 2, 'Conciliar las cifras con contabilidad antes de empezar cualquier análisis'),
    ('analisis-financiero', 'construccion', 3, 'Definir por escrito cada supuesto de escenario, con su responsable'),
    ('analisis-financiero', 'construccion', 4, 'Construir los escenarios base, optimista y pesimista'),
    ('analisis-financiero', 'construccion', 5, 'Validar los totales contra el cierre antes de publicar'),
    ('analisis-financiero', 'construccion', 6, 'Publicar el informe junto con la versión de supuestos utilizada'),
    ('analisis-financiero', 'riesgo', 1, 'Supuestos no documentados que nadie puede defender después'),
    ('analisis-financiero', 'riesgo', 2, 'Cambios tardíos en el plan contable'),
    ('analisis-financiero', 'riesgo', 3, 'Costes imputados de forma incorrecta entre productos'),
    ('analisis-financiero', 'checklist', 1, 'Supuestos documentados y con responsable'),
    ('analisis-financiero', 'checklist', 2, 'Diferencia cero con contabilidad al cierre'),
    ('analisis-financiero', 'checklist', 3, 'Tres escenarios publicados'),
    ('analisis-financiero', 'checklist', 4, 'Versión archivada en el repositorio de informes'),
    ('analisis-financiero', 'metrica', 1, 'Diferencia cero con contabilidad al cierre'),
    ('analisis-financiero', 'metrica', 2, 'Tres escenarios publicados cada trimestre'),
    ('analisis-financiero', 'metrica', 3, 'Supuestos con responsable en el 100% de los casos'),
    ('analisis-financiero', 'descripcion', 1, 'Reporting financiero, cálculo de rentabilidad por cliente y escenarios de presupuesto a doce meses. Cuando Finanzas necesita cifras conciliadas con contabilidad o escenarios de presupuesto con supuestos documentados.'),
    ('analisis-financiero', 'doc', 1, 'Tipo de proyecto: Análisis financiero y de escenarios'),
    ('analisis-financiero', 'doc', 2, 'Política de publicación de informes'),
    ('analisis-financiero', 'doc', 3, 'Catálogo oficial de KPI'),
    ('catalogo-analisis', 'entregable', 1, 'Entregable: Definición publicada con su propietario'),
    ('catalogo-analisis', 'entregable', 2, 'Entregable: Análisis validado con sus totales de control'),
    ('catalogo-analisis', 'entregable', 3, 'Entregable: Registro de revisiones trimestrales'),
    ('catalogo-analisis', 'operacion', 1, 'Revisar cada trimestre que cada definición sigue vigente'),
    ('catalogo-analisis', 'operacion', 2, 'Auditar los accesos a datos a nivel de cliente o de empleado'),
    ('catalogo-analisis', 'operacion', 3, 'Actualizar el análisis cuando cambie la fuente de datos'),
    ('catalogo-analisis', 'operacion', 4, 'Retirar las definiciones obsoletas avisando a los usuarios'),
    ('catalogo-analisis', 'construccion', 1, 'Identificar el dato de negocio y asignar su propietario'),
    ('catalogo-analisis', 'construccion', 2, 'Documentar la definición, la fuente, la frecuencia y el nivel de sensibilidad'),
    ('catalogo-analisis', 'construccion', 3, 'Aplicar las reglas de agregación: ningún grupo menor de cinco personas'),
    ('catalogo-analisis', 'construccion', 4, 'Publicar la definición en el catálogo oficial de KPI'),
    ('catalogo-analisis', 'construccion', 5, 'Crear el análisis o la extracción y validar sus totales con la fuente'),
    ('catalogo-analisis', 'construccion', 6, 'Revisar el resultado con el propietario antes de difundirlo'),
    ('catalogo-analisis', 'riesgo', 1, 'Definiciones paralelas en hojas de cálculo'),
    ('catalogo-analisis', 'riesgo', 2, 'Reidentificación por cruce de variables'),
    ('catalogo-analisis', 'riesgo', 3, 'Datos personales en comentarios de texto libre'),
    ('catalogo-analisis', 'checklist', 1, 'Propietario asignado'),
    ('catalogo-analisis', 'checklist', 2, 'Definición publicada en el catálogo'),
    ('catalogo-analisis', 'checklist', 3, 'Agregados con al menos cinco personas por grupo'),
    ('catalogo-analisis', 'checklist', 4, 'Revisión trimestral programada'),
    ('catalogo-analisis', 'metrica', 1, 'Propietario asignado al 100% de los datos'),
    ('catalogo-analisis', 'metrica', 2, 'Revisiones trimestrales al día'),
    ('catalogo-analisis', 'metrica', 3, 'Cero incidencias de privacidad'),
    ('catalogo-analisis', 'descripcion', 1, 'Definición oficial de indicadores, análisis de plantilla, de soporte y de texto libre, siempre con propietario y reglas de privacidad. Cuando un dato de negocio necesita una definición compartida o un análisis que pueda afectar a personas identificables.'),
    ('catalogo-analisis', 'doc', 1, 'Tipo de proyecto: Catálogo y análisis de datos de negocio'),
    ('catalogo-analisis', 'doc', 2, 'Catálogo oficial de KPI'),
    ('catalogo-analisis', 'doc', 3, 'Política de acceso a datos analíticos'),
    ('pipeline-batch', 'entregable', 1, 'Entregable: DAG documentado con su propietario'),
    ('pipeline-batch', 'entregable', 2, 'Entregable: Esquemas registrados en SCHM'),
    ('pipeline-batch', 'entregable', 3, 'Entregable: Panel de estado de la carga'),
    ('pipeline-batch', 'operacion', 1, 'Vigilar que la carga termina antes de las 06:00'),
    ('pipeline-batch', 'operacion', 2, 'Revisar cada semana los reintentos y los fallos recurrentes'),
    ('pipeline-batch', 'operacion', 3, 'Avisar a los consumidores con una semana de antelación ante cualquier cambio de esquema'),
    ('pipeline-batch', 'operacion', 4, 'Ejecutar cargas de recuperación cuando un lote falla y no se puede esperar al siguiente ciclo'),
    ('pipeline-batch', 'construccion', 1, 'Identificar el sistema de origen, su frecuencia de cambio y su propietario'),
    ('pipeline-batch', 'construccion', 2, 'Definir las capas Bronze, Silver y Gold del nuevo flujo'),
    ('pipeline-batch', 'construccion', 3, 'Registrar el esquema en el registro de esquemas antes de cargar datos'),
    ('pipeline-batch', 'construccion', 4, 'Implementar el DAG con reintentos y alertas en OBS'),
    ('pipeline-batch', 'construccion', 5, 'Probar con un volumen real en preproducción y comparar los totales con el origen'),
    ('pipeline-batch', 'construccion', 6, 'Activar en producción dentro de la ventana de carga, de 02:00 a 05:00'),
    ('pipeline-batch', 'riesgo', 1, 'Cambios de esquema en el sistema de origen sin aviso'),
    ('pipeline-batch', 'riesgo', 2, 'Cargas que terminan fuera de la ventana'),
    ('pipeline-batch', 'riesgo', 3, 'Duplicados causados por reintentos'),
    ('pipeline-batch', 'checklist', 1, 'Esquema registrado antes de cargar'),
    ('pipeline-batch', 'checklist', 2, 'Totales comparados con el origen'),
    ('pipeline-batch', 'checklist', 3, 'Alerta de fallo configurada'),
    ('pipeline-batch', 'checklist', 4, 'Ventana de carga respetada'),
    ('pipeline-batch', 'metrica', 1, 'El 99% de las cargas termina antes de las 06:00'),
    ('pipeline-batch', 'metrica', 2, 'Cero diferencias de totales con el origen'),
    ('pipeline-batch', 'metrica', 3, 'Reintentos inferiores al 2% de las ejecuciones'),
    ('pipeline-batch', 'descripcion', 1, 'Flujo nocturno que extrae datos de un sistema de gestión, los transforma por capas y los publica en el data warehouse. Cuando un sistema de origen no emite eventos en tiempo real y sus datos se necesitan cada mañana.'),
    ('pipeline-batch', 'doc', 1, 'Tipo de proyecto: Pipeline de ingesta por lotes'),
    ('pipeline-batch', 'doc', 2, 'Arquitectura de pipelines'),
    ('pipeline-batch', 'doc', 3, 'SLA de ingesta y calidad de datos'),
    ('pipeline-batch', 'doc', 4, 'Guía de incidencias en pipelines'),
    ('ingesta-streaming', 'entregable', 1, 'Entregable: Esquema del evento registrado'),
    ('ingesta-streaming', 'entregable', 2, 'Entregable: Topic configurado y documentado'),
    ('ingesta-streaming', 'entregable', 3, 'Entregable: Panel de retraso y de eventos descartados'),
    ('ingesta-streaming', 'operacion', 1, 'Vigilar el retraso cada minuto, con alertas en OBS'),
    ('ingesta-streaming', 'operacion', 2, 'Revisar cada día los eventos descartados y su causa'),
    ('ingesta-streaming', 'operacion', 3, 'Escalar las particiones antes de los picos previstos'),
    ('ingesta-streaming', 'operacion', 4, 'Reprocesar desde el bus cuando se detecta una pérdida'),
    ('ingesta-streaming', 'construccion', 1, 'Definir el tipo de evento, su clave de negocio y su esquema'),
    ('ingesta-streaming', 'construccion', 2, 'Acordar con los consumidores el retraso máximo tolerado'),
    ('ingesta-streaming', 'construccion', 3, 'Configurar el topic y las particiones según el volumen esperado'),
    ('ingesta-streaming', 'construccion', 4, 'Implementar la deduplicación por clave de evento'),
    ('ingesta-streaming', 'construccion', 5, 'Probar picos de tráfico en preproducción'),
    ('ingesta-streaming', 'construccion', 6, 'Activar en producción con monitorización del retraso'),
    ('ingesta-streaming', 'riesgo', 1, 'Picos de tráfico que superan las particiones'),
    ('ingesta-streaming', 'riesgo', 2, 'Reintentos que duplican eventos'),
    ('ingesta-streaming', 'riesgo', 3, 'Consumidores lentos que atrasan el bus'),
    ('ingesta-streaming', 'checklist', 1, 'Esquema registrado'),
    ('ingesta-streaming', 'checklist', 2, 'Deduplicación probada con reintentos'),
    ('ingesta-streaming', 'checklist', 3, 'Retraso medido en preproducción'),
    ('ingesta-streaming', 'checklist', 4, 'Alerta de retraso configurada'),
    ('ingesta-streaming', 'metrica', 1, 'Retraso inferior a 60 segundos en el 99% de los eventos'),
    ('ingesta-streaming', 'metrica', 2, 'Duplicados inferiores al 0,1%'),
    ('ingesta-streaming', 'metrica', 3, 'Cero pérdidas sin alerta asociada'),
    ('ingesta-streaming', 'descripcion', 1, 'Flujo continuo de eventos de negocio desde el bus hasta el lago de datos, con deduplicación y control de retraso. Cuando un proceso de negocio necesita reaccionar en minutos, por ejemplo un pedido, un pago o una incidencia de entrega.'),
    ('ingesta-streaming', 'doc', 1, 'Tipo de proyecto: Ingesta en tiempo real'),
    ('ingesta-streaming', 'doc', 2, 'Arquitectura de pipelines'),
    ('ingesta-streaming', 'doc', 3, 'Guía de incidencias en pipelines'),
    ('modelado-dwh', 'entregable', 1, 'Entregable: Modelo dimensional documentado'),
    ('modelado-dwh', 'entregable', 2, 'Entregable: Capa semántica con las métricas definidas'),
    ('modelado-dwh', 'entregable', 3, 'Entregable: Pruebas de totales publicadas'),
    ('modelado-dwh', 'operacion', 1, 'Revisar cada mes las consultas lentas y particionar las tablas grandes'),
    ('modelado-dwh', 'operacion', 2, 'Mantener la historia de las dimensiones sin reescribirla'),
    ('modelado-dwh', 'operacion', 3, 'Actualizar la documentación de cada tabla en el catálogo CAT'),
    ('modelado-dwh', 'operacion', 4, 'Avisar con antelación antes de cambiar el grano o las claves'),
    ('modelado-dwh', 'construccion', 1, 'Definir el proceso de negocio y el grano de la tabla de hechos'),
    ('modelado-dwh', 'construccion', 2, 'Diseñar las dimensiones con claves de negocio y su historia'),
    ('modelado-dwh', 'construccion', 3, 'Documentar las métricas en la capa semántica'),
    ('modelado-dwh', 'construccion', 4, 'Implementar la tabla y comparar los totales con la fuente'),
    ('modelado-dwh', 'construccion', 5, 'Probar las consultas de Analytics con datos reales'),
    ('modelado-dwh', 'construccion', 6, 'Publicar en Gold y avisar a los consumidores'),
    ('modelado-dwh', 'riesgo', 1, 'Tablas sin particionar que ralentizan las consultas'),
    ('modelado-dwh', 'riesgo', 2, 'Cambios retroactivos en dimensiones'),
    ('modelado-dwh', 'riesgo', 3, 'Métricas duplicadas fuera de la capa semántica'),
    ('modelado-dwh', 'checklist', 1, 'Grano documentado'),
    ('modelado-dwh', 'checklist', 2, 'Claves de negocio validadas'),
    ('modelado-dwh', 'checklist', 3, 'Totales conciliados con la fuente'),
    ('modelado-dwh', 'checklist', 4, 'Documentación en CAT'),
    ('modelado-dwh', 'metrica', 1, 'Refresco completo antes de las 07:00'),
    ('modelado-dwh', 'metrica', 2, 'Cero diferencias de totales con la fuente'),
    ('modelado-dwh', 'metrica', 3, 'Consultas de DASH inferiores a 3 segundos'),
    ('modelado-dwh', 'descripcion', 1, 'Diseño de las tablas de hechos y dimensiones, y de la capa semántica de métricas que consumen los cuadros de mando. Cuando una nueva área de negocio necesita métricas propias o cuando una métrica existente se calcula de varias formas.'),
    ('modelado-dwh', 'doc', 1, 'Tipo de proyecto: Modelado del data warehouse'),
    ('modelado-dwh', 'doc', 2, 'Arquitectura de pipelines'),
    ('modelado-dwh', 'doc', 3, 'Catálogo de datasets principales'),
    ('gobierno-calidad', 'entregable', 1, 'Entregable: Inventario con propietarios y niveles de sensibilidad'),
    ('gobierno-calidad', 'entregable', 2, 'Entregable: Reglas de calidad documentadas'),
    ('gobierno-calidad', 'entregable', 3, 'Entregable: Informe mensual de calidad'),
    ('gobierno-calidad', 'operacion', 1, 'Revisar cada semana las reglas en fallo'),
    ('gobierno-calidad', 'operacion', 2, 'Corregir los falsos positivos junto con el propietario del dato'),
    ('gobierno-calidad', 'operacion', 3, 'Auditar la clasificación de los datasets nuevos'),
    ('gobierno-calidad', 'operacion', 4, 'Actualizar el linaje tras cada cambio de pipeline'),
    ('gobierno-calidad', 'construccion', 1, 'Inventariar los datasets y asignar un propietario a cada uno'),
    ('gobierno-calidad', 'construccion', 2, 'Asignar el nivel de sensibilidad según la política de clasificación'),
    ('gobierno-calidad', 'construccion', 3, 'Definir las reglas de calidad críticas y las de aviso'),
    ('gobierno-calidad', 'construccion', 4, 'Implementar las reglas en cada carga'),
    ('gobierno-calidad', 'construccion', 5, 'Documentar el linaje en el catálogo CAT'),
    ('gobierno-calidad', 'construccion', 6, 'Revisar los resultados con los propietarios cada mes'),
    ('gobierno-calidad', 'riesgo', 1, 'Clasificaciones inconsistentes entre equipos'),
    ('gobierno-calidad', 'riesgo', 2, 'Falsos positivos que bloquean cargas válidas'),
    ('gobierno-calidad', 'riesgo', 3, 'Linaje desactualizado tras cambios'),
    ('gobierno-calidad', 'checklist', 1, 'Propietario en todos los datasets'),
    ('gobierno-calidad', 'checklist', 2, 'Nivel de sensibilidad asignado'),
    ('gobierno-calidad', 'checklist', 3, 'Reglas críticas activas en cada carga'),
    ('gobierno-calidad', 'checklist', 4, 'Linaje actualizado'),
    ('gobierno-calidad', 'metrica', 1, 'El 100% de las tablas con nivel de sensibilidad'),
    ('gobierno-calidad', 'metrica', 2, 'El 90% de las tablas con descripción y propietario'),
    ('gobierno-calidad', 'metrica', 3, 'Reglas críticas ejecutadas en cada carga'),
    ('gobierno-calidad', 'descripcion', 1, 'Inventario de datasets con propietarios, clasificación de sensibilidad, reglas de calidad y linaje documentado. Cuando se incorpora una nueva fuente de datos o cuando una regla de calidad falla con frecuencia.'),
    ('gobierno-calidad', 'doc', 1, 'Tipo de proyecto: Gobierno y calidad de datos'),
    ('gobierno-calidad', 'doc', 2, 'Política de clasificación de datos'),
    ('gobierno-calidad', 'doc', 3, 'SLA de ingesta y calidad de datos'),
    ('plataforma-servicios', 'entregable', 1, 'Entregable: Catálogo de servicios publicado'),
    ('plataforma-servicios', 'entregable', 2, 'Entregable: Documentación de acceso'),
    ('plataforma-servicios', 'entregable', 3, 'Entregable: Acuerdo de nivel de servicio'),
    ('plataforma-servicios', 'operacion', 1, 'Vigilar disponibilidad y límites de uso cada día'),
    ('plataforma-servicios', 'operacion', 2, 'Revisar las copias y hacer una restauración de prueba cada mes'),
    ('plataforma-servicios', 'operacion', 3, 'Atender las solicitudes de entornos de desarrollo con datos anonimizados'),
    ('plataforma-servicios', 'operacion', 4, 'Revisar el coste mensual por servicio'),
    ('plataforma-servicios', 'construccion', 1, 'Definir los servicios que expone la plataforma y quién los consume'),
    ('plataforma-servicios', 'construccion', 2, 'Modelar el coste y los límites de uso de cada servicio'),
    ('plataforma-servicios', 'construccion', 3, 'Configurar el acceso autenticado y la auditoría'),
    ('plataforma-servicios', 'construccion', 4, 'Probar disponibilidad y tiempos de respuesta en preproducción'),
    ('plataforma-servicios', 'construccion', 5, 'Publicar la documentación de acceso'),
    ('plataforma-servicios', 'construccion', 6, 'Activar con un acuerdo de nivel de servicio firmado'),
    ('plataforma-servicios', 'riesgo', 1, 'Consultas no acotadas que saturan la base de datos'),
    ('plataforma-servicios', 'riesgo', 2, 'Copias sin verificar durante meses'),
    ('plataforma-servicios', 'riesgo', 3, 'Entornos de desarrollo con datos sin anonimizar'),
    ('plataforma-servicios', 'checklist', 1, 'Acceso autenticado y auditado'),
    ('plataforma-servicios', 'checklist', 2, 'Copias verificadas'),
    ('plataforma-servicios', 'checklist', 3, 'Documentación publicada'),
    ('plataforma-servicios', 'checklist', 4, 'Coste por servicio medido'),
    ('plataforma-servicios', 'metrica', 1, 'Disponibilidad del 99,5% mensual'),
    ('plataforma-servicios', 'metrica', 2, 'Restauración de prueba completada cada mes'),
    ('plataforma-servicios', 'metrica', 3, 'Entorno de desarrollo disponible en menos de 30 minutos'),
    ('plataforma-servicios', 'descripcion', 1, 'Lago de datos, API de consulta, copias de los datos analíticos y entornos de desarrollo para los equipos. Cuando varios equipos necesitan acceder a los mismos datos de forma autenticada, o cuando hace falta un entorno de pruebas con datos.'),
    ('plataforma-servicios', 'doc', 1, 'Tipo de proyecto: Plataforma y servicios de datos'),
    ('plataforma-servicios', 'doc', 2, 'Política de retención y copias de los datos'),
    ('plataforma-servicios', 'doc', 3, 'Política de anonimización'),
    ('aplicacion', 'entregable', 1, 'Entregable: Aplicación desplegada en el entorno de producción'),
    ('aplicacion', 'entregable', 2, 'Entregable: Pruebas automatizadas con sus resultados'),
    ('aplicacion', 'entregable', 3, 'Entregable: Notas de versión para el equipo de soporte'),
    ('aplicacion', 'operacion', 1, 'Vigilar fallos fatales y tiempos de carga cada día'),
    ('aplicacion', 'operacion', 2, 'Publicar las versiones móviles en las tiendas con un plan de retirada de versiones antiguas'),
    ('aplicacion', 'operacion', 3, 'Atender los bugs según el proceso de resolución de bugs'),
    ('aplicacion', 'operacion', 4, 'Revisar cada mes las dependencias del cliente'),
    ('aplicacion', 'construccion', 1, 'Escribir la historia de usuario con criterios de aceptación medibles'),
    ('aplicacion', 'construccion', 2, 'Diseñar la arquitectura del cliente y los contratos con la API'),
    ('aplicacion', 'construccion', 3, 'Implementar los flujos con pruebas unitarias y de componentes'),
    ('aplicacion', 'construccion', 4, 'Ejecutar pruebas de extremo a extremo en preproducción'),
    ('aplicacion', 'construccion', 5, 'Revisar seguridad y accesibilidad antes de la entrega'),
    ('aplicacion', 'construccion', 6, 'Desplegar en producción según la guía de despliegues'),
    ('aplicacion', 'riesgo', 1, 'Regresiones en los flujos de facturación'),
    ('aplicacion', 'riesgo', 2, 'Fragmentación de dispositivos Android'),
    ('aplicacion', 'riesgo', 3, 'Cambios de políticas de las tiendas de aplicaciones'),
    ('aplicacion', 'checklist', 1, 'Criterios de aceptación cumplidos'),
    ('aplicacion', 'checklist', 2, 'Pruebas de extremo a extremo en preproducción'),
    ('aplicacion', 'checklist', 3, 'Revisión de seguridad realizada'),
    ('aplicacion', 'checklist', 4, 'Plan de vuelta atrás documentado'),
    ('aplicacion', 'metrica', 1, 'Carga inicial inferior a 2,5 segundos en móvil'),
    ('aplicacion', 'metrica', 2, 'Fallos fatales inferiores al 0,5% de las sesiones'),
    ('aplicacion', 'metrica', 3, 'Cobertura de pruebas del 80% en la lógica crítica'),
    ('aplicacion', 'descripcion', 1, 'Aplicaciones que usan los clientes directamente: la web de clientes, las aplicaciones móviles y el panel de administración. Cuando se necesita una nueva funcionalidad visible para el usuario final o una versión nueva de una aplicación.'),
    ('aplicacion', 'doc', 1, 'Tipo de proyecto: Aplicación web o móvil'),
    ('aplicacion', 'doc', 2, 'Guía de despliegues'),
    ('aplicacion', 'doc', 3, 'Política de calidad y pruebas'),
    ('aplicacion', 'doc', 4, 'Proceso de resolución de bugs'),
    ('api-servicio', 'entregable', 1, 'Entregable: Contrato publicado con su versión'),
    ('api-servicio', 'entregable', 2, 'Entregable: Pruebas de contrato en el pipeline'),
    ('api-servicio', 'entregable', 3, 'Entregable: Documentación de la API con ejemplos'),
    ('api-servicio', 'operacion', 1, 'Vigilar la latencia p95 y la tasa de errores'),
    ('api-servicio', 'operacion', 2, 'Gestionar las deprecaciones con seis meses de aviso'),
    ('api-servicio', 'operacion', 3, 'Revisar los límites de uso de los integradores cada mes'),
    ('api-servicio', 'operacion', 4, 'Actualizar el contrato cuando cambie el modelo de datos'),
    ('api-servicio', 'construccion', 1, 'Definir el contrato de la API antes de implementarla'),
    ('api-servicio', 'construccion', 2, 'Diseñar el versionado y los límites de uso por cliente'),
    ('api-servicio', 'construccion', 3, 'Implementar con pruebas de contrato'),
    ('api-servicio', 'construccion', 4, 'Medir la latencia en preproducción con carga simulada'),
    ('api-servicio', 'construccion', 5, 'Publicar la documentación y los ejemplos en el portal de documentación'),
    ('api-servicio', 'construccion', 6, 'Desplegar con despliegue gradual y una vuelta atrás probada'),
    ('api-servicio', 'riesgo', 1, 'Cambios incompatibles para los integradores'),
    ('api-servicio', 'riesgo', 2, 'Consultas costosas sin límite'),
    ('api-servicio', 'riesgo', 3, 'Datos obsoletos servidos desde la caché'),
    ('api-servicio', 'checklist', 1, 'Contrato revisado por los consumidores'),
    ('api-servicio', 'checklist', 2, 'Límites de uso configurados'),
    ('api-servicio', 'checklist', 3, 'Latencia medida en preproducción'),
    ('api-servicio', 'checklist', 4, 'Documentación publicada'),
    ('api-servicio', 'metrica', 1, 'Latencia p95 inferior a 200 ms'),
    ('api-servicio', 'metrica', 2, 'Ninguna ruta sin documentación'),
    ('api-servicio', 'metrica', 3, 'Errores 5xx inferiores al 0,1% de las peticiones'),
    ('api-servicio', 'descripcion', 1, 'Servicios que exponen datos y operaciones a otras aplicaciones y a los integradores externos. Cuando una aplicación o un tercero necesita una operación de negocio accesible por red de forma estable.'),
    ('api-servicio', 'doc', 1, 'Tipo de proyecto: API y servicio backend'),
    ('api-servicio', 'doc', 2, 'Requisitos de red de las APIs'),
    ('api-servicio', 'doc', 3, 'Política de versionado de la API'),
    ('integracion', 'entregable', 1, 'Entregable: Integración documentada con su flujo de errores'),
    ('integracion', 'entregable', 2, 'Entregable: Inventario de claves y destinos'),
    ('integracion', 'entregable', 3, 'Entregable: Panel de fallos por proveedor'),
    ('integracion', 'operacion', 1, 'Revisar cada semana las tasas de fallo del proveedor'),
    ('integracion', 'operacion', 2, 'Rotar las claves según la política de seguridad'),
    ('integracion', 'operacion', 3, 'Gestionar los eventos de webhooks cuyo destino está caído'),
    ('integracion', 'operacion', 4, 'Actualizar la integración cuando el proveedor cambie su API'),
    ('integracion', 'construccion', 1, 'Identificar al proveedor y su acuerdo de nivel de servicio'),
    ('integracion', 'construccion', 2, 'Diseñar los reintentos, la idempotencia y el tratamiento de errores'),
    ('integracion', 'construccion', 3, 'Guardar las claves en el gestor de secretos, nunca en el código'),
    ('integracion', 'construccion', 4, 'Probar con el entorno de pruebas (sandbox) del proveedor'),
    ('integracion', 'construccion', 5, 'Registrar la integración en el inventario de destinos y claves'),
    ('integracion', 'construccion', 6, 'Activar con monitorización de fallos y alerta'),
    ('integracion', 'riesgo', 1, 'Reintentos que duplican cobros'),
    ('integracion', 'riesgo', 2, 'Destinos caídos que saturan la cola de envíos'),
    ('integracion', 'riesgo', 3, 'Cambios no anunciados del proveedor'),
    ('integracion', 'checklist', 1, 'Idempotencia probada'),
    ('integracion', 'checklist', 2, 'Claves en el gestor de secretos'),
    ('integracion', 'checklist', 3, 'Sandbox validado'),
    ('integracion', 'checklist', 4, 'Monitorización y alertas configuradas'),
    ('integracion', 'metrica', 1, 'Pagos fallidos inferiores al 1,5%'),
    ('integracion', 'metrica', 2, 'Notificaciones entregadas en 60 segundos el 99% de las veces'),
    ('integracion', 'metrica', 3, 'Cero cobros duplicados'),
    ('integracion', 'descripcion', 1, 'Conexiones con proveedores externos de pagos, notificaciones, facturación y eventos hacia los sistemas de los clientes. Cuando la plataforma necesita un servicio que no se construye internamente o cuando un cliente quiere recibir eventos en sus propios sistemas.'),
    ('integracion', 'doc', 1, 'Tipo de proyecto: Integración con terceros'),
    ('integracion', 'doc', 2, 'Requisitos de red de las APIs'),
    ('integracion', 'doc', 3, 'Política de seguridad de aplicaciones'),
    ('plataforma-desarrollo', 'entregable', 1, 'Entregable: Pipeline documentada'),
    ('plataforma-desarrollo', 'entregable', 2, 'Entregable: Suite de pruebas con sus umbrales'),
    ('plataforma-desarrollo', 'entregable', 3, 'Entregable: Informe mensual de calidad'),
    ('plataforma-desarrollo', 'operacion', 1, 'Revisar las cuarentenas cada cinco días laborables'),
    ('plataforma-desarrollo', 'operacion', 2, 'Actualizar runners y herramientas cada mes'),
    ('plataforma-desarrollo', 'operacion', 3, 'Atender las solicitudes de otros equipos sobre la pipeline'),
    ('plataforma-desarrollo', 'operacion', 4, 'Medir la cobertura y los fallos por equipo'),
    ('plataforma-desarrollo', 'construccion', 1, 'Definir los pasos de la pipeline y su tiempo objetivo'),
    ('plataforma-desarrollo', 'construccion', 2, 'Configurar pruebas unitarias, de integración y de extremo a extremo'),
    ('plataforma-desarrollo', 'construccion', 3, 'Poner en cuarentena las pruebas inestables con un responsable'),
    ('plataforma-desarrollo', 'construccion', 4, 'Automatizar la actualización de dependencias'),
    ('plataforma-desarrollo', 'construccion', 5, 'Documentar la plataforma en el portal de documentación técnica'),
    ('plataforma-desarrollo', 'construccion', 6, 'Medir el tiempo de la pipeline cada semana'),
    ('plataforma-desarrollo', 'riesgo', 1, 'Pruebas inestables que bloquean entregas'),
    ('plataforma-desarrollo', 'riesgo', 2, 'Dependencias con vulnerabilidades abiertas'),
    ('plataforma-desarrollo', 'riesgo', 3, 'Runners saturados en los picos de entregas'),
    ('plataforma-desarrollo', 'checklist', 1, 'Tiempo de pipeline medido'),
    ('plataforma-desarrollo', 'checklist', 2, 'Cuarentena revisada'),
    ('plataforma-desarrollo', 'checklist', 3, 'Dependencias al día'),
    ('plataforma-desarrollo', 'checklist', 4, 'Documentación publicada'),
    ('plataforma-desarrollo', 'metrica', 1, 'Pipeline completa en menos de 12 minutos'),
    ('plataforma-desarrollo', 'metrica', 2, 'Dependencias críticas corregidas en 14 días'),
    ('plataforma-desarrollo', 'metrica', 3, 'Cuarentena inferior a cinco días laborables'),
    ('plataforma-desarrollo', 'descripcion', 1, 'Pipelines de integración continua, suites de pruebas, actualizaciones de dependencias y documentación técnica compartida. Cuando las entregas se bloquean por la lentitud o la inestabilidad de la pipeline, o cuando hay que mantener las dependencias de todos los equipos.'),
    ('plataforma-desarrollo', 'doc', 1, 'Tipo de proyecto: Plataforma de desarrollo y calidad'),
    ('plataforma-desarrollo', 'doc', 2, 'Política de calidad y pruebas'),
    ('plataforma-desarrollo', 'doc', 3, 'Convenciones de proyectos y tareas'),
    ('seguridad-acceso', 'entregable', 1, 'Entregable: Modelo de amenazas'),
    ('seguridad-acceso', 'entregable', 2, 'Entregable: Matriz de roles y permisos'),
    ('seguridad-acceso', 'entregable', 3, 'Entregable: Informe de revisión de seguridad'),
    ('seguridad-acceso', 'operacion', 1, 'Revisar los accesos cada trimestre'),
    ('seguridad-acceso', 'operacion', 2, 'Corregir las vulnerabilidades críticas en 14 días'),
    ('seguridad-acceso', 'operacion', 3, 'Revisar los registros de auditoría de acciones administrativas'),
    ('seguridad-acceso', 'operacion', 4, 'Revisar cada mes los hallazgos aceptados como riesgo'),
    ('seguridad-acceso', 'construccion', 1, 'Modelar las amenazas de la aplicación o del servicio'),
    ('seguridad-acceso', 'construccion', 2, 'Definir roles y permisos mínimos para cada uno'),
    ('seguridad-acceso', 'construccion', 3, 'Integrar la autenticación con el inicio de sesión único corporativo'),
    ('seguridad-acceso', 'construccion', 4, 'Revisar la aplicación con el nivel 2 de OWASP ASVS'),
    ('seguridad-acceso', 'construccion', 5, 'Registrar cada hallazgo con fecha y responsable'),
    ('seguridad-acceso', 'construccion', 6, 'Aprobar la entrega con la revisión de seguridad firmada'),
    ('seguridad-acceso', 'riesgo', 1, 'Sesiones que no caducan tras una baja'),
    ('seguridad-acceso', 'riesgo', 2, 'Permisos excesivos para los roles de soporte'),
    ('seguridad-acceso', 'riesgo', 3, 'Hallazgos aceptados sin fecha de revisión'),
    ('seguridad-acceso', 'checklist', 1, 'Modelo de amenazas revisado'),
    ('seguridad-acceso', 'checklist', 2, 'MFA activo para cuentas internas'),
    ('seguridad-acceso', 'checklist', 3, 'Hallazgos críticos cerrados'),
    ('seguridad-acceso', 'checklist', 4, 'Roles con permisos mínimos'),
    ('seguridad-acceso', 'metrica', 1, 'Cero hallazgos críticos abiertos en producción'),
    ('seguridad-acceso', 'metrica', 2, 'Cero cuentas internas sin MFA'),
    ('seguridad-acceso', 'metrica', 3, 'Acciones administrativas auditadas al 100%'),
    ('seguridad-acceso', 'descripcion', 1, 'Inicio de sesión único, roles y permisos, revisión de seguridad de las aplicaciones y gestión de hallazgos. Cuando una aplicación nueva maneja datos sensibles o cuando hay que revisar permisos y sesiones de la plataforma.'),
    ('seguridad-acceso', 'doc', 1, 'Tipo de proyecto: Seguridad, identidad y acceso'),
    ('seguridad-acceso', 'doc', 2, 'Política de seguridad de aplicaciones'),
    ('seguridad-acceso', 'doc', 3, 'Guía de despliegues'),
    ('contenedores', 'entregable', 1, 'Entregable: Clúster configurado y documentado'),
    ('contenedores', 'entregable', 2, 'Entregable: Plantillas de namespace versionadas'),
    ('contenedores', 'entregable', 3, 'Entregable: Guía de operación del clúster'),
    ('contenedores', 'operacion', 1, 'Revisar cuotas y consumo cada semana'),
    ('contenedores', 'operacion', 2, 'Actualizar la versión del clúster cada tres meses, antes de que termine su soporte'),
    ('contenedores', 'operacion', 3, 'Vigilar reinicios de pods y de nodos'),
    ('contenedores', 'operacion', 4, 'Atender las solicitudes de ampliación de cuota con una tarea en el proyecto K8S'),
    ('contenedores', 'construccion', 1, 'Definir los namespaces y las cuotas por entorno y por organización'),
    ('contenedores', 'construccion', 2, 'Configurar las redes y las políticas de tráfico entre namespaces'),
    ('contenedores', 'construccion', 3, 'Desplegar con plantillas revisadas y versionadas en el repositorio de infraestructura'),
    ('contenedores', 'construccion', 4, 'Probar el escalado y la recuperación en preproducción'),
    ('contenedores', 'construccion', 5, 'Documentar el procedimiento en la guía de Kubernetes'),
    ('contenedores', 'construccion', 6, 'Activar en producción en la ventana acordada'),
    ('contenedores', 'riesgo', 1, 'Cuotas agotadas en los picos de carga'),
    ('contenedores', 'riesgo', 2, 'Versiones del clúster sin soporte'),
    ('contenedores', 'riesgo', 3, 'Nodos sin plan de reemplazo'),
    ('contenedores', 'checklist', 1, 'Cuotas definidas por namespace'),
    ('contenedores', 'checklist', 2, 'Escalado probado'),
    ('contenedores', 'checklist', 3, 'Versión del clúster dentro de soporte'),
    ('contenedores', 'checklist', 4, 'Documentación actualizada'),
    ('contenedores', 'metrica', 1, 'Disponibilidad del clúster del 99,9% mensual'),
    ('contenedores', 'metrica', 2, 'Despliegue completo en menos de 15 minutos'),
    ('contenedores', 'metrica', 3, 'Ninguna versión del clúster sin soporte'),
    ('contenedores', 'descripcion', 1, 'Clústeres Kubernetes gestionados con sus namespaces, cuotas, redes y procesos de actualización. Cuando una aplicación nueva necesita un entorno de ejecución propio o cuando hay que ampliar la capacidad de un clúster.'),
    ('contenedores', 'doc', 1, 'Tipo de proyecto: Plataforma de contenedores'),
    ('contenedores', 'doc', 2, 'Guía de despliegues en Kubernetes'),
    ('contenedores', 'doc', 3, 'Inventario de activos principales'),
    ('infraestructura-codigo', 'entregable', 1, 'Entregable: Módulos documentados'),
    ('infraestructura-codigo', 'entregable', 2, 'Entregable: Estado remoto configurado y protegido'),
    ('infraestructura-codigo', 'entregable', 3, 'Entregable: Registro de cambios del entorno'),
    ('infraestructura-codigo', 'operacion', 1, 'Detectar derivas entre el código y la infraestructura real'),
    ('infraestructura-codigo', 'operacion', 2, 'Revisar los estados bloqueados y su causa'),
    ('infraestructura-codigo', 'operacion', 3, 'Actualizar los módulos cuando cambien las versiones del proveedor cloud'),
    ('infraestructura-codigo', 'operacion', 4, 'Retirar los recursos sin propietario'),
    ('infraestructura-codigo', 'construccion', 1, 'Escribir los módulos de Terraform con variables documentadas'),
    ('infraestructura-codigo', 'construccion', 2, 'Revisar cada cambio con al menos dos personas'),
    ('infraestructura-codigo', 'construccion', 3, 'Generar y revisar el plan antes de aplicarlo'),
    ('infraestructura-codigo', 'construccion', 4, 'Aplicar primero en desarrollo y después en preproducción'),
    ('infraestructura-codigo', 'construccion', 5, 'Registrar el cambio en el repositorio con su motivo'),
    ('infraestructura-codigo', 'construccion', 6, 'Aplicar en producción en la ventana acordada'),
    ('infraestructura-codigo', 'riesgo', 1, 'Cambios manuales fuera de Terraform'),
    ('infraestructura-codigo', 'riesgo', 2, 'Estados bloqueados por ejecuciones interrumpidas'),
    ('infraestructura-codigo', 'riesgo', 3, 'Recursos huérfanos que siguen generando coste'),
    ('infraestructura-codigo', 'checklist', 1, 'Plan revisado por dos personas'),
    ('infraestructura-codigo', 'checklist', 2, 'Cambio aplicado primero en desarrollo'),
    ('infraestructura-codigo', 'checklist', 3, 'Ningún cambio manual fuera de Terraform'),
    ('infraestructura-codigo', 'checklist', 4, 'Recursos con propietario'),
    ('infraestructura-codigo', 'metrica', 1, 'Ningún cambio manual en producción'),
    ('infraestructura-codigo', 'metrica', 2, 'Recursos con etiqueta de propietario al 100%'),
    ('infraestructura-codigo', 'metrica', 3, 'Derivas corregidas en 48 horas'),
    ('infraestructura-codigo', 'descripcion', 1, 'Módulos de Terraform que definen la infraestructura, con revisión de cambios, estado remoto y propietario de cada recurso. Cuando se crea un recurso nuevo en la nube o cuando hay que reproducir un entorno completo de forma idéntica.'),
    ('infraestructura-codigo', 'doc', 1, 'Tipo de proyecto: Infraestructura como código'),
    ('infraestructura-codigo', 'doc', 2, 'Red corporativa'),
    ('infraestructura-codigo', 'doc', 3, 'Política de acceso a la infraestructura'),
    ('observabilidad', 'entregable', 1, 'Entregable: Paneles por servicio con su documentación'),
    ('observabilidad', 'entregable', 2, 'Entregable: Alertas con escalado asignado'),
    ('observabilidad', 'entregable', 3, 'Entregable: Página de estado publicada'),
    ('observabilidad', 'operacion', 1, 'Revisar las alertas falsas cada semana y ajustar sus umbrales'),
    ('observabilidad', 'operacion', 2, 'Ajustar los umbrales tras cambios importantes de carga'),
    ('observabilidad', 'operacion', 3, 'Publicar el estado de los servicios en la página de estado'),
    ('observabilidad', 'operacion', 4, 'Revisar el coste de los logs cada mes'),
    ('observabilidad', 'construccion', 1, 'Definir los servicios a vigilar y sus objetivos de nivel de servicio'),
    ('observabilidad', 'construccion', 2, 'Configurar métricas, trazas y logs con el mismo identificador de petición'),
    ('observabilidad', 'construccion', 3, 'Crear alertas con responsable y escalado definidos'),
    ('observabilidad', 'construccion', 4, 'Probar las alertas con fallos simulados'),
    ('observabilidad', 'construccion', 5, 'Documentar el panel de cada servicio'),
    ('observabilidad', 'construccion', 6, 'Activar y revisar el ruido de las alertas la primera semana'),
    ('observabilidad', 'riesgo', 1, 'Alertas ruidosas que acaban silenciadas'),
    ('observabilidad', 'riesgo', 2, 'Coste de logs descontrolado'),
    ('observabilidad', 'riesgo', 3, 'Métricas de disponibilidad mal calculadas'),
    ('observabilidad', 'checklist', 1, 'Objetivos definidos'),
    ('observabilidad', 'checklist', 2, 'Alertas probadas con fallos simulados'),
    ('observabilidad', 'checklist', 3, 'Escalado asignado'),
    ('observabilidad', 'checklist', 4, 'Panel documentado'),
    ('observabilidad', 'metrica', 1, 'Alerta crítica en menos de 3 minutos'),
    ('observabilidad', 'metrica', 2, 'Página de estado actualizada en 5 minutos'),
    ('observabilidad', 'metrica', 3, 'Falsos positivos inferiores al 10%'),
    ('observabilidad', 'descripcion', 1, 'Métricas, trazas, logs, alertas con escalado y página de estado público de los servicios. Cuando un servicio nuevo entra en producción o cuando las alertas se disparan sin dar información útil.'),
    ('observabilidad', 'doc', 1, 'Tipo de proyecto: Observabilidad y operación'),
    ('observabilidad', 'doc', 2, 'Guardia y escalado'),
    ('continuidad', 'entregable', 1, 'Entregable: Plan de recuperación del servicio'),
    ('continuidad', 'entregable', 2, 'Entregable: Procedimiento de restauración verificado'),
    ('continuidad', 'entregable', 3, 'Entregable: Informe del último simulacro'),
    ('continuidad', 'operacion', 1, 'Verificar cada día que las copias se han completado'),
    ('continuidad', 'operacion', 2, 'Restaurar una copia de prueba cada mes'),
    ('continuidad', 'operacion', 3, 'Hacer el simulacro completo cada seis meses'),
    ('continuidad', 'operacion', 4, 'Actualizar el plan tras cada cambio de arquitectura'),
    ('continuidad', 'construccion', 1, 'Clasificar el servicio por criticidad'),
    ('continuidad', 'construccion', 2, 'Definir el RPO y el RTO acordados con el negocio'),
    ('continuidad', 'construccion', 3, 'Configurar las copias y su período de retención'),
    ('continuidad', 'construccion', 4, 'Probar la restauración en un entorno aislado'),
    ('continuidad', 'construccion', 5, 'Documentar el procedimiento de recuperación paso a paso'),
    ('continuidad', 'construccion', 6, 'Programar el simulacro en el plan de recuperación'),
    ('continuidad', 'riesgo', 1, 'Copias que nadie ha comprobado que se pueden restaurar'),
    ('continuidad', 'riesgo', 2, 'Plan de recuperación desactualizado'),
    ('continuidad', 'riesgo', 3, 'Dependencias ocultas entre aplicaciones'),
    ('continuidad', 'checklist', 1, 'RPO y RTO acordados por escrito'),
    ('continuidad', 'checklist', 2, 'Restauración probada en entorno aislado'),
    ('continuidad', 'checklist', 3, 'Retención configurada'),
    ('continuidad', 'checklist', 4, 'Simulacro programado'),
    ('continuidad', 'metrica', 1, 'RPO de una hora'),
    ('continuidad', 'metrica', 2, 'RTO de cuatro horas'),
    ('continuidad', 'metrica', 3, 'Simulacro completado cada seis meses'),
    ('continuidad', 'descripcion', 1, 'Copias de seguridad, planes de recuperación ante desastres y simulacros periódicos con su informe. Cuando un servicio pasa a ser crítico, cuando cambia su arquitectura o cuando una auditoría pide evidencias de recuperación.'),
    ('continuidad', 'doc', 1, 'Tipo de proyecto: Continuidad, copias y recuperación'),
    ('continuidad', 'doc', 2, 'Política de copias y recuperación'),
    ('continuidad', 'doc', 3, 'Inventario de activos principales'),
    ('seguridad-accesos', 'entregable', 1, 'Entregable: Matriz de accesos por rol'),
    ('seguridad-accesos', 'entregable', 2, 'Entregable: Configuración de red documentada'),
    ('seguridad-accesos', 'entregable', 3, 'Entregable: Registro de excepciones con fecha de revisión'),
    ('seguridad-accesos', 'operacion', 1, 'Revisar los accesos privilegiados cada trimestre'),
    ('seguridad-accesos', 'operacion', 2, 'Aplicar los parches críticos en un máximo de 72 horas'),
    ('seguridad-accesos', 'operacion', 3, 'Responder a las alertas de SECOP según su severidad'),
    ('seguridad-accesos', 'operacion', 4, 'Renovar los certificados antes de su caducidad'),
    ('seguridad-accesos', 'construccion', 1, 'Definir los accesos necesarios por rol y por entorno'),
    ('seguridad-accesos', 'construccion', 2, 'Configurar MFA y privilegios mínimos'),
    ('seguridad-accesos', 'construccion', 3, 'Configurar las reglas de red y de CDN con cifrado en tránsito'),
    ('seguridad-accesos', 'construccion', 4, 'Aplicar los parches de la línea base'),
    ('seguridad-accesos', 'construccion', 5, 'Revisar la configuración con un escaneo de seguridad'),
    ('seguridad-accesos', 'construccion', 6, 'Documentar cada excepción en el registro de excepciones'),
    ('seguridad-accesos', 'riesgo', 1, 'Roles con permisos excesivos'),
    ('seguridad-accesos', 'riesgo', 2, 'Certificados caducados que cortan el servicio'),
    ('seguridad-accesos', 'riesgo', 3, 'Parches críticos sin aplicar durante semanas'),
    ('seguridad-accesos', 'checklist', 1, 'MFA activo en las cuentas privilegiadas'),
    ('seguridad-accesos', 'checklist', 2, 'Privilegios mínimos aplicados'),
    ('seguridad-accesos', 'checklist', 3, 'Parches críticos aplicados'),
    ('seguridad-accesos', 'checklist', 4, 'Certificados vigentes'),
    ('seguridad-accesos', 'metrica', 1, 'MFA en el 100% de las cuentas privilegiadas'),
    ('seguridad-accesos', 'metrica', 2, 'Parches críticos aplicados en 72 horas'),
    ('seguridad-accesos', 'metrica', 3, 'Respuesta inicial a incidentes críticos en 30 minutos'),
    ('seguridad-accesos', 'descripcion', 1, 'Cuentas privilegiadas, MFA, reglas de red y CDN, parches de la línea base y respuesta a incidentes de seguridad. Cuando se abre un acceso nuevo a la infraestructura, cuando se publica un servicio en internet o cuando hay un parche crítico.'),
    ('seguridad-accesos', 'doc', 1, 'Tipo de proyecto: Seguridad perimetral y accesos'),
    ('seguridad-accesos', 'doc', 2, 'Política de acceso a la infraestructura'),
    ('seguridad-accesos', 'doc', 3, 'Política de parches'),
    ('diseno-producto', 'entregable', 1, 'Entregable: Mapa de flujos aprobado'),
    ('diseno-producto', 'entregable', 2, 'Entregable: Prototipo validado con usuarios'),
    ('diseno-producto', 'entregable', 3, 'Entregable: Especificación de entrega con criterios de aceptación'),
    ('diseno-producto', 'operacion', 1, 'Revisar el flujo cuando cambie una métrica de uso'),
    ('diseno-producto', 'operacion', 2, 'Actualizar el prototipo cuando cambie el producto'),
    ('diseno-producto', 'operacion', 3, 'Medir la activación del flujo tras su publicación'),
    ('diseno-producto', 'operacion', 4, 'Archivar los prototipos descartados con el motivo del descarte'),
    ('diseno-producto', 'construccion', 1, 'Describir el problema y el usuario objetivo con datos de uso'),
    ('diseno-producto', 'construccion', 2, 'Mapear el flujo actual y el flujo deseado'),
    ('diseno-producto', 'construccion', 3, 'Prototipar las pantallas clave, incluidos los estados de error'),
    ('diseno-producto', 'construccion', 4, 'Validar el prototipo con usuarios antes de escribir la especificación'),
    ('diseno-producto', 'construccion', 5, 'Preparar la entrega con las especificaciones y los criterios de aceptación'),
    ('diseno-producto', 'construccion', 6, 'Aprobar con Producto antes de abrir la épica'),
    ('diseno-producto', 'riesgo', 1, 'Prototipos que no pasan a desarrollo'),
    ('diseno-producto', 'riesgo', 2, 'Flujos que tapan contenido importante'),
    ('diseno-producto', 'riesgo', 3, 'Decisiones tomadas sin datos de uso'),
    ('diseno-producto', 'checklist', 1, 'Usuario objetivo definido con datos'),
    ('diseno-producto', 'checklist', 2, 'Prototipo validado'),
    ('diseno-producto', 'checklist', 3, 'Accesibilidad revisada'),
    ('diseno-producto', 'checklist', 4, 'Entrega aprobada por Producto'),
    ('diseno-producto', 'metrica', 1, 'Prototipo validado antes de cada épica'),
    ('diseno-producto', 'metrica', 2, 'Activación superior al 60% de los usuarios nuevos'),
    ('diseno-producto', 'metrica', 3, 'Pantallas revisadas por accesibilidad al 100%'),
    ('diseno-producto', 'descripcion', 1, 'Definición de los flujos de usuario, prototipos validados y especificaciones entregadas a desarrollo. Cuando se va a construir una funcionalidad nueva o cuando un flujo existente tiene una métrica de uso preocupante.'),
    ('diseno-producto', 'doc', 1, 'Tipo de proyecto: Diseño de producto y flujos'),
    ('diseno-producto', 'doc', 2, 'Entrega de diseño a desarrollo'),
    ('diseno-producto', 'doc', 3, 'Guía del sistema de diseño'),
    ('sistema-diseno', 'entregable', 1, 'Entregable: Componente documentado con ejemplos'),
    ('sistema-diseno', 'entregable', 2, 'Entregable: Pruebas visuales en la pipeline'),
    ('sistema-diseno', 'entregable', 3, 'Entregable: Notas de versión para Frontend'),
    ('sistema-diseno', 'operacion', 1, 'Revisar cada trimestre los componentes duplicados'),
    ('sistema-diseno', 'operacion', 2, 'Actualizar las pruebas visuales tras cambios de navegador'),
    ('sistema-diseno', 'operacion', 3, 'Retirar los componentes sin uso con aviso previo'),
    ('sistema-diseno', 'operacion', 4, 'Mantener la compatibilidad entre versiones menores'),
    ('sistema-diseno', 'construccion', 1, 'Definir el componente y todos sus estados'),
    ('sistema-diseno', 'construccion', 2, 'Usar solo los tokens de marca para colores, tipografía y espaciado'),
    ('sistema-diseno', 'construccion', 3, 'Documentar el uso correcto y las excepciones permitidas'),
    ('sistema-diseno', 'construccion', 4, 'Crear las pruebas visuales en los navegadores soportados'),
    ('sistema-diseno', 'construccion', 5, 'Publicar en DSYS con su número de versión'),
    ('sistema-diseno', 'construccion', 6, 'Avisar a los equipos de Frontend del cambio y de su impacto'),
    ('sistema-diseno', 'riesgo', 1, 'Componentes duplicados por equipos que no conocen el sistema'),
    ('sistema-diseno', 'riesgo', 2, 'Colores fijados fuera de los tokens'),
    ('sistema-diseno', 'riesgo', 3, 'Cambios visuales no anunciados que rompen pantallas'),
    ('sistema-diseno', 'checklist', 1, 'Usa tokens de marca'),
    ('sistema-diseno', 'checklist', 2, 'Todos los estados documentados'),
    ('sistema-diseno', 'checklist', 3, 'Prueba visual creada'),
    ('sistema-diseno', 'checklist', 4, 'Versión publicada y anunciada'),
    ('sistema-diseno', 'metrica', 1, 'Ningún componente sin documentación'),
    ('sistema-diseno', 'metrica', 2, 'Contraste de 4,5:1 en ambos temas'),
    ('sistema-diseno', 'metrica', 3, 'Componentes duplicados retirados cada trimestre'),
    ('sistema-diseno', 'descripcion', 1, 'Componentes reutilizables, tokens de marca, documentación y pruebas visuales publicados en DSYS. Cuando varios equipos construyen la misma pieza de interfaz por separado o cuando hay que cambiar un estilo en toda la aplicación.'),
    ('sistema-diseno', 'doc', 1, 'Tipo de proyecto: Sistema de diseño y componentes'),
    ('sistema-diseno', 'doc', 2, 'Guía del sistema de diseño'),
    ('sistema-diseno', 'doc', 3, 'Política de marca digital'),
    ('investigacion-usuarios', 'entregable', 1, 'Entregable: Guion de sesión aprobado'),
    ('investigacion-usuarios', 'entregable', 2, 'Entregable: Informe de hallazgos con severidad'),
    ('investigacion-usuarios', 'entregable', 3, 'Entregable: Hallazgos registrados como tareas o bugs'),
    ('investigacion-usuarios', 'operacion', 1, 'Realizar una ronda de pruebas cada trimestre'),
    ('investigacion-usuarios', 'operacion', 2, 'Archivar las grabaciones con el consentimiento firmado'),
    ('investigacion-usuarios', 'operacion', 3, 'Convertir cada hallazgo crítico en un bug o una tarea'),
    ('investigacion-usuarios', 'operacion', 4, 'Revisar la adopción de los cambios propuestos en la ronda siguiente'),
    ('investigacion-usuarios', 'construccion', 1, 'Definir la pregunta de investigación y el método'),
    ('investigacion-usuarios', 'construccion', 2, 'Reclutar cinco participantes representativos por ronda'),
    ('investigacion-usuarios', 'construccion', 3, 'Preparar el guion de sesión y las tareas'),
    ('investigacion-usuarios', 'construccion', 4, 'Realizar las sesiones y registrar las observaciones'),
    ('investigacion-usuarios', 'construccion', 5, 'Sintetizar los hallazgos por severidad'),
    ('investigacion-usuarios', 'construccion', 6, 'Compartir resultados con Producto y Diseño'),
    ('investigacion-usuarios', 'riesgo', 1, 'Muestra no representativa de los clientes reales'),
    ('investigacion-usuarios', 'riesgo', 2, 'Conclusiones sin datos que las respalden'),
    ('investigacion-usuarios', 'riesgo', 3, 'Resultados que no llegan a desarrollo'),
    ('investigacion-usuarios', 'checklist', 1, 'Consentimiento firmado por cada participante'),
    ('investigacion-usuarios', 'checklist', 2, 'Cinco participantes por ronda'),
    ('investigacion-usuarios', 'checklist', 3, 'Hallazgos con severidad asignada'),
    ('investigacion-usuarios', 'checklist', 4, 'Tareas creadas en el proyecto'),
    ('investigacion-usuarios', 'metrica', 1, 'Una ronda de pruebas por trimestre'),
    ('investigacion-usuarios', 'metrica', 2, 'Hallazgos críticos convertidos en tareas al 100%'),
    ('investigacion-usuarios', 'metrica', 3, 'Cinco participantes por ronda'),
    ('investigacion-usuarios', 'descripcion', 1, 'Entrevistas y pruebas de usabilidad con clientes piloto, síntesis de hallazgos y conversión en tareas. Cuando una decisión de producto depende de cómo entienden los usuarios una pantalla o un proceso.'),
    ('investigacion-usuarios', 'doc', 1, 'Tipo de proyecto: Investigación de usuarios'),
    ('investigacion-usuarios', 'doc', 2, 'Política de usabilidad'),
    ('accesibilidad-i18n', 'entregable', 1, 'Entregable: Informe de accesibilidad con los criterios revisados'),
    ('accesibilidad-i18n', 'entregable', 2, 'Entregable: Catálogo de cadenas traducidas por idioma'),
    ('accesibilidad-i18n', 'entregable', 3, 'Entregable: Excepciones documentadas con su justificación'),
    ('accesibilidad-i18n', 'operacion', 1, 'Revisar cada entrega con lector de pantalla'),
    ('accesibilidad-i18n', 'operacion', 2, 'Actualizar las traducciones con cada cambio de texto'),
    ('accesibilidad-i18n', 'operacion', 3, 'Medir la cobertura de idiomas cada mes'),
    ('accesibilidad-i18n', 'operacion', 4, 'Revisar el contraste de cada color nuevo'),
    ('accesibilidad-i18n', 'construccion', 1, 'Revisar el diseño contra los criterios WCAG 2.2 AA'),
    ('accesibilidad-i18n', 'construccion', 2, 'Preparar todas las cadenas de texto para traducción, sin texto fijo en el código'),
    ('accesibilidad-i18n', 'construccion', 3, 'Probar la navegación con teclado y con lector de pantalla'),
    ('accesibilidad-i18n', 'construccion', 4, 'Revisar las traducciones con una persona de cada mercado'),
    ('accesibilidad-i18n', 'construccion', 5, 'Corregir los fallos y documentar las excepciones aceptadas'),
    ('accesibilidad-i18n', 'construccion', 6, 'Aprobar antes de publicar en cada idioma'),
    ('accesibilidad-i18n', 'riesgo', 1, 'Textos traducidos que no caben en el diseño'),
    ('accesibilidad-i18n', 'riesgo', 2, 'Fallos de navegación con teclado en componentes a medida'),
    ('accesibilidad-i18n', 'riesgo', 3, 'Traducciones desactualizadas tras un cambio de texto'),
    ('accesibilidad-i18n', 'checklist', 1, 'Contraste revisado'),
    ('accesibilidad-i18n', 'checklist', 2, 'Navegación con teclado probada'),
    ('accesibilidad-i18n', 'checklist', 3, 'Traducciones completas para cada idioma'),
    ('accesibilidad-i18n', 'checklist', 4, 'Excepciones documentadas'),
    ('accesibilidad-i18n', 'metrica', 1, 'Ningún fallo crítico de accesibilidad en producción'),
    ('accesibilidad-i18n', 'metrica', 2, 'Traducciones al 100% antes de publicar'),
    ('accesibilidad-i18n', 'metrica', 3, 'Texto alternativo en el 100% de las imágenes informativas'),
    ('accesibilidad-i18n', 'descripcion', 1, 'Revisión de accesibilidad según WCAG, preparación de textos traducibles y validación de cada idioma antes de publicar. Cuando se publica una funcionalidad en un mercado nuevo o cuando una auditoría detecta fallos de accesibilidad.'),
    ('accesibilidad-i18n', 'doc', 1, 'Tipo de proyecto: Accesibilidad e internacionalización'),
    ('accesibilidad-i18n', 'doc', 2, 'Accesibilidad según WCAG 2.2 AA'),
    ('accesibilidad-i18n', 'doc', 3, 'Contenidos y plantillas'),
    ('contenidos-comunicacion', 'entregable', 1, 'Entregable: Contenido publicado con su fecha de revisión'),
    ('contenidos-comunicacion', 'entregable', 2, 'Entregable: Plantillas probadas en los clientes de correo'),
    ('contenidos-comunicacion', 'entregable', 3, 'Entregable: Informe de uso del contenido'),
    ('contenidos-comunicacion', 'operacion', 1, 'Revisar los contenidos obsoletos cada seis meses'),
    ('contenidos-comunicacion', 'operacion', 2, 'Actualizar las plantillas tras cada cambio de marca'),
    ('contenidos-comunicacion', 'operacion', 3, 'Medir el uso de los artículos de ayuda cada mes'),
    ('contenidos-comunicacion', 'operacion', 4, 'Retirar las piezas con versiones antiguas del logotipo'),
    ('contenidos-comunicacion', 'construccion', 1, 'Definir el objetivo y la audiencia del contenido'),
    ('contenidos-comunicacion', 'construccion', 2, 'Redactar con el tono corporativo y revisar la marca'),
    ('contenidos-comunicacion', 'construccion', 3, 'Revisar la accesibilidad del contenido y de sus plantillas'),
    ('contenidos-comunicacion', 'construccion', 4, 'Probar las plantillas de correo en los cuatro clientes principales'),
    ('contenidos-comunicacion', 'construccion', 5, 'Publicar y medir su uso durante las primeras dos semanas'),
    ('contenidos-comunicacion', 'construccion', 6, 'Programar la revisión del contenido cada seis meses'),
    ('contenidos-comunicacion', 'riesgo', 1, 'Contenidos duplicados entre idiomas'),
    ('contenidos-comunicacion', 'riesgo', 2, 'Versiones antiguas del logotipo en uso'),
    ('contenidos-comunicacion', 'riesgo', 3, 'Plantillas que se rompen en clientes de correo antiguos'),
    ('contenidos-comunicacion', 'checklist', 1, 'Audiencia definida'),
    ('contenidos-comunicacion', 'checklist', 2, 'Tono y marca revisados'),
    ('contenidos-comunicacion', 'checklist', 3, 'Plantilla probada'),
    ('contenidos-comunicacion', 'checklist', 4, 'Revisión programada'),
    ('contenidos-comunicacion', 'metrica', 1, 'Contenido revisado cada seis meses'),
    ('contenidos-comunicacion', 'metrica', 2, 'Plantillas probadas en cuatro clientes de correo'),
    ('contenidos-comunicacion', 'metrica', 3, 'Artículos de ayuda que resuelven el 70% de los casos sin contactar a soporte'),
    ('contenidos-comunicacion', 'descripcion', 1, 'Plantillas de correo, páginas de marketing, contenidos de ayuda y piezas de marca publicadas en los canales digitales. Cuando hay que comunicar un cambio de producto, lanzar una campaña o actualizar la ayuda a los clientes.'),
    ('contenidos-comunicacion', 'doc', 1, 'Tipo de proyecto: Contenidos y comunicación digital'),
    ('contenidos-comunicacion', 'doc', 2, 'Contenidos y plantillas'),
    ('contenidos-comunicacion', 'doc', 3, 'Política de marca digital');


CREATE TEMP TABLE status_info (pos int PRIMARY KEY, code text NOT NULL, name text NOT NULL, category text NOT NULL) ON COMMIT DROP;
INSERT INTO status_info (pos, code, name, category) VALUES
    (0, 'todo', 'Por hacer', 'todo'),
    (1, 'in_progress', 'En curso', 'in_progress'),
    (2, 'in_review', 'En revisión', 'in_progress'),
    (3, 'done', 'Hecho', 'done');

-- ---------------------------------------------------------------------------
-- Organizaciones (áreas tecnológicas)
-- ---------------------------------------------------------------------------

CREATE TEMP TABLE org_map ON COMMIT DROP AS
SELECT v.idx, v.code, uuidv7() AS organization_id, v.name, v.description, v.days
FROM (VALUES
    (1, 'ANA', 'Analytics', 'Analítica de negocio, informes y modelos predictivos para toda la compañía.', 400),
    (2, 'PLA', 'Plataforma de Datos', 'Ingesta, pipelines, data warehouse y gobierno del dato.', 400),
    (3, 'ING', 'Ingeniería de Software', 'Desarrollo de las aplicaciones web, móviles y APIs de la compañía.', 380),
    (4, 'CLO', 'Infraestructura Cloud', 'Plataforma cloud, operaciones, redes y seguridad.', 380),
    (5, 'EXP', 'Experiencia Digital', 'Diseño de producto, UX, accesibilidad y contenidos digitales.', 360)
) AS v (idx, code, name, description, days);

INSERT INTO core.organizations (organization_id, name, description, created_at, updated_at)
SELECT organization_id, name, description,
    CURRENT_TIMESTAMP - days * INTERVAL '1 day', CURRENT_TIMESTAMP - days * INTERVAL '1 day'
FROM org_map;

-- ---------------------------------------------------------------------------
-- Usuarios: 99 generados + el superadministrador. Los nombres se combinan por
-- índice, así que los correos son únicos y reproducibles.
-- ---------------------------------------------------------------------------

CREATE TEMP TABLE first_names (idx int PRIMARY KEY, ascii text NOT NULL, display text NOT NULL) ON COMMIT DROP;
INSERT INTO first_names (idx, ascii, display) VALUES
    (1, 'lucia', 'Lucía'), (2, 'marcos', 'Marcos'), (3, 'elena', 'Elena'), (4, 'javier', 'Javier'),
    (5, 'carmen', 'Carmen'), (6, 'diego', 'Diego'), (7, 'paula', 'Paula'), (8, 'andres', 'Andrés'),
    (9, 'sofia', 'Sofía'), (10, 'raul', 'Raúl'), (11, 'irene', 'Irene'), (12, 'hugo', 'Hugo'),
    (13, 'nuria', 'Nuria'), (14, 'alejandro', 'Alejandro'), (15, 'laura', 'Laura'), (16, 'sergio', 'Sergio'),
    (17, 'marta', 'Marta'), (18, 'pablo', 'Pablo'), (19, 'cristina', 'Cristina'), (20, 'daniel', 'Daniel'),
    (21, 'alba', 'Alba'), (22, 'adrian', 'Adrián'), (23, 'claudia', 'Claudia'), (24, 'ivan', 'Iván'),
    (25, 'rocio', 'Rocío'), (26, 'mario', 'Mario'), (27, 'lorena', 'Lorena'), (28, 'oscar', 'Óscar'),
    (29, 'beatriz', 'Beatriz'), (30, 'victor', 'Víctor'), (31, 'miriam', 'Miriam'), (32, 'ruben', 'Rubén'),
    (33, 'sara', 'Sara'), (34, 'alvaro', 'Álvaro'), (35, 'patricia', 'Patricia'), (36, 'jorge', 'Jorge'),
    (37, 'eva', 'Eva'), (38, 'tomas', 'Tomás'), (39, 'nerea', 'Nerea'), (40, 'gonzalo', 'Gonzalo'),
    (41, 'ines', 'Inés'), (42, 'david', 'David'), (43, 'olga', 'Olga'), (44, 'ismael', 'Ismael'),
    (45, 'celia', 'Celia'), (46, 'enrique', 'Enrique'), (47, 'noelia', 'Noelia'), (48, 'fernando', 'Fernando'),
    (49, 'yolanda', 'Yolanda'), (50, 'samuel', 'Samuel');

CREATE TEMP TABLE last_names (idx int PRIMARY KEY, ascii text NOT NULL, display text NOT NULL) ON COMMIT DROP;
INSERT INTO last_names (idx, ascii, display) VALUES
    (1, 'herrera', 'Herrera'), (2, 'vidal', 'Vidal'), (3, 'ortega', 'Ortega'), (4, 'molina', 'Molina'),
    (5, 'ruiz', 'Ruiz'), (6, 'navarro', 'Navarro'), (7, 'castillo', 'Castillo'), (8, 'gil', 'Gil'),
    (9, 'mendoza', 'Mendoza'), (10, 'pena', 'Peña'), (11, 'campos', 'Campos'), (12, 'serrano', 'Serrano'),
    (13, 'ibanez', 'Ibáñez'), (14, 'ramos', 'Ramos'), (15, 'dominguez', 'Domínguez'), (16, 'blanco', 'Blanco'),
    (17, 'figueroa', 'Figueroa'), (18, 'santana', 'Santana'), (19, 'vega', 'Vega'), (20, 'ortiz', 'Ortiz'),
    (21, 'moreno', 'Moreno'), (22, 'alonso', 'Alonso'), (23, 'gutierrez', 'Gutiérrez'), (24, 'romero', 'Romero'),
    (25, 'soto', 'Soto'), (26, 'delgado', 'Delgado'), (27, 'iglesias', 'Iglesias'), (28, 'cortes', 'Cortés'),
    (29, 'prieto', 'Prieto'), (30, 'lozano', 'Lozano'), (31, 'esteban', 'Esteban'), (32, 'maldonado', 'Maldonado'),
    (33, 'cano', 'Cano'), (34, 'nieto', 'Nieto'), (35, 'vargas', 'Vargas'), (36, 'guerrero', 'Guerrero'),
    (37, 'cabrera', 'Cabrera'), (38, 'aguilar', 'Aguilar'), (39, 'medina', 'Medina'), (40, 'vazquez', 'Vázquez'),
    (41, 'reyes', 'Reyes'), (42, 'ferrer', 'Ferrer'), (43, 'cruz', 'Cruz'), (44, 'moya', 'Moya'),
    (45, 'rojas', 'Rojas'), (46, 'leon', 'León'), (47, 'garrido', 'Garrido'), (48, 'bravo', 'Bravo'),
    (49, 'pascual', 'Pascual'), (50, 'benitez', 'Benítez');

-- k = 1..99. Los 3 últimos de la lista de deshabilitados quedan fuera de los proyectos.
CREATE TEMP TABLE user_seed ON COMMIT DROP AS
SELECT g.k,
    f.display || ' ' || l.display AS full_name,
    lower(f.ascii) || '.' || lower(l.ascii) || '@athenatfg.dev' AS email,
    g.k IN (17, 58, 91) AS disabled,
    200 + (g.k * 37) % 160 AS days
FROM generate_series(1, 99) AS g (k)
JOIN first_names f ON f.idx = (g.k - 1) % 50 + 1
JOIN last_names l ON l.idx = ((g.k - 1) % 50 + 17 * ((g.k - 1) / 50)) % 50 + 1;

CREATE TEMP TABLE user_map ON COMMIT DROP AS
SELECT s.k, uuidv7() AS user_id, s.email, s.full_name, s.disabled, s.is_superadmin, s.days
FROM (
    SELECT 0 AS k, 'superadmin@athenatfg.dev' AS email, 'Administrador de la plataforma' AS full_name,
        false AS disabled, true AS is_superadmin, 360 AS days
    UNION ALL
    SELECT k, email, full_name, disabled, false, days FROM user_seed
) s;

INSERT INTO core.users (user_id, email, full_name, hashed_password, disabled, is_superadmin, created_at, updated_at)
SELECT user_id, email, full_name,
    '$argon2id$v=19$m=65536,t=3,p=4$WA1BCOQp5dlRY6bkiX1A2w$3bwNax+Eoy089NAnkPs2Wv6gHLBxqTspM6A9E2gd31c',
    disabled, is_superadmin,
    CURRENT_TIMESTAMP - days * INTERVAL '1 day', CURRENT_TIMESTAMP - days * INTERVAL '1 day'
FROM user_map;

-- ---------------------------------------------------------------------------
-- Membresías. Cada usuario tiene una organización principal; ~40% tienen una
-- segunda. Los usuarios 1 a 10 (dos por organización) son admin, y el resto de
-- roles se reparte: member, contributor y algún admin más.
-- ---------------------------------------------------------------------------

CREATE TEMP TABLE membership_plan ON COMMIT DROP AS
SELECT u.k, (u.k - 1) % 5 + 1 AS org_idx,
    CASE WHEN u.k <= 10 THEN 'admin'
         WHEN random() < 0.45 THEN 'member'
         ELSE 'contributor' END AS role
FROM user_seed u
UNION ALL
SELECT u.k, ((u.k - 1) % 5 + 1 + floor(random() * 4)::int) % 5 + 1,
    CASE WHEN random() < 0.05 THEN 'admin'
         WHEN random() < 0.45 THEN 'member'
         ELSE 'contributor' END
FROM user_seed u
WHERE random() < 0.4;

CREATE TEMP TABLE membership_map ON COMMIT DROP AS
SELECT uuidv7() AS membership_id, u.user_id, o.organization_id, p.role,
    CURRENT_TIMESTAMP - (30 + random() * 150) * INTERVAL '1 day' AS created_at
FROM membership_plan p
JOIN user_map u ON u.k = p.k
JOIN org_map o ON o.idx = p.org_idx;

INSERT INTO core.memberships (membership_id, user_id, organization_id, role, created_at, updated_at)
SELECT membership_id, user_id, organization_id, role, created_at, created_at
FROM membership_map;

-- Miembros activos (no deshabilitados ni superadministradores): los que trabajan
CREATE TEMP TABLE member_pool ON COMMIT DROP AS
SELECT m.organization_id, m.user_id, m.role
FROM membership_map m
JOIN user_map u ON u.user_id = m.user_id
WHERE NOT u.disabled AND NOT u.is_superadmin;

-- ---------------------------------------------------------------------------
-- Equipos: 4 por organización
-- ---------------------------------------------------------------------------

CREATE TEMP TABLE team_map ON COMMIT DROP AS
SELECT uuidv7() AS team_id, o.organization_id, t.name, t.description,
    admin.user_id AS created_by,
    CURRENT_TIMESTAMP - (20 + random() * 120) * INTERVAL '1 day' AS created_at,
    5 + floor(random() * 6)::int AS size
FROM org_map o
CROSS JOIN LATERAL (
    SELECT v.name, v.description
    FROM (VALUES
        ('Backend', 'APIs, base de datos e integraciones entre sistemas.'),
        ('Frontend', 'Aplicación web y sistema de componentes.'),
        ('Diseño', 'Producto, experiencia de usuario e interfaz.'),
        ('QA', 'Pruebas manuales y automatizadas.'),
        ('Datos', 'Analítica, informes y modelos.'),
        ('Operaciones', 'Despliegues, infraestructura y soporte de producción.'),
        ('Seguridad', 'Revisiones de seguridad, accesos y cumplimiento.'),
        ('Arquitectura', 'Decisiones técnicas y estándares transversales.'),
        ('Soporte', 'Atención a incidencias y coordinación con clientes.'),
        ('Producto', 'Priorización del backlog y seguimiento de objetivos.')
    ) AS v (name, description)
    ORDER BY random() + length(o.name) * 0
    LIMIT 4
) t
CROSS JOIN LATERAL (
    SELECT p.user_id FROM member_pool p
    WHERE p.organization_id = o.organization_id AND p.role = 'admin'
    ORDER BY random() + length(t.name) * 0
    LIMIT 1
) admin;

INSERT INTO core.teams (team_id, organization_id, name, description, created_at, updated_at, created_by, updated_by)
SELECT team_id, organization_id, name, description, created_at, created_at, created_by, created_by
FROM team_map;

INSERT INTO core.team_members (team_member_id, team_id, user_id, organization_id, added_by, created_at, updated_at)
SELECT uuidv7(), r.team_id, r.user_id, r.organization_id, r.created_by, r.created_at, r.created_at
FROM (
    SELECT t.team_id, t.organization_id, t.created_by, t.created_at, t.size, p.user_id,
        row_number() OVER (PARTITION BY t.team_id ORDER BY random()) AS rn
    FROM team_map t
    JOIN member_pool p ON p.organization_id = t.organization_id
) r
WHERE r.rn <= r.size;

-- ---------------------------------------------------------------------------
-- Proyectos: 20 por organización
-- ---------------------------------------------------------------------------

CREATE TEMP TABLE project_map ON COMMIT DROP AS
SELECT uuidv7() AS project_id, o.code, o.organization_id, o.name AS org_name, p.key, p.name,
    CURRENT_TIMESTAMP - (5 + random() * 195) * INTERVAL '1 day' AS created_at,
    creator.user_id AS created_by,
    pp.description, pp.type_slug, pp.type_name, pp.purpose, pp.dependency, pp.metric, pp.risk
FROM (VALUES
    ('ANA', 'DASH', 'Cuadro de mando ejecutivo'),
    ('ANA', 'CHURN', 'Modelo de predicción de abandono'),
    ('ANA', 'FCST', 'Previsión de ventas'),
    ('ANA', 'MKTG', 'Atribución de marketing'),
    ('ANA', 'COHRT', 'Análisis de cohortes de clientes'),
    ('ANA', 'NPS', 'Encuestas de satisfacción'),
    ('ANA', 'ABTST', 'Experimentación A/B'),
    ('ANA', 'REPRT', 'Informes automáticos mensuales'),
    ('ANA', 'SEGM', 'Segmentación de clientes'),
    ('ANA', 'PRICE', 'Elasticidad de precios'),
    ('ANA', 'KPIS', 'Catálogo de KPI corporativos'),
    ('ANA', 'HRANL', 'Analítica de personas'),
    ('ANA', 'FINAN', 'Reporting financiero'),
    ('ANA', 'SUPP', 'Analítica de soporte'),
    ('ANA', 'TEXT', 'Análisis de texto libre'),
    ('ANA', 'CAMP', 'Rendimiento de campañas'),
    ('ANA', 'UNIT', 'Economía unitaria'),
    ('ANA', 'ALERT', 'Alertas de negocio'),
    ('ANA', 'SIMUL', 'Simulación de escenarios'),
    ('ANA', 'OKR', 'Seguimiento de objetivos trimestrales'),
    ('PLA', 'LAKE', 'Lago de datos corporativo'),
    ('PLA', 'ETL', 'Pipelines de ingesta batch'),
    ('PLA', 'STRM', 'Ingesta en streaming'),
    ('PLA', 'DWH', 'Data warehouse central'),
    ('PLA', 'CAT', 'Catálogo y linaje de datos'),
    ('PLA', 'DQ', 'Calidad de datos'),
    ('PLA', 'GOV', 'Gobierno y clasificación del dato'),
    ('PLA', 'MDM', 'Gestión de datos maestros'),
    ('PLA', 'FEAT', 'Almacén de features para ML'),
    ('PLA', 'APIS', 'API de datos interna'),
    ('PLA', 'ORCH', 'Orquestación de flujos'),
    ('PLA', 'MIGR', 'Migración de datos heredados'),
    ('PLA', 'PRIV', 'Anonimización y privacidad'),
    ('PLA', 'COST', 'Optimización de costes de datos'),
    ('PLA', 'BKUP', 'Retención y copias de seguridad'),
    ('PLA', 'SCHM', 'Registro de esquemas'),
    ('PLA', 'REPL', 'Replicación entre regiones'),
    ('PLA', 'OBS', 'Observabilidad de pipelines'),
    ('PLA', 'SQLG', 'Capa semántica SQL'),
    ('PLA', 'DEVX', 'Entorno de desarrollo de datos'),
    ('ING', 'WEBAPP', 'Aplicación web de clientes'),
    ('ING', 'APIG', 'API pública v2'),
    ('ING', 'MOBA', 'App móvil Android'),
    ('ING', 'MOBI', 'App móvil iOS'),
    ('ING', 'AUTH', 'Autenticación y SSO'),
    ('ING', 'PAYM', 'Pasarela de pagos'),
    ('ING', 'NOTIF', 'Servicio de notificaciones'),
    ('ING', 'SRCH', 'Buscador global'),
    ('ING', 'BILL', 'Facturación de suscripciones'),
    ('ING', 'MICRO', 'Migración a microservicios'),
    ('ING', 'CI', 'Integración continua'),
    ('ING', 'TESTS', 'Plataforma de pruebas automatizadas'),
    ('ING', 'PERF', 'Optimización de rendimiento'),
    ('ING', 'SDK', 'SDK para integradores'),
    ('ING', 'WEBH', 'Webhooks y eventos'),
    ('ING', 'CACHE', 'Caché distribuida'),
    ('ING', 'DEPS', 'Actualización de dependencias'),
    ('ING', 'DOCS', 'Portal de documentación técnica'),
    ('ING', 'ADMN', 'Panel de administración'),
    ('ING', 'SEC', 'Revisión de seguridad de aplicaciones'),
    ('CLO', 'K8S', 'Clústeres Kubernetes gestionados'),
    ('CLO', 'IAC', 'Infraestructura como código'),
    ('CLO', 'OBSV', 'Observabilidad unificada'),
    ('CLO', 'BKP', 'Copias de seguridad y recuperación'),
    ('CLO', 'NET', 'Red privada virtual'),
    ('CLO', 'CDN', 'Distribución de contenidos'),
    ('CLO', 'DBAAS', 'Bases de datos gestionadas'),
    ('CLO', 'CICD', 'Pipelines de despliegue'),
    ('CLO', 'FINOPS', 'Optimización de costes cloud'),
    ('CLO', 'SERVL', 'Funciones serverless'),
    ('CLO', 'STOR', 'Almacenamiento de objetos'),
    ('CLO', 'LOGS', 'Centralización de logs'),
    ('CLO', 'IAM', 'Gestión de identidades y accesos'),
    ('CLO', 'SECOP', 'Operaciones de seguridad'),
    ('CLO', 'DR', 'Plan de recuperación ante desastres'),
    ('CLO', 'PATCH', 'Gestión de parches'),
    ('CLO', 'EDGE', 'Computación en el borde'),
    ('CLO', 'CHAOS', 'Ingeniería del caos'),
    ('CLO', 'SLA', 'Panel de disponibilidad y SLA'),
    ('CLO', 'MIGR', 'Migración de cargas al cloud'),
    ('EXP', 'DSYS', 'Sistema de diseño'),
    ('EXP', 'UXR', 'Investigación de usuarios'),
    ('EXP', 'PROTO', 'Prototipado de flujos'),
    ('EXP', 'A11Y', 'Accesibilidad'),
    ('EXP', 'ONB', 'Onboarding de clientes'),
    ('EXP', 'DARK', 'Modo oscuro y temas'),
    ('EXP', 'I18N', 'Internacionalización'),
    ('EXP', 'MOBX', 'Experiencia en móvil'),
    ('EXP', 'CONT', 'Gestión de contenidos'),
    ('EXP', 'FORM', 'Formularios inteligentes'),
    ('EXP', 'ICON', 'Biblioteca de iconografía'),
    ('EXP', 'ANIM', 'Microinteracciones'),
    ('EXP', 'TOUR', 'Tours guiados de producto'),
    ('EXP', 'RESE', 'Pruebas de usabilidad'),
    ('EXP', 'BRAND', 'Guía de marca digital'),
    ('EXP', 'EMAILT', 'Plantillas de correo'),
    ('EXP', 'PERSO', 'Personalización de la experiencia'),
    ('EXP', 'PAGES', 'Páginas de marketing'),
    ('EXP', 'WIDG', 'Widgets embebibles'),
    ('EXP', 'HELP', 'Centro de ayuda')
) AS p (code, key, name)
JOIN org_map o ON o.code = p.code
JOIN project_profile pp ON pp.key = p.key AND pp.code = p.code
CROSS JOIN LATERAL (
    SELECT m.user_id FROM member_pool m
    WHERE m.organization_id = o.organization_id AND m.role IN ('admin', 'member')
    ORDER BY random() + length(p.key) * 0
    LIMIT 1
) creator;

INSERT INTO core.projects (project_id, organization_id, key, name, description, created_by, updated_by, created_at, updated_at, task_counter)
SELECT project_id, organization_id, key, name,
    description,
    created_by, created_by, created_at, created_at, 0
FROM project_map;

-- Tamaño del equipo y de la carga de trabajo de cada proyecto
CREATE TEMP TABLE project_plan ON COMMIT DROP AS
SELECT p.*,
    8 + floor(random() * 8)::int AS team_size,
    120 + floor(random() * 80)::int AS n_items,
    3 + floor(random() * 3)::int AS n_epics,
    least(1.0::float8, greatest(0.0::float8,
        extract(epoch FROM CURRENT_TIMESTAMP - p.created_at)::float8 / 86400 / 200 + (random() - 0.5) * 0.3)) AS maturity
FROM project_map p;

-- Miembros de cada proyecto: el creador es admin; algunos más son admin o viewer
CREATE TEMP TABLE pm ON COMMIT DROP AS
SELECT x.project_id, x.organization_id, x.user_id, x.created_by, x.created_at,
    CASE
        WHEN x.rn = 1 THEN 'admin'
        WHEN x.org_role <> 'contributor' AND x.roll_admin < 0.25 THEN 'admin'
        WHEN x.roll_viewer < 0.15 THEN 'viewer'
        ELSE 'member'
    END AS role,
    CASE WHEN x.rn = 1 THEN x.created_at
         ELSE x.created_at + (CURRENT_TIMESTAMP - x.created_at) * x.roll_added * 0.5
    END AS added_at
FROM (
    SELECT p.project_id, p.organization_id, p.created_by, p.created_at, p.team_size,
        m.user_id, m.role AS org_role,
        row_number() OVER (PARTITION BY p.project_id ORDER BY (m.user_id = p.created_by) DESC, random()) AS rn,
        count(*) OVER (PARTITION BY p.project_id) AS members,
        random() AS roll_admin, random() AS roll_viewer, random() AS roll_added
    FROM project_plan p
    JOIN member_pool m ON m.organization_id = p.organization_id
) x
WHERE x.rn <= least(x.team_size, x.members);

INSERT INTO core.project_members (project_member_id, project_id, user_id, organization_id, role, added_by, created_at, updated_at)
SELECT uuidv7(), project_id, user_id, organization_id, role, created_by, added_at, added_at
FROM pm;

-- ---------------------------------------------------------------------------
-- Elementos de trabajo: se planifican todos antes de insertarlos
-- ---------------------------------------------------------------------------

CREATE TEMP TABLE item_seed ON COMMIT DROP AS
SELECT p.project_id, p.code, p.organization_id, p.created_by, p.created_at AS project_created,
    p.maturity, p.n_items, p.n_epics, g.number, p.type_slug, p.type_name, p.purpose, p.dependency, p.metric, p.risk,
    random() AS type_roll, random() AS status_roll, random() AS progress_roll,
    random() AS priority_roll, random() AS assign_roll, random() AS epic_roll,
    random() AS due_roll, random() AS detail_roll, random() AS estimate_roll
FROM project_plan p
CROSS JOIN LATERAL generate_series(1, p.n_items) AS g (number);

-- Tipo y estado (rank: 0 Por hacer, 1 En curso, 2 En revisión, 3 Hecho).
-- Las primeras tareas no-épica nunca son subtareas: siempre hay un padre posible.
CREATE TEMP TABLE item_plan ON COMMIT DROP AS
SELECT s.*,
    CASE
        WHEN s.number <= s.n_epics THEN 'epic'
        WHEN s.number > s.n_epics + 4 AND s.type_roll < 0.18 THEN 'subtask'
        WHEN s.type_roll < 0.40 THEN 'bug'
        ELSE 'task'
    END AS type,
    CASE
        WHEN s.number <= s.n_epics THEN
            CASE WHEN s.maturity + (s.status_roll - 0.5) * 0.3 > 0.8 THEN 3
                 WHEN s.maturity + (s.status_roll - 0.5) * 0.3 > 0.25 THEN 1
                 ELSE 0 END
        ELSE
            CASE
                WHEN s.status_roll < 0.12 + 0.62 * s.maturity THEN 3
                WHEN s.status_roll < 0.12 + 0.62 * s.maturity + (0.50 - 0.40 * s.maturity + 0.15 * s.number::float8 / s.n_items) THEN 0
                WHEN s.progress_roll < 0.6 THEN 1
                ELSE 2
            END
    END AS rank
FROM item_seed s;

-- Fechas: la creación sigue el orden de los números, y la última edición va después
CREATE TEMP TABLE item_time ON COMMIT DROP AS
SELECT x.*,
    x.created_at + (CURRENT_TIMESTAMP - x.created_at)
        * CASE WHEN x.rank = 0 THEN random() * 0.3 ELSE 0.1 + random() * 0.85 END AS updated_at,
    uuidv7() AS item_id
FROM (
    SELECT ip.*,
        ip.project_created + (CURRENT_TIMESTAMP - ip.project_created)
            * (0.02 + 0.88 * ip.number::float8 / ip.n_items) AS created_at
    FROM item_plan ip
) x;

CREATE TEMP TABLE item_text ON COMMIT DROP AS
SELECT it.*,
    (SELECT ts.body FROM type_step ts WHERE ts.type_slug = it.type_slug AND ts.kind = 'construccion' ORDER BY random() + it.number * 0 LIMIT 1) AS pick_construccion,
    (SELECT ts.body FROM type_step ts WHERE ts.type_slug = it.type_slug AND ts.kind = 'operacion' ORDER BY random() + it.number * 0 LIMIT 1) AS pick_operacion,
    (SELECT ts.body FROM type_step ts WHERE ts.type_slug = it.type_slug AND ts.kind = 'checklist' ORDER BY random() + it.number * 0 LIMIT 1) AS pick_checklist,
    (SELECT ts.body FROM type_step ts WHERE ts.type_slug = it.type_slug AND ts.kind = 'doc' ORDER BY random() + it.number * 0 LIMIT 1) AS pick_doc,
    (SELECT ts.body FROM type_step ts WHERE ts.type_slug = it.type_slug AND ts.kind = 'descripcion') AS type_description,
    (SELECT ts.body FROM type_step ts WHERE ts.type_slug = it.type_slug AND ts.kind = 'entregable' AND ts.pos = least(it.number, 3)) AS entregable,
    (SELECT ts.body FROM type_step ts WHERE ts.type_slug = it.type_slug AND ts.kind = 'operacion' AND ts.pos = greatest(it.number - 3, 1)) AS operacion_epic,
    CASE WHEN random() < 0.5 THEN it.risk
         ELSE (SELECT ts.body FROM type_step ts WHERE ts.type_slug = it.type_slug AND ts.kind = 'riesgo' ORDER BY random() + it.number * 0 LIMIT 1)
    END AS bug_risk
FROM item_time it;

CREATE TEMP TABLE item_full ON COMMIT DROP AS
SELECT it.item_id, it.project_id, it.code, it.organization_id, it.number, it.type, it.rank,
    it.created_at, it.updated_at, it.n_epics, it.epic_roll, it.detail_roll, it.progress_roll,
    it.purpose, it.metric, it.pick_construccion, it.pick_operacion, it.pick_checklist, it.pick_doc,
    it.bug_risk, it.type_description, it.type_name,
    CASE it.type
        WHEN 'epic' THEN CASE WHEN it.number <= 3
            THEN rtrim(it.entregable, '.')
            ELSE 'Operación: ' || rtrim(it.operacion_epic, '.') END
        WHEN 'subtask' THEN 'Comprobar: ' || lower(left(rtrim(it.pick_checklist, '.'), 1)) || substr(rtrim(it.pick_checklist, '.'), 2)
        WHEN 'bug' THEN 'Incidencia: ' || lower(left(rtrim(it.bug_risk, '.'), 1)) || substr(rtrim(it.bug_risk, '.'), 2)
        ELSE (CASE WHEN it.number % 5 < 3 THEN rtrim(it.pick_construccion, '.') ELSE rtrim(it.pick_operacion, '.') END)
            || ' (ciclo ' || (1 + it.number % 3) || ')'
    END AS title,
    CASE
        WHEN it.type = 'epic' THEN it.type_description
        WHEN it.type = 'subtask' THEN NULL
        WHEN it.detail_roll < 0.6 THEN 'Objetivo del proyecto: ' || it.purpose || '. Tipo de proyecto: ' || it.type_name || '.'
    END AS description,
    CASE
        WHEN it.priority_roll < CASE WHEN it.type = 'bug' THEN 0.05 ELSE 0.18 END THEN 'low'
        WHEN it.priority_roll < CASE WHEN it.type = 'bug' THEN 0.40 ELSE 0.70 END THEN 'medium'
        WHEN it.priority_roll < CASE WHEN it.type = 'bug' THEN 0.80 ELSE 0.93 END THEN 'high'
        ELSE 'urgent'
    END AS priority,
    CASE WHEN it.type IN ('task', 'bug') AND it.estimate_roll < 0.85
        THEN (ARRAY[60, 120, 180, 240, 360, 480, 720, 960, 1440])[1 + floor(random() * 9)::int] END AS estimate_minutes,
    CASE WHEN it.rank < 3 AND it.due_roll < 0.45
        THEN CURRENT_DATE + (floor(random() * 60) - 15)::int END AS due_date,
    creator.user_id AS creator_id,
    CASE WHEN it.rank > 0 OR it.assign_roll < 0.4 THEN assignee.user_id END AS assignee_id
FROM item_text it
CROSS JOIN LATERAL (
    SELECT m.user_id FROM pm m
    WHERE m.project_id = it.project_id AND m.role <> 'viewer'
    ORDER BY random() + it.number * 0
    LIMIT 1
) creator
CROSS JOIN LATERAL (
    SELECT m.user_id FROM pm m
    WHERE m.project_id = it.project_id AND m.role <> 'viewer'
    ORDER BY random() + it.number * 0 + it.assign_roll * 0
    LIMIT 1
) assignee;

CREATE INDEX ON item_full (project_id, type);

-- Padre: las tareas y bugs se cuelgan de una épica (80%); las subtareas, de una tarea o bug anterior
CREATE TEMP TABLE item_parent ON COMMIT DROP AS
SELECT i.item_id, p.item_id AS parent_id
FROM item_full i
LEFT JOIN LATERAL (
    SELECT c.item_id FROM item_full c
    WHERE c.project_id = i.project_id
      AND ((i.type IN ('task', 'bug') AND i.epic_roll < 0.8 AND c.type = 'epic')
        OR (i.type = 'subtask' AND c.type IN ('task', 'bug') AND c.number < i.number))
    ORDER BY random() + i.number * 0
    LIMIT 1
) p ON true
WHERE i.type IN ('task', 'bug', 'subtask');

-- Épicas primero, después tareas y bugs, y por último subtareas (cada padre existe antes que sus hijos)
INSERT INTO core.tasks (task_id, organization_id, project_id, number, type, parent_id, title, description, status_id, priority,
    estimate_minutes, due_date, assignee_id, created_by, updated_by, created_at, updated_at)
SELECT i.item_id, i.organization_id, i.project_id, i.number, i.type, p.parent_id, i.title, i.description,
    CASE i.rank WHEN 0 THEN 'todo' WHEN 1 THEN 'in_progress' WHEN 2 THEN 'in_review' ELSE 'done' END,
    i.priority, i.estimate_minutes, i.due_date, i.assignee_id, i.creator_id, coalesce(i.assignee_id, i.creator_id),
    i.created_at, i.updated_at
FROM item_full i
LEFT JOIN item_parent p ON p.item_id = i.item_id
WHERE i.type = 'epic';

INSERT INTO core.tasks (task_id, organization_id, project_id, number, type, parent_id, title, description, status_id, priority,
    estimate_minutes, due_date, assignee_id, created_by, updated_by, created_at, updated_at)
SELECT i.item_id, i.organization_id, i.project_id, i.number, i.type, p.parent_id, i.title, i.description,
    CASE i.rank WHEN 0 THEN 'todo' WHEN 1 THEN 'in_progress' WHEN 2 THEN 'in_review' ELSE 'done' END,
    i.priority, i.estimate_minutes, i.due_date, i.assignee_id, i.creator_id, coalesce(i.assignee_id, i.creator_id),
    i.created_at, i.updated_at
FROM item_full i
LEFT JOIN item_parent p ON p.item_id = i.item_id
WHERE i.type IN ('task', 'bug');

INSERT INTO core.tasks (task_id, organization_id, project_id, number, type, parent_id, title, description, status_id, priority,
    estimate_minutes, due_date, assignee_id, created_by, updated_by, created_at, updated_at)
SELECT i.item_id, i.organization_id, i.project_id, i.number, i.type, p.parent_id, i.title, i.description,
    CASE i.rank WHEN 0 THEN 'todo' WHEN 1 THEN 'in_progress' WHEN 2 THEN 'in_review' ELSE 'done' END,
    i.priority, i.estimate_minutes, i.due_date, i.assignee_id, i.creator_id, coalesce(i.assignee_id, i.creator_id),
    i.created_at, i.updated_at
FROM item_full i
LEFT JOIN item_parent p ON p.item_id = i.item_id
WHERE i.type = 'subtask';

UPDATE core.projects p
SET task_counter = s.max_number
FROM (
    SELECT project_id, max(number) AS max_number FROM item_full GROUP BY project_id
) s
WHERE p.project_id = s.project_id;

-- ---------------------------------------------------------------------------
-- Detalles de los bugs (todos los campos; la resolución solo en los cerrados)
-- ---------------------------------------------------------------------------

INSERT INTO core.bug_details (task_id, task_type, organization_id, severity, steps_to_reproduce, environment,
    affected_version, resolution, root_cause, resolution_summary, fixed_in_version, created_at, updated_at)
SELECT i.item_id, 'bug', i.organization_id,
    (ARRAY['blocker', 'critical', 'major', 'major', 'minor', 'minor', 'trivial'])[1 + floor(random() * 7)::int],
    format('Seguir el procedimiento de operación: %s. Comparar con la métrica de referencia: %s.', rtrim(i.pick_operacion, '.'), i.metric),
    (SELECT tt.body FROM text_template tt WHERE tt.kind = 'environment' ORDER BY random() + i.number * 0 LIMIT 1),
    format('%s.%s.%s', 1 + floor(random() * 3)::int, floor(random() * 10)::int, floor(random() * 10)::int),
    r.resolution,
    CASE WHEN r.resolution = 'fixed'
        THEN rtrim(i.bug_risk, '.') END,
    CASE WHEN r.resolution = 'fixed'
        THEN 'Corrección validada según «' || i.pick_doc || '».' END,
    CASE WHEN r.resolution = 'fixed'
        THEN format('%s.%s.%s', 1 + floor(random() * 3)::int, floor(random() * 10)::int, floor(random() * 10)::int) END,
    i.created_at, i.updated_at
FROM item_full i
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

-- ---------------------------------------------------------------------------
-- Historial: creación, estados, prioridad, asignación, descripción y severidad
-- ---------------------------------------------------------------------------

INSERT INTO core.task_events (event_id, organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT uuidv7(), i.organization_id, i.project_id, i.item_id, i.creator_id, 'created',
    jsonb_build_object('type', i.type, 'title', i.title), i.created_at
FROM item_full i;

INSERT INTO core.task_events (event_id, organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT uuidv7(), i.organization_id, i.project_id, i.item_id, coalesce(i.assignee_id, i.creator_id), 'field_changed',
    jsonb_build_object(
        'field', 'status',
        'from', jsonb_build_object('status_id', sf.code, 'name', sf.name, 'category', sf.category),
        'to', jsonb_build_object('status_id', st.code, 'name', st.name, 'category', st.category)
    ),
    i.created_at + (i.updated_at - i.created_at) * (step.n::float8 / i.rank)
FROM item_full i
CROSS JOIN LATERAL generate_series(1, i.rank) AS step (n)
JOIN status_info sf ON sf.pos = step.n - 1
JOIN status_info st ON st.pos = step.n
WHERE i.rank > 0;

INSERT INTO core.task_events (event_id, organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT uuidv7(), i.organization_id, i.project_id, i.item_id, i.creator_id, 'field_changed',
    jsonb_build_object('field', 'priority', 'from', 'medium', 'to', i.priority),
    i.created_at + (i.updated_at - i.created_at) / 3
FROM item_full i
WHERE i.priority <> 'medium' AND i.detail_roll > 0.7;

INSERT INTO core.task_events (event_id, organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT uuidv7(), i.organization_id, i.project_id, i.item_id, i.creator_id, 'field_changed',
    jsonb_build_object(
        'field', 'assignee',
        'from', NULL,
        'to', jsonb_build_object('user_id', u.user_id, 'name', coalesce(u.full_name, u.email))
    ),
    i.created_at + (i.updated_at - i.created_at) / 20
FROM item_full i
JOIN core.users u ON u.user_id = i.assignee_id
WHERE i.assignee_id IS NOT NULL;

-- Los textos largos solo registran que cambiaron, sin valores
INSERT INTO core.task_events (event_id, organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT uuidv7(), i.organization_id, i.project_id, i.item_id, i.creator_id, 'field_changed',
    jsonb_build_object('field', 'description'),
    i.created_at + (i.updated_at - i.created_at) / 2
FROM item_full i
WHERE i.description IS NOT NULL AND i.detail_roll < 0.3;

INSERT INTO core.task_events (event_id, organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT uuidv7(), i.organization_id, i.project_id, i.item_id, i.creator_id, 'bug_changed',
    jsonb_build_object('field', 'severity',
        'from', CASE WHEN b.severity = 'minor' THEN 'major' ELSE 'minor' END,
        'to', b.severity),
    i.created_at + (i.updated_at - i.created_at) / 4
FROM item_full i
JOIN core.bug_details b ON b.task_id = i.item_id
WHERE i.type = 'bug' AND i.detail_roll < 0.4;

INSERT INTO core.task_events (event_id, organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT uuidv7(), i.organization_id, i.project_id, i.item_id, i.creator_id, 'bug_changed',
    jsonb_build_object('field', 'root_cause'),
    i.updated_at
FROM item_full i
JOIN core.bug_details b ON b.task_id = i.item_id
WHERE b.resolution = 'fixed';

-- ---------------------------------------------------------------------------
-- Tiempo registrado: quien trabaja en un elemento lo imputa (no en épicas)
-- ---------------------------------------------------------------------------

INSERT INTO core.time_entries (time_entry_id, organization_id, project_id, task_id, task_type, user_id, work_date,
    minutes, comment, created_by, created_at, updated_at)
SELECT uuidv7(), i.organization_id, i.project_id, i.item_id, i.type, i.assignee_id,
    i.created_at::date + floor(random() * (CURRENT_DATE - i.created_at::date + 1))::int,
    (ARRAY[30, 60, 90, 120, 180, 240, 300, 360, 480])[1 + floor(random() * 9)::int],
    CASE WHEN random() < 0.4
        THEN rtrim(i.pick_construccion, '.')
    END,
    i.assignee_id, i.updated_at, i.updated_at
FROM item_full i
CROSS JOIN LATERAL generate_series(1, CASE WHEN i.rank = 3 THEN 2 + floor(random() * 2)::int ELSE 1 + floor(random() * 2)::int END) AS n
WHERE i.type <> 'epic' AND i.rank > 0 AND i.assignee_id IS NOT NULL;

-- ---------------------------------------------------------------------------
-- Comentarios: en un tercio de los elementos (con edición en algunos) y en cada proyecto
-- ---------------------------------------------------------------------------

CREATE TEMP TABLE comment_seed ON COMMIT DROP AS
SELECT x.organization_id, x.project_id, x.task_id, x.n, x.ts, x.pick_doc, x.pick_checklist,
    x.project_key, x.n_items,
    x.ts + (CURRENT_TIMESTAMP - x.ts) * random() * 0.5 AS edited_ts,
    random() AS roll_edit,
    random() AS roll_ref
FROM (
    SELECT i.organization_id, i.project_id, i.item_id AS task_id, n,
        i.created_at + (CURRENT_TIMESTAMP - i.created_at) * random() AS ts,
        i.pick_doc, i.pick_checklist, p.key AS project_key, p.n_items
    FROM item_full i
    JOIN project_plan p ON p.project_id = i.project_id
    CROSS JOIN LATERAL generate_series(1, 1 + floor(random() * 5)::int) AS n
    WHERE i.detail_roll > 0.3
) x;

INSERT INTO core.comments (comment_id, organization_id, project_id, task_id, author_id, body, created_at, updated_at, edited_at)
SELECT uuidv7(), c.organization_id, c.project_id, c.task_id, author.user_id,
    (CASE WHEN c.roll_edit > 0.5
        THEN format('Esto está recogido en «%s»; falta cumplir: %s.', c.pick_doc,
            lower(left(rtrim(c.pick_checklist, '.'), 1)) || substr(rtrim(c.pick_checklist, '.'), 2))
        ELSE (SELECT tt.body FROM text_template tt WHERE tt.kind = 'comment' ORDER BY random() + c.n * 0 LIMIT 1)
    END)
    || CASE WHEN c.roll_ref < 0.3
        THEN ' Relacionado con ' || c.project_key || '-' || (1 + floor(random() * c.n_items))::int || '.'
        ELSE '' END,
    c.ts,
    CASE WHEN c.roll_edit < 0.25 THEN c.edited_ts ELSE c.ts END,
    CASE WHEN c.roll_edit < 0.25 THEN c.edited_ts END
FROM comment_seed c
CROSS JOIN LATERAL (
    SELECT m.user_id FROM pm m
    WHERE m.project_id = c.project_id
    ORDER BY random() + c.n * 0
    LIMIT 1
) author;

CREATE TEMP TABLE project_comment_seed ON COMMIT DROP AS
SELECT p.organization_id, p.project_id, p.purpose, p.metric, n,
    p.created_at + (CURRENT_TIMESTAMP - p.created_at) * random() AS ts
FROM project_plan p
CROSS JOIN LATERAL generate_series(1, 2) AS n;

INSERT INTO core.comments (comment_id, organization_id, project_id, task_id, author_id, body, created_at, updated_at, edited_at)
SELECT uuidv7(), c.organization_id, c.project_id, NULL, author.user_id,
    CASE WHEN c.n = 1 THEN format('Recordad el objetivo del proyecto: %s.', c.purpose)
         ELSE format('Métrica de seguimiento: %s.', c.metric) END,
    c.ts, c.ts, NULL
FROM project_comment_seed c
CROSS JOIN LATERAL (
    SELECT m.user_id FROM pm m
    WHERE m.project_id = c.project_id AND m.role = 'admin'
    ORDER BY random() + c.n * 0
    LIMIT 1
) author;

-- ---------------------------------------------------------------------------
-- Ajustes de rag: quien los guardó es el superadministrador de la demo
-- ---------------------------------------------------------------------------

UPDATE rag.app_settings
SET updated_by = u.user_id
FROM user_map u
WHERE u.is_superadmin;

COMMIT;
