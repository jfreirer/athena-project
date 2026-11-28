# Ficha del proyecto: Optimización de costes cloud (FINOPS)

Organización: Infraestructura Cloud
Clave del proyecto: FINOPS
Tipo de proyecto: Infraestructura como código

## Objetivo
Controlar y reducir el coste cloud por equipo.

## Descripción del tipo
Módulos de Terraform que definen la infraestructura, con revisión de cambios, estado remoto y propietario de cada recurso. Cuando se crea un recurso nuevo en la nube o cuando hay que reproducir un entorno completo de forma idéntica.

## Entregables
- Módulos documentados.
- Estado remoto configurado y protegido.
- Registro de cambios del entorno.

## Plan de construcción
1. Escribir los módulos de Terraform con variables documentadas.
2. Revisar cada cambio con al menos dos personas.
3. Generar y revisar el plan antes de aplicarlo.
4. Aplicar primero en desarrollo y después en preproducción.
5. Registrar el cambio en el repositorio con su motivo.
6. Aplicar en producción en la ventana acordada.

## Dependencias
Facturación del proveedor cloud.

## Métricas de éxito
- Ningún equipo por encima de su presupuesto mensual.
- Ningún cambio manual en producción.
- Recursos con etiqueta de propietario al 100%.
- Derivas corregidas en 48 horas.

## Riesgos conocidos
- Recursos huérfanos sin etiqueta de propietario.
- Cambios manuales fuera de Terraform.
- Estados bloqueados por ejecuciones interrumpidas.
- Recursos huérfanos que siguen generando coste.

## Checklist antes de aprobar
- Plan revisado por dos personas.
- Cambio aplicado primero en desarrollo.
- Ningún cambio manual fuera de Terraform.
- Recursos con propietario.

## Equipo responsable
El equipo de Operaciones ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-infraestructura-codigo.md
- red-corporativa.md
- politica-acceso-iam.pdf
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
