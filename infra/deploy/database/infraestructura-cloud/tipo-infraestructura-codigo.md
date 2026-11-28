# Tipo de proyecto: Infraestructura como código

Organización: Infraestructura Cloud

## Descripción
Módulos de Terraform que definen la infraestructura, con revisión de cambios, estado remoto y propietario de cada recurso.

## Cuándo usarlo
Cuando se crea un recurso nuevo en la nube o cuando hay que reproducir un entorno completo de forma idéntica.

## Cómo construirlo
1. Escribir los módulos de Terraform con variables documentadas.
2. Revisar cada cambio con al menos dos personas.
3. Generar y revisar el plan antes de aplicarlo.
4. Aplicar primero en desarrollo y después en preproducción.
5. Registrar el cambio en el repositorio con su motivo.
6. Aplicar en producción en la ventana acordada.

## Entregables
- Módulos documentados.
- Estado remoto configurado y protegido.
- Registro de cambios del entorno.

## Checklist de aprobación
- Plan revisado por dos personas.
- Cambio aplicado primero en desarrollo.
- Ningún cambio manual fuera de Terraform.
- Recursos con propietario.

## Riesgos habituales
- Cambios manuales fuera de Terraform.
- Estados bloqueados por ejecuciones interrumpidas.
- Recursos huérfanos que siguen generando coste.

## Métricas de referencia
- Ningún cambio manual en producción.
- Recursos con etiqueta de propietario al 100%.
- Derivas corregidas en 48 horas.

## Operación posterior
- Detectar derivas entre el código y la infraestructura real.
- Revisar los estados bloqueados y su causa.
- Actualizar los módulos cuando cambien las versiones del proveedor cloud.
- Retirar los recursos sin propietario.

## Documentación relacionada
- tipo-infraestructura-codigo.md
- red-corporativa.md
- politica-acceso-iam.pdf
