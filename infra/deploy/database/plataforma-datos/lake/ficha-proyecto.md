# Ficha del proyecto: Lago de datos corporativo (LAKE)

Organización: Plataforma de Datos
Clave del proyecto: LAKE
Tipo de proyecto: Plataforma y servicios de datos

## Objetivo
Almacenar los datos brutos de todas las fuentes corporativas.

## Descripción del tipo
Lago de datos, API de consulta, copias de los datos analíticos y entornos de desarrollo para los equipos. Cuando varios equipos necesitan acceder a los mismos datos de forma autenticada, o cuando hace falta un entorno de pruebas con datos.

## Entregables
- Catálogo de servicios publicado.
- Documentación de acceso.
- Acuerdo de nivel de servicio.

## Plan de construcción
1. Definir los servicios que expone la plataforma y quién los consume.
2. Modelar el coste y los límites de uso de cada servicio.
3. Configurar el acceso autenticado y la auditoría.
4. Probar disponibilidad y tiempos de respuesta en preproducción.
5. Publicar la documentación de acceso.
6. Activar con un acuerdo de nivel de servicio firmado.

## Dependencias
Fuentes de Ingeniería de Software y de Soporte.

## Métricas de éxito
- Ningún dato bruto sin catalogar en 24 horas.
- Disponibilidad del 99,5% mensual.
- Restauración de prueba completada cada mes.
- Entorno de desarrollo disponible en menos de 30 minutos.

## Riesgos conocidos
- Crecimiento de costes por duplicados.
- Consultas no acotadas que saturan la base de datos.
- Copias sin verificar durante meses.
- Entornos de desarrollo con datos sin anonimizar.

## Checklist antes de aprobar
- Acceso autenticado y auditado.
- Copias verificadas.
- Documentación publicada.
- Coste por servicio medido.

## Equipo responsable
El equipo de Datos ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-plataforma-servicios.md
- politica-retencion-backups.pdf
- politica-anonimizacion.pdf
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
