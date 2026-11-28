# Ficha del proyecto: Cuadro de mando ejecutivo (DASH)

Organización: Analytics
Clave del proyecto: DASH
Tipo de proyecto: Cuadro de mando e informes

## Objetivo
Mostrar a la dirección los KPI principales en un panel único.

## Descripción del tipo
Paneles de dirección, cuadros de mando operativos e informes periódicos que consumen tablas Gold de Plataforma de Datos. Cuando la pregunta de negocio se responde con un panel que se actualiza solo o con un informe que se envía en una fecha fija.

## Entregables
- Panel o informe publicado con sus filtros documentados.
- Ficha de cada KPI con su propietario y su definición oficial.
- Registro de las validaciones frente a la fuente de referencia.

## Plan de construcción
1. Definir la audiencia, las preguntas de negocio y el propietario de cada KPI.
2. Confirmar en el catálogo oficial la definición de cada métrica antes de diseñar nada.
3. Localizar las tablas Gold necesarias en el data warehouse y pedir el acceso.
4. Diseñar el panel o el informe con los filtros acordados y el tiempo de carga objetivo.
5. Validar las cifras con la fuente de referencia durante dos cierres consecutivos.
6. Publicar con el nivel de acceso que indica la política de acceso a datos analíticos.

## Dependencias
Data warehouse de Plataforma de Datos y catálogo de KPI.

## Métricas de éxito
- Tiempo de carga inferior a 3 segundos en el 95% de las consultas.
- Tiempo de carga inferior a 3 segundos en el 95% de las consultas.
- Cero diferencias con la fuente de referencia tras cada publicación.
- Uso mensual por la audiencia prevista.

## Riesgos conocidos
- Métricas duplicadas entre áreas con definiciones distintas.
- Definiciones de KPI distintas entre áreas.
- Carga tardía del data warehouse que deja el panel sin datos.
- Filtros que cambian el significado de la cifra.

## Checklist antes de aprobar
- Cada KPI tiene definición oficial en el catálogo.
- Las cifras se han validado en dos cierres.
- El acceso se ha revisado según la política.
- El tiempo de carga se ha medido en condiciones reales.

## Equipo responsable
El equipo de Datos ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-cuadro-mando.md
- catalogo-kpi-oficial.md
- politica-publicacion-informes.pdf
- guia-incidencias-dashboards.md
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
