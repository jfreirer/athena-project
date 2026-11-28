# Ficha del proyecto: Infraestructura como código (IAC)

Organización: Infraestructura Cloud
Clave del proyecto: IAC
Tipo de proyecto: Infraestructura como código

## Objetivo
Definir la infraestructura con código Terraform revisado.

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
Repositorios de módulos y CI.

## Métricas de éxito
- Ningún cambio manual fuera de Terraform.
- Ningún cambio manual en producción.
- Recursos con etiqueta de propietario al 100%.
- Derivas corregidas en 48 horas.

## Riesgos conocidos
- Estados de Terraform bloqueados por errores.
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
