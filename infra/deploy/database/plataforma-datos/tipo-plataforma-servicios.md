# Tipo de proyecto: Plataforma y servicios de datos

Organización: Plataforma de Datos

## Descripción
Lago de datos, API de consulta, copias de los datos analíticos y entornos de desarrollo para los equipos.

## Cuándo usarlo
Cuando varios equipos necesitan acceder a los mismos datos de forma autenticada, o cuando hace falta un entorno de pruebas con datos.

## Cómo construirlo
1. Definir los servicios que expone la plataforma y quién los consume.
2. Modelar el coste y los límites de uso de cada servicio.
3. Configurar el acceso autenticado y la auditoría.
4. Probar disponibilidad y tiempos de respuesta en preproducción.
5. Publicar la documentación de acceso.
6. Activar con un acuerdo de nivel de servicio firmado.

## Entregables
- Catálogo de servicios publicado.
- Documentación de acceso.
- Acuerdo de nivel de servicio.

## Checklist de aprobación
- Acceso autenticado y auditado.
- Copias verificadas.
- Documentación publicada.
- Coste por servicio medido.

## Riesgos habituales
- Consultas no acotadas que saturan la base de datos.
- Copias sin verificar durante meses.
- Entornos de desarrollo con datos sin anonimizar.

## Métricas de referencia
- Disponibilidad del 99,5% mensual.
- Restauración de prueba completada cada mes.
- Entorno de desarrollo disponible en menos de 30 minutos.

## Operación posterior
- Vigilar disponibilidad y límites de uso cada día.
- Revisar las copias y hacer una restauración de prueba cada mes.
- Atender las solicitudes de entornos de desarrollo con datos anonimizados.
- Revisar el coste mensual por servicio.

## Documentación relacionada
- tipo-plataforma-servicios.md
- politica-retencion-backups.pdf
- politica-anonimizacion.pdf
