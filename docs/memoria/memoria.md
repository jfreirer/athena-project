<div align="center">

# Athena

## Plataforma web multiorganización para la gestión de proyectos de software con asistencia de inteligencia artificial basada en el histórico de la organización

<!-- TODO: confirmar el título definitivo del trabajo (el de la ficha debe coincidir con el aprobado en el plan de trabajo) -->

**Julio Freire Rodríguez** <!-- TODO: confirmar nombre completo tal y como figura en la matrícula -->

Grado de Ingeniería Informática
<!-- TODO: mención (p. ej. Ingeniería del Software) -->

Área: <!-- TODO: área del Trabajo Final (p. ej. Desarrollo web / Inteligencia artificial) -->

**Tutor de TF:** <!-- TODO: nombre del tutor -->

**Profesor responsable de la asignatura:** <!-- TODO: nombre(s) -->

<!-- TODO: fecha de entrega (dd de mes de aaaa) -->

Universitat Oberta de Catalunya

</div>

---

Esta obra está sujeta a una licencia de Reconocimiento-CompartirIgual 3.0 España de Creative Commons. <!-- TODO: confirmar la licencia elegida para el trabajo -->

---

# Ficha del Trabajo Final

| | |
|---|---|
| **Título del trabajo** | Athena: plataforma web multiorganización para la gestión de proyectos de software con asistencia de inteligencia artificial <!-- TODO --> |
| **Nombre del autor** | Julio Freire Rodríguez <!-- TODO --> |
| **Tutor de TF** | <!-- TODO --> |
| **Nombre del PRA** | <!-- TODO --> |
| **Fecha de entrega** | <!-- TODO --> |
| **Titulación** | Grado de Ingeniería Informática |
| **Área del Trabajo Final** | <!-- TODO --> |
| **Idioma del trabajo** | Castellano |
| **Palabras clave** | Gestión de proyectos, Inteligencia artificial, RAG, Búsqueda semántica, Multi-tenant, FastAPI, React, PostgreSQL, pgvector <!-- TODO: revisar --> |

## Resumen del Trabajo

El proyecto consiste en el desarrollo de **Athena**, una aplicación web para gestionar proyectos de software en varias organizaciones aisladas entre sí. Reúne en un único sitio la planificación del trabajo (épicas, tareas, bugs y subtareas con un flujo de estados), el seguimiento del esfuerzo (horas imputadas, comentarios e historial) y la documentación de cada organización (carpetas, versiones y descarga). Su finalidad es acabar con la dispersión de la información entre herramientas distintas y convertir el histórico acumulado en una ayuda para el equipo.

Sobre ese histórico, la aplicación incorpora funciones de inteligencia artificial basadas en recuperación aumentada de generación (RAG): una búsqueda semántica híbrida (vectorial y por palabras), un asistente conversacional que responde con fuentes citadas, la sugerencia de estimación y de responsable de una tarea a partir de tareas parecidas ya terminadas, la revisión de estimaciones de tareas cerradas, la propuesta de resolución de un bug a partir de bugs similares resueltos, la planificación de un proyecto nuevo a partir de su descripción, y el descubrimiento de tareas, documentos y menciones relacionados. Todas respetan el aislamiento entre organizaciones y los permisos del usuario, y ninguna modifica datos sin una decisión explícita de la persona.

La solución se compone de una SPA en React 19 y TypeScript y de dos APIs REST en Python (FastAPI): `domain-api`, que gestiona los datos de negocio y emite la identidad, y `rag-api`, que gestiona documentos, indexación y funciones de IA con un proceso en segundo plano (*worker*). Ambas comparten una base de datos PostgreSQL 18 con la extensión pgvector, con un schema propio cada una, y los ficheros se guardan en un almacenamiento compatible con S3. Los modelos de Google Gemini generan los vectores y los textos. El sistema se ha desplegado en Azure Container Apps y se acompaña de un conjunto de pruebas automáticas de integración de más de 500 casos sobre un PostgreSQL real.

El resultado es un sistema funcional que cubre los casos de uso definidos, con las funciones de IA como complemento opcional: si el proveedor de modelos no está disponible, el resto de la aplicación sigue operando. <!-- TODO: revisar el resumen cuando estén cerrados los resultados y las conclusiones -->

## Abstract

The project consists of developing **Athena**, a web application for managing software projects across several mutually isolated organizations. It brings together, in a single place, work planning (epics, tasks, bugs and subtasks with a status workflow), effort tracking (logged hours, comments and history) and each organization's documentation (folders, versions and download). Its purpose is to end the scattering of information among different tools and to turn the accumulated history into support for the team.

On top of that history, the application adds artificial intelligence features based on retrieval-augmented generation (RAG): a hybrid semantic search (vector and keyword), a conversational assistant that answers with cited sources, estimate and assignee suggestions for a task based on similar finished tasks, a review of the estimates of closed tasks, resolution proposals for a bug based on similar resolved bugs, planning of a new project from its description, and discovery of related tasks, documents and mentions. All of them honour the isolation between organizations and the user's permissions, and none changes data without an explicit decision by the person.

The solution consists of a React 19 and TypeScript SPA and two Python REST APIs (FastAPI): `domain-api`, which manages business data and issues the identity, and `rag-api`, which manages documents, indexing and AI features with a background worker. Both share a PostgreSQL 18 database with the pgvector extension, each with its own schema, and files are stored in S3-compatible storage. Google Gemini models generate the vectors and the texts. The system has been deployed on Azure Container Apps and is backed by more than 500 automated integration tests against a real PostgreSQL.

The result is a working system that covers the defined use cases, with the AI features as an optional complement: if the model provider is unavailable, the rest of the application keeps working.

---

# Índice

- [1. Introducción](#1-introducción)
  - [1.1. Contexto y justificación del Trabajo](#11-contexto-y-justificación-del-trabajo)
  - [1.2. Objetivos del Trabajo](#12-objetivos-del-trabajo)
    - [1.2.1. Objetivo general](#121-objetivo-general)
    - [1.2.2. Objetivos específicos](#122-objetivos-específicos)
  - [1.3. Impacto en sostenibilidad, ético-social y de diversidad](#13-impacto-en-sostenibilidad-ético-social-y-de-diversidad)
  - [1.4. Enfoque y método seguido](#14-enfoque-y-método-seguido)
  - [1.5. Planificación del trabajo](#15-planificación-del-trabajo)
  - [1.6. Breve sumario de productos obtenidos](#16-breve-sumario-de-productos-obtenidos)
  - [1.7. Breve descripción de otros capítulos de la memoria](#17-breve-descripción-de-otros-capítulos-de-la-memoria)
- [2. Estado del arte](#2-estado-del-arte)
  - [2.1. Herramientas existentes para la gestión de proyectos con IA](#21-herramientas-existentes-para-la-gestión-de-proyectos-con-ia)
  - [2.2. Tecnologías utilizadas en el sector](#22-tecnologías-utilizadas-en-el-sector)
    - [2.2.1. Recuperación aumentada de generación (RAG)](#221-recuperación-aumentada-de-generación-rag)
    - [2.2.2. Vectores de texto y búsqueda por similitud](#222-vectores-de-texto-y-búsqueda-por-similitud)
    - [2.2.3. Búsqueda híbrida](#223-búsqueda-híbrida)
    - [2.2.4. Estimación de esfuerzo a partir del histórico](#224-estimación-de-esfuerzo-a-partir-del-histórico)
    - [2.2.5. Plataformas web modernas](#225-plataformas-web-modernas)
  - [2.3. Avances recientes y retos](#23-avances-recientes-y-retos)
  - [2.4. Contribución de Athena al estado del arte](#24-contribución-de-athena-al-estado-del-arte)
- [3. Análisis y diseño](#3-análisis-y-diseño)
  - [3.1. Alcance del proyecto](#31-alcance-del-proyecto)
    - [3.1.1. Funcionalidades incluidas](#311-funcionalidades-incluidas)
    - [3.1.2. Funcionalidades excluidas](#312-funcionalidades-excluidas)
    - [3.1.3. Supuestos y restricciones](#313-supuestos-y-restricciones)
  - [3.2. Actores principales y sus responsabilidades](#32-actores-principales-y-sus-responsabilidades)
    - [3.2.1. Reglas de acceso relevantes](#321-reglas-de-acceso-relevantes)
  - [3.3. Requisitos funcionales y casos de uso](#33-requisitos-funcionales-y-casos-de-uso)
    - [3.3.1. Criterios y metodología de requisitos](#331-criterios-y-metodología-de-requisitos)
    - [3.3.2. Catálogo de casos de uso](#332-catálogo-de-casos-de-uso)
    - [3.3.3. Casos de uso breves](#333-casos-de-uso-breves)
    - [3.3.4. Fichas de casos de uso](#334-fichas-de-casos-de-uso)
    - [3.3.5. Matriz de permisos](#335-matriz-de-permisos)
    - [3.3.6. Trazabilidad entre objetivos, casos de uso y pantallas](#336-trazabilidad-entre-objetivos-casos-de-uso-y-pantallas)
  - [3.4. Requisitos no funcionales](#34-requisitos-no-funcionales)
    - [3.4.1. Seguridad y privacidad](#341-seguridad-y-privacidad)
    - [3.4.2. Fiabilidad, integridad y trazabilidad](#342-fiabilidad-integridad-y-trazabilidad)
    - [3.4.3. Rendimiento y escalabilidad](#343-rendimiento-y-escalabilidad)
    - [3.4.4. Usabilidad y accesibilidad](#344-usabilidad-y-accesibilidad)
    - [3.4.5. Diseño responsive y compatibilidad](#345-diseño-responsive-y-compatibilidad)
    - [3.4.6. Mantenibilidad, portabilidad y calidad del código](#346-mantenibilidad-portabilidad-y-calidad-del-código)
    - [3.4.7. Restricciones de la IA](#347-restricciones-de-la-ia)
  - [3.5. Modelo de datos y diagramas de clases](#35-modelo-de-datos-y-diagramas-de-clases)
    - [3.5.1. Decisiones generales de modelado](#351-decisiones-generales-de-modelado)
    - [3.5.2. Schema `core` (domain-api)](#352-schema-core-domain-api)
    - [3.5.3. Schema `rag` (rag-api)](#353-schema-rag-rag-api)
    - [3.5.4. Reglas entre schemas](#354-reglas-entre-schemas)
    - [3.5.5. Evolución de las migraciones](#355-evolución-de-las-migraciones)
  - [3.6. Arquitectura del sistema](#36-arquitectura-del-sistema)
    - [3.6.1. Visión general y componentes](#361-visión-general-y-componentes)
    - [3.6.2. Decisiones de arquitectura](#362-decisiones-de-arquitectura)
    - [3.6.3. domain-api: tres capas por módulo](#363-domain-api-tres-capas-por-módulo)
    - [3.6.4. rag-api: capas, worker e integraciones](#364-rag-api-capas-worker-e-integraciones)
    - [3.6.5. Comunicación y seguridad entre servicios](#365-comunicación-y-seguridad-entre-servicios)
    - [3.6.6. Arquitectura del frontend](#366-arquitectura-del-frontend)
    - [3.6.7. Stack tecnológico y justificación](#367-stack-tecnológico-y-justificación)
  - [3.7. Interfaz de usuario](#37-interfaz-de-usuario)
    - [3.7.1. Metodología](#371-metodología)
    - [3.7.2. Estructura general de la interfaz](#372-estructura-general-de-la-interfaz)
    - [3.7.3. Catálogo de pantallas](#373-catálogo-de-pantallas)
    - [3.7.4. Capturas por área](#374-capturas-por-área)
    - [3.7.5. Particularidades de la interfaz](#375-particularidades-de-la-interfaz)
- [4. Implementación](#4-implementación)
  - [4.1. Entorno de desarrollo y herramientas](#41-entorno-de-desarrollo-y-herramientas)
    - [4.1.1. Infraestructura local con Docker Compose](#411-infraestructura-local-con-docker-compose)
    - [4.1.2. Arranque del entorno](#412-arranque-del-entorno)
  - [4.2. Configuración de los proyectos](#42-configuración-de-los-proyectos)
    - [4.2.1. Backend](#421-backend)
    - [4.2.2. Frontend](#422-frontend)
  - [4.3. Implementación del backend de gestión (`domain-api`)](#43-implementación-del-backend-de-gestión-domain-api)
    - [4.3.1. Organización del código](#431-organización-del-código)
    - [4.3.2. Reglas de negocio destacadas](#432-reglas-de-negocio-destacadas)
    - [4.3.3. Acceso a datos y transacciones](#433-acceso-a-datos-y-transacciones)
  - [4.4. Modelo de datos y migraciones](#44-modelo-de-datos-y-migraciones)
  - [4.5. Autenticación, multiorganización y permisos](#45-autenticación-multiorganización-y-permisos)
    - [4.5.1. Flujo de acceso](#451-flujo-de-acceso)
    - [4.5.2. Usuarios globales y membresías](#452-usuarios-globales-y-membresías)
    - [4.5.3. Autorización declarada en la firma de cada endpoint](#453-autorización-declarada-en-la-firma-de-cada-endpoint)
    - [4.5.4. Medidas adicionales](#454-medidas-adicionales)
  - [4.6. Implementación del frontend (`main-app`)](#46-implementación-del-frontend-main-app)
    - [4.6.1. Estructura](#461-estructura)
    - [4.6.2. Rutas y pantallas](#462-rutas-y-pantallas)
    - [4.6.3. Decisiones de implementación del frontend](#463-decisiones-de-implementación-del-frontend)
  - [4.7. Funciones de inteligencia artificial (rag-api)](#47-funciones-de-inteligencia-artificial-rag-api)
    - [4.7.1. Documentos, carpetas y almacenamiento](#471-documentos-carpetas-y-almacenamiento)
    - [4.7.2. Indexación](#472-indexación)
    - [4.7.3. Búsqueda semántica híbrida](#473-búsqueda-semántica-híbrida)
    - [4.7.4. Asistente conversacional](#474-asistente-conversacional)
    - [4.7.13. Configuración de IA en tiempo de ejecución](#4713-configuración-de-ia-en-tiempo-de-ejecución)
    - [4.7.5. Sugerencia de estimación](#475-sugerencia-de-estimación)
    - [4.7.6. Revisión de estimaciones de tareas cerradas](#476-revisión-de-estimaciones-de-tareas-cerradas)
    - [4.7.7. Sugerencia de responsable](#477-sugerencia-de-responsable)
    - [4.7.8. Propuesta de resolución de un bug](#478-propuesta-de-resolución-de-un-bug)
    - [4.7.9. Planificación de un proyecto a partir de su descripción](#479-planificación-de-un-proyecto-a-partir-de-su-descripción)
    - [4.7.10. Tareas y documentos relacionados](#4710-tareas-y-documentos-relacionados)
    - [4.7.11. Menciones entre tareas y comentarios](#4711-menciones-entre-tareas-y-comentarios)
    - [4.7.12. Administración de la indexación](#4712-administración-de-la-indexación)
    - [4.7.14. Parámetros principales de las funciones de IA](#4714-parámetros-principales-de-las-funciones-de-ia)
  - [4.8. Despliegue y configuración en producción](#48-despliegue-y-configuración-en-producción)
    - [4.8.1. Arquitectura de producción](#481-arquitectura-de-producción)
    - [4.8.2. Imágenes](#482-imágenes)
    - [4.8.3. Base de datos y datos de demostración](#483-base-de-datos-y-datos-de-demostración)
    - [4.8.4. Configuración y secretos](#484-configuración-y-secretos)
    - [4.8.5. Decisiones y lecciones del despliegue](#485-decisiones-y-lecciones-del-despliegue)
    - [4.8.6. Verificación tras el despliegue](#486-verificación-tras-el-despliegue)
  - [4.9. Calidad y pruebas](#49-calidad-y-pruebas)
    - [4.9.1. Estrategia](#491-estrategia)
    - [4.9.2. Qué se verifica](#492-qué-se-verifica)
    - [4.9.3. Resultado de la ejecución](#493-resultado-de-la-ejecución)
    - [4.9.4. Evaluación de las funciones de IA](#494-evaluación-de-las-funciones-de-ia)
    - [4.9.5. Limitaciones de la estrategia de calidad](#495-limitaciones-de-la-estrategia-de-calidad)
- [5. Resultados](#5-resultados)
  - [5.1. Resultados funcionales](#51-resultados-funcionales)
  - [5.2. Resultados técnicos](#52-resultados-técnicos)
  - [5.3. Resultados de las pruebas](#53-resultados-de-las-pruebas)
  - [5.4. Evaluación de las funciones de IA](#54-evaluación-de-las-funciones-de-ia)
  - [5.5. Seguimiento de la planificación](#55-seguimiento-de-la-planificación)
  - [5.6. Despliegue y uso en entorno real](#56-despliegue-y-uso-en-entorno-real)
- [6. Conclusiones y trabajos futuros](#6-conclusiones-y-trabajos-futuros)
  - [6.1. Valoración general del proyecto desarrollado](#61-valoración-general-del-proyecto-desarrollado)
  - [6.2. Cumplimiento de los objetivos planteados](#62-cumplimiento-de-los-objetivos-planteados)
  - [6.3. Reflexión sobre la planificación y el enfoque seguido](#63-reflexión-sobre-la-planificación-y-el-enfoque-seguido)
  - [6.4. Impacto académico, técnico y personal](#64-impacto-académico-técnico-y-personal)
  - [6.5. Posibles ampliaciones y evolución del sistema](#65-posibles-ampliaciones-y-evolución-del-sistema)
    - [6.5.1. Mejoras funcionales derivadas de las incidencias](#651-mejoras-funcionales-derivadas-de-las-incidencias)
    - [6.5.2. Nuevas funciones de IA](#652-nuevas-funciones-de-ia)
    - [6.5.3. Mejoras técnicas](#653-mejoras-técnicas)
    - [6.5.4. Evolución del producto](#654-evolución-del-producto)
- [7. Glosario](#7-glosario)
  - [7.1. Conceptos de dominio](#71-conceptos-de-dominio)
  - [7.2. Conceptos técnicos](#72-conceptos-técnicos)
  - [7.3. Tecnologías utilizadas](#73-tecnologías-utilizadas)
- [8. Bibliografía](#8-bibliografía)
- [9. Anexos](#9-anexos)
  - [9.1. Código fuente y repositorio](#91-código-fuente-y-repositorio)
  - [9.2. Catálogo de la API](#92-catálogo-de-la-api)
    - [9.2.1. Leyenda de permisos](#921-leyenda-de-permisos)
    - [9.2.2. domain-api](#922-domain-api)
    - [9.2.3. rag-api](#923-rag-api)
  - [9.3. Parámetros de configuración](#93-parámetros-de-configuración)
    - [9.3.1. domain-api](#931-domain-api)
    - [9.3.2. rag-api (API y worker)](#932-rag-api-api-y-worker)
    - [9.3.3. main-app (frontend)](#933-main-app-frontend)
    - [9.3.4. Infraestructura de desarrollo](#934-infraestructura-de-desarrollo)
  - [9.4. Alternativas de diseño descartadas](#94-alternativas-de-diseño-descartadas)
    - [9.4.1. De workflow configurable a global y fijo](#941-de-workflow-configurable-a-global-y-fijo)
  - [9.5. Incidencias y limitaciones detectadas](#95-incidencias-y-limitaciones-detectadas)
    - [9.5.1. Resumen](#951-resumen)
    - [9.5.2. Incidencias originales: detalle](#952-incidencias-originales-detalle)
    - [9.5.3. Incidencias nuevas: detalle](#953-incidencias-nuevas-detalle)
    - [9.5.4. Limitaciones técnicas vigentes](#954-limitaciones-técnicas-vigentes)
  - [9.6. Preguntas de evaluación de la demo](#96-preguntas-de-evaluación-de-la-demo)
    - [9.6.1. Condiciones de la prueba](#961-condiciones-de-la-prueba)
    - [9.6.2. Verificación de las claves citadas](#962-verificación-de-las-claves-citadas)
    - [9.6.3. Preguntas y fuentes esperadas](#963-preguntas-y-fuentes-esperadas)
    - [9.6.4. Método de medida](#964-método-de-medida)
  - [9.7. Guía de puesta en marcha en desarrollo](#97-guía-de-puesta-en-marcha-en-desarrollo)

---

# Lista de figuras

- Figura 1: Diagrama de Gantt de la planificación seguida
- Figura 2: Diagrama de casos de uso de Athena
- Figura 3: Schema core: tablas y asociaciones
- Figura 4: Schema core: detalle de las tablas
- Figura 5: Diagrama de clases del dominio de gestión (domain-api)
- Figura 6: Schema rag: tablas y asociaciones, con sus claves hacia core
- Figura 7: Schema rag: detalle de las tablas
- Figura 8: Diagrama de clases de rag-api
- Figura 9: Arquitectura del sistema: entorno de desarrollo y despliegue en Azure Container Apps
- Figura 10: Arquitectura en tres capas de domain-api (ejemplo con el módulo tasks)
- Figura 11: Secuencia de la creación de una tarea (POST /projects/{id}/tasks)
- Figura 12: Arquitectura de rag-api: capas, worker e integraciones
- Figura 13: Pasada del worker de rag-api
- Figura 14: Flujo de indexación de rag-api (documentos y datos de core)
- Figura 15: Estructura del diseño de la zona autenticada
- Figura 16: PANT-01 Inicio de sesión
- Figura 17: PANT-02 Perfil · Datos personales
- Figura 18: PANT-03 Perfil · Acceso y seguridad
- Figura 19: PANT-51 Perfil · Organizaciones
- Figura 20: PANT-11 Organizaciones
- Figura 21: PANT-37 Nueva organización
- Figura 22: PANT-38 Editar organización
- Figura 23: PANT-39 Eliminar organización
- Figura 24: PANT-04 Usuarios
- Figura 25: PANT-05 Añadir usuario (cuenta existente)
- Figura 26: PANT-06 Añadir usuario (cuenta nueva)
- Figura 27: PANT-07 Detalle de usuario
- Figura 28: PANT-08 Quitar usuario
- Figura 29: PANT-54 Listado de equipos
- Figura 30: PANT-09 Nuevo equipo
- Figura 31: PANT-10 Detalle de equipo
- Figura 32: PANT-12 Proyectos
- Figura 33: PANT-13 Nuevo proyecto
- Figura 34: PANT-14 Planificación · Planificación
- Figura 35: PANT-14b Planificación · Basada en
- Figura 36: PANT-15 Miembros del proyecto
- Figura 37: PANT-16 Añadir miembros al proyecto
- Figura 38: PANT-52 Comentarios del proyecto
- Figura 39: PANT-21 Backlog
- Figura 40: PANT-22 Tablero
- Figura 41: PANT-23 Cerrar bug · resolución
- Figura 42: PANT-24 Nueva tarea
- Figura 43: PANT-25 Detalle de tarea
- Figura 44: PANT-26 Detalle de bug
- Figura 45: PANT-53 Actividad de la tarea
- Figura 46: PANT-29 Registrar horas
- Figura 47: PANT-40 Inicio
- Figura 48: PANT-41 Análisis · Horas
- Figura 49: PANT-41b Análisis · Flujo
- Figura 50: PANT-41c Análisis · Estimaciones
- Figura 51: PANT-41d Análisis · Backlog
- Figura 52: PANT-44 Estimaciones del proyecto
- Figura 53: PANT-28 Sugerencia de estimación
- Figura 54: PANT-47 Responsable sugerido
- Figura 55: PANT-27 Sugerencias de resolución de un bug
- Figura 56: PANT-45 Relacionados
- Figura 57: PANT-46 Menciones
- Figura 58: PANT-35 Búsqueda semántica
- Figura 59: PANT-36 Asistente
- Figura 60: PANT-31 Documentación
- Figura 61: PANT-32 Subir documento
- Figura 62: PANT-33 Editar documento
- Figura 63: PANT-33b Versiones de un documento
- Figura 64: PANT-34 Nueva carpeta
- Figura 65: PANT-42 Indexación
- Figura 66: PANT-43 Configuración de la plataforma
- Figura 67: PANT-48 Paleta de comandos
- Figura 68: PANT-49 Acceso denegado
- Figura 69: PANT-50 Elemento no encontrado
- Figura 70: Boceto de la pantalla Documentación (/documents)
- Figura 71: Flujo de indexación de documentos y datos de core
- Figura 72: Boceto de la pantalla de búsqueda semántica (/search)
- Figura 73: Barra lateral del asistente conversacional
- Figura 74: Secuencia de POST /assistant/query (sin persistencia, con reescritura de la pregunta)
- Figura 75: Pestaña de revisión de estimaciones de un proyecto
- Figura 76: Secuencia de la propuesta de resolución de un bug (cola y sondeo)
- Figura 77: Pantalla de administración de la indexación
- Figura 78: Arquitectura de despliegue en Azure Container Apps
- Figura 79: Container Apps de Athena en el portal de Azure

---

# 1. Introducción

## 1.1. Contexto y justificación del Trabajo

Los equipos que desarrollan software reparten su información entre varias herramientas: una para las tareas, otra para el tiempo dedicado, otra para los documentos y, a menudo, ninguna para lo que aprendieron de sus errores anteriores. Esta dispersión tiene tres consecuencias frecuentes en la práctica:

- **Las estimaciones se hacen a ojo.** Rara vez se contrasta una estimación con el esfuerzo real que costaron trabajos parecidos. La investigación sobre estimación de esfuerzo en proyectos ágiles muestra que la tendencia a estimar mal es un problema recurrente y que el histórico de tareas es una fuente valiosa para corregirla [6].
- **Los errores se repiten.** Un bug resuelto hace meses no se encuentra cuando aparece otro muy similar, porque la solución quedó en un comentario o en la memoria de quien lo arregló.
- **El conocimiento depende de las personas.** La documentación y las decisiones quedan en carpetas o conversaciones que nadie vuelve a consultar, y se pierden cuando una persona cambia de proyecto o de empresa.

Las grandes plataformas de gestión de trabajo han empezado a incorporar funciones de inteligencia artificial para atacar parte de estos problemas (detección de incidencias duplicadas, resúmenes, asignación sugerida, búsqueda en lenguaje natural) [7][8][9][10]. Sin embargo, suelen ser servicios cerrados, vinculados a un plan comercial y a un proveedor concreto, y su comportamiento interno (qué datos usan, con qué criterio recomiendan) no es inspeccionable. Los avances recientes en modelos de lenguaje, en vectores de texto (*embeddings*) y en bases de datos con soporte vectorial hacen viable construir esas ayudas sobre una arquitectura abierta, controlada y explicable, que cite en qué casos pasados se basa cada recomendación [2][3][5].

La necesidad que se detecta es, por tanto, la de una herramienta que reúna en un único sitio la **gestión de proyectos**, el **seguimiento del trabajo** y la **documentación** de cada organización, y que utilice ese historial para asistir al equipo con inteligencia artificial, **sin que los datos de una organización sean accesibles para otra** y sin que la IA tome decisiones por las personas.

La aportación de este Trabajo Final es **Athena**, una aplicación web multiorganización que implementa esa propuesta con una arquitectura moderna (React, FastAPI, PostgreSQL con pgvector y modelos Gemini) y que, además de ser un producto funcional, deja documentadas las decisiones de diseño que lo hacen mantenible, seguro y explicable.

## 1.2. Objetivos del Trabajo

### 1.2.1. Objetivo general

Desarrollar una aplicación web multiorganización para gestionar proyectos de software, que permita planificar y seguir el trabajo, registrar el esfuerzo real y documentar el conocimiento, y que use ese histórico para asistir a los usuarios mediante inteligencia artificial, sin que los datos de una organización sean accesibles para otra.

### 1.2.2. Objetivos específicos

| # | Objetivo | Cómo se comprueba en la aplicación |
|---|---|---|
| OE1 | Administrar varias organizaciones aisladas entre sí, con sus miembros y equipos | Un usuario solo ve los datos de las organizaciones de las que es miembro |
| OE2 | Gestionar proyectos con roles por proyecto (propietario, miembro, visor) | Cada rol puede hacer solo lo que le corresponde en cada proyecto |
| OE3 | Organizar el trabajo en épicas, tareas, bugs y subtareas con un flujo de estados | Cada elemento recorre los estados por hacer, en curso, en revisión y hecho, con tablero y backlog |
| OE4 | Registrar el tiempo dedicado y compararlo con lo estimado | Existe un análisis de horas por proyecto, por épica y por persona, y de estimado frente a real |
| OE5 | Mantener el historial de cada tarea y las conversaciones asociadas | Cada cambio queda registrado con su autor y su fecha |
| OE6 | Gestionar documentación por organización, proyecto o tarea, con versiones y carpetas | Se pueden subir, versionar, descargar y organizar documentos en los tres ámbitos |
| OE7 | Sugerir estimaciones a partir de tareas parecidas ya terminadas | La sugerencia muestra en qué tareas se basa |
| OE8 | Proponer cómo resolver un bug a partir de bugs parecidos resueltos antes | La propuesta cita los bugs en los que se basa y el usuario puede valorarla |
| OE9 | Planificar un proyecto nuevo a partir de su descripción, usando proyectos anteriores como referencia | El usuario revisa y edita el plan antes de crear el proyecto |
| OE10 | Buscar por similitud de significado en el contenido de la organización | Pantalla de búsqueda semántica híbrida con filtros |
| OE11 | Ofrecer un asistente conversacional que responda con el contenido de la organización | Barra lateral con respuestas y fuentes enlazadas |
| OE12 | Ofrecer ayudas basadas en el histórico: sugerencia de responsable, revisión de estimaciones, tareas y documentos relacionados y menciones | Cada ayuda muestra las tareas de referencia y no modifica datos |
| OE13 | Permitir administrar el índice semántico y la configuración de IA | Pantallas de indexación (cobertura, reindexado, exclusiones) y de configuración de la plataforma |
| OE14 | Garantizar la seguridad, la trazabilidad y la calidad del sistema | Autenticación con contraseñas robustas, autorización por rol en cada petición, historial de cambios y pruebas automáticas de integración |
| OE15 | Desplegar el sistema en un entorno de nube reproducible | Imágenes de contenedor para cada componente y despliegue documentado en Azure |

<!-- TODO: contrastar OE1-OE15 con los objetivos aprobados en el plan de trabajo; ajustar numeración si difiere. -->

## 1.3. Impacto en sostenibilidad, ético-social y de diversidad

El desarrollo de Athena se plantea desde tres dimensiones, alineadas con los Objetivos de Desarrollo Sostenible (ODS) de la Agenda 2030 [1].

- **Sostenibilidad.** Athena contribuye al **ODS 9** (industria, innovación e infraestructuras) al proponer una infraestructura digital abierta y reproducible para la gestión del conocimiento técnico de un equipo, y al **ODS 8** (trabajo decente y crecimiento económico) al reducir el tiempo que se pierde buscando información y repitiendo trabajo ya resuelto. La IA tiene también un coste energético y económico: el diseño lo tiene en cuenta evitando llamadas innecesarias al modelo (las estimaciones y las revisiones son estadísticas y no usan el modelo de lenguaje; las propuestas no se generan si no hay referencias; hay caché de 24 horas y límites por usuario y hora) y reutilizando los vectores ya calculados. El despliegue usa un entorno de Azure Container Apps de tipo Standard/Consumption, con servicios gestionados en lugar de servidores propios. <!-- TODO: si se configuró escalado a cero, mencionarlo -->.
- **Impacto ético-social.** Las funciones de IA se han diseñado como **ayudas explicables**: cada sugerencia muestra las tareas, documentos o comentarios de los que procede, el usuario decide si la usa y la IA nunca escribe datos por su cuenta. La sugerencia de responsable afecta a personas, así que se limita a mostrar quién resolvió tareas parecidas, sin ranking de rendimiento ni métricas de carga. El aislamiento entre organizaciones se garantiza tanto en la aplicación como en la base de datos, y el historial de cambios con autoría favorece la transparencia en los equipos, en línea con el **ODS 16** (instituciones sólidas). Los textos enviados a un proveedor externo de modelos obligan a tener en cuenta el Reglamento General de Protección de Datos [14] y el Reglamento de Inteligencia Artificial [15]; en la práctica, esto implica usar un plan del proveedor que no reutilice los datos para entrenar y no enviar al modelo contenido al que el usuario no tiene acceso.
- **Diversidad y derechos humanos.** La interfaz es en español, utiliza componentes accesibles basados en Base UI y shadcn/ui (que gestionan foco, teclado y atributos ARIA) y no exige conocimientos técnicos de IA. Se evita cualquier clasificación o priorización automática de personas. Apoya los principios de los **ODS 5 y 10** (igualdad de género y reducción de las desigualdades) al no introducir sesgos en la asignación de trabajo ni en el acceso a la información. <!-- TODO: confirmar/ajustar este párrafo y, si se hizo alguna prueba de accesibilidad (teclado, contraste), mencionarla -->

## 1.4. Enfoque y método seguido

Athena se ha desarrollado como un proyecto creado desde cero, con un enfoque **iterativo e incremental**: se construyó primero la base común (autenticación, organizaciones y permisos) y sobre ella se fueron añadiendo, por capas funcionales, los equipos, los proyectos, las tareas, el tiempo, los comentarios, la documentación y, por último, las funciones de IA. Cada incremento se acompañó de pruebas automáticas y de la actualización de la documentación técnica, de modo que el diseño escrito y el código no se alejaran.

Las decisiones técnicas principales se tomaron valorando alternativas y quedan recogidas en el anexo 9.4:

- **Dos servicios backend** (gestión e IA) en lugar de uno, porque la IA tiene otro ciclo de vida, dependencias pesadas, trabajo en segundo plano y coste por uso.
- **Una sola base de datos PostgreSQL con dos schemas**, con integridad referencial real entre ellos, y **pgvector** para los vectores en lugar de una base de datos vectorial aparte.
- **Cola de trabajos en PostgreSQL** (con `FOR UPDATE SKIP LOCKED`) en lugar de un bróker de mensajes.
- **Recuperación aumentada de generación (RAG)** en lugar de ajustar un modelo con los datos de la organización.

El control de versiones se gestiona con Git, con un repositorio en GitHub y ramas `dev` y `main` integradas mediante *pull requests* en las primeras etapas. Las dependencias de Python se gestionan con `uv` y las del frontend con `pnpm`. El entorno de desarrollo se levanta con Docker Compose (PostgreSQL con pgvector, almacenamiento S3 compatible). El análisis estático del frontend se hace con oxlint y el de tipos con TypeScript. <!-- TODO: indicar el IDE/editor utilizado y declarar el uso de asistentes de programación con IA (el repositorio contiene un opencode.json), según exija la normativa de la asignatura sobre uso de IA generativa -->

La documentación técnica se apoya en diagramas UML (casos de uso, clases y secuencias), diagramas entidad-relación y prototipos de baja fidelidad de las pantallas, creados con draw.io y Mermaid.

## 1.5. Planificación del trabajo

El historial de Git del proyecto abarca **111 commits entre el 13 de julio y el 1 de diciembre de 2026**. A partir de él se reconstruye la planificación efectivamente seguida, agrupada en fases.

| Fase | Periodo | Contenido |
|---|---|---|
| 1. Arranque y entorno base | 13/07 – 25/07 | Repositorio, contenedor de PostgreSQL (después con pgvector), esqueleto de `domain-api` con FastAPI, SPA con React, TypeScript, Vite, Tailwind, React Query y shadcn/ui |
| 2. Base de `domain-api` | 31/07 – 23/08 | Alembic, ORM y esquemas Pydantic, CRUD de organizaciones y reorganización de la arquitectura de la API |
| 3. Preparación de `rag-api` | 01/09 – 28/09 | Dependencias de RAG, esqueleto de `rag-api`, configuración de entorno por componente |
| 4. Núcleo de gestión | 02/10 – 18/10 | Seguridad OAuth2/JWT, usuarios globales y membresías (multi-tenant), equipos, paginación y búsqueda en listados, proyectos y roles, tareas, imputación de tiempo, comentarios, historial, tablero y flujo de trabajo, pruebas |
| 5. Documentación técnica y prototipos | 18/10 – 26/10 | Documentación de diseño, 39 prototipos de pantalla, diagramas |
| 6. Funciones de IA e interfaz | 27/10 – 21/11 | Documentos y almacenamiento, indexación, búsqueda semántica, asistente, estimación, propuestas de bugs, planificación de proyectos, ajustes de interfaz |
| 7. Despliegue en Azure y datos de demostración | 21/11 – 29/11 | Imágenes de contenedor, despliegue en Azure Container Apps, esquema SQL y datos de demo, corpus documental |
| 8. Funciones adicionales | 28/11 – 01/12 | Sugerencia de responsable, menciones, relacionados, hilo de conversación del asistente, análisis del proyecto, administración de la indexación |
| 9. Memoria | 10/12 – <!-- TODO: fecha de entrega --> | Revisión de toda la documentación y redacción de esta memoria |

```mermaid
gantt
    title Planificación seguida (reconstruida del historial de Git)
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m
    section Base
    Arranque y entorno base          :f1, 2026-07-13, 2026-07-25
    Base de domain-api               :f2, 2026-07-31, 2026-08-23
    Preparación de rag-api           :f3, 2026-09-01, 2026-09-28
    section Desarrollo
    Núcleo de gestión                :f4, 2026-10-02, 2026-10-18
    Documentación y prototipos       :f5, 2026-10-18, 2026-10-26
    Funciones de IA e interfaz       :f6, 2026-10-27, 2026-11-21
    section Cierre
    Despliegue en Azure y demo       :f7, 2026-11-21, 2026-11-29
    Funciones adicionales            :f8, 2026-11-28, 2026-12-01
    Memoria                          :f9, 2026-12-10, 2026-12-20
```
*Figura 1: Diagrama de Gantt de la planificación seguida*

<!-- TODO: (1) incluir o sustituir por el diagrama de Gantt de la planificación INICIAL entregada en el plan de trabajo; (2) comentar las desviaciones; (3) fijar la fecha de fin de la fase 9. Nota: las fases 5 y 6 están poco reflejadas en los commits (la documentación del 25/10 ya describe las funciones de IA, pero el código de `rag-api` se registró en pocos commits grandes, p. ej. el del 15/11): validar las fechas reales de esas fases. -->

## 1.6. Breve sumario de productos obtenidos

A lo largo del proyecto se han generado los siguientes productos:

- **Código fuente** de la aplicación: `domain-api` (≈9.500 líneas de aplicación y ≈4.600 de pruebas), `rag-api` (≈12.000 y ≈6.800) y `main-app` (≈28.000 líneas de TypeScript, sin contar los componentes base de shadcn/ui ni el código generado). Repositorio: `github.com/jfreirer/athena-project`.
- **Base de datos**: migraciones de Alembic (19 en `core` y 9 en `rag`), script SQL completo de creación y datos de demostración reproducibles.
- **Imágenes de contenedor** de los cuatro componentes (frontend, `domain-api`, `rag-api`/worker y almacenamiento) y guía de despliegue en Azure.
- **Corpus documental de demostración**: documentos y fichas de proyecto de una organización ficticia, para evaluar las funciones de IA.
- **Documentación**: esta memoria, que integra la especificación de casos de uso, el diseño técnico, el catálogo de la API y el anexo de incidencias; 39 prototipos de pantalla y los diagramas de diseño.
- **Pruebas**: más de 500 casos de prueba automáticos (235 en `domain-api`, 268 en `rag-api`) ejecutados contra PostgreSQL real, y una batería de 23 preguntas de evaluación del asistente.
- **Presentación oral** para la defensa. <!-- TODO: pendiente de preparar -->

## 1.7. Breve descripción de otros capítulos de la memoria

2. **Estado del arte.** Revisa las herramientas existentes de gestión de proyectos con IA, las tecnologías de recuperación aumentada, búsqueda vectorial e híbrida y estimación de esfuerzo en las que se apoya Athena, y sitúa su contribución.
3. **Análisis y diseño.** Define el alcance, los actores, los requisitos funcionales (casos de uso y fichas) y no funcionales, el modelo de datos, la arquitectura y los prototipos de interfaz.
4. **Implementación.** Describe el entorno, la construcción del backend y del frontend, la autenticación multiorganización, cada función de IA, el despliegue en Azure y la estrategia de calidad y pruebas.
5. **Resultados.** Presenta lo logrado frente a los objetivos, con métricas del código, de las pruebas y de la evaluación de las funciones de IA.
6. **Conclusiones y trabajos futuros.** Valora el trabajo, la planificación y el impacto, y propone líneas de evolución.
7. **Glosario.** Define los conceptos de dominio, los técnicos y las tecnologías utilizadas.
8. **Bibliografía.**
9. **Anexos.** Repositorio, catálogo de la API, parámetros de configuración, alternativas descartadas, incidencias y limitaciones, preguntas de evaluación y guía de puesta en marcha.

# 2. Estado del arte

La gestión de proyectos de software se apoya hoy en plataformas de seguimiento de trabajo (*issue trackers*) que centralizan tareas, estados y responsables. En los últimos años, estas plataformas han empezado a incorporar funciones de inteligencia artificial generativa, y en paralelo han madurado las técnicas de recuperación de información que permiten usar el histórico de una organización como contexto para un modelo de lenguaje. Este capítulo revisa ambas líneas y sitúa la contribución de Athena.

## 2.1. Herramientas existentes para la gestión de proyectos con IA

Las plataformas comerciales más extendidas ofrecen ya ayudas basadas en IA, con enfoques parecidos pero distinto grado de apertura:

- **Jira (Atlassian).** Incorpora funciones de IA para resumir hilos de comentarios, mejorar descripciones, buscar en lenguaje natural, sugerir valores de campos a partir de incidencias similares y detectar posibles duplicados al crear un elemento de trabajo; su agente de *triage* compara el elemento con trabajo similar del espacio para proponer actualizaciones de campos, duplicados y enlaces [7][8]. Es un servicio en la nube vinculado a los planes de pago de Atlassian.
- **Linear.** Utiliza modelos de lenguaje y *embeddings* vectoriales para detectar incidencias similares o duplicadas al crear una nueva [9]. Su *Triage Intelligence* combina búsqueda, ordenación y razonamiento con modelos de lenguaje para sugerir responsables, equipos, proyectos, etiquetas e incidencias relacionadas a partir de cómo trabaja ya el equipo [9].
- **Asana.** Ofrece funciones de resumen y de actualizaciones de estado generadas a partir de la actividad reciente del proyecto, y un entorno para construir automatizaciones con IA [10].
- **ClickUp.** Su asistente (Brain) permite hacer preguntas y buscar en tareas, documentos y espacios de trabajo, resumir la actividad de tareas y redactar contenido, con disponibilidad según el plan y el rol del usuario [11].

Estas herramientas demuestran que las ayudas basadas en similitud (duplicados, relacionados, responsable sugerido) y en lenguaje natural (resúmenes, preguntas sobre el trabajo) tienen valor para los equipos. Sin embargo, comparten limitaciones que justifican un desarrollo propio con fines de investigación y aprendizaje:

- Son **servicios cerrados**: no es posible inspeccionar qué datos se utilizan ni con qué criterio se recomienda, ni sustituir el proveedor de modelos.
- Sus recomendaciones **no suelen citar de forma explícita** los casos pasados en los que se basan, o lo hacen de manera limitada, lo que dificulta valorarlas.
- Apenas abordan las **estimaciones de esfuerzo apoyadas en el tiempo realmente imputado** a tareas parecidas ni la **revisión** de estimaciones ya cerradas.
- Su cobertura **combinada de gestión, tiempo y documentación con recuperación semántica** depende del producto y del plan contratado.

## 2.2. Tecnologías utilizadas en el sector

### 2.2.1. Recuperación aumentada de generación (RAG)

La recuperación aumentada de generación (*retrieval-augmented generation*, RAG) combina un modelo de lenguaje con una memoria no paramétrica: antes de generar la respuesta, se recuperan fragmentos relevantes de un conjunto de documentos y se proporcionan al modelo como contexto [2]. Frente a ajustar (*fine-tuning*) un modelo con los datos de la organización, RAG permite **actualizar el conocimiento sin reentrenar**, **citar las fuentes** y **aplicar los permisos de acceso en la recuperación**, razones por las que Athena lo adopta como patrón común de todas sus funciones de IA.

### 2.2.2. Vectores de texto y búsqueda por similitud

Los modelos de *embeddings* convierten un texto en un vector numérico de modo que textos con significado parecido quedan cerca según una medida de distancia (en Athena, el coseno). Athena emplea el modelo `gemini-embedding-001` de Google, con salida reducida a 768 dimensiones y tipos de tarea distintos para documentos y consultas [12]. La búsqueda de los vectores más cercanos se acelera con índices aproximados; los grafos navegables jerárquicos (HNSW) ofrecen una buena relación entre precisión, velocidad e inserción continua y no necesitan entrenamiento previo [3]. La extensión **pgvector** de PostgreSQL incorpora el tipo vectorial, los índices HNSW e IVFFlat y, desde la versión 0.8, el recorrido iterativo del índice cuando un filtro descarta vecinos [5], lo que permite aplicar filtros de permisos dentro de la misma consulta SQL.

### 2.2.3. Búsqueda híbrida

La búsqueda puramente vectorial no es fiable con identificadores exactos (por ejemplo, una clave de tarea como `ATH-12` o un código de error). La búsqueda de texto completo ofrece el complemento léxico. Para fusionar los dos rankings se usa **Reciprocal Rank Fusion (RRF)**, un método simple que puntúa cada resultado por la suma de 1/(k + posición) en cada lista y que, según su trabajo de referencia, supera de forma consistente a la mayoría de los métodos de fusión y a los sistemas individuales [4]. Athena aplica RRF con k = 60.

### 2.2.4. Estimación de esfuerzo a partir del histórico

La estimación del esfuerzo de tareas de software es un problema clásico. Trabajos como el de Choetkiertikul et al. proponen modelos de aprendizaje profundo que estiman los puntos de historia de una tarea a partir de su texto, entrenados con decenas de miles de incidencias de proyectos reales [6], y la investigación reciente explora el uso de modelos de lenguaje para la misma tarea [13]. Athena adopta un enfoque más sencillo y explicable: no entrena ningún modelo, sino que busca tareas terminadas y parecidas de la propia organización y calcula la mediana ponderada y los cuartiles de su **tiempo real imputado**, mostrando las tareas de referencia.

### 2.2.5. Plataformas web modernas

La parte de aplicación se apoya en tecnologías consolidadas: **FastAPI** y **Pydantic** (validación declarativa, documentación OpenAPI, inyección de dependencias y soporte asíncrono nativo), **SQLAlchemy 2.0** con **asyncpg** para el acceso asíncrono, **PostgreSQL** como base de datos transaccional, **React** con **TanStack Router y Query** y **shadcn/ui** para la interfaz, y contenedores Docker desplegados en **Azure Container Apps**. Los motivos de cada elección se desarrollan en el apartado 3.6.7.

## 2.3. Avances recientes y retos

Los avances más relevantes para este trabajo son:

- **Modelos de lenguaje de propósito general accesibles por API**, con salida estructurada validable (JSON con esquema), que permiten usar el modelo como un componente más de un flujo controlado.
- **Bases de datos relacionales con soporte vectorial**, que evitan sistemas separados y permiten combinar filtros relacionales, permisos y similitud en una sola consulta.
- **Arquitecturas multiinquilino** (*multi-tenant*) sobre un esquema compartido, que simplifican la operación frente a una base de datos por cliente, a costa de exigir que el aislamiento se garantice por diseño.

Los retos que persisten, y que Athena aborda de forma explícita, son la **fiabilidad** de las respuestas generadas (alucinaciones), la **privacidad** de los datos enviados a proveedores externos, el **aislamiento** entre organizaciones en la recuperación, el **coste** por uso y la **explicabilidad** de las recomendaciones.

## 2.4. Contribución de Athena al estado del arte

Athena no pretende competir con las plataformas comerciales, sino ofrecer una implementación **abierta, inspeccionable y explicable** de las ayudas basadas en el histórico, integrada con la gestión del trabajo, el tiempo y la documentación. Sus rasgos distintivos son:

| Aspecto | Plataformas comerciales | Athena |
|---|---|---|
| Código y datos | Servicio cerrado | Código completo y esquema de datos documentados; el proveedor de modelos queda detrás de interfaces intercambiables |
| Citas de las fuentes | Limitadas | Cada respuesta, propuesta o sugerencia muestra las tareas, comentarios o documentos en los que se basa |
| Estimaciones | Sin base en tiempo real imputado (según la documentación consultada) | Mediana ponderada y cuartiles del tiempo real de tareas parecidas, con revisión de tareas ya cerradas |
| Propuestas de resolución de bugs | Búsqueda de duplicados y relacionados | Propuestas redactadas por el modelo con citas obligatorias a bugs resueltos con causa raíz y solución documentadas |
| Aislamiento y permisos | Gestionado por el proveedor | Aislamiento por organización en la base de datos (claves foráneas compuestas) y filtro de permisos aplicado dentro de la propia consulta vectorial |
| Decisiones sobre personas | Asignación y priorización sugeridas | Solo muestra quién resolvió tareas parecidas; no asigna ni mide carga |
| Control de coste y fallos | No inspeccionable | Cola de trabajos con reintentos, límites por usuario, caché de propuestas y degradación elegante si el proveedor no responde |

<!-- TODO: validar esta tabla con las capacidades actuales de cada producto antes de la entrega; las afirmaciones sobre productos comerciales se basan en su documentación pública consultada en diciembre de 2026 y pueden haber cambiado. -->

# 3. Análisis y diseño

En este capítulo se presentan los aspectos clave del análisis y el diseño de Athena. Se definen el alcance del proyecto, los actores y los requisitos funcionales (casos de uso y fichas) y no funcionales; se describen el modelo de datos y la arquitectura del sistema, y se muestran los prototipos de interfaz que guiaron la implementación.

## 3.1. Alcance del proyecto

El objetivo principal de Athena es unificar en una sola aplicación la gestión de proyectos de software, el seguimiento del esfuerzo y la documentación de una organización, y aprovechar ese histórico con inteligencia artificial para ayudar al equipo, sin que los datos de una organización sean accesibles para otra.

El alcance abarca el desarrollo de una **aplicación web multiorganización**: una única instancia da servicio a varias organizaciones, que son independientes entre sí y están administradas por sus propios responsables. Dentro de este alcance se incluyen las siguientes funcionalidades:

### 3.1.1. Funcionalidades incluidas

- **Acceso y cuenta:** inicio y cierre de sesión, perfil personal (nombre, correo, contraseña) y cambio de organización activa por cada usuario con más de una.
- **Plataforma (superadministrador):** creación, edición y eliminación de organizaciones vacías, y configuración global de la IA (clave de la API de Google e indexación automática).
- **Personas y equipos:** alta, cambio de rol y baja de miembros de una organización, y gestión de equipos y de sus miembros.
- **Proyectos:** alta, edición y borrado; miembros con rol de proyecto; y **planificación asistida por IA** al crear un proyecto nuevo.
- **Trabajo:** épicas, tareas, bugs y subtareas numerados por proyecto (por ejemplo `ATH-12`); backlog y tablero con cuatro estados fijos (por hacer, en curso, en revisión, hecho); detalle de tarea; datos del bug y de su resolución.
- **Seguimiento:** registro de horas, comentarios en proyectos y tareas, historial de cambios de cada tarea, **panel de inicio** con el trabajo personal y **análisis** del proyecto (horas, flujo de trabajo, estimado frente a real y backlog).
- **Documentación:** documentos de organización, de proyecto o de tarea, con carpetas jerárquicas (en organización y proyecto), versiones y descarga.
- **Inteligencia artificial sobre el histórico:**
  - búsqueda semántica híbrida;
  - asistente conversacional en una barra lateral;
  - sugerencia de estimación y de responsable al crear o editar una tarea;
  - revisión de las estimaciones de tareas cerradas;
  - propuesta de resolución de bugs;
  - tareas y documentos relacionados;
  - menciones entre tareas y comentarios.
- **Administración del índice semántico:** cobertura por tipo de contenido, reindexado individual, por lotes o de lo pendiente, y exclusiones.
- **Interfaz de apoyo:** paleta de comandos, pantallas de acceso denegado y de elemento no encontrado.

### 3.1.2. Funcionalidades excluidas

- **Facturación, calendarios y notificaciones por correo.**
- **Aplicaciones móviles nativas:** la interfaz es web y adaptable, pero no existe una aplicación móvil.
- **Integraciones con repositorios de código, sistemas de integración continua o correo.**
- **Flujos de trabajo configurables por proyecto:** el flujo es global y de cuatro estados fijos (ver el apartado 9.4 sobre esta decisión).
- **Desactivación y borrado de cuentas de usuario** desde la interfaz (ver el anexo 9.5).
- **Mantenimiento operativo del sistema** (copias de seguridad automatizadas, monitorización, integración continua): son decisiones de infraestructura y no casos de uso.
- **Acciones agénticas del asistente** (modificar tareas desde el chat): el asistente solo consulta.

### 3.1.3. Supuestos y restricciones

- **Entorno de uso:** navegador web moderno; la interfaz está en español.
- **Dependencia externa:** las funciones de IA requieren un proveedor de modelos en la nube (Google Gemini). Si no está disponible, el resto de la aplicación sigue funcionando y las funciones de IA muestran un mensaje.
- **Volumen:** el diseño se ha dimensionado para el volumen de datos de una organización mediana (miles de tareas por organización) y no para decenas de miles de organizaciones.
- **Ámbito académico:** el alcance se ha acotado para que la aplicación esté completa y probada en el tiempo disponible; las mejoras detectadas se documentan como trabajo futuro (apartados 6.5 y 9.5).

## 3.2. Actores principales y sus responsabilidades

Athena distingue los permisos a dos niveles: el **rol en la organización** y el **rol en el proyecto**. Un mismo usuario puede pertenecer a varias organizaciones con roles distintos en cada una y elige con cuál trabaja mediante el selector de organización. La organización activa se envía en cada petición (cabecera `X-Organization-Id`) y las APIs la comprueban en todas ellas.

| Actor | Descripción | Hereda de |
|---|---|---|
| **Visitante** | Persona sin sesión iniciada. Solo accede al formulario de inicio de sesión. | — |
| **Superadministrador** | Administra la plataforma: crea, edita y elimina organizaciones y configura la IA. Es un indicador de la cuenta (`is_superadmin`), no un rol de organización. Puede hacer todo en cualquier organización. | Administrador de organización |
| **Administrador de organización** | Rol `admin`. Gestiona los miembros, los equipos y los proyectos de su organización, administra el índice semántico y puede escribir la documentación de organización. Tiene rol de propietario en todos los proyectos. | Project Manager |
| **Project Manager** | Rol `member` de la organización. Crea proyectos (y es propietario de los que crea) y consulta la organización: usuarios, equipos y documentación. Ve todos los proyectos en modo lectura donde no tiene rol, y la búsqueda y el asistente trabajan sobre todos ellos. | Miembro |
| **Miembro** | Rol `contributor`, el más bajo. Ve su espacio de trabajo (Inicio y los proyectos en los que participa) y crea y edita tareas en ellos. Lee la documentación de la organización y usa la búsqueda y el asistente sobre ella y sobre sus proyectos. No crea proyectos ni ve usuarios ni equipos. Su rol en un proyecto queda limitado a «miembro de proyecto». | — |
| **Propietario del proyecto** | Rol de proyecto `admin`. Gestiona los datos y los miembros del proyecto y puede borrar tareas. | Miembro de proyecto |
| **Miembro de proyecto** | Rol de proyecto `member`. Crea y mueve tareas, comenta, registra horas, gestiona los documentos del proyecto y usa las ayudas de IA. | Visor de proyecto |
| **Visor de proyecto** | Rol de proyecto `viewer`. Consulta el proyecto sin modificarlo. | — |

Las relaciones de herencia se representan en el diagrama de casos de uso (apartado 3.3). En la interfaz los roles de organización se muestran como «Administrador», «Project Manager» y «Miembro», y el rol de proyecto `admin` como «Propietario».

### 3.2.1. Reglas de acceso relevantes

- Un proyecto de otra organización, o uno que el usuario no puede ver, devuelve «no encontrado» como si no existiera, para no revelar qué existe. Una organización a la que no se pertenece devuelve «prohibido», exista o no.
- El último administrador de una organización no puede dejarla sin administradores.
- Solo un superadministrador puede crear, editar o quitar cuentas de superadministrador; la promoción de una cuenta existente se hace por línea de comandos.
- Los permisos de la interfaz (qué botones y rutas se muestran) son una comodidad; las dos APIs vuelven a validar todos los permisos en cada petición.


## 3.3. Requisitos funcionales y casos de uso

Este apartado recoge los requisitos funcionales de Athena expresados como casos de uso. Describe qué hace y qué ve cada actor, no cómo lo resuelve el sistema internamente (eso se trata en el capítulo de diseño). Todo lo que se afirma aquí se ha contrastado con la interfaz (`apps/frontend/main-app/src`), con las reglas de autorización del frontend (`src/lib/permissions.ts`) y con los routers y esquemas de `domain-api` y `rag-api`.

### 3.3.1. Criterios y metodología de requisitos

Los requisitos funcionales se documentan con los criterios siguientes.

- **Un caso de uso es una meta del usuario que le aporta valor** («mover una tarea a Hecho», «proponer cómo resolver un bug»). No es una operación técnica («insertar fila», «validar token») ni un paso de una pantalla.
- **Se describe lo que el usuario hace y ve**, no la implementación. Las decisiones internas se explican en el diseño técnico.
- **Mantenimiento de entidades:** el alta, la baja, la modificación y el listado de una misma entidad se agrupan en un único caso de uso llamado «Gestionar…».
- **Ficha o caso breve:** solo los casos de uso complejos tienen ficha. Los demás se describen brevemente (apartado 3.3.3) o se remiten a la ficha de su grupo.
- **Ficha:** contiene actores, objetivo, precondiciones, postcondiciones, datos que introduce el usuario por pantalla, flujo principal y flujos alternativos. En la tabla de datos, la columna **Pantalla** remite a la captura de la aplicación (identificador **PANT-xx**, catalogado en el apartado 3.7) y la columna **N** numera los campos de esa pantalla en orden de aparición, de arriba abajo y de izquierda a derecha (por ejemplo, **PANT-05 (2)** es el segundo campo de la pantalla PANT-05). Cuando un campo es condicional (depende del tipo de elemento, del rol o del ámbito) y no se ve en la captura, conserva el número que le corresponde por posición. Una «—» indica un campo que pertenece a un menú, diálogo o sección sin captura propia.
- **Pantallas:** cada pantalla se identifica con un código PANT-xx que corresponde a una captura real de la aplicación (apartado 3.7). Algunas pantallas tienen variantes, con sufijo de letra (por ejemplo, PANT-41 a PANT-41d para las cuatro pestañas de Análisis). PANT-17 a PANT-20 (configuración del flujo de trabajo) y PANT-30 (informe de horas, sustituido por PANT-41, Análisis) ya no existen. Cuando el comportamiento descrito en una ficha va más allá de lo que muestra la captura (diálogos de confirmación, mensajes de error, estados vacíos), se describe en el texto de la ficha.
- **Incidencias:** cuando el comportamiento actual difiere de lo esperable, la ficha lo describe tal como funciona y remite al «Anexo de incidencias (apartado 9.5)» con su identificador (I-xx). No se copia el contenido de las incidencias.

> **Nota sobre el flujo de trabajo.** El antiguo caso de uso «Configurar el flujo de trabajo» (F-04, PANT-17 a PANT-20) ya no existe. El flujo de estados es **global y fijo** para todos los proyectos: cuatro estados definidos en código («Por hacer», «En curso», «En revisión», «Hecho») y todas las transiciones permitidas entre ellos. Nadie lo configura, y por eso no hay tablas de flujo de trabajo ni pantalla de configuración.

**Exclusiones.** Quedan fuera de los casos de uso los elementos siguientes.

| Elemento | Motivo |
|---|---|
| Configuración del flujo de trabajo por proyecto | Retirada: el flujo es global y fijo (nota anterior). |
| Edición de la organización por su propio administrador | La API lo permite (`PATCH /organizations/current`), pero la interfaz solo ofrece editar organizaciones al superadministrador, desde la gestión de organizaciones (UC-04). Ver el «Anexo de incidencias (apartado 9.5)» (I-03). |
| Promoción de una cuenta existente a superadministrador | Se hace por línea de comandos en el servidor (`apps/backend/domain-api/app/scripts/set_superadmin.py`). Desde la interfaz, un superadministrador solo puede crear cuentas nuevas con ese rol al añadir un usuario (UC-06). |
| Desactivación y borrado de cuentas de usuario | Ni la interfaz ni la API ofrecen desactivar ni borrar cuentas. El modelo tiene el indicador `disabled` (una cuenta desactivada no puede iniciar sesión) y la interfaz solo lo refleja: la etiqueta «Desactivado» y el recuento de desactivadas en Usuarios (UC-06). |
| Actividad reciente en Inicio | `GET /home/activity` existe en `domain-api`, pero la pantalla Inicio no la muestra (ver UC-11). |
| Procesos internos de indexación y sincronización | Los ejecuta un proceso en segundo plano (`python -m app.worker`). El usuario solo los gobierna desde Indexación (UC-28) y Configuración (UC-05). |
| Registro de cambios en el historial de una tarea | Es un efecto de otros casos de uso. Su consulta forma parte de UC-14. |
| Facturación, calendarios, notificaciones por correo, aplicación móvil, integraciones con repositorios o correo | Fuera del alcance del proyecto. |

### 3.3.2. Catálogo de casos de uso

#### Actores

Hay dos familias de roles independientes: los de organización (qué puede hacer cada persona en una organización) y los de proyecto (qué puede hacer en cada proyecto). El rol de organización condiciona el de proyecto: un administrador de organización (o un superadministrador) actúa como propietario en todos los proyectos de su organización, un Project Manager ve todos los proyectos como visor donde no tiene rol y un Miembro nunca llega a propietario aunque se le asigne ese rol.

| Actor | Hereda de | Descripción |
|---|---|---|
| Superadministrador | Administrador de organización | Cuenta con el indicador `is_superadmin`. Administra la plataforma (organizaciones y configuración de IA), puede hacer todo en cualquier organización, aunque no pertenezca a ella, y es el único que crea, edita o quita cuentas de superadministrador. |
| Administrador de organización | Project Manager | Rol `admin` de la organización. Gestiona usuarios, equipos y proyectos; escribe la documentación de la organización; administra la indexación. Es propietario en todos los proyectos de su organización. |
| Project Manager | Miembro | Rol `member` de la organización. Crea proyectos (y es propietario de los que crea), consulta usuarios y equipos y ve todos los proyectos de la organización, como visor donde no tiene rol. La búsqueda y el asistente trabajan sobre todos ellos. |
| Miembro | — | Rol `contributor`, el más bajo. Trabaja solo en los proyectos en los que participa (su rol en ellos queda limitado a «Miembro»). Lee la documentación de la organización y usa búsqueda y asistente sobre ella y sobre sus proyectos. No crea proyectos y no ve usuarios ni equipos. |
| Propietario del proyecto | Miembro de proyecto | Rol `admin` del proyecto. Edita el proyecto, gestiona sus miembros y elimina tareas. |
| Miembro de proyecto | Visor de proyecto | Rol `member` del proyecto. Trabaja en él: tareas, tablero, comentarios, horas, documentos y asistencias de IA. |
| Visor de proyecto | — | Rol `viewer` del proyecto. Consulta sin modificar. La interfaz lo muestra con la etiqueta «Lector» (selectores de rol y listas de miembros). |

Los casos de uso de cuenta (sesión, perfil, cambio de organización, Inicio) se aplican a todos los usuarios con sesión iniciada.

#### Tabla de casos de uso

| ID | Caso de uso | Actores | Pantallas | Tratamiento |
|---|---|---|---|---|
| UC-01 | Iniciar y cerrar sesión | Todos | PANT-01 | Breve |
| UC-02 | Gestionar mi perfil | Todos | PANT-02, PANT-03, PANT-51 | Ficha F-01 |
| UC-03 | Cambiar de organización | Todos con acceso a más de una organización | Selector de la barra lateral; PANT-48 | Breve |
| UC-04 | Gestionar organizaciones | Superadministrador | PANT-11, PANT-37, PANT-38, PANT-39 | Breve |
| UC-05 | Configurar la plataforma (clave de la API de Google e indexación automática) | Superadministrador | PANT-43 | Ficha F-12 |
| UC-06 | Gestionar miembros de la organización | Administrador (gestiona); Project Manager (consulta) | PANT-04 a PANT-08 | Ficha F-02, variante A |
| UC-07 | Gestionar equipos | Administrador (gestiona); Project Manager (consulta) | PANT-09, PANT-10, PANT-54 | Ficha F-02, variante B |
| UC-08 | Gestionar proyectos | Administrador (crea, edita, elimina); Project Manager (crea; edita los suyos); propietario (edita el suyo) | PANT-12, PANT-13 | Ficha F-03 |
| UC-09 | Gestionar miembros del proyecto | Propietario del proyecto | PANT-15, PANT-16 | Ficha F-02, variante C |
| UC-10 | Crear proyecto con planificación asistida por IA | Administrador; Project Manager | PANT-13, PANT-14, PANT-14b | Ficha F-04 |
| UC-11 | Consultar mi espacio de trabajo (Inicio) | Todos | PANT-40 | Breve |
| UC-12 | Gestionar tareas (épicas, tareas, bugs, subtareas) | Miembro de proyecto (propietario elimina) | PANT-21, PANT-24, PANT-25, PANT-26 | Ficha F-05 |
| UC-13 | Mover tareas en el tablero (incluye cerrar un bug con su resolución) | Miembro de proyecto | PANT-22, PANT-23 | Ficha F-06 |
| UC-14 | Consultar backlog, tablero y detalle de tarea | Visor de proyecto | PANT-21, PANT-22, PANT-25, PANT-26, PANT-50 | Breve |
| UC-15 | Gestionar comentarios | Visor (lee); miembro de proyecto (escribe) | PANT-52 (proyecto), PANT-53 (tarea) | Breve |
| UC-16 | Registrar y gestionar horas | Miembro de proyecto | PANT-29 | Ficha F-08 |
| UC-17 | Analizar el proyecto (horas, flujo, estimaciones, backlog) | Visor de proyecto | PANT-41, PANT-41b, PANT-41c, PANT-41d | Ficha F-15 |
| UC-18 | Sugerir estimación de una tarea | Miembro de proyecto | PANT-28 | Ficha F-05 (variante) |
| UC-19 | Revisar estimaciones de tareas cerradas | Visor de proyecto | PANT-44 | Ficha F-13 |
| UC-20 | Sugerir responsable de una tarea | Miembro de proyecto | PANT-47 | Ficha F-05 (variante) |
| UC-21 | Proponer resolución de un bug | Miembro de proyecto (el visor consulta y valora) | PANT-26, PANT-27 | Ficha F-07 |
| UC-22 | Consultar tareas y documentos relacionados | Visor de proyecto | PANT-45 | Breve |
| UC-23 | Consultar menciones entre tareas y comentarios | Visor de proyecto | PANT-46 | Breve |
| UC-24 | Gestionar documentos | Todos leen la documentación a la que acceden; administrador escribe la de la organización; miembro de proyecto escribe la del proyecto y de sus tareas | PANT-31 a PANT-33b | Ficha F-09 |
| UC-25 | Gestionar carpetas de documentos | Igual que UC-24 | PANT-31, PANT-34 | Ficha F-09 |
| UC-26 | Buscar semánticamente | Todos los miembros de la organización | PANT-35 | Ficha F-10 |
| UC-27 | Conversar con el asistente | Todos los miembros de la organización | PANT-36 | Ficha F-11 |
| UC-28 | Administrar la indexación | Administrador de organización | PANT-42 | Ficha F-14 |

La paleta de comandos (PANT-48), el aviso de acceso denegado (PANT-49) y el de elemento no encontrado (PANT-50) son transversales: la primera se describe en UC-03 y UC-14; las otras dos, en el apartado 3.3.5 y en UC-14.

En total son 28 casos de uso: 8 se describen como casos breves y los otros 20 se reparten en 15 fichas (F-01 a F-15), algunas de las cuales agrupan varios casos como variantes.

#### Diagrama de casos de uso

![Diagrama de casos de uso](casos-de-uso.png)

*Figura 2: Diagrama de casos de uso de Athena*

El diagrama agrupa los 28 casos de uso por áreas funcionales (plataforma, personas y equipos, proyectos, cuenta, IA, documentación, trabajo, equipo del proyecto y seguimiento). Cada caso de uso se asocia al actor de menor privilegio que puede ejecutarlo; los actores de mayor privilegio lo alcanzan por herencia (flecha con triángulo hueco): Superadministrador hereda de Administrador de organización, este de Project Manager y este de Miembro, en la familia de roles de organización; y Propietario del proyecto hereda de Miembro de proyecto y este de Visor de proyecto, en la de roles de proyecto. Ambas familias son independientes: la relación entre ellas (el administrador de la organización actúa como propietario en todos los proyectos, y el Project Manager como visor donde no tiene rol) se recoge en la descripción de los actores y en la matriz de permisos (apartado 3.3.5), no en el diagrama. Las asociaciones con matices (por ejemplo, en UC-06 y UC-07 el Project Manager consulta y el Administrador gestiona) se detallan en las fichas. Se dibujan además tres relaciones entre casos de uso: UC-10 (planificación asistida por IA) extiende UC-08 (Gestionar proyectos), porque amplía la creación de un proyecto; UC-18 (sugerir estimación) y UC-20 (sugerir responsable) extienden UC-12 (Gestionar tareas), porque son ayudas opcionales del formulario de tarea; y UC-13 (mover tareas en el tablero) incluye «Cerrar un bug con su resolución», paso que se ejecuta cuando el elemento movido es un bug que pasa a «Hecho» y que no tiene identificador propio en el catálogo.

### 3.3.3. Casos de uso breves

Se describen aquí los casos cuyo flujo es evidente y para los que una ficha no aportaría información.

**UC-01 Iniciar y cerrar sesión.** *Actores:* todos. *Pantalla:* PANT-01 (`/login`).
El usuario introduce su correo («nombre@empresa.com») y su contraseña (con un botón para mostrarla u ocultarla) y pulsa **Iniciar sesión**. El correo debe tener formato válido («Introduce un correo electrónico válido») y ninguno de los dos campos puede estar vacío («Introduce tu correo electrónico», «Introduce tu contraseña»). Con datos incorrectos la aplicación muestra «Correo electrónico o contraseña incorrectos.», vacía la contraseña y devuelve el foco a ese campo. Si el servidor no responde, avisa de que no está disponible. La sesión caduca a los 480 minutos (valor por defecto, sin renovación) y entonces la aplicación vuelve a la pantalla de acceso conservando la ruta a la que se iba. Si se abre sesión en otra pestaña, la aplicación la sigue. Se cierra con **Cerrar sesión** en el menú del usuario (pie de la barra lateral). Las cuentas desactivadas no pueden iniciar sesión; el mensaje que se muestra se recoge en el «Anexo de incidencias (apartado 9.5)» (I-02).

**UC-03 Cambiar de organización.** *Actores:* cualquier usuario con acceso a más de una organización (el superadministrador, a todas). *Pantallas:* selector del pie de la barra lateral y paleta de comandos (PANT-48).
En el pie de la barra lateral, el selector muestra la organización activa y, al abrirlo, la lista de organizaciones del usuario con su rol; la activa lleva la etiqueta «Activa». Al elegir otra, los proyectos, usuarios, equipos, documentos, el índice y el asistente pasan a ser los de esa organización (el asistente reinicia su conversación). También puede hacerse desde la paleta de comandos (PANT-48; se abre con Ctrl/Cmd+K o con el botón «Ir a…» de la barra lateral), en el grupo «Cambiar de organización». Los datos de una organización nunca son accesibles desde otra: toda petición lleva la organización activa y el servidor comprueba la pertenencia.

**UC-04 Gestionar organizaciones.** *Actor:* superadministrador. *Pantallas:* PANT-11 (listado, `/admin/organizations`), PANT-37 (crear), PANT-38 (editar) y PANT-39 (eliminar).
El superadministrador lista todas las organizaciones de la plataforma (buscar «por nombre o descripción» y ordenar por nombre o por número de usuarios), abre el detalle de una (nombre, descripción y fecha de creación), crea, edita y elimina. El listado muestra, por organización, su nombre, su descripción, el número de usuarios y la etiqueta «Activa» en la organización en uso; cada fila tiene un menú **···** con **Gestionar usuarios**, **Editar** y **Eliminar**. Los formularios son «Nueva organización» (botón **Nueva organización**) y «Editar organización». Al crear o editar define el **nombre** (obligatorio, hasta 255 caracteres, único) y una **descripción** opcional (hasta 255). Si el nombre ya existe: «Ya existe una organización con ese nombre.». Las organizaciones no tienen dominio. Confirmaciones: «Organización creada», «Organización actualizada» y «Organización eliminada». La eliminación solo es posible si la organización está vacía («Solo se pueden eliminar organizaciones vacías: quita antes a sus usuarios y elimina sus equipos»); en caso contrario el servidor responde con un conflicto. Una organización nueva no tiene miembros: el superadministrador la activa y añade a su primer administrador desde Usuarios (UC-06). Desde el menú de la fila o del detalle, la opción **Gestionar usuarios** activa esa organización y abre Usuarios.

**UC-11 Consultar mi espacio de trabajo (Inicio).** *Actores:* todos los miembros de la organización. *Pantalla:* PANT-40 (`/`).
Inicio resume el trabajo del usuario en la organización activa. El encabezado muestra «Hola de nuevo, {nombre}», la fecha y la organización. Debajo hay cuatro indicadores: **Tareas abiertas** (asignadas al usuario y sin terminar, con el número de proyectos), **En curso** (con su porcentaje sobre las abiertas), **Vencidas** (con la fecha límite pasada, y cuántas vencen próximamente) y **Horas esta semana** (con la comparación respecto de la semana anterior, desde el lunes). Después aparecen dos tarjetas: **Mis proyectos** (proyectos en los que participa, primero donde tiene más trabajo pendiente, con su progreso y un enlace «Ver todos») y **Mis tareas** (asignadas al usuario en todos sus proyectos, por fecha límite, con pestañas Pendientes, En curso y Por hacer y el botón «Ver más» hasta 100). Sin organización seleccionada se muestra «Ninguna organización seleccionada». Si una tarjeta no carga, ofrece reintentar. Los datos proceden de `GET /home/summary`, `/home/tasks` y `/home/projects` de `domain-api`, que usa el día en la zona horaria del navegador. El endpoint `GET /home/activity` (comentarios e historial recientes) existe pero la pantalla no lo usa.

**UC-14 Consultar backlog, tablero y detalle de tarea.** *Actores:* cualquier rol de proyecto (el Project Manager, solo lectura en los proyectos donde no tiene rol). *Pantallas:* PANT-21 (backlog, `/projects/$projectId`), PANT-22 (tablero), PANT-25 (detalle de tarea, `/projects/$projectId/tasks/$taskNumber`), PANT-26 (detalle de bug) y PANT-50 (proyecto no encontrado).
La cabecera del proyecto muestra su clave, su nombre, su descripción, el rol del usuario («Tu rol») y la fecha de creación, y se organiza en pestañas, cada una con su contador: Backlog, Tablero, Miembros, Comentarios, Documentos y Estimaciones. El **backlog** es una tabla jerárquica: las épicas se expanden para mostrar sus tareas y bugs (hasta 100 por épica), y la búsqueda o los filtros la convierten en una lista plana. Permite buscar por título o por número («12», «#12» o «ATH-12») en «Buscar por título o número…», filtrar por responsable («Cualquier responsable», «Asignadas a mí», «Sin asignar»), por estado («Cualquier estado», «Sin terminar» o uno concreto) y ordenar por columna; el menú **Columnas** elige las columnas opcionales (Tipo, Progreso, Estado, Prioridad, Responsable, Fecha límite, Estimado y Registrado; la clave y el título siempre se muestran). El botón **Nuevo** crea una tarea, un bug o una épica (F-05), y cada épica tiene un botón **+** para crear una tarea dentro de ella. Los filtros viven en la dirección, de modo que se conservan al recargar y se pueden compartir. El **tablero** muestra tareas y bugs (no épicas ni subtareas) en cuatro columnas, una por estado (cada una con su contador y un botón **+**), con la búsqueda y los filtros por responsable y por épica («Todas las épicas»; no hay filtro de estado, porque las columnas ya lo son); cada columna carga hasta 100 tarjetas, y el botón **Nueva tarea** de la cabecera crea una nueva. El **detalle** muestra tipo, identificador, épica, descripción, estado, prioridad, responsable, fecha límite, estimación (con la revisión de UC-19) y, en los bugs, la severidad y los datos del bug (pasos para reproducir, entorno, versión afectada, resolución, versión corregida y, si existe, causa raíz y solución; «Sin documentar» si no se anotó). Sus pestañas, con contador, son: Subtareas (o «Tareas y bugs» en una épica, con su progreso), Actividad (comentarios e historial de cambios), Horas, Documentos, Sugerencias (solo bugs), Relacionados y Menciones. Un menú **···** («Más acciones») ofrece Editar y Eliminar a quien tiene permiso (F-05). La paleta de comandos (Ctrl/Cmd+K) permite saltar directamente a una tarea escribiendo su código («ATH-12») o parte del título. Si el proyecto no existe, se ha eliminado, es de otra organización o el usuario no participa en él, se muestra «Proyecto no encontrado» (PANT-50) con un botón **Volver a proyectos**.

**UC-15 Gestionar comentarios.** *Actores:* el visor lee; el miembro de proyecto escribe. *Pantallas:* pestaña **Comentarios** del proyecto (PANT-52) y pestaña **Actividad** del detalle de tarea (PANT-53).
La pestaña de comentarios del proyecto es la «conversación general del proyecto» (para hablar de una tarea concreta se usa la pestaña Actividad de la tarea). El usuario escribe un comentario en el cuadro «Escribe un comentario…» (texto plano, de 1 a 10 000 caracteres; Ctrl/Cmd+Enter lo envía) y confirma con **Comentar**. Cada comentario tiene un menú **···** («Acciones del comentario»): el usuario puede editar sus propios comentarios (aparece «editado») y eliminar los suyos; el propietario del proyecto puede eliminar los de cualquiera («¿Eliminar este comentario?», «Comentario eliminado»). Solo el autor edita: el servidor responde 403 si otro lo intenta. En la actividad de una tarea se alternan comentarios e historial (cambios de estado, responsable, fechas, etc.) con un selector «Todo», «Comentarios» e «Historial», y se cargan los anteriores con «Ver anteriores». Los comentarios se indexan para la búsqueda y el asistente (UC-26, UC-27) y alimentan las menciones (UC-23).

**UC-22 Consultar tareas y documentos relacionados.** *Actores:* cualquier rol de proyecto. *Pantalla:* pestaña **Relacionados** del detalle de tarea (PANT-45).
La pestaña muestra, a partir del texto ya indexado de la tarea y sin usar ningún modelo de lenguaje, dos columnas: **Tareas parecidas** (hasta 5, con su proyecto y una barra de similitud; se abren en otra pestaña) y **Documentos** (hasta 3, con su origen —organización, proyecto o tarea— y similitud). Solo se incluyen elementos que el usuario puede ver y solo con una similitud mínima de 0,65 (valores por defecto de `rag-api`). Los comentarios no se incluyen. Si la tarea aún no está indexada, la pestaña explica que se buscará lo parecido «cuando la tarea se haya indexado, un minuto después de guardarla»; si no hay nada, indica «No hay tareas ni documentos parecidos». El contador de la pestaña suma ambos grupos. Es solo lectura.

**UC-23 Consultar menciones entre tareas y comentarios.** *Actores:* cualquier rol de proyecto. *Pantalla:* pestaña **Menciones** del detalle de tarea (PANT-46).
La pestaña lista las tareas (y los comentarios de tareas) cuyo texto nombra a esta por su código, por ejemplo «ATH-12». La coincidencia es exacta (ATH-12 no coincide con ATH-123) y se calcula sobre el texto indexado, sin modelo de lenguaje. Cada mención muestra el código y el título de la tarea que la contiene, un extracto con unos 80 caracteres a cada lado de la mención y su proyecto. Se devuelven como máximo 20 tareas, solo de proyectos visibles para el usuario. Sin resultados: «Ninguna tarea ni comentario menciona esta tarea.». Es solo lectura.

### 3.3.4. Fichas de casos de uso

#### 3.3.4.1. F-01 Gestionar mi perfil

**Caso de uso:** UC-02 · **Actores:** todos los usuarios con sesión iniciada.

**Objetivo:** mantener al día el nombre, el correo de acceso y la contraseña, y consultar las organizaciones a las que se pertenece.

**Precondiciones**
- El usuario tiene la sesión iniciada.

**Postcondiciones**
- Los datos modificados quedan guardados. El nuevo correo y la nueva contraseña se usan en el siguiente inicio de sesión.
- El nombre se guarda en la cuenta, por lo que lo ven todas las organizaciones del usuario.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-02 | 1 | Nombre completo | No | Hasta 255 caracteres («Máximo 255 caracteres»). Si se deja vacío, se muestra el correo («Si lo dejas vacío se mostrará tu correo.»). |
| PANT-03 | 1 | Correo electrónico | Sí | Formato válido («Introduce el correo electrónico», «Introduce un correo electrónico válido»). Hasta 255 caracteres. |
| PANT-03 | 2 | Contraseña actual (para el correo) | Sí | Debe ser la de la cuenta («Introduce tu contraseña actual»). |
| PANT-03 | 3 | Contraseña actual (para la contraseña) | Sí | Debe ser la de la cuenta. |
| PANT-03 | 4 | Nueva contraseña | Sí | De 8 a 128 caracteres («Mínimo 8 caracteres», «Máximo 128 caracteres»). Distinta de la actual. |
| PANT-03 | 5 | Repite la nueva contraseña | Sí | Debe coincidir con el campo 4. |

La página tiene tres pestañas: **Datos personales** (PANT-02), **Acceso y seguridad** (PANT-03, con las tarjetas «Correo electrónico» y «Contraseña») y **Organizaciones** (PANT-51: «Tus organizaciones», lista de solo lectura con el rol del usuario en cada una y la etiqueta «Activa» en la actual; para el superadministrador aclara que puede acceder a todas). La cabecera de la página muestra el nombre, el correo y la fecha de creación de la cuenta, y la pestaña Organizaciones indica cuántas son.

**Flujo principal: datos personales**
1. El usuario abre **Mi perfil** desde el menú del usuario y modifica su nombre (1).
2. Pulsa **Guardar**. La aplicación confirma «Datos actualizados».

**Flujo principal: correo**
1. En **Acceso y seguridad**, el usuario introduce el nuevo correo (1) y su contraseña actual (2).
2. Pulsa **Cambiar correo**. La aplicación confirma «Correo actualizado» e indica «A partir de ahora inicia sesión con {correo}».

**Flujo principal: contraseña**
1. En la tarjeta **Contraseña**, introduce la actual (3), la nueva (4) y la repetición (5).
2. Pulsa **Cambiar contraseña**. La aplicación confirma «Contraseña cambiada» («Úsala la próxima vez que inicies sesión») y limpia el formulario.

**Flujos alternativos**
- **A1. Sin cambios en el nombre:** el botón **Guardar** está desactivado hasta que el formulario cambia.
- **A2. Nombre vacío:** se guarda sin nombre y la aplicación muestra el correo en su lugar.
- **A3. Mismo correo:** «Es tu correo actual»; no se realiza ningún cambio.
- **A4. Contraseña actual incorrecta:** «La contraseña no es correcta», junto al campo correspondiente.
- **A5. Correo en uso:** «Ese correo ya lo usa otra cuenta», junto al campo del correo.
- **A6. Nueva contraseña igual a la actual:** «Debe ser distinta de la actual», junto al campo 4.
- **A7. Repetición distinta:** «Las contraseñas no coinciden», junto al campo 5.

---

#### 3.3.4.2. F-02 Gestionar miembros de la organización, equipos y miembros del proyecto

**Casos de uso:** UC-06 (miembros de la organización), UC-07 (equipos) y UC-09 (miembros del proyecto). Los tres comparten la misma forma de trabajo: buscar, asignar y quitar.

**Actores:** administrador de organización (gestiona miembros y equipos); Project Manager (consulta usuarios y equipos); propietario del proyecto (gestiona los miembros de su proyecto). El rol «Miembro» no ve Usuarios ni Equipos.

**Objetivo:** dar acceso a la organización o al proyecto a las personas adecuadas, con el rol correcto, y retirarlo cuando ya no proceda.

**Precondiciones**
- El usuario es administrador de la organización (UC-06 y UC-07) o propietario del proyecto (UC-09). El administrador de la organización también gestiona cualquier proyecto.

**Postcondiciones**
- La persona aparece en la lista correspondiente con su rol.
- Al quitarla, deja de tener acceso a ese ámbito, pero su cuenta sigue existiendo.

##### Variante A: miembros de la organización (UC-06)

La página Usuarios (PANT-04, `/members`) muestra dos indicadores (usuarios, con las altas recientes y el recuento de activos y desactivados, y administradores, con el número de Project Managers), el cuadro «Buscar por nombre o correo…», el botón **Añadir usuario** y una tabla paginada ordenable por Usuario, Rol y Alta, con un menú **···** por fila. Una cuenta desactivada lleva la etiqueta «Desactivado» (la interfaz no permite desactivar cuentas; ver exclusiones). El detalle de un usuario (PANT-07, `/members/$userId`) muestra su rol, su fecha de alta y la pestaña Equipos con los equipos a los que pertenece.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-05 | 1 | Correo electrónico | Sí | Formato válido, hasta 255 caracteres. |
| PANT-05 | 2 | Rol | Sí | Administrador, Project Manager o Miembro. Por defecto, Project Manager. |
| PANT-06 | 1 | Correo electrónico | Sí | Igual que en PANT-05. |
| PANT-06 | 2 | Rol | Sí | Igual que en PANT-05. |
| PANT-06 | 3 | Nombre completo | No | Hasta 255 caracteres. |
| PANT-06 | 4 | Superadministrador | No | Interruptor. Solo lo ve y lo usa un superadministrador, y solo al crear una cuenta nueva; no aparece en la captura, que corresponde a un administrador. |
| PANT-06 | 5 | Contraseña inicial | Sí | De 8 a 128 caracteres («La contraseña debe tener entre 8 y 128 caracteres»). |

**Flujo principal: añadir un usuario con cuenta existente**
1. El administrador abre **Usuarios** y pulsa **Añadir usuario** (PANT-04).
2. Introduce el correo (PANT-05 (1)) y elige el rol (PANT-05 (2)). La aplicación describe cada rol bajo el selector.
3. Pulsa **Añadir**. La aplicación confirma «Usuario añadido».

**Flujo principal: añadir un usuario sin cuenta**
1. Como en el flujo anterior, pero el correo no corresponde a ninguna cuenta. La aplicación no lo trata como error: muestra «No existe ninguna cuenta con ese correo» («Indica su nombre y una contraseña inicial para crearla. Compártela con esa persona por un canal seguro.») y los campos **Nombre completo** y **Contraseña inicial** (PANT-06 (3) y (5)), además del interruptor **Superadministrador** (4) si quien actúa es un superadministrador.
2. El administrador completa los campos y pulsa **Crear cuenta y añadir** (el botón **Añadir** cambia de nombre). La aplicación confirma «Cuenta creada y añadida» e indica su rol.

**Flujo principal: editar, cambiar de rol o quitar a un miembro**
1. En el menú **···** de un usuario (lista o detalle, PANT-07), el administrador elige **Editar** (nombre y rol; el correo solo se muestra) o **Hacer administrador** / **Hacer Project Manager**, que alterna entre ambos roles. El rol «Miembro» se asigna desde **Editar**.
2. Para quitarlo elige **Quitar de la organización** y confirma con **Quitar** en PANT-08 («¿Quitar a {nombre}?»: perderá el acceso a la organización y saldrá de todos sus equipos; su cuenta no se elimina). La aplicación confirma «Usuario quitado».

**Flujos alternativos**
- **A1. La persona ya pertenece a la organización:** «Esa persona ya pertenece a la organización.».
- **A2. Último administrador:** la aplicación no lo impide de antemano y el servidor lo rechaza con «La organización debe tener al menos un administrador.». Solo un superadministrador puede dejar la organización sin administrador. Ver el «Anexo de incidencias (apartado 9.5)» (I-01).
- **A3. Salir de la organización:** si el usuario se quita a sí mismo, el diálogo es «¿Salir de la organización?» («Perderás el acceso a {organización} y a sus equipos. Solo un administrador podrá volver a añadirte.»), con el botón **Salir**, y la aplicación confirma «Has salido de la organización».
- **A4. Cuentas de superadministrador:** un administrador de organización no puede crearlas, editarlas ni quitarlas («Solo un superadministrador puede editar a un superadministrador.»); sus acciones no se ofrecen en la fila.
- **A5. Cambio de nombre:** el nombre pertenece a la cuenta, así que también cambia en las demás organizaciones de la persona. El correo y la contraseña solo los cambia su titular (F-01).

##### Variante B: equipos (UC-07)

La página Equipos (PANT-54, `/teams`) muestra cuatro indicadores (equipos, tamaño medio, usuarios con equipo y usuarios sin equipo), el cuadro «Buscar por nombre o descripción…», el botón **Nuevo equipo** y una tabla ordenable por Equipo, Miembros y Creado, con un menú **···** por fila. El detalle de un equipo (PANT-10, `/teams/$teamId`) muestra su descripción, el número de miembros, la fecha de creación y la pestaña Miembros.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-09 | 1 | Nombre | Sí | De 1 a 100 caracteres («Introduce un nombre», «Máximo 100 caracteres»). Único en la organización. |
| PANT-09 | 2 | Descripción | No | Hasta 500 caracteres. |
| PANT-10 | 1 | Buscar usuarios (panel «Añadir miembros a {equipo}», abierto desde PANT-10) | No | Busca entre los usuarios de la organización por nombre o correo para añadirlos al equipo. |

**Flujo principal**
1. El administrador abre **Equipos** (PANT-54) y pulsa **Nuevo equipo** (PANT-09). Introduce nombre (1) y descripción (2) y pulsa **Crear**. La aplicación confirma «Equipo creado».
2. En el detalle del equipo (PANT-10), pulsa **Añadir miembros**, busca personas (1) y pulsa **Añadir** junto a cada una; el botón **Hecho** cierra el panel.
3. Para quitar a una persona, pulsa el icono de su fila y confirma «¿Quitar a {nombre} del equipo?» («Seguirá perteneciendo a la organización y a sus otros equipos»); la aplicación confirma «Miembro quitado».
4. Para editar o eliminar el equipo, usa el menú **···** («Más acciones») de la cabecera del detalle o el de su fila en el listado. Al eliminar, confirma «¿Eliminar {equipo}?» (sus miembros «saldrán del equipo, pero seguirán en la organización»); la aplicación confirma «Equipo eliminado».

**Flujos alternativos**
- **A6. Nombre repetido:** «Ya existe un equipo con ese nombre en la organización.».
- **A7. Persona ya en el equipo:** «Esa persona ya pertenece al equipo.».
- Los equipos no tienen roles: todos sus miembros son iguales. Un Project Manager consulta equipos y miembros pero no los modifica.

##### Variante C: miembros del proyecto (UC-09)

La pestaña **Miembros** del proyecto (PANT-15) lista, para cada miembro, su persona, su rol (Propietario, Miembro o Lector, que son las etiquetas que muestra la interfaz para los roles `admin`, `member` y `viewer`) y sus equipos, con un menú **···** por fila y el botón **Añadir miembros**.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-16 | 1 | Añadir como | Sí | Propietario, Miembro o Lector. Por defecto, Miembro. |
| PANT-16 | 2 | Buscar usuarios | No | Busca entre los usuarios de la organización por nombre o correo (se muestran 8 resultados). |

**Flujo principal**
1. El propietario del proyecto abre **Miembros** (PANT-15) y pulsa **Añadir miembros**.
2. En el panel «Añadir miembros a {proyecto}» (PANT-16), elige el rol (1), busca a la persona (2) y pulsa **Añadir** junto a ella; el botón **Hecho** cierra el panel. Quien ya participa aparece con su rol en lugar del botón.
3. Para cambiar un rol, usa el menú **···** de la fila, **Rol en el proyecto** (Propietario, Miembro, Lector). La aplicación confirma «Rol actualizado».
4. Para quitar a un miembro, elige **Quitar del proyecto** y confirma con **Quitar** «¿Quitar a {nombre} del proyecto?» («Sus tareas del proyecto quedarán sin asignar»).

**Flujos alternativos**
- **A8. Persona ya en el proyecto:** «Esa persona ya participa en el proyecto.». Solo se puede añadir a personas que ya son miembros de la organización.
- **A9. Salir del proyecto:** un propietario puede quitarse a sí mismo («¿Salir del proyecto?», «Dejarás de ver el proyecto…» o, si es administrador de la organización, «Seguirás pudiendo gestionarlo»).
- **A10. Miembro o visor sin permisos de gestión:** no ve la columna de acciones y no puede salir por sí mismo. Ver el «Anexo de incidencias (apartado 9.5)» (I-06).
- **A11. Rol «Miembro» de la organización:** aunque se le asigne Propietario en un proyecto, actúa como miembro de proyecto (el servidor limita su rol).

---

#### 3.3.4.3. F-03 Gestionar proyectos

**Caso de uso:** UC-08 · **Actores:** administrador de organización (crea, edita y elimina cualquier proyecto); Project Manager (crea proyectos y edita los suyos); propietario del proyecto (edita el suyo).

**Objetivo:** crear, actualizar y eliminar proyectos dentro de la organización.

**Precondiciones**
- Para crear: rol de Project Manager o superior en la organización.
- Para editar: ser propietario del proyecto o administrador de la organización.
- Para eliminar: ser administrador de la organización.

**Postcondiciones**
- El proyecto aparece en la lista con su clave, nombre y descripción. Quien lo crea queda como propietario (salvo un superadministrador ajeno a la organización).
- Al eliminarlo se borran sus épicas, tareas y subtareas. Sus miembros siguen en la organización.

La página Proyectos (PANT-12, `/projects`) lista, con el cuadro «Buscar por nombre, clave o descripción…» y el botón **Nuevo proyecto**, los proyectos en una tabla paginada con las columnas Clave, Proyecto (nombre y descripción), Tu rol y Miembros, y un menú **···** por fila. En «Tu rol» aparece Propietario, Miembro o Lector y, cuando el usuario no tiene rol propio en el proyecto y accede por su rol de organización, «Vía organización». El administrador y el Project Manager ven todos los proyectos de la organización; el rol Miembro, solo aquellos en los que participa («Aún no participas en ningún proyecto»).

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-13 | 1 | Nombre | Sí | De 1 a 100 caracteres («Introduce un nombre», «Máximo 100 caracteres»). Único en la organización. La clave se sugiere a partir del nombre mientras no se escriba otra. |
| PANT-13 | 2 | Clave | Sí | De 2 a 10 caracteres, empieza por una letra y solo contiene letras y números («Debe empezar por una letra», «Mínimo 2 caracteres», «Solo letras y números»). Se guarda en mayúsculas y sin acentos. No se puede cambiar después. |
| PANT-13 | 3 | Descripción | No | Hasta 2000 caracteres («Máximo 2000 caracteres»). |

**Flujo principal: crear un proyecto**
1. El administrador o el Project Manager abre **Proyectos** y pulsa **Nuevo proyecto** (PANT-13).
2. Introduce nombre (1), clave (2) y descripción (3). Bajo la clave, la aplicación indica cómo se numerarán las tareas («Las tareas se numerarán PDAD-1, PDAD-2… No se podrá cambiar.»).
3. Pulsa **Crear** (los botones del panel son **Cancelar**, **Proponer planificación** y **Crear**). La aplicación confirma «Proyecto creado» («Ya puedes añadir miembros a {nombre}») y abre el proyecto.

**Flujo principal: editar un proyecto**
1. El propietario abre **Editar** desde el menú **···** del proyecto (en la lista o junto al nombre en la cabecera) y cambia el nombre (1) o la descripción (3).
2. La clave aparece deshabilitada («No se puede cambiar: identifica las tareas del proyecto»).
3. Pulsa **Guardar**. La aplicación confirma «Proyecto actualizado».

**Flujo principal: eliminar un proyecto**
1. El administrador de la organización elige **Eliminar** (en la lista o en la cabecera del proyecto).
2. La aplicación pide confirmación («¿Eliminar {nombre}?»), avisa de que se eliminan épicas, tareas y subtareas, y de que los miembros siguen en la organización.
3. Confirma. La aplicación muestra «Proyecto eliminado».

**Flujos alternativos**
- **A1. Clave repetida:** «Ya hay un proyecto con esa clave», junto al campo 2.
- **A2. Nombre repetido:** «Ya hay un proyecto con ese nombre», junto al campo 1.
- **A3. Propietario que intenta eliminar:** la opción no se ofrece en el menú y el servidor lo rechazaría: solo el administrador de la organización elimina proyectos.
- **A4. Planificación asistida:** si la descripción tiene al menos 50 caracteres, el botón **Proponer planificación** del mismo panel se activa (F-04); el pie de la descripción lo recuerda («Con al menos 50 caracteres puedes pedir una planificación en épicas y tareas basada en proyectos parecidos.»).

---

#### 3.3.4.4. F-04 Crear proyecto con planificación asistida por IA

**Caso de uso:** UC-10 · **Actores:** administrador de organización y Project Manager.

**Objetivo:** crear un proyecto partiendo de una planificación propuesta por IA a partir de proyectos parecidos de la organización, revisada y ajustada por el usuario antes de crear nada.

**Precondiciones**
- El usuario puede crear proyectos (Project Manager o superior).
- La descripción del proyecto tiene al menos 50 caracteres para pedir la planificación.
- La clave de la API de Google está configurada (F-12). Para que la propuesta tenga referencias, otros proyectos de la organización deben estar indexados (F-14); si no, se propone solo a partir de la descripción (A6).

**Postcondiciones**
- Si el usuario confirma, se crea el proyecto con las épicas y tareas revisadas; las estimaciones pasan a las tareas. El usuario queda como propietario.
- Si descarta la propuesta, no se crea nada. Si pulsa **Crear solo el proyecto**, se crea sin épicas ni tareas.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-13 | 1 | Nombre | Sí | De 1 a 100 caracteres. |
| PANT-13 | 2 | Clave | Sí | De 2 a 10 caracteres, empieza por letra. |
| PANT-13 | 3 | Descripción | Sí, para planificar | Entre 50 y 2000 caracteres para **Proponer planificación**. Bajo 50, el botón está desactivado (al pasar el ratón: «Escribe una descripción de al menos 50 caracteres»). |
| PANT-14 | 1 a 3 | Nombre, clave y descripción del proyecto (pestaña Proyecto) | Nombre y clave, sí; descripción, no | Mismas reglas que PANT-13. |
| PANT-14 | 4 | Título de la épica (pestaña Planificación) | Sí | Hasta 255 caracteres. |
| PANT-14 | 5 | Descripción de la épica | No | Hasta 20 000 caracteres. |
| PANT-14 | 6 | Título de la tarea | Sí | Hasta 255 caracteres. |
| PANT-14 | 7 | Estimación de la tarea | No | Formato como 8h, 1h 30m o 90m («Escribe una duración como 8h, 1h 30m o 90m»); «Sin estimar» si se deja vacía. La estimación de cada épica es la suma de las de sus tareas y no se edita. |
| PANT-14 | 8 | Descripción de la tarea | No | Hasta 20 000 caracteres. |
| PANT-14 | 9 | Épica de la tarea | No | Una de las épicas propuestas; se cambia con **Mover a {épica}** en el menú **···** de la tarea. |

**Flujo principal**
1. En **Nuevo proyecto** (PANT-13), introduce nombre (1), clave (2) y descripción (3) y pulsa **Proponer planificación**. La aplicación abre la revisión («Planificación del nuevo proyecto», PANT-14, `/projects/plan/$draftId`).
2. Mientras se genera, muestra el progreso: «Buscando proyectos parecidos», «Analizando sus tareas», «Proponiendo la planificación» y «Calculando estimaciones» (y «En cola, empezará en unos segundos…» si aún no ha empezado). El usuario puede salir: las propuestas sin terminar aparecen como aviso en el panel de nuevo proyecto («Tienes una propuesta de planificación sin terminar») para retomarlas.
3. La revisión tiene tres pestañas, cada una con su contador. **Proyecto**: nombre, clave y descripción (1 a 3). **Planificación** (PANT-14): épicas y tareas editables (4 a 9), con el total de épicas, tareas y tiempo estimado; se puede añadir una épica con **Añadir épica**, añadir una tarea a una épica (menú **···** de la épica, «Nueva tarea en esta épica»), mover una tarea a otra épica y quitar épicas («Quitar la épica y sus tareas») o tareas («Quitar la tarea»). **Basada en** (PANT-14b): los proyectos de referencia con su similitud, número de tareas y horas reales (y estimadas). Bajo cada tarea se explica su estimación («Sugerida 8h (entre 6h y 10h) por…» con las tareas parecidas) o que no hay estimación por falta de tareas parecidas terminadas.
4. Elige **Crear proyecto con esta planificación** en el menú **Más acciones** (**···** junto al título de la revisión), que también contiene **Crear solo el proyecto** y **Descartar**. La aplicación confirma «Proyecto creado» con el número de épicas y tareas y abre el proyecto.

**Flujos alternativos**
- **A1. Descartar:** **Descartar** elimina la propuesta y vuelve a Proyectos; no se crea nada.
- **A2. Crear sin planificación:** **Crear solo el proyecto** crea el proyecto y descarta la propuesta.
- **A3. La IA no está disponible o falla:** la revisión se abre con un plan vacío y el aviso «No se pudo proponer una planificación. Puedes crear el proyecto sin planificación.»; en el panel de nuevo proyecto, «No se pudo proponer una planificación… Puedes crear el proyecto igualmente.».
- **A4. Demasiadas propuestas:** «Has pedido demasiadas propuestas en la última hora. Inténtalo más tarde.» (10 por hora y usuario, valor por defecto de `rag-api`).
- **A5. Nombre o clave repetidos:** «Ya hay un proyecto con ese nombre / esa clave» junto al campo en PANT-14.
- **A6. Sin proyectos parecidos:** «Sin proyectos de referencia»: la planificación se propone solo desde la descripción y las tareas no llevan estimación.
- **A7. Datos incompletos:** con un título vacío, una estimación no válida o una clave incorrecta, **Crear proyecto con esta planificación** queda desactivado.
- **A8. Propuesta ya aplicada o descartada:** al abrir su dirección, la aplicación lo indica y, si se aplicó, enlaza al proyecto.

**Notas.** La propuesta se limita por defecto a 10 épicas y 60 tareas; la creación admite hasta 20 épicas y 150 tareas. Las referencias son solo proyectos que el usuario puede ver. La planificación no incluye miembros: se añaden después (F-02). El flujo de estados es el fijo de la aplicación.

---

#### 3.3.4.5. F-05 Gestionar tareas, con sugerencia de estimación y de responsable

**Casos de uso:** UC-12 (gestionar tareas), UC-18 (sugerir estimación) y UC-20 (sugerir responsable) · **Actores:** miembro de proyecto y propietario del proyecto. El visor solo consulta (UC-14).

**Objetivo:** registrar el trabajo del proyecto como épicas, tareas, bugs y subtareas, con sus datos, y mantenerlo actualizado, con ayuda opcional de la IA para estimar y para asignar.

**Precondiciones**
- El usuario es miembro (o propietario) del proyecto, o administrador de la organización.
- Para asignar una tarea, el responsable debe ser miembro del proyecto.
- Para eliminar, el usuario debe ser propietario del proyecto (el miembro puede crear y editar, no eliminar).

**Postcondiciones**
- La tarea aparece en el backlog, en el tablero (si es tarea o bug) y en la épica a la que pertenece. Los cambios quedan en el historial de la tarea.
- Al eliminar una tarea se eliminan sus subtareas y se pierden sus horas. Al eliminar una épica, sus tareas y bugs se conservan, fuera de cualquier épica.

**Datos que introduce el usuario (crear o editar)**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-24 | 1 | Tipo | Sí | Tarea, Bug o Épica. Por defecto, Tarea. Solo se elige al crear: al editar el campo no se muestra. El título del panel es «Nueva tarea», «Nuevo bug» o «Nueva épica» al crear y «Editar» al editar. |
| PANT-24 | 2 | Título | Sí | De 1 a 255 caracteres («Introduce un título»). |
| PANT-24 | 3 | Descripción | No | Hasta 20 000 caracteres. |
| PANT-24 | 4 | Severidad (solo bug; sección «Datos del bug») | Sí | Bloqueante, Crítica, Mayor, Menor o Trivial. Por defecto, Mayor. |
| PANT-24 | 5 | Pasos para reproducir (solo bug) | No | Hasta 20 000 caracteres. |
| PANT-24 | 6 | Entorno (solo bug) | No | Hasta 255 caracteres. |
| PANT-24 | 7 | Versión afectada (solo bug) | No | Hasta 50 caracteres. |
| PANT-24 | 8 | Estado (sección «Detalles») | No | Uno de los cuatro estados fijos. Por defecto, «Por hacer». |
| PANT-24 | 9 | Prioridad | Sí | Urgente, Alta, Media o Baja. Por defecto, Media. |
| PANT-24 | 10 | Responsable | No | Miembro del proyecto o «Sin asignar». Junto al campo está el botón **Sugerir** (UC-20, PANT-47). |
| PANT-24 | 11 | Fecha límite | No | Una fecha, o sin fecha. |
| PANT-24 | 12 | Estimación (sección «Planificación») | No | Duración como 8h, 1h 30m, 1.5h, 90m o 1:30; un número solo se interpreta como horas («Escribe una duración como 8h o 1h 30m»). Solo tareas y bugs. El servidor admite hasta 600 000 minutos. Junto al campo está el botón **Sugerir** (UC-18, PANT-28). |
| PANT-24 | 13 | Épica | No | Una de las épicas del proyecto. Solo tareas y bugs. |
| PANT-24 | — | Resolución, versión corregida, causa raíz y solución aplicada (solo al editar un bug; sección «Resolución», entre la fecha límite y la estimación) | No | Resolución y versión corregida hasta 50 caracteres; causa raíz y solución aplicada, hasta 10 000; ver F-06. |
| PANT-25 | 1 | Nueva subtarea («Añadir subtarea y pulsar Enter») | No | Solo título, hasta 255 caracteres. Se añade con Intro desde la pestaña Subtareas de una tarea o un bug. |

**Flujo principal: crear una tarea**
1. En el backlog (PANT-21), el usuario pulsa **Nuevo** y elige **Tarea**, **Bug** o **Épica**. También puede usar el botón **Nueva tarea** del tablero (PANT-22) o el **+** de una de sus columnas (que fija el estado), el **+** de una épica en el backlog o el botón **Nueva tarea** de la pestaña «Tareas y bugs» de una épica. Se abre el formulario (PANT-24).
2. Elige el tipo (1), escribe el título (2) y, si quiere, la descripción (3). En un bug completa severidad (4) y los datos del bug: pasos para reproducir, entorno y versión afectada (5 a 7).
3. Completa estado (8), prioridad (9), responsable (10), fecha límite (11), estimación (12) y épica (13) si procede.
4. Pulsa **Crear** (o **Crear y añadir otra**, que deja el panel abierto y en blanco). La aplicación confirma «Tarea creada», «Bug creado» o «Épica creada».

**Flujo principal: editar una tarea**
1. En el detalle (PANT-25 o PANT-26), el usuario abre el menú **···** («Más acciones») y elige **Editar**. Se abre el mismo formulario con el tipo fijo. El detalle es de solo lectura: no se edita en línea.
2. Modifica los campos y pulsa **Guardar**. La aplicación confirma «Cambios guardados» y registra cada cambio en el historial.
3. El estado también se cambia desde el selector de la fila del backlog o desde el tablero (F-06).

**Flujo principal: eliminar una tarea**
1. El propietario del proyecto abre el menú **···** («Más acciones») y elige **Eliminar**.
2. La aplicación muestra «¿Eliminar {identificador}?» con el número de subtareas y de horas que se perderán (o, en una épica, que sus tareas se conservan).
3. Confirma. La aplicación muestra «Tarea eliminada» («Bug eliminado», «Épica eliminada») y vuelve a la épica o al backlog.

**Flujo principal: subtarea rápida**
1. En la pestaña **Subtareas** de una tarea o bug, el usuario escribe el título («Añadir subtarea y pulsar Enter») y pulsa Intro. No se piden más datos. Una subtarea no tiene estimación ni subtareas propias.

**Flujo principal: sugerir estimación (UC-18)**
1. Al crear o editar una tarea o un bug con título, el usuario pulsa **Sugerir** junto a la estimación (12). Sin título, el panel pide «Escribe primero un título».
2. El panel emergente «Estimación sugerida» (PANT-28) muestra la estimación, el rango y la confianza («Entre 6h 30m y 14h 30m · Confianza media») y la lista «Basada en» con las tareas parecidas ya terminadas, con su estimación frente al tiempo real («Estimado → real»).
3. El usuario pulsa **Usar** para rellenar el campo 12. La estimación solo se guarda cuando guarda la tarea. Si edita el título, la descripción, los pasos o el entorno de una tarea existente, el formulario avisa «El alcance ha cambiado: revisa la estimación con el botón de sugerencia».
4. El cálculo no usa un modelo de lenguaje: es la mediana ponderada y el rango intercuartílico del tiempo real de entre 3 y 8 tareas parecidas ya terminadas (similitud mínima de 0,65), redondeados a 30 minutos, con más peso para las del mismo proyecto. Si no hay al menos tres referencias, el panel lo explica y no propone cifra.

**Flujo principal: sugerir responsable (UC-20)**
1. Al crear o editar una tarea o un bug con título, el usuario pulsa **Sugerir** junto al responsable.
2. El panel emergente «Responsable sugerido» (PANT-47: «Quién terminó tareas parecidas. Solo es una sugerencia.») muestra hasta tres personas que terminaron tareas parecidas, ordenadas de más a menos, con el número de tareas parecidas y sus códigos. No muestra la carga de trabajo.
3. El usuario pulsa **Usar** junto a una persona para rellenar el campo 10. Solo es una sugerencia: nadie queda asignado hasta guardar.

**Flujos alternativos**
- **A1. Responsable que no es miembro del proyecto:** «El responsable debe participar en el proyecto.».
- **A2. Estimación con formato incorrecto:** el formulario pide una duración válida (8h, 1h 30m).
- **A3. Tarea eliminada por otro usuario:** «La tarea ya no existe. Recarga la página.».
- **A4. Jerarquía no válida:** el servidor impone que una épica no tiene padre, una tarea o un bug solo pertenecen a una épica, y una subtarea a una tarea o a un bug; los mensajes se muestran en español.
- **A5. Sin referencias para sugerir:** «No hay suficientes tareas parecidas terminadas con horas registradas para sugerir una estimación.» o, para el responsable, «Todavía nadie ha terminado una tarea parecida en el proyecto.».
- **A6. Servicio de sugerencias no disponible:** «No se pudo calcular una sugerencia ahora mismo. Inténtalo más tarde.»; el resto del formulario sigue funcionando.
- **A7. Cambio de estado:** todas las transiciones entre los cuatro estados están permitidas; no existen restricciones de flujo por proyecto.
- **A8. Sin permiso:** el visor no ve las acciones de creación ni edición, y un miembro de proyecto no ve **Eliminar**.

---

#### 3.3.4.6. F-06 Mover tareas en el tablero (incluye cerrar un bug con su resolución)

**Caso de uso:** UC-13 · **Actor:** miembro de proyecto.

**Objetivo:** cambiar el estado de una tarea o un bug moviendo su tarjeta entre columnas y, al cerrar un bug, documentar cómo se resolvió.

**Precondiciones**
- El usuario es miembro del proyecto (o propietario, o administrador de la organización).

**Postcondiciones**
- La tarea queda en el nuevo estado y el cambio aparece en su historial.
- Si es un bug que pasa a «Hecho» desde un estado no terminado, se guardan los datos de resolución indicados.

**Datos que introduce el usuario (solo al cerrar un bug)**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-23 | 1 | Resolución | No | Corregido, Duplicado, No se puede reproducir, No se corregirá, Funciona según lo previsto o «Sin indicar». Por defecto, Corregido. |
| PANT-23 | 2 | Versión corregida | No | Hasta 50 caracteres (por ejemplo, 2.3.1). |
| PANT-23 | 3 | Causa raíz | No | Hasta 10 000 caracteres. |
| PANT-23 | 4 | Solución aplicada | No | Hasta 10 000 caracteres. |

**Flujo principal**
1. En el tablero (PANT-22), el usuario arrastra una tarjeta a otra columna (**Por hacer**, **En curso**, **En revisión**, **Hecho**) o usa el menú **···** de la tarjeta, en el apartado «Mover a». Las columnas son los cuatro estados fijos; todas las transiciones están permitidas.
2. La tarjeta se muestra de inmediato en su nueva columna mientras se guarda el cambio, y la tarea cambia de estado.

**Flujo principal: cerrar un bug**
1. Si la tarjeta es un bug y la columna de destino es «Hecho» (viniendo de un estado no terminado), aparece el diálogo «¿Cómo se resolvió?» (PANT-23): «Opcional. Documentarlo ayuda a resolver antes los bugs parecidos».
2. El usuario completa resolución (1), versión corregida (2), causa raíz (3) y solución aplicada (4). Todo es opcional.
3. Pulsa **Guardar y cerrar** para cerrar con los datos, o **Cerrar sin documentar** para cerrarlo sin ellos. **Cancelar** no cambia nada.
4. El mismo diálogo aparece al cambiar el estado de un bug a «Hecho» desde el selector de estado del backlog.

**Flujos alternativos**
- **A1. Cambio rechazado por el servidor:** la tarea conserva su estado anterior y la aplicación muestra el error.
- **A2. Cerrar un bug desde la lista de hijos de una épica:** el cambio de estado desde esa lista no abre el diálogo y el bug se cierra sin documentar. Ver el «Anexo de incidencias (apartado 9.5)» (I-04).
- **A3. Corregir la resolución más tarde:** la resolución de un bug ya cerrado se edita desde **Editar** (sección «Resolución» del formulario, F-05).
- **A4. Sin permiso de escritura:** las tarjetas no se arrastran ni muestran menú; el tablero es de solo lectura.
- **A5. Más de 100 tarjetas en una columna:** la columna muestra «Y N más. Usa los filtros para verlas.».

**Nota.** Los bugs documentados alimentan las propuestas de resolución (F-07) y las referencias de la planificación (F-04).

---

#### 3.3.4.7. F-07 Proponer resolución de un bug

**Caso de uso:** UC-21 · **Actores:** miembro de proyecto (pide propuestas); visor (las consulta y las valora).

**Objetivo:** recibir propuestas de cómo resolver un bug, basadas en bugs parecidos ya resueltos, con los bugs de referencia a la vista.

**Precondiciones**
- El bug no está resuelto (su estado no es «Hecho»).
- Para pedir propuestas, el usuario puede editar tareas del proyecto.
- La clave de la API de Google está configurada (F-12) y los bugs anteriores están indexados y tienen documentada su resolución (F-06, F-14) para que las propuestas sean útiles.

**Postcondiciones**
- Las propuestas quedan guardadas en la pestaña **Sugerencias** del bug, con su historial (las últimas 20) y quién las pidió. No se aplican automáticamente al bug.
- El usuario puede valorar la ronda de propuestas como útil o no útil (una valoración por persona, que sustituye a la anterior).

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-27 | 1 | Valoración | No | Útil o No útil, para la ronda de propuestas mostrada. |

**Flujo principal**
1. El usuario abre el bug (PANT-26) y entra en la pestaña **Sugerencias** (PANT-27), cuyo panel se titula «Propuestas de resolución» («Generadas con IA a partir de bugs anteriores. Revísalas antes de aplicarlas.»).
2. Pulsa **Proponer resolución** (si ya hay propuestas, el mismo botón se llama **Regenerar**).
3. La aplicación muestra el progreso: «En cola…», «Buscando bugs parecidos…», «Leyendo cómo se resolvieron…» y «Redactando propuestas…». La generación es asíncrona, por un proceso en segundo plano.
4. Cada propuesta muestra su título, el nivel de confianza (alta, media o baja), la barra de similitud de los bugs en que se basa, la **causa probable**, los pasos y los bugs de referencia. Debajo aparece la lista **Bugs parecidos resueltos** con la solución documentada o «Resolución no documentada».
5. El usuario valora con **Útil** o **No útil** (1) tras «¿Te han servido?».

**Flujos alternativos**
- **A1. Sin bugs parecidos resueltos:** «No hay bugs parecidos resueltos todavía. Cuando se cierren bugs similares documentando cómo se resolvieron, podrán usarse como referencia.».
- **A2. Generación fallida:** «No se pudieron generar propuestas. Inténtalo de nuevo más tarde.» y, si existen, los bugs parecidos.
- **A3. Bug ya resuelto:** «Este bug ya está resuelto.»; no se ofrece pedir propuestas. Si el servidor lo rechaza: «Solo se proponen soluciones para bugs sin resolver.».
- **A4. Demasiadas peticiones:** «Has pedido demasiadas propuestas en la última hora. Inténtalo más tarde.» (20 por hora, valor por defecto).
- **A5. Servicio no disponible:** «Las propuestas no están disponibles en este momento. Inténtalo más tarde.».
- **A6. Repetir la petición:** si el bug no ha cambiado en las últimas 24 horas, se devuelven las últimas propuestas sin generar otras. **Regenerar** fuerza una nueva ronda; las anteriores se conservan como «Propuestas anteriores».
- **A7. Visor:** ve las propuestas y puede valorarlas, pero no el botón de pedirlas.
- **A8. Sin acción de aplicar:** el panel dice «Revísalas antes de aplicarlas», pero no hay forma de aplicar ni de rechazar una propuesta. Si el usuario la usa, la copia a mano. Ver el «Anexo de incidencias (apartado 9.5)» (I-07).

---

#### 3.3.4.8. F-08 Registrar y gestionar horas

**Caso de uso:** UC-16 · **Actor:** miembro de proyecto.

**Objetivo:** registrar el tiempo dedicado a una tarea, corregirlo o eliminarlo, para compararlo con lo estimado.

**Precondiciones**
- El usuario es miembro del proyecto (o propietario, o administrador de la organización).
- La tarea no es una épica: las horas se registran en sus tareas y bugs (y subtareas).

**Postcondiciones**
- El registro aparece en la pestaña **Horas** de la tarea (y en las de su épica, que suman las de sus tareas), en la columna «Registrado» del backlog, en Inicio (horas de la semana) y en Análisis (F-15).
- Solo el autor del registro o un propietario del proyecto puede editarlo o eliminarlo.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-29 | 1 | Tiempo | Sí | Formatos como 1h 30m, 1.5h, 90m, 1:30 o 2 (horas). Entre 1 minuto y 24 horas («Indica cuánto tiempo», «Escribe una duración como 1h 30m, 1.5h o 90m», «Máximo 24 horas por registro»). |
| PANT-29 | 2 | Día | Sí | Por defecto, hoy. No puede ser futuro («Indica el día», «No se pueden registrar horas en días futuros»). |
| PANT-29 | 3 | Comentario | No | Hasta 500 caracteres («Máximo 500 caracteres»). |

**Flujo principal: registrar horas**
1. En la pestaña **Horas** de la tarea (PANT-25), el usuario pulsa **Registrar horas**. La pestaña muestra una tabla con las columnas Día, Persona, Tiempo y Comentario.
2. En el panel «Registrar horas» (PANT-29) introduce el tiempo (1), el día (2) y, si quiere, un comentario (3).
3. Pulsa **Registrar**. La aplicación confirma «Horas registradas». La pestaña muestra el progreso del tiempo registrado frente a la estimación.

**Flujo principal: editar o eliminar un registro**
1. En el menú **···** («Acciones del registro») de una fila, el usuario elige **Editar** (panel «Editar registro», con el botón **Guardar**) o **Eliminar**.
2. Al eliminar, la aplicación pide confirmación («¿Eliminar este registro?»).
3. La aplicación confirma «Registro actualizado» o «Registro eliminado».

**Flujos alternativos**
- **A1. Registro de otra persona:** solo su autor o un propietario del proyecto puede cambiarlo; sin permiso, la acción no se ofrece y el servidor responde 403.
- **A2. Épica:** la opción **Registrar horas** no aparece; la pestaña muestra «Registrado en sus tareas y bugs».
- **A3. Visor:** consulta el tiempo registrado pero no puede registrar.

---

#### 3.3.4.9. F-09 Gestionar documentos y carpetas

**Casos de uso:** UC-24 (documentos) y UC-25 (carpetas) · **Actores:** cualquier miembro de la organización lee los documentos de la organización; el administrador de organización los escribe; cualquier rol de proyecto (o el Project Manager y el administrador) lee los del proyecto y de sus tareas; el miembro de proyecto (o propietario) los escribe.

**Objetivo:** guardar la documentación de la organización, de cada proyecto y de cada tarea, ordenada en carpetas y con versiones.

**Precondiciones**
- El usuario tiene permiso de lectura en el ámbito, y de escritura para subir, editar o eliminar. Un Project Manager que no es miembro de un proyecto lo ve en solo lectura («Acceso de solo lectura en este proyecto»).

**Postcondiciones**
- El documento aparece en su carpeta con su estado de procesamiento. Cada versión nueva pasa a ser la actual y se conserva el historial.
- Un documento indexado correctamente está disponible para la búsqueda (F-10) y el asistente (F-11).

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-32 | 1 | Subir a | Sí | Organización o un proyecto en el que el usuario escribe. Solo aparece en la página de documentación de la organización (en la pestaña Documentos de un proyecto o de una tarea el destino ya está fijado). |
| PANT-32 | 2 | Fichero | Sí | PDF, Word (.docx), Excel (.xlsx), PowerPoint (.pptx), Markdown, texto o CSV. Máximo 50 MB. El tipo se detecta por el contenido y debe corresponder a la extensión. |
| PANT-32 | 3 | Título | No | Hasta 255 caracteres. Por defecto, el nombre del fichero sin extensión. |
| PANT-32 | 4 | Descripción | No | Hasta 5000 caracteres. |
| PANT-32 | 5 | Carpeta | No | Sin carpeta, o una carpeta del ámbito. Por defecto, la carpeta donde se navega. Solo aparece si el ámbito tiene carpetas (no existe en los documentos de tarea). |
| PANT-33 | 1 | Título | Sí | De 1 a 255 caracteres. |
| PANT-33 | 2 | Descripción | No | Hasta 5000 caracteres. |
| PANT-33 | 3 | Carpeta | No | Mover el documento a otra carpeta o a la raíz («Sin carpeta»). |
| PANT-31 | — | Nueva versión | Sí, si se sube | Fichero con las mismas reglas que PANT-32 (2). No tiene panel propio: se elige con **Subir nueva versión** en el menú **···** del documento, que abre el selector de ficheros del sistema. |
| PANT-34 | 1 | Crear en | Sí | Organización o proyecto (solo al crear; la carpeta nueva queda dentro de la carpeta seleccionada). |
| PANT-34 | 2 | Nombre | Sí | De 1 a 255 caracteres. Único dentro de la carpeta padre. |

La página Documentación (PANT-31, `/documents`) muestra cuatro indicadores (Documentos, Almacenamiento, En la búsqueda y Con incidencias), el cuadro «Buscar por título, descripción, fichero o código», un filtro por ámbito («Todos los ámbitos», «Organización», «Proyectos», «Tareas»), los botones **Nueva carpeta** y **Subir documento**, un árbol («Todos los documentos», «Organización» con sus carpetas y «Proyectos» con las de cada proyecto) y el listado del nodo seleccionado, con su orden («Por título», «Última modificación»). Cada documento tiene un menú **···** con **Descargar**, **Versiones**, **Subir nueva versión**, **Editar** y **Eliminar**. Los proyectos y las tareas tienen su propia pestaña **Documentos**, con las mismas acciones pero solo en su ámbito.

**Flujo principal: subir un documento**
1. El usuario abre **Documentos** del ámbito y pulsa **Subir documento** (PANT-32).
2. Elige el destino (1) si procede, el fichero (2) y, si quiere, título (3), descripción (4) y carpeta (5).
3. Pulsa **Subir**. La aplicación confirma «Documento subido».

**Flujo principal: estado de procesamiento**
1. Tras subirlo, el documento aparece como **Sin indexar**: no se procesa por sí solo y no sale en la búsqueda ni en el asistente. Un administrador lo indexa desde Indexación (F-14) y entonces pasa a **En cola** y **Procesando**. Si el superadministrador activó la indexación automática (F-12), se procesa al subirlo. Una versión nueva de un documento ya indexado (o en cola) se procesa siempre.
2. Si el fichero no se puede leer (dañado, protegido o escaneado sin texto), aparece **Error al procesar**, con el motivo al pasar el ratón.
3. Un administrador puede excluir un documento del índice (etiqueta **Excluido del índice**).
4. Cuando termina, el documento no muestra ninguna etiqueta.

**Flujo principal: nueva versión**
1. En el menú **···** del documento, el usuario elige **Subir nueva versión** (no disponible mientras se procesa) y selecciona el fichero. La aplicación confirma «Nueva versión subida».
2. Las versiones anteriores se conservan. En **Versiones** (PANT-33b) se listan con número, fichero, tamaño, fecha y autor, y se pueden descargar; la que usa la búsqueda lleva la etiqueta **En búsqueda**.

**Flujo principal: editar, mover y eliminar**
1. En **Editar** (PANT-33, panel «Editar documento»), cambia título (1), descripción (2) o carpeta (3) y pulsa **Guardar**.
2. Para eliminar un documento confirma «¿Eliminar {título}?» («Se eliminarán todas sus versiones y dejará de aparecer en las búsquedas»).
3. Para crear una carpeta (PANT-34, panel «Nueva carpeta»), elige dónde crearla (1), introduce el nombre (2) y pulsa **Guardar**. Para renombrarla usa **Renombrar** en su menú **···** del árbol («Renombrar carpeta»).
4. Para eliminar una carpeta, confirma «¿Eliminar la carpeta {nombre}?». Solo se pueden eliminar carpetas vacías.

**Flujo principal: descargar**
1. El usuario pulsa **Descargar** (o el título). La aplicación pide un enlace temporal y abre el fichero.

**Flujos alternativos**
- **A1. Fichero demasiado grande:** «El fichero es demasiado grande (máximo 50 MB).».
- **A2. Tipo no admitido:** «Tipo de fichero no admitido (o la extensión no corresponde al contenido)…».
- **A3. Fichero vacío o datos no válidos:** «El fichero está vacío o los datos no son válidos.».
- **A4. Mismo contenido que la versión actual:** «El fichero es igual que la versión actual.».
- **A5. Carpeta con nombre repetido o no vacía:** «Ya hay una carpeta con ese nombre aquí, o la carpeta no está vacía.».
- **A6. Mover una carpeta:** el servidor admite cambiar la carpeta padre (rechaza moverla dentro de sí misma o de una subcarpeta), pero la interfaz solo ofrece renombrar y eliminar carpetas; los documentos sí se mueven entre carpetas. Ver el «Anexo de incidencias (apartado 9.5)» (I-05).
- **A7. Sin permiso de escritura:** las acciones de subir, editar y eliminar no aparecen; solo se consulta y descarga (candado «Solo lectura» en el árbol).
- **A8. Documentos de tarea:** no tienen carpetas.

---

#### 3.3.4.10. F-10 Buscar semánticamente

**Caso de uso:** UC-26 · **Actores:** miembro de la organización con cualquier rol. El alcance depende del rol: el Miembro busca en los documentos de la organización y en sus proyectos; el Project Manager y el administrador, en todos los proyectos.

**Objetivo:** encontrar información relevante en la documentación y en los datos de trabajo de la organización aunque la consulta no use las mismas palabras.

**Precondiciones**
- El usuario es miembro de la organización.
- Hay contenido indexado (F-14) y la clave de la API de Google está configurada (F-12).

**Postcondiciones**
- La búsqueda no modifica ningún dato. Devuelve fragmentos ordenados por relevancia, con su origen y un enlace.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-35 | 1 | Consulta | Sí | Texto libre de 1 a 1000 caracteres. Se lanza sola tras una pausa de 300 ms al escribir. |
| PANT-35 | 2 | Tipo de origen | No | Todos los orígenes, Documentos, Proyectos, Tareas, Comentarios o Historial de tareas. |
| PANT-35 | 3 | Proyecto | No | «Toda la organización» o un proyecto visible (se muestra como «CLAVE · nombre»). |
| PANT-35 | 4 | Número de resultados | No | 10, 20 o 50 resultados. Por defecto, 10. |

**Flujo principal**
1. El usuario abre **Búsqueda** (`/search`, PANT-35, «Búsqueda semántica») y escribe la consulta (1) en el cuadro «Buscar por significado…».
2. Opcionalmente ajusta el tipo de origen (2), el proyecto (3) y el número de resultados (4).
3. La aplicación llama a `POST /search` de `rag-api`, que combina la similitud vectorial y la búsqueda de texto completo (fusión por rango, RRF con k = 60). Así, un código como «ATH-12» o el nombre de un error se encuentra tal como está escrito.
4. La interfaz muestra cada resultado con su tipo, una barra de similitud, su origen, el fragmento y un enlace a la tarea, el proyecto o la documentación.

**Flujos alternativos**
- **A1. Sin consulta:** «Escribe una consulta», con ejemplos.
- **A2. Sin resultados:** «No hay fragmentos relevantes para esa consulta con los filtros actuales.».
- **A3. Proyecto no visible:** «El proyecto seleccionado no existe o ya no está disponible.» (el servidor responde 404).
- **A4. Servicio de embeddings no disponible:** «La búsqueda semántica no está disponible ahora mismo. Inténtalo de nuevo en unos minutos.» (503).
- **A5. Contenido no indexado o excluido:** no aparece en los resultados.

**Diferencia con la búsqueda de F-09:** la búsqueda de la lista de documentos compara el texto con el título, la descripción, el fichero y el código; esta ficha compara el significado con el contenido y cubre además proyectos, tareas, comentarios e historial.

---

#### 3.3.4.11. F-11 Conversar con el asistente

**Caso de uso:** UC-27 · **Actores:** miembro de la organización con cualquier rol (mismo alcance que F-10).

**Objetivo:** hacer preguntas en lenguaje natural sobre el contenido de la organización y recibir respuestas con las fuentes recuperadas.

**Precondiciones**
- El usuario es miembro de la organización.
- Hay contenido indexado (F-14) y la clave de la API de Google está configurada (F-12).

**Postcondiciones**
- No se guarda nada en el servidor: el hilo vive solo en el navegador y se pierde al recargar la página, al reiniciarlo o al cambiar de organización.
- Cada respuesta muestra las fuentes recuperadas.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-36 | 1 | **Regenerar respuesta** (icono bajo la última respuesta) | No | Repite la última pregunta y sustituye la última respuesta. Desactivado mientras se responde. |
| PANT-36 | 2 | Pregunta («Pregunta sobre tareas, bugs, comentarios, historial y documentos…») | Sí | Texto libre de 1 a 4000 caracteres. Se envía con la flecha **Enviar** o con Intro (Mayús+Intro, salto de línea). |
| PANT-36 | 3 | **Reiniciar conversación** (icono de reiniciar, a la izquierda de la barra del cuadro de texto) | No | Vacía el hilo y vuelve a la pantalla inicial. Desactivado mientras se responde o si no hay mensajes. |
| PANT-36 | 4 | Selector de proyecto (junto a **Enviar**) | No | Por defecto «Todos los proyectos». Si se elige un proyecto visible, la consulta se limita a él. |

**Flujo principal**
1. El usuario pulsa el logotipo de la cabecera (o Ctrl/Cmd+J) y se despliega la barra lateral derecha del asistente («Athena Assistant», PANT-36), junto al contenido; el mismo gesto la oculta.
2. Escribe la pregunta (2) y, si quiere, elige un proyecto en el selector «Todos los proyectos» (4).
3. Pulsa **Enviar**. La aplicación envía la pregunta y los mensajes anteriores del hilo y muestra «Pensando…» hasta recibir la respuesta, que se interpreta como Markdown.
4. Si ya hay hilo, el servidor primero reescribe la pregunta con el modelo de lenguaje para que se entienda sin la conversación (conservando códigos como «ATH-12»), y con esa versión busca. Cada pregunta con historial supone, por tanto, dos llamadas al modelo. Solo se usan los 10 últimos mensajes del hilo; no hay compactación ni resumen.
5. La búsqueda combinada recupera hasta 6 fragmentos con una similitud mínima de 0,6 (o que contengan un código de la pregunta) y el modelo responde citándolos con [n]. Cada respuesta muestra sus fuentes como etiquetas enlazables a la tarea, el proyecto o el documento; si se pulsa una en un móvil, el panel se cierra.
6. El usuario puede seguir la conversación, usar **Regenerar respuesta** (1) o **Reiniciar conversación** (3).

**Flujos alternativos**
- **A1. Sin fuentes suficientes:** el modelo debe decirlo explícitamente; el servidor no valida las citas.
- **A2. Error:** el aviso aparece bajo el cuadro de texto, la pregunta se devuelve al cuadro y el resto de la aplicación sigue funcionando. Mensajes: «El asistente no está disponible ahora mismo. Inténtalo de nuevo en unos minutos.» (503) y «No se encontró el proyecto seleccionado.» (404).
- **A3. Reescritura fallida:** si la reescritura falla, se busca con la pregunta tal como se escribió.
- **A4. Regenerar:** pide una nueva respuesta a la última pregunta y sustituye a la anterior.
- **A5. Reiniciar o cambiar de organización:** se descarta el hilo y la selección de proyecto; no se puede recuperar. Una respuesta que llega tras un reinicio se descarta.
- **A6. Hilo muy largo:** el servidor admite como máximo 50 mensajes de historial (422 si se supera), mientras que la interfaz envía el hilo completo; tras unas 25 preguntas hay que reiniciar la conversación. <!-- TODO: verificar el comportamiento real de la interfaz con hilos de más de 50 mensajes -->

**Nota.** El asistente consulta el índice unificado (documentos, proyectos, tareas, comentarios e historial), distinto de los comentarios entre personas.

---

#### 3.3.4.12. F-12 Configurar la plataforma

**Caso de uso:** UC-05 · **Actor:** superadministrador.

**Objetivo:** gestionar la clave de la API de Google con la que se generan los embeddings y se consultan los modelos, y decidir si el contenido nuevo se indexa solo o a petición.

**Precondiciones**
- El usuario es superadministrador de la plataforma. Para el resto, la entrada **Configuración** no aparece y el servidor responde 403.

**Postcondiciones**
- Los valores se guardan una sola vez para toda la aplicación (afectan a todas las organizaciones) y se aplican de inmediato en el proceso que atiende la petición y en pocos segundos en los demás.
- La clave se guarda cifrada y no se vuelve a mostrar.

La pantalla Configuración (PANT-43, `/admin/settings`: «Ajustes generales de la aplicación. Afectan a todas las organizaciones.») es una tarjeta «Indexación e IA» con el pie «Última modificación: {fecha} por {persona}» y el botón **Guardar**.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-43 | 1 | API key de Google | No | Entre 10 y 256 caracteres («La clave parece demasiado corta.»). Vacío, se mantiene la actual. Se muestra solo su estado («Configurada» o «Sin configurar»), los cuatro últimos caracteres y su origen («Guardada en la aplicación» o «Procede de la variable de entorno GOOGLE_API_KEY»). |
| PANT-43 | 2 | Indexación automática | No | Interruptor. Desactivado por defecto. |

**Flujo principal: cambiar la clave**
1. El superadministrador abre **Configuración**, pega la clave nueva en el campo «Pega una clave nueva para sustituirla» (1) y pulsa **Guardar**. La aplicación confirma «Configuración guardada».
2. Para volver a usar la variable de entorno, pulsa **Quitar la clave guardada** y confirma «¿Quitar la clave guardada?» («Sin ninguna clave la indexación y el agente dejarán de funcionar»). La aplicación confirma «Clave eliminada».

**Flujo principal: activar la indexación automática**
1. Activa el interruptor (2) y pulsa **Guardar**.
2. La aplicación pide confirmar «¿Activar la indexación automática?»: proyectos, tareas, comentarios y documentos nuevos o modificados de todas las organizaciones se indexarán solos, se pondrá al día todo lo acumulado y se consumirá cuota de Gemini.
3. Confirma con **Activar**. Con la opción desactivada, solo se indexa lo que un administrador pide desde Indexación (F-14); las versiones nuevas de documentos ya indexados se siguen actualizando.

**Flujos alternativos**
- **A1. Clave demasiado corta:** el botón **Guardar** se desactiva y se muestra el aviso junto al campo.
- **A2. Clave no válida para el servidor:** «La clave de API no es válida: revisa que esté completa.» (422).
- **A3. Sin permiso:** «Solo el superadministrador de la plataforma puede ver y cambiar la configuración.».
- **A4. Error de carga:** «No se pudo cargar la configuración», con **Reintentar**.

---

#### 3.3.4.13. F-13 Revisar estimaciones de tareas cerradas

**Caso de uso:** UC-19 · **Actores:** cualquier rol de proyecto (solo lectura).

**Objetivo:** detectar las tareas terminadas cuya estimación quedó muy lejos de lo que costaron tareas parecidas, para aprender de ello y estimar mejor.

**Precondiciones**
- El usuario puede ver el proyecto.
- Hay tareas terminadas con estimación, y tareas parecidas terminadas con horas registradas, ya indexadas (F-14).

**Postcondiciones**
- No se modifica nada. La revisión no usa ningún modelo de lenguaje ni genera embeddings: reutiliza los vectores ya guardados.

**Datos que introduce el usuario:** ninguno. La pantalla se abre desde la pestaña **Estimaciones** del proyecto (`/projects/$projectId/estimates`, PANT-44).

**Flujo principal**
1. El usuario abre la pestaña **Estimaciones** del proyecto.
2. La aplicación revisa las tareas terminadas más recientes con estimación (hasta 50, «Revisadas: N», junto a la frase «Tareas terminadas cuya estimación queda fuera de lo que costaron tareas parecidas…») y muestra las que quedan fuera del rango de lo que costaron tareas parecidas, de la más alejada a la menos.
3. Cada fila muestra el código y el título de la tarea (que se abre en otra pestaña), una etiqueta **Por debajo** o **Por encima** y la línea «Estimada Xh · real Yh · parecidas terminadas entre A y B».
4. En el detalle de una tarea o bug terminado, junto a la estimación aparece una nota con flecha («{estimación} vs. parecidas (A y B)») si es revisable.

**Criterio de la revisión.** El rango de referencia es el intercuartílico del tiempo real de entre 3 y 8 tareas parecidas ya terminadas (similitud mínima de 0,65), redondeado a 30 minutos. Una tarea se marca cuando su estimación queda por debajo del mínimo o por encima del máximo de ese rango.

**Flujos alternativos**
- **A1. Ninguna fuera de rango:** «Ninguna tarea terminada se aleja de lo que costaron tareas parecidas.».
- **A2. Tarea no revisable:** no está terminada, no tiene estimación, aún no está indexada o no hay suficientes referencias; en ese caso la nota no aparece.
- **A3. Servicio no disponible:** «La revisión de estimaciones no está disponible ahora mismo. Inténtalo más tarde.» (error mostrado como «No se pudo revisar las estimaciones»).
- **A4. Cargando:** se muestran marcadores de posición hasta recibir el resultado.

---

#### 3.3.4.14. F-14 Administrar la indexación

**Caso de uso:** UC-28 · **Actor:** administrador de organización (el superadministrador actúa sobre la organización que tenga activa).

**Objetivo:** ver qué contenido de la organización pueden usar la búsqueda y el asistente, indexar lo que falte y excluir lo que no deba consultarse.

**Precondiciones**
- El usuario es administrador de la organización. Para el resto, la entrada **Indexación** no aparece y la página responde «Solo los administradores de la organización pueden gestionar la indexación.».
- La clave de la API de Google está configurada (F-12) y el proceso de indexación (`python -m app.worker`) está en marcha.

**Postcondiciones**
- Los elementos reindexados se encolan y el proceso en segundo plano los procesa; si su texto no ha cambiado, no se generan embeddings de nuevo.
- Los elementos excluidos desaparecen del índice (se borran sus fragmentos) y no se reindexan hasta volver a incluirlos.

La pantalla Indexación (PANT-42, `/indexing`) muestra dos gráficos («Nivel de indexación» por tipo de contenido, sin contar lo excluido, y «Elementos sin indexar y excluidos»), un listado paginado y ordenable de elementos (Tipo, Elemento, Ámbito, Estado, Fragmentos y Última indexación, con un menú **···** por fila) y el botón **Reindexar**.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-42 | 1 | Buscar en el índice | No | «Buscar por título o código…», hasta 255 caracteres. |
| PANT-42 | 2 | Tipo | No | Todos los tipos, Proyectos, Tareas, Historial de tareas, Comentarios o Documentos. |
| PANT-42 | 3 | Estado | No | Todos los estados, Indexado, En cola, Error, Sin indexar o Excluido. |
| PANT-42 | 4 | Selección de elementos | No | Casillas por fila y de página; hasta 500 elementos por reindexación. |

**Flujo principal: indexar lo pendiente**
1. El administrador abre **Indexación** y ve los gráficos y el listado.
2. Pulsa **Reindexar → Pendientes (N)** y confirma «¿Reindexar los pendientes?» (elementos sin indexar o con error; se generarán embeddings con Gemini).
3. La aplicación confirma «Indexación en cola» con el número de elementos.

**Flujo principal: reindexar elementos concretos**
1. Filtra o busca (1 a 3), marca los elementos (4) y elige **Reindexar → Seleccionados (N)**; o usa **Reindexar** en el menú de una fila.
2. Confirma. La aplicación indica cuántos se encolaron y cuántos se omitieron (excluidos o ya en cola).

**Flujo principal: excluir e incluir**
1. En el menú de una fila elige **Excluir del índice** (en un historial, **Excluir la tarea**) y confirma. Excluir un proyecto cubre sus tareas, historial, comentarios y documentos; una tarea, su historial, comentarios y documentos. La aplicación confirma «Excluido del índice».
2. Para revertirlo, elige **Volver a incluir**: el elemento se encola de nuevo («Vuelve a estar incluido»).

**Flujos alternativos**
- **A1. La cola no avanza:** si hay trabajos en cola y el último terminó hace más de 5 minutos (o ninguno), aparece «La cola de indexación no avanza» con la indicación de comprobar el proceso de indexación.
- **A2. Nada pendiente:** «No hay nada pendiente».
- **A3. Reindexar un elemento excluido o ya en cola:** el servidor lo rechaza (409) o lo omite; la opción está desactivada en la fila.
- **A4. Sin elementos:** «Nada que indexar».
- **A5. Error de carga:** «No se pudo cargar el estado del índice» o «No se pudo cargar el listado», con **Reintentar**.

---

#### 3.3.4.15. F-15 Analizar el proyecto

**Caso de uso:** UC-17 · **Actores:** cualquier rol de proyecto (solo lectura). Sustituye al antiguo informe de horas (PANT-30).

**Objetivo:** ver cómo evoluciona un proyecto en un periodo: horas dedicadas, flujo de trabajo, estimaciones frente a lo real y estado del backlog.

**Precondiciones**
- El usuario puede ver al menos un proyecto. Un Project Manager y un administrador ven todos; un Miembro, los suyos.

**Postcondiciones**
- No se modifica nada.

La pantalla Análisis (`/analysis`) tiene un selector de proyecto (con el formato «CLAVE · nombre»), un selector de periodo y cuatro pestañas, cada una con su captura: Horas (PANT-41), Flujo (PANT-41b), Estimaciones (PANT-41c) y Backlog (PANT-41d).

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-41 | 1 | Proyecto | Sí | Uno de los proyectos del usuario; por defecto, el primero por nombre (hasta 100). |
| PANT-41 | 2 | Periodo | No | Todo el proyecto (por defecto), Este mes, Últimos 30 días, Últimas 12 semanas o Personalizado (rango de fechas). El periodo no puede superar 5 años. |
| PANT-41 | 3 | Pestaña | No | Horas, Flujo, Estimaciones o Backlog. Proyecto, periodo y pestaña se guardan en la dirección. |

**Flujo principal**
1. El usuario abre **Análisis**, elige el proyecto y el periodo.
2. **Horas** (PANT-41): indicadores de horas registradas, estimado total, consumido del estimado y media semanal, el gráfico «Horas por semana y persona» y los desgloses «Por persona» y «Por épica».
3. **Flujo** (PANT-41b): «Flujo de tareas», con las tareas y bugs creados frente a terminados por semana.
4. **Estimaciones** (PANT-41c): «Estimado frente a real», con un punto por cada tarea o bug terminado con estimación en el periodo.
5. **Backlog** (PANT-41d): indicadores de tareas **Vencidas**, **Sin estimar** y **Sin descripción** y el gráfico «Tareas por estado», sobre lo creado en el periodo.

**Flujos alternativos**
- **A1. Periodo no válido:** «La fecha de inicio es posterior a la de fin.» (el servidor responde 422, igual que si el periodo supera los 5 años).
- **A2. Sin proyectos:** «No hay proyectos que analizar».
- **A3. Sin horas:** la pestaña Horas muestra «Sin horas registradas».
- **A4. Error de carga:** «No se pudo cargar el análisis» o «No se pudo cargar el informe».

### 3.3.5. Matriz de permisos

Las tablas siguientes resumen qué puede hacer cada actor. Se han contrastado con `apps/frontend/main-app/src/lib/permissions.ts` (que solo decide qué muestra la interfaz) y con las dependencias de autorización de los routers (`require_role`, `AdminTenant`, `ProjectCreator`, `OrganizationReader`, `ProjectViewer`, `ProjectContributor` y `ProjectAdmin`), que son las que realmente se aplican. `rag-api` replica las mismas reglas. Cuando un usuario sin permiso entra por la dirección de una sección que no le corresponde (por ejemplo, un Miembro en Usuarios, Equipos o Indexación), la interfaz muestra «No tienes acceso a esta sección» (PANT-49), con un botón **Volver al inicio**; las entradas correspondientes ni siquiera aparecen en la barra lateral.

**Capacidades de organización y de plataforma**

| Capacidad | Superadministrador | Administrador | Project Manager | Miembro |
|---|---|---|---|---|
| Iniciar sesión, gestionar el perfil, ver Inicio | Sí | Sí | Sí | Sí |
| Cambiar de organización | Sí (a todas) | Sí (a las suyas) | Sí (a las suyas) | Sí (a las suyas) |
| Listar, crear, editar y eliminar organizaciones | Sí | — | — | — |
| Configurar la plataforma (clave de Google, indexación automática) | Sí | — | — | — |
| Crear, editar o quitar cuentas de superadministrador | Sí | — | — | — |
| Ver usuarios y equipos | Sí | Sí | Sí | — |
| Añadir, cambiar de rol o quitar usuarios; gestionar equipos y sus miembros | Sí | Sí | — | — |
| Ver proyectos | Todos | Todos | Todos (lectura donde no tiene rol) | Solo en los que participa |
| Crear proyectos y planificarlos con IA | Sí | Sí | Sí | — |
| Eliminar proyectos | Sí | Sí | — | — |
| Administrar la indexación (estado, reindexar, excluir) | Sí | Sí | — | — |
| Leer documentos de la organización | Sí | Sí | Sí | Sí |
| Escribir documentos y carpetas de la organización | Sí | Sí | — | — |
| Búsqueda semántica y asistente | Todo | Todos los proyectos | Todos los proyectos | Documentos de la organización y sus proyectos |
| Análisis | Sí | Sí | Sí | Sí (sus proyectos) |

**Capacidades dentro de un proyecto**

El administrador de la organización y el superadministrador actúan como propietario en todos los proyectos de la organización. El Project Manager actúa como visor en los proyectos donde no tiene rol y como propietario en los que crea. El rol de organización «Miembro» limita su rol de proyecto a miembro.

| Capacidad | Propietario | Miembro de proyecto | Visor |
|---|---|---|---|
| Consultar backlog, tablero, detalle, comentarios, horas, documentos, relacionados, menciones, estimaciones y análisis | Sí | Sí | Sí |
| Valorar las propuestas de resolución de un bug | Sí | Sí | Sí |
| Crear y editar épicas, tareas, bugs y subtareas; mover en el tablero; cerrar un bug | Sí | Sí | — |
| Eliminar épicas, tareas, bugs y subtareas | Sí | — | — |
| Sugerir estimación y responsable; proponer la resolución de un bug | Sí | Sí | — |
| Comentar; editar y eliminar sus propios comentarios | Sí | Sí | — |
| Eliminar comentarios de otras personas | Sí | — | — |
| Registrar horas; editar y eliminar sus propios registros | Sí | Sí | — |
| Editar y eliminar registros de horas de otras personas | Sí | — | — |
| Subir, editar y eliminar documentos y carpetas del proyecto y de sus tareas | Sí | Sí | — |
| Editar el proyecto (nombre y descripción) | Sí | — | — |
| Gestionar los miembros del proyecto | Sí | — | — |

### 3.3.6. Trazabilidad entre objetivos, casos de uso y pantallas

Se mantienen los once objetivos específicos originales y se añaden cuatro, detectados al contrastar la aplicación con los objetivos iniciales (apartado 1.2.2): OE12 (sugerencias y revisiones basadas en el histórico), OE13 (administración del índice y de la configuración de IA), OE14 (seguridad, trazabilidad y calidad) y OE15 (despliegue reproducible en la nube).

| Objetivo específico | Casos de uso | Pantallas | Fichas |
|---|---|---|---|
| OE1. Varias organizaciones aisladas, con sus miembros y equipos | UC-01, UC-03, UC-04, UC-06, UC-07 | PANT-01, PANT-04 a PANT-11, PANT-37 a PANT-39, PANT-48, PANT-54 | F-02 |
| OE2. Proyectos con roles por proyecto (propietario, miembro, visor) | UC-08, UC-09, UC-10 | PANT-12, PANT-13, PANT-15, PANT-16 | F-02, F-03 |
| OE3. Épicas, tareas, bugs y subtareas con flujo de estados | UC-12, UC-13, UC-14 | PANT-21 a PANT-26, PANT-50 | F-05, F-06 |
| OE4. Registro y comparación de horas | UC-16, UC-17 | PANT-29, PANT-41 a PANT-41d | F-08, F-15 |
| OE5. Historial y comentarios | UC-14, UC-15 | PANT-52, PANT-53 | (breves) |
| OE6. Documentación con versiones y carpetas | UC-24, UC-25 | PANT-31 a PANT-34 (incluye PANT-33b) | F-09 |
| OE7. Sugerir estimaciones | UC-18, UC-10 | PANT-28, PANT-14, PANT-14b | F-05, F-04 |
| OE8. Proponer la resolución de bugs | UC-13, UC-21 | PANT-23, PANT-26, PANT-27 | F-06, F-07 |
| OE9. Planificar un proyecto nuevo | UC-10 | PANT-13, PANT-14, PANT-14b | F-04 |
| OE10. Búsqueda semántica | UC-26 | PANT-35 | F-10 |
| OE11. Asistente conversacional | UC-27 | PANT-36 | F-11 |
| OE12. Sugerencias y revisiones basadas en el histórico (responsable, revisión de estimaciones, relacionados, menciones) | UC-19, UC-20, UC-22, UC-23 | PANT-47 (sugerencia de responsable), PANT-44, PANT-45, PANT-46 | F-05, F-13 |
| OE13. Administración del índice y de la configuración de IA | UC-05, UC-28 | PANT-43, PANT-42 | F-12, F-14 |
| OE14. Seguridad, trazabilidad y calidad | UC-01, UC-02, UC-05; transversal (apartados 3.4 y 4.9) | PANT-01 a PANT-03, PANT-43, PANT-49, PANT-51 | F-01, F-12 |
| OE15. Despliegue reproducible en la nube | — (requisito no funcional, apartado 4.8) | — | — |
| Visión de conjunto (apoya a OE3 y OE4): espacio de trabajo personal y análisis del proyecto | UC-11, UC-17 | PANT-40, PANT-41 a PANT-41d | F-15 |
| Transversal: acceso y cuenta | UC-01, UC-02 | PANT-01 a PANT-03, PANT-51 | F-01 |

Todos los casos de uso UC-01 a UC-28 aparecen al menos una vez en la tabla.

## 3.4. Requisitos no funcionales

Además de las funcionalidades descritas mediante casos de uso, Athena debe cumplir una serie de requisitos no funcionales. Se identifican con el prefijo **RNF** y, cuando es posible, se indica cómo se verifica en el código o en las pruebas.

### 3.4.1. Seguridad y privacidad

| ID | Requisito | Verificación |
|---|---|---|
| RNF-SEG-01 | Autenticación con correo y contraseña, y token JWT firmado (HS256) con caducidad de 8 horas | `domain-api/app/core/security.py`; `tests/test_profile.py`, `tests/test_tenant_access.py` |
| RNF-SEG-02 | Contraseñas almacenadas con Argon2id, entre 8 y 128 caracteres; rehash transparente al iniciar sesión y verificación de un hash ficticio cuando el correo no existe, para que el tiempo de respuesta no revele qué correos existen | `domain-api/app/core/security.py`; esquemas Pydantic de `users` |
| RNF-SEG-03 | Autorización en cada petición según el rol en la organización y en el proyecto, declarada en la firma del endpoint mediante dependencias; si falla, la petición termina antes de ejecutar la función | `app/modules/*/dependencies.py` en ambas APIs |
| RNF-SEG-04 | **Aislamiento entre organizaciones**: ningún dato de una organización es accesible desde otra, ni siquiera por error de código. Se garantiza con claves foráneas compuestas que incluyen la organización, filtros por el contexto de seguridad en todas las consultas y filtro de permisos en la propia consulta vectorial | `tests/test_tenant_access.py`, `tests/test_auth.py` de `rag-api` |
| RNF-SEG-05 | No revelar qué existe: un recurso fuera del alcance del usuario responde 404 (proyecto) o 403 uniforme (organización) | Dependencias de proyecto y de organización |
| RNF-SEG-06 | Los endpoints internos entre servicios (`/internal/*`) se autentican con un token de servicio comparado en tiempo constante y no usan el JWT del usuario; no aparecen en la documentación OpenAPI | `domain-api/app/modules/internal`; `tests/test_internal.py` |
| RNF-SEG-07 | Subidas de ficheros acotadas: máximo de 50 MB comprobado antes de leer el cuerpo, tipo detectado por el contenido y no por la extensión, lista cerrada de formatos y nombre de fichero fuera de la ruta de almacenamiento | `rag-api/app/core/upload_limit.py`, `modules/documents/files.py` |
| RNF-SEG-08 | Descargas mediante URL temporal firmada (5 minutos); los ficheros no pasan por la API | `rag-api/app/core/storage` |
| RNF-SEG-09 | La clave de la API de Google se guarda cifrada (Fernet) y nunca se devuelve por la API | `rag-api/app/core/secrets.py`, `modules/settings` |
| RNF-SEG-10 | La IA no puede ver más de lo que ve el usuario: las propuestas en segundo plano congelan la lista de proyectos permitidos en el momento de la petición | `rag.bug_resolution_suggestions.allowed_project_ids` |

### 3.4.2. Fiabilidad, integridad y trazabilidad

| ID | Requisito | Verificación |
|---|---|---|
| RNF-FIA-01 | Integridad referencial completa en la base de datos (claves foráneas, restricciones `CHECK`, índices únicos), incluida la integridad entre los dos schemas | Migraciones de Alembic; `tests/test_schema.py` |
| RNF-FIA-02 | Las reglas de borrado (`CASCADE`, `RESTRICT`, `SET NULL`) se declaran en la base de datos, de modo que se cumplen aunque se escriba sin pasar por la API | Migraciones |
| RNF-FIA-03 | Cada cambio relevante de una tarea queda registrado en un historial de solo inserción, con autor y fecha; las instantáneas guardan nombres y no identificadores, para que el historial siga siendo legible aunque se renombre o borre algo | `activity/recorder.py`, `task_events` |
| RNF-FIA-04 | Auditoría de autoría (`created_by`, `updated_by`) que sobrevive a que la persona abandone la organización | Modelos de `core` |
| RNF-FIA-05 | Concurrencia segura: numeración atómica de tareas, bloqueo para no dejar una organización sin administradores, reclamación de trabajos con `FOR UPDATE SKIP LOCKED` y SAVEPOINTs para duplicados por carrera | `tests/test_indexing.py`, `tests/test_tasks.py` |
| RNF-FIA-06 | **Degradación elegante**: si `rag-api`, el almacenamiento o el proveedor de IA no responden, la gestión de proyectos sigue funcionando y las funciones de IA muestran un aviso | El frontend trata los errores de `rag-api` como no bloqueantes |
| RNF-FIA-07 | Los trabajos en segundo plano son idempotentes, con reintentos con espera exponencial (máximo 3), *lease* de 15 minutos para recuperar los de un proceso caído y un único trabajo activo por fuente | `rag-api/app/core/table_queue.py`, `modules/indexing/jobs.py` |
| RNF-FIA-08 | Los resultados de IA guardan su trazabilidad (modelo, versión del prompt, tokens, instantánea de la entrada) para poder auditarlos | Tablas de sugerencias y borradores |

### 3.4.3. Rendimiento y escalabilidad

| ID | Requisito | Verificación |
|---|---|---|
| RNF-REN-01 | Las operaciones lentas (indexar, generar propuestas o planes) no bloquean la petición: se encolan y se responde `202 Accepted`; el cliente sondea | Routers de `bug_resolution`, `planning`; hooks de la interfaz |
| RNF-REN-02 | Las APIs son asíncronas de extremo a extremo (FastAPI, asyncpg); las tareas intensivas de CPU (Argon2, extracción de texto) se ejecutan en un hilo aparte | `app/core/database.py` |
| RNF-REN-03 | Los listados traen sus datos en una sola consulta con joins y subconsultas (sin consultas N+1), con paginación (máximo 100 elementos por página) y ordenación estable | `TaskRepository`, `app/core/pagination.py` |
| RNF-REN-04 | La búsqueda por similitud usa un índice HNSW con el filtro de permisos aplicado durante el recorrido, y comprueba que la consulta usa ese índice | `tests/test_schema.py` |
| RNF-REN-05 | La sugerencia de estimación en el formulario no debe bloquear la edición: el cliente aplica un tiempo máximo de 10 s | `src/services/estimates/estimates.service.ts` |
| RNF-REN-06 | Los procesos de `rag-api` pueden escalar horizontalmente: varios *workers* se reparten los trabajos sin repetirlos | `tests/test_indexing.py` |

<!-- TODO: no se han realizado mediciones de rendimiento (tiempos de respuesta, carga). Si se desea fijar objetivos cuantitativos (p. ej. p95 < 500 ms en listados), medir con los datos de demostración y registrar el resultado en 4.9 -->

### 3.4.4. Usabilidad y accesibilidad

| ID | Requisito |
|---|---|
| RNF-USA-01 | La interfaz es consistente: mismos patrones de listado (búsqueda, filtros, ordenación, paginación en la URL), formularios en panel lateral y diálogos de confirmación para acciones destructivas |
| RNF-USA-02 | La navegación muestra solo lo que el rol del usuario permite; las rutas protegidas redirigen a una pantalla de acceso denegado |
| RNF-USA-03 | Los estados de la interfaz son recuperables y compartibles: filtros, páginas y pestañas viven en la URL |
| RNF-USA-04 | Los resultados de IA se presentan siempre como sugerencias que el usuario aplica o descarta; las propuestas muestran sus referencias y se pueden valorar |
| RNF-USA-05 | Atajos y accesos rápidos: paleta de comandos y atajo Ctrl/Cmd+J para el asistente |
| RNF-ACC-01 | Se utilizan componentes de Base UI y shadcn/ui, que gestionan foco, teclado y atributos ARIA; el diseño busca contraste suficiente y textos legibles. No se plantea una certificación formal, pero el diseño se alinea con los principios de WCAG [16] <!-- TODO: si se ejecuta una auditoría (Lighthouse, axe), incluir el resultado en 4.9 --> |

### 3.4.5. Diseño responsive y compatibilidad

La aplicación se diseña para su uso principal en ordenadores de escritorio y portátiles, con adaptación a tabletas y móviles: por debajo de 768 píxeles de ancho, la barra lateral se convierte en un panel superpuesto. No se plantea una aplicación móvil nativa. El acceso se realiza exclusivamente desde un navegador web, sin instalaciones.

### 3.4.6. Mantenibilidad, portabilidad y calidad del código

| ID | Requisito | Verificación |
|---|---|---|
| RNF-MAN-01 | Arquitectura por módulos funcionales y por capas (presentación, negocio, acceso a datos); las dependencias solo apuntan hacia abajo y la capa de negocio no conoce HTTP | Estructura `app/modules/<módulo>` |
| RNF-MAN-02 | Cada servicio versiona su base de datos con una cadena de migraciones propia y `alembic check` confirma que los modelos y las migraciones coinciden | `tests/test_migrations.py` |
| RNF-MAN-03 | La lógica depende de interfaces (`Protocol`) para el almacenamiento, los vectores, el modelo de lenguaje y la comunicación entre servicios, de modo que los proveedores son sustituibles y las pruebas usan implementaciones falsas deterministas | `rag-api/tests/fakes.py` |
| RNF-MAN-04 | Tipado estático en el frontend (TypeScript con comprobación de variables y parámetros sin usar) y análisis estático con oxlint | `package.json`, `.oxlintrc.json` |
| RNF-MAN-05 | Pruebas automáticas de integración con PostgreSQL real y migraciones reales | Apartado 4.9 |
| RNF-POR-01 | Cada componente se empaqueta como imagen de contenedor; los ajustes se hacen por variables de entorno | `infra/deploy/*/Dockerfile` |
| RNF-POR-02 | El almacenamiento de ficheros es intercambiable (S3 o disco) y el proveedor de IA queda detrás de interfaces | `StorageBackend`, `Embedder`, `LLM` |

### 3.4.7. Restricciones de la IA

| ID | Requisito |
|---|---|
| RNF-IA-01 | Ninguna función de IA modifica datos por sí sola: el usuario revisa y decide |
| RNF-IA-02 | Las sugerencias deben mostrar sus referencias (tareas, documentos, comentarios) |
| RNF-IA-03 | Si no hay referencias suficientes, el sistema lo indica y no genera una respuesta inventada (las propuestas de bugs sin referencias no llaman al modelo; las estimaciones exigen un mínimo de tres referencias) |
| RNF-IA-04 | La salida del modelo en las propuestas y en la planificación se pide en JSON y se valida contra un esquema, descartando las citas fuera de contexto |
| RNF-IA-05 | El coste está acotado: límites por usuario y hora, caché de 24 horas para propuestas y reutilización de vectores |

## 3.5. Modelo de datos y diagramas de clases

Athena guarda todos sus datos en una única base de datos PostgreSQL 18 con la extensión pgvector, organizada en dos schemas: `core`, propiedad de domain-api (gestión de organizaciones, proyectos y tareas), y `rag`, propiedad de rag-api (documentos, índice semántico y funciones de IA). Cada servicio tiene su propia cadena de migraciones de Alembic y su propia tabla de versión (`core.alembic_version` y `rag.alembic_version`), de modo que evolucionan de forma independiente, pero comparten la base de datos para poder declarar claves foráneas reales entre ambos schemas.

| Schema | Dueño | Tablas | Migraciones | Versión actual (head) |
|---|---|---|---|---|
| `core` | domain-api | 12 | 19 | `5c1e7a9b3d20` |
| `rag` | rag-api | 12 | 9 | `e4b8c2f1a7d3` |

El script `infra/deploy/database/01_schema.sql` crea desde cero las 24 tablas, sus índices y claves, anota los *heads* de Alembic en cada schema e inserta las filas iniciales que el worker necesita (un cursor por fuente en `rag.sync_cursors` y la fila única de `rag.app_settings`). Es el volcado del estado real de la base de datos y la referencia que se ha usado para redactar este apartado.

> Los diagramas de esta sección proceden de los ficheros editables de `docs/design/` (draw.io), regenerados a partir del esquema SQL real (`infra/deploy/database/01_schema.sql`) y de los modelos, con exportaciones PNG y PDF en `docs/design/img/`.

### 3.5.1. Decisiones generales de modelado

| Tema | Decisión | Motivo |
|---|---|---|
| SGBD | PostgreSQL 18 con pgvector | Integridad referencial completa, `CHECK`, índices parciales y de expresión, JSONB, `uuidv7()` nativo y vectores en la misma base de datos que los datos relacionales |
| Claves primarias | `UUID` con valor por defecto `uuidv7()`; el nombre de la columna incluye la entidad (`task_id`) | No se pueden adivinar ni enumerar y no revelan el volumen de negocio. La versión 7 es ordenable por tiempo, de modo que el índice B-tree crece por el final como con un entero. Cuando el servicio necesita conocer el identificador antes de insertar (documentos y versiones, cuya clave de almacenamiento lo incluye) lo genera con `uuid.uuid7()` de Python 3.14 |
| Multi-tenant | Base de datos y schema compartidos; toda tabla de una organización lleva `organization_id` | Ver «Alternativas valoradas» más abajo |
| Enumerados | `VARCHAR(20)` + `CHECK`, no enums nativos de PostgreSQL | Añadir un valor es un `ALTER … CHECK` trivial; un enum nativo no permite quitar valores y complica las migraciones |
| Borrado | Físico, con reglas `CASCADE` / `RESTRICT` / `SET NULL` declaradas en la base de datos. Los usuarios no se borran: se desactivan (`users.disabled`) | Las reglas de borrado viven en un solo sitio y se cumplen aunque se escriba sin pasar por la API. El borrado lógico (`deleted_at`) obligaría a filtrar en todas las consultas y rompería las restricciones de unicidad |
| Auditoría | `created_by`, `updated_by` y `added_by` apuntan a `users` con `RESTRICT` | Apuntan al usuario y no a su membresía, para que la autoría sobreviva a que la persona deje la organización. Son anulables en la base de datos, pero el servicio las rellena siempre |
| Fechas | `TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP`; `updated_at` se actualiza en cada cambio real | Instantes absolutos. `updated_at` es además el cursor con el que rag-api detecta cambios en `core` para reindexar |
| Unicidad de nombres | Índices únicos sobre `lower(name)` por organización (proyectos y equipos) | Evita «Backend» y «backend» sin alterar lo que escribió el usuario |
| Historial | `task_events`, solo inserción, con `data JSONB` | Guarda instantáneas (nombres, no identificadores): el historial se sigue leyendo bien aunque luego se renombre o se borre el usuario o el elemento relacionado |
| Numeración de tareas | Contador `projects.task_counter` y `UNIQUE (project_id, number)` | Identificadores legibles (`ATH-12`) que nunca se reutilizan. El contador se incrementa con un `UPDATE … RETURNING` atómico que bloquea la fila del proyecto hasta el fin de la transacción: dos altas simultáneas nunca obtienen el mismo número |
| Resolución de bugs | Campos opcionales `resolution`, `root_cause`, `resolution_summary` y `fixed_in_version` en `bug_details` | Documentar cómo se arregló un bug alimenta las propuestas de resolución de bugs futuros (solo sirven de referencia los de resolución `fixed`). Son opcionales para no frenar el cierre |
| Estados de tarea | Cuatro códigos fijos (`todo`, `in_progress`, `in_review`, `done`) guardados en `tasks.status_id` con un `CHECK`; nombres, categoría y orden en el código | El workflow es global y fijo (ver 3.5.5, historia de las migraciones): no existen tablas de workflow ni estado inicial por proyecto |

#### Alternativas valoradas para el multi-tenant

1. **Una base de datos por organización.** Aislamiento máximo, pero cada alta crea una base de datos y cada migración debe aplicarse N veces; además, un usuario que pertenece a varias organizaciones obligaría a duplicar su cuenta.
2. **Un schema por organización.** Mismo problema de migraciones y peor rendimiento del catálogo con muchas organizaciones.
3. **Schema compartido con `organization_id` (elegido).** Una sola migración y un solo *pool* de conexiones. Un usuario es global y entra en cada organización mediante una membresía.
4. **Row Level Security de PostgreSQL (descartado como mecanismo principal).** Exigiría fijar la organización en cada conexión del *pool* en cada petición, y las claves foráneas compuestas ya cubren la integridad. Podría añadirse más adelante como segunda barrera.

El riesgo del modelo elegido es mezclar datos de organizaciones distintas por un error de código. Se mitiga en dos niveles:

- **En la base de datos:** las claves foráneas entre tablas de una organización son **compuestas** e incluyen `organization_id` o `project_id`. Por ejemplo, `project_members (user_id, organization_id) → memberships (user_id, organization_id)` impide añadir a un proyecto a alguien que no pertenece a su organización, aunque el código lo intente. Por eso existen restricciones únicas aparentemente redundantes con la clave primaria (`uq_projects_project_organization`, `uq_comments_comment_organization`, `uq_tasks_task_project`…): son el destino de esas claves compuestas, incluidas las que llegan desde `rag`.
- **En la aplicación:** toda consulta filtra por la organización o el proyecto del contexto de seguridad (ver 3.6.3), nunca por valores del cuerpo de la petición.

### 3.5.2. Schema `core` (domain-api)

El schema `core` contiene 12 tablas. Todas las de una organización heredan de `OrganizationScopedMixin` (`apps/backend/domain-api/app/core/models.py`), que añade `organization_id` con su clave foránea `ON DELETE RESTRICT` y un índice.

| Tabla | Propósito | Claves y restricciones destacables |
|---|---|---|
| `organizations` | Organización (tenant) | `name`, `description` |
| `users` | Cuenta global de usuario | `email` único; `hashed_password` (Argon2id); `disabled`; `is_superadmin` |
| `memberships` | Pertenencia de un usuario a una organización, con su rol (`admin`, `member`, `contributor`) | `UNIQUE (user_id, organization_id)`; `user_id → users` con `CASCADE`; `organization_id → organizations` con `RESTRICT` |
| `teams` | Equipo dentro de una organización | Índice único `(organization_id, lower(name))` |
| `team_members` | Pertenencia de un miembro de la organización a un equipo | FK compuesta `(user_id, organization_id) → memberships` con `CASCADE` |
| `projects` | Proyecto con clave corta (`ATH`) y contador de tareas | `key` con `CHECK` `^[A-Z][A-Z0-9]{1,9}$`, único por organización; nombre único por organización sin distinguir mayúsculas; `task_counter` |
| `project_members` | Miembros de un proyecto con su rol (`admin`, `member`, `viewer`) | FK compuesta a `memberships` y a `projects` (ambas `CASCADE`); `UNIQUE (project_id, user_id)` |
| `tasks` | Elemento de trabajo: épica, tarea, bug o subtarea (tabla única) | `UNIQUE (project_id, number)`; FKs compuestas al proyecto, al padre y al asignado; `CHECK` de tipo, estado, prioridad, jerarquía y estimación |
| `bug_details` | Datos exclusivos de los bugs: severidad, pasos, entorno, versión afectada y resolución | PK = `task_id` (relación 1:1); FK `(task_id, task_type, organization_id) → tasks` con `task_type` forzado a `'bug'` |
| `time_entries` | Imputación de tiempo (minutos, de 1 a 1440 por entrada) de un usuario a una tarea, tarea de tipo bug o subtarea | FK al tipo de tarea que excluye las épicas; `user_id → users` con `RESTRICT` |
| `comments` | Comentario de proyecto o de tarea (misma tabla) | `task_id` anulable; `CHECK` de longitud 1–10 000; `UNIQUE (comment_id, organization_id)` como destino de las FK desde `rag` |
| `task_events` | Historial de cambios de una tarea, solo inserción | `kind` (`created`, `field_changed`, `bug_changed`); `data JSONB` con instantáneas |

#### Diagrama entidad-relación

La vista de alto nivel muestra las tablas, sus claves primarias y foráneas, la cardinalidad (notación de pata de gallo) y el comportamiento al borrar (`ON DELETE`); en rojo, las relaciones que bloquean el borrado del padre. Las claves foráneas de auditoría hacia `users` (`created_by`, `updated_by`, `added_by`), todas con `RESTRICT`, no se dibujan para no saturar el diagrama.

![Diseño relacional de core: tablas y asociaciones](../design/img/01-relacional-tablas-asociaciones.png)

*Figura 3: Schema core: tablas y asociaciones*

El diagrama de detalle recoge todas las columnas con sus tipos, valores por defecto, valores de los enumerados y restricciones únicas compuestas (versión sin etiquetas en las relaciones: `14-relacional-core-detalle-tablas-simplificado`).

![Diseño relacional de core: detalle de las tablas](../design/img/02-relacional-detalle-tablas.png)

*Figura 4: Schema core: detalle de las tablas*

#### Diagrama de clases del dominio

El modelo de dominio se ha implementado como clases persistentes de SQLAlchemy en `app/modules/*/models.py`. El diagrama no muestra `created_at`, `updated_at` ni las columnas de auditoría.

![Diagrama de clases del dominio de gestión](../design/img/03-clases-principales.png)

*Figura 5: Diagrama de clases del dominio de gestión (domain-api)*

`Membership` es una **clase asociación** entre `User` y `Organization` (un usuario es global y entra en cada organización con un rol). `TeamMember` y `ProjectMember` dependen de la membresía y no de la cuenta: quitar a alguien de la organización lo quita en cascada de sus equipos y proyectos. Los enumerados de rol tienen comportamiento (`level`, `at_least()`), usado por las dependencias de autorización. Un superadministrador no es un rol de membresía, sino el indicador `User.isSuperadmin`.

Decisiones reflejadas en el diagrama:

- **Jerarquía `WorkItem` → `Epic` / `Task` / `Bug` / `Subtask`** (completa y disjunta) con persistencia en **tabla única** (*single table inheritance*): una clase ORM `Task` con el discriminador `type`, más `BugDetails` (1:1) para lo exclusivo de los bugs. Se descartó una tabla por subtipo porque comparten casi todos los atributos y la numeración, y se listan juntos en el tablero y el *backlog*. Las épicas y las subtareas no llevan estimación (`ck_tasks_estimate`): una épica suma la de sus hijos y la de una subtarea cuenta en la de su padre.
- **Reglas de la jerarquía** (`PARENT_TYPES` en `tasks/models.py`): una épica no tiene padre; una tarea o un bug pueden colgar de una épica; una subtarea cuelga siempre de una tarea o de un bug. La base de datos comprueba una parte (`ck_tasks_parent`: la épica sin padre y la subtarea con padre) y el servicio la otra (el tipo del padre), lo que es seguro porque el tipo de un elemento es inmutable.
- **Agregación, no composición, de los hijos de una épica:** al borrar una épica sus tareas sobreviven (el servicio las desvincula antes de borrarla, y el historial lo registra con el motivo `epic_deleted`), aunque la clave foránea del padre sea `CASCADE` para que sí se borren las subtareas de una tarea.
- **Estados como enumerado en código:** `TaskStatus` y la tabla `STATUSES` de `workflows/statuses.py` definen, para cada estado, su nombre en español («Por hacer», «En curso», «En revisión», «Hecho»), su categoría (`todo`, `in_progress`, `done`), su posición en el tablero y cuál es el inicial. Todas las transiciones entre estados distintos están permitidas.
- **Sin navegación ORM (`relationship()`):** en SQLAlchemy asíncrono, acceder a una relación no cargada falla, y la carga perezosa ocultaría consultas N+1. Los repositorios traen lo necesario con *joins* explícitos (ver 3.6.3).
- **Modelo de datos más capa de servicios:** las entidades solo contienen datos y las reglas de negocio están en los servicios, porque casi todas necesitan consultar otras tablas (permisos, jerarquía, miembros del proyecto).
- **Atributos derivados** (`key`, la clave legible `ATH-12` formada por la del proyecto y el número, y en las consultas el tiempo imputado o la estimación total de una épica): se calculan en las consultas, no se guardan.

#### Detalles no evidentes del schema

- **Restringir una clave foránea según el tipo de la fila referenciada.** `bug_details.task_type` solo puede valer `'bug'` (`CHECK`) y forma parte de la FK `(task_id, task_type, organization_id) → tasks (task_id, type, organization_id)`: la base de datos rechaza detalles de bug en una tarea de otro tipo. `time_entries` aplica el mismo patrón para impedir imputar horas a una épica (`task_type` solo admite `task`, `bug` y `subtask`). Funciona porque el tipo es inmutable.
- **`ON DELETE SET NULL (assignee_id)`** (PostgreSQL 15 o superior). La FK del asignado es compuesta, `(project_id, assignee_id) → project_members (project_id, user_id)`; con la lista de columnas solo se limpia el asignado y no `project_id`. Así, quitar a alguien del proyecto (o de la organización, por la cascada) desasigna sus tareas y el servicio lo anota en el historial con el motivo `member_left`.
- **Cascadas que respetan el contexto.** Las FKs del padre y del proyecto son compuestas (`(parent_id, project_id)`), de modo que una subtarea no puede colgar de una tarea de otro proyecto. Por la misma razón una tarea no puede cambiar de proyecto.
- **Comentarios de proyecto o de tarea en la misma tabla.** Con `MATCH SIMPLE`, la FK `(task_id, project_id) → tasks` no se comprueba cuando `task_id` es nulo, de modo que una sola tabla y dos claves foráneas cubren ambos casos.
- **Estado de la tarea sin clave foránea.** Al eliminar las tablas de workflow (3.5.5), `tasks.status_id` pasó a ser un código validado por `ck_tasks_status`. Desaparecen, por tanto, el índice único parcial del estado inicial por proyecto y la regla `NO ACTION` que impedía borrar estados en uso.
- **Usuarios no borrables.** Ningún usuario se borra: la FK desde `memberships` es `CASCADE`, pero todas las de autoría (`created_by`, `author_id`, `actor_id`, `time_entries.user_id`…) son `RESTRICT`, de modo que un usuario con actividad solo puede desactivarse.
- **Borrar una organización** solo es posible si está vacía: todas las tablas la referencian con `RESTRICT`, y el servicio traduce el error de integridad (dentro de un `SAVEPOINT`) a una excepción de dominio `OrganizationNotEmpty`.
- **Historial como instantáneas.** `task_events.data` guarda nombres y valores en el momento del cambio (por ejemplo, el nombre del estado o del asignado), no identificadores, y para los textos largos solo que cambiaron. Por eso el historial sigue siendo legible tras renombrar o borrar.

### 3.5.3. Schema `rag` (rag-api)

El schema `rag` contiene 12 tablas. Las tablas del schema `core` que rag-api necesita (para declarar claves foráneas y para leer permisos y datos de sincronización) se declaran en `app/core/external_tables.py` con la marca `info={"external": True}`: rag-api nunca escribe en ellas y sus migraciones no las tocan (`alembic/env.py` solo procesa el schema `rag`).

| Tabla | Contenido |
|---|---|
| `folders` | Carpetas jerárquicas de documentos, de la organización o de un proyecto |
| `documents` | Documento con alcance `organization`, `project` o `task`, título, descripción, versión actual y versión indexada |
| `document_versions` | Cada fichero subido: clave en el almacenamiento, nombre, tipo, tamaño, SHA-256 y estado de indexación (`not_indexed`, `pending`, `processing`, `indexed`, `failed`) |
| `chunks` | Fragmentos de texto indexados de cualquier fuente (documento, proyecto, tarea, comentario o historial de tarea), con sus lexemas en español (`content_tsv`, índice GIN) para la búsqueda por palabras |
| `chunk_embeddings` | Vector de 768 dimensiones de cada fragmento, por modelo, con índice HNSW de distancia coseno |
| `ingestion_jobs` | Cola de indexación: subidas de documentos y cambios detectados en `core` |
| `sync_cursors` | Hasta dónde se ha leído cada fuente de `core` (una fila por tipo: `project`, `task`, `comment`, `task_history`) |
| `index_exclusions` | Proyectos, tareas, comentarios o documentos que un administrador mantiene fuera del índice |
| `bug_resolution_suggestions` | Petición de propuesta de resolución para un bug: instantánea de la entrada, estado en la cola y resultado |
| `bug_resolution_feedback` | Valoración (útil o no útil) de cada usuario a una propuesta |
| `project_plan_drafts` | Borrador de planificación de un proyecto nuevo: estado en la cola, referencias, propuesta y plan aplicado |
| `app_settings` | Fila única con la clave de API de Gemini (cifrada) y el indicador de indexación automática |

![Diseño relacional de rag: tablas y asociaciones](../design/img/07-relacional-rag-tablas-asociaciones.png)

*Figura 6: Schema rag: tablas y asociaciones, con sus claves hacia core*

El detalle de columnas, tipos, valores por defecto, restricciones e índices relevantes de las tablas de `rag` (versión sin etiquetas en las relaciones: `13-relacional-rag-detalle-tablas-simplificado`):

![Diseño relacional de rag: detalle de las tablas](../design/img/08-relacional-rag-detalle-tablas.png)

*Figura 7: Schema rag: detalle de las tablas*

#### Decisiones de diseño de `rag`

| Tema | Decisión | Motivo |
|---|---|---|
| Ubicación | Misma base de datos que `core`, schema propio y cadena de Alembic propia | Cada servicio evoluciona su modelo de forma independiente, pero se pueden declarar FKs reales entre schemas |
| Integridad entre servicios | FKs reales y compuestas hacia `core` (`(project_id, organization_id)`, `(task_id, project_id)`, `(comment_id, organization_id)`) con `CASCADE` | Si se borra un proyecto, tarea o comentario en domain-api, desaparecen también sus documentos, fragmentos, vectores y propuestas, sin código de sincronización |
| Índice único y polimórfico | Una sola tabla `chunks` para todas las fuentes, con `source_type` y una columna de referencia por tipo; un `CHECK` (`ck_chunks_source_references`) obliga a rellenar solo las del tipo; `source_key` es una columna generada con el identificador de la fuente | Una sola consulta k-NN busca en documentos, tareas y comentarios a la vez, filtrando por tipo si hace falta. Cada fragmento conserva su FK real, así que el borrado en cascada funciona. Se descartó una FK genérica (`source_id` sin clave foránea) por perder la integridad referencial |
| Unicidad del fragmento | `UNIQUE (source_type, source_key, chunk_index)` | La reindexación de una fuente sustituye sus fragmentos de una vez |
| Vectores aparte | `chunk_embeddings` separada de `chunks`, con `embedding_model` (p. ej. `gemini-embedding-001@768`) y `UNIQUE (chunk_id, embedding_model)` | Permite regenerar los vectores con otro modelo sin tocar el texto |
| Columnas copiadas | `organization_id`, `project_id`, `task_id`, `document_id`, `comment_id` y `source_type` se copian en `chunk_embeddings` | El filtro de permisos se aplica durante el recorrido del índice HNSW, sin un *join* previo. Si el filtro se aplicara después, un usuario con pocos proyectos visibles obtendría pocos resultados aunque existiesen más |
| Índice vectorial | HNSW con distancia coseno; 768 dimensiones (`output_dimensionality` de Gemini) y vectores normalizados (norma L2) | HNSW no necesita entrenamiento previo (a diferencia de IVFFlat) y funciona bien con inserciones continuas. 768 dimensiones reducen a la cuarta parte el espacio respecto a las 3072 nativas del modelo, con poca pérdida |
| Búsqueda por palabras | Columna generada `content_tsv = to_tsvector('spanish', content)` con índice GIN | Un código como `ATH-12` o un nombre de error se encuentra por sus letras, algo que un vector no garantiza. La búsqueda híbrida fusiona ambas listas (3.6.4) |
| Ficheros | La base de datos solo guarda la referencia (`storage_key`, tamaño, tipo, SHA-256) | Los ficheros van a un almacenamiento de objetos: la base de datos no crece con binarios y las descargas no pasan por la API. La clave nunca incluye el nombre original del fichero |
| Versiones | `documents.current_version_id` e `indexed_version_id` apuntan a `document_versions` (FKs circulares, `ON DELETE SET NULL (columna)`) | Se puede subir una versión nueva mientras se sigue buscando sobre la anterior; al indexarla se sustituyen todos los fragmentos a la vez |
| Colas en tabla | `ingestion_jobs`, `bug_resolution_suggestions` y `project_plan_drafts` tienen estado, etapa, intentos, `run_after` y *lease* (`locked_at`, `locked_by`) | La fila es a la vez el dato y su trabajo pendiente; no hay un *broker* de mensajes. Los índices parciales `WHERE status = 'pending'` hacen rápido el reclamo del trabajo; el índice único parcial `uq_ingestion_jobs_active_source` impide dos trabajos activos para la misma fuente y tipo |
| Resultados de IA en JSONB | `similar_bugs`, `proposals`, `references`, `proposal`, `applied_plan` e `input_snapshot`, con trazabilidad (`llm_model`, `embedding_model`, `prompt_version`, `input_tokens`, `output_tokens`) | Son documentos de solo lectura con estructura variable que se muestran tal cual; se validan con Pydantic al escribirlos. La trazabilidad permite auditar y comparar versiones del *prompt* |
| Permisos congelados | `allowed_project_ids UUID[]` guardado al pedir una propuesta o un borrador | El worker trabaja en segundo plano sin el token del usuario: nunca busca fuera de lo que el usuario podía ver en el momento de pedirlo |
| Caché de propuestas | `input_hash` (SHA-256 de la entrada) con índice `(task_id, input_hash)` | Una nueva petición idéntica en las últimas 24 horas devuelve la propuesta anterior sin repetir el trabajo ni gastar tokens |
| Ajustes de la aplicación | `app_settings` con `singleton boolean PRIMARY KEY CHECK (singleton)` | Garantiza una única fila. La clave de Gemini se guarda cifrada con Fernet (`app/core/secrets.py`, clave derivada de `JWT_SECRET_KEY`) y nunca se devuelve por la API |
| Exclusiones del índice | `index_exclusions` con `UNIQUE (scope, source_id)` y sin FK en `source_id` | El identificador apunta a una tabla distinta según el alcance. Si la fuente se borra, la fila queda sin efecto; es inocua |
| Nombres de carpeta | Índice único `(organization_id, project_id, parent_id, lower(name)) NULLS NOT DISTINCT` (PostgreSQL 15 o superior) | Sin `NULLS NOT DISTINCT`, dos carpetas raíz (`parent_id` nulo) con el mismo nombre no colisionarían |
| Borrado de carpetas | FKs del padre y de los documentos `NO ACTION` | Una carpeta con contenido no se puede borrar por sí sola, pero la cascada desde el proyecto sí puede borrar el árbol entero en una sentencia (`NO ACTION` se comprueba al final de la sentencia) |
| Cursores | `sync_cursors` no es de una organización: es global por tipo de fuente | Un mismo worker recorre todas las organizaciones |

#### Diagrama de clases de rag-api

El diagrama muestra las clases persistentes, los objetos de valor que se guardan dentro de columnas JSONB y la relación con las entidades de `core` (en gris). `TrabajoEnCola` es una interfaz conceptual: en el código no hay una clase base común (cada tabla repite las columnas), pero la clase genérica `TableQueue[M]` implementa las operaciones (`claim`, `set_stage`, `finish`, `fail`, `recover_expired_leases`) para cualquier modelo con esas columnas.

![Diagrama de clases de rag-api](../design/img/09-clases-rag.png)

*Figura 8: Diagrama de clases de rag-api*

Un `Chunk` (y un `IngestionJob`) pertenece a exactamente **una fuente** (`{xor}`): una `DocumentVersion`, un proyecto, un elemento de trabajo (la tarea o su historial) o un comentario. Se modela con una clave foránea por tipo y un `CHECK`, en lugar de una FK genérica.

Los objetos de valor (`SimilarBug`, `BugProposal`, `ProposedEpic`, `ProposedTask`, `EstimateSuggestion`…) no tienen identidad propia ni se consultan por separado: se guardan dentro de la entidad que los produce y se validan con esquemas Pydantic al escribirlos. En el código corresponden a `SimilarBugRead` y `ProposalRead` (`bug_resolution/schemas.py`), a `ReferenceProject`, `ProposedEpic`, `ProposedTask` y `Proposal` (`planning/schemas.py`) y a `EstimateSuggestion` (`estimates/schemas.py`).

### 3.5.4. Reglas entre schemas

- **Orden de migraciones:** primero `core` y después `rag`. La primera migración de `rag` (`a134f587e17a`) necesita `core` al menos en `f4dfa08be1ff` (restricción única de comentarios, destino de la FK desde `chunks`) y la de propuestas de bugs (`0cf726ca8b17`), en `3f2dc72ed65e` (campos de resolución de bugs). Para bajar `core` por debajo de esas revisiones hay que deshacer antes las de `rag`.
- **Dependencia unidireccional de esquema:** `rag` referencia a `core` (organizaciones, usuarios, proyectos, tareas y comentarios), nunca al revés. domain-api no conoce la existencia de rag-api.
- **Borrar una organización** sigue bloqueado mientras tenga filas en cualquiera de los dos schemas, porque todas las tablas de `rag` la referencian con `RESTRICT`. Borrar un proyecto, una tarea o un comentario elimina en cascada sus documentos, fragmentos, vectores y propuestas. Un borrador de planificación sobrevive al borrado del proyecto creado a partir de él (`SET NULL (project_id)`).
- **Ficheros huérfanos:** el `CASCADE` borra filas, no ficheros del almacenamiento de objetos. El worker ejecuta cada 24 horas un recolector (`collect_orphans`) que borra los objetos sin fila en `document_versions`, con 24 horas de margen para no eliminar subidas en curso. Cada pasada también elimina los borradores de planificación no aplicados con más de 30 días.
- **Lectura cruzada sin escritura:** rag-api lee `users`, `memberships`, `projects`, `project_members` y los datos que necesita para sincronizar, pero nunca escribe en `core`. Los datos calculados que dependen de las reglas de domain-api (horas reales, estructura de proyectos, datos de bugs) los obtiene por HTTP de los endpoints internos, no por SQL (3.6.5).

### 3.5.5. Evolución de las migraciones

#### Migraciones de `core` (19)

Cadena lineal, de la más antigua a la más reciente.

| N.º | Revisión | Descripción |
|---|---|---|
| 1 | `ab761b36f49c` | Crea `organizations` |
| 2 | `978901907419` | Renombra el campo identificador de la organización |
| 3 | `087ee885fd08` | Crea `users` |
| 4 | `dafb68e7a270` | Añade `memberships` y hace globales a los usuarios (un usuario puede pertenecer a varias organizaciones) |
| 5 | `e4c175ab6089` | Crea `teams` y `team_members` |
| 6 | `a7a5064ee3bf` | Añade autores de auditoría a equipos y miembros |
| 7 | `d47e1efb466c` | Añade `is_superadmin` y reduce los roles a `admin` y `member` (migración de datos: `owner` → `admin`, `guest` → `member`) |
| 8 | `2644fb3939b3` | Crea `projects` y `project_members` |
| 9 | `40e8714d147a` | Crea `tasks` y el contador `projects.task_counter` |
| 10 | `bbf40b34fec3` | Workflows por proyecto (`workflow_statuses`, `workflow_transitions`), tipo `bug` y tabla `bug_details` |
| 11 | `3c21a7cb073f` | Crea `time_entries` y añade estimaciones a las tareas |
| 12 | `fa471edb70f1` | Crea `comments` y `task_events` |
| 13 | `f0885fb99347` | Hace `NOT NULL` las marcas de tiempo de las organizaciones |
| 14 | `f4dfa08be1ff` | Añade la restricción única `(comment_id, organization_id)` (destino de la FK desde `rag`) |
| 15 | `3f2dc72ed65e` | Añade los campos de resolución de bugs |
| 16 | `c1a9b7e2d4f6` | Añade el rol de organización `contributor` |
| 17 | `e7b2c9d1a4f8` | Renombra `organizations.domain` a `description` |
| 18 | `f3a9d1c2b7e5` | Workflow global: un único conjunto de estados y transiciones para todos los proyectos |
| 19 | `5c1e7a9b3d20` | Estados como códigos: elimina las tablas de workflow |

#### Migraciones de `rag` (9)

| N.º | Revisión | Descripción |
|---|---|---|
| 1 | `a134f587e17a` | Crea el schema `rag` (extensión `vector`, `folders`, `documents`, `document_versions`, `chunks`, `chunk_embeddings`, `ingestion_jobs`, `sync_cursors`) |
| 2 | `0cf726ca8b17` | Añade `bug_resolution_suggestions` y `bug_resolution_feedback` |
| 3 | `d5cd1b5fa064` | Añade `project_plan_drafts` |
| 4 | `3b7f5f2c9e11` | Añade `assistant_conversations` y `assistant_messages` |
| 5 | `8c41d7a9b5e2` | Elimina las dos tablas anteriores |
| 6 | `9e3a6c1f2b74` | Añade `index_exclusions` |
| 7 | `b2d94e7a1c35` | Añade el estado `not_indexed` a las versiones y lo hace valor por defecto |
| 8 | `c7f1a8d3e925` | Añade `app_settings` |
| 9 | `e4b8c2f1a7d3` | Añade `chunks.content_tsv` (búsqueda de texto completo) con índice GIN |

#### Hitos del modelo

- **Del workflow por proyecto al workflow fijo.** La migración 10 introdujo estados y transiciones configurables por proyecto, con su categoría y un único estado inicial (índice único parcial). La 18 los unificó en un solo conjunto global (las tareas en estados personalizados pasaron al estado de la misma categoría) y la 19 eliminó las tablas, dejando los estados como cuatro códigos en el código y un `CHECK`. La razón fue de simplicidad: la configuración por proyecto no aportaba valor a los casos de uso previstos y complicaba el tablero, las métricas y la sincronización. Las dos últimas migraciones no son reversibles (hay que restaurar una copia de seguridad). <!-- TODO: el autor debe confirmar el motivo exacto de este cambio de diseño -->
- **Evolución de los roles.** Se partió de `owner`, `admin`, `member` y `guest`; la migración 7 los redujo a `admin` y `member` y creó el indicador de superadministrador, y la 16 añadió `contributor` (mostrado como «Miembro»), el rol más bajo. En la interfaz `admin` es «Administrador» y `member`, «Project Manager».
- **El asistente con tablas y su retirada.** La migración 4 almacenó las conversaciones del asistente en el servidor; la 5 las eliminó al decidir que el hilo vive en el navegador y se envía con cada pregunta. Al no haber conversaciones guardadas tampoco hay datos privados por usuario que proteger en el servidor.
- **Indexación bajo demanda.** La migración 7 y la 8 cambiaron el comportamiento por defecto: los documentos subidos ya no se indexan solos (estado `not_indexed`) salvo que el superadministrador active la indexación automática; un administrador decide qué se indexa desde la pantalla «Indexación» y puede dejar contenido fuera con las exclusiones (migración 6).
- **Búsqueda híbrida.** La migración 9 añadió la búsqueda por texto completo para complementar la semántica.

---

## 3.6. Arquitectura del sistema

### 3.6.1. Visión general y componentes

Athena se compone de una **SPA** (React) y **dos APIs REST** (Python, FastAPI) que comparten una base de datos PostgreSQL, cada una propietaria de su schema, más un **worker** que ejecuta el código de rag-api en segundo plano, un almacenamiento de objetos compatible con S3 y un proveedor externo de IA (Google Gemini).

![Arquitectura del sistema](../design/img/04-arquitectura-sistema.png)

*Figura 9: Arquitectura del sistema: entorno de desarrollo y despliegue en Azure Container Apps*

| Componente | Desarrollo | Producción (Azure) | Responsabilidad |
|---|---|---|---|
| main-app (frontend) | Vite, puerto 5173 | Container App `athena-frontend`: nginx (puerto 80, ingress público) sirviendo la SPA compilada | Interfaz de usuario. Las URLs de las APIs (`VITE_DOMAIN_API_URL`, `VITE_RAG_API_URL`) se incrustan en el *bundle* en el momento de la compilación, por lo que cambiarlas exige reconstruir la imagen |
| domain-api | Uvicorn, puerto 8000 | Container App `athena-domain-api` (puerto 8000, ingress público) | API de gestión; emite los JWT; propietaria de `core` |
| rag-api (API) | Uvicorn, puerto 8001 | Container App `athena-rag-api` (puerto 8001, ingress público) | Documentos, búsqueda y funciones de IA; propietaria de `rag` |
| rag-api (worker) | `python -m app.worker` (una o varias instancias) | Container App `athena-worker`: misma imagen que rag-api con otro comando, sin ingress, 1 réplica | Indexación, sincronización con `core`, generación con IA y mantenimiento |
| PostgreSQL 18 + pgvector | Docker (`pgvector/pgvector:pg18`), puerto 54320 | Azure Database for PostgreSQL Flexible Server dentro de la red virtual, con la extensión `vector` permitida | Datos de ambos servicios en una sola base de datos |
| Almacenamiento de ficheros | Garage 2.4.1 en Docker, puertos 3900 (S3) y 3903 (administración); `garage-webui` en el 3909 | Container App `athena-garage` (imagen propia en el registro, puerto 3900) | Ficheros de los documentos (bucket `athena-documents`) |
| Google Gemini | Servicio externo (HTTPS) | Servicio externo (HTTPS) | Vectores (`gemini-embedding-001`, 768 dimensiones) y generación de texto |
| Azure Container Registry | — | Un único registro con las imágenes `frontend`, `domain-api`, `rag-api` y `garage` | Las imágenes se construyen (`docker buildx build --platform linux/amd64`) y se publican a mano, sin integración continua |

En producción, las migraciones se aplican con el script `infra/deploy/database/01_schema.sql` para la primera puesta en marcha (destructivo, solo para bases nuevas o de demostración) o con dos *Container Apps Jobs* manuales (`alembic upgrade head`, primero domain-api y después rag-api) para los despliegues incrementales. Los datos de demostración se cargan con `02_sample_data.sql` (tres organizaciones, 36 usuarios y 27 proyectos; contraseña de demo documentada en el README de despliegue).

<!-- TODO: verificar el tipo de environment de Azure Container Apps realmente desplegado: el README de despliegue lo describe como Standard/Consumption, pero también menciona que el actual es Express (sin Azure Files, y por tanto con almacenamiento efímero en Garage) -->
<!-- TODO: verificar el FQDN real de la rag-api desplegada: el README indica que el valor documentado es una suposición por el patrón del nombre -->

### 3.6.2. Decisiones de arquitectura

- **SPA y APIs REST desacopladas.** El frontend solo conoce los contratos HTTP/JSON, documentados automáticamente con OpenAPI. No comparte código con el *backend* y mantiene un cliente HTTP por API con la misma sesión.
- **Dos servicios *backend*.** La IA tiene otro ciclo de vida, dependencias pesadas, trabajo en segundo plano y un coste por uso; separarla permite desplegarla, escalarla o desactivarla sin tocar la gestión. Si rag-api no responde, el resto de la aplicación sigue funcionando: el frontend trata sus errores como no bloqueantes.
- **Base de datos compartida con schemas separados.** Evita duplicar datos entre servicios y da integridad referencial real (borrados en cascada hasta los vectores). A cambio, ambos servicios dependen del modelo de `core`: rag-api declara las tablas que usa en `external_tables.py` y replica las reglas de acceso, con pruebas que comprueban que responde igual que domain-api.
- **Inicio de sesión único con un JWT compartido.** domain-api emite el JWT (HS256, 8 horas por defecto, `sub` = identificador del usuario) y rag-api lo valida con el mismo secreto. No hay *refresh token*, por simplicidad: el frontend cierra la sesión al expirar. Contrapartida asumida: no hay revocación de tokens y el token se guarda en `localStorage`. <!-- TODO: confirmar que esta decisión se menciona como limitación en el apartado correspondiente de la memoria -->
- **Organización activa en la cabecera `X-Organization-Id`, no en el token.** Cambiar de organización no obliga a pedir otro token; ambas APIs comprueban la membresía del usuario en cada petición.
- **Trabajo pesado fuera de la petición.** Lo que tarda segundos o depende de servicios externos (indexar; llamadas al LLM en las propuestas de bugs y en la planificación) se encola en PostgreSQL y lo ejecuta el worker. La API responde `202 Accepted` y el frontend sondea cada 2 segundos mientras el trabajo está en curso. Las funciones síncronas (búsqueda, sugerencia de estimación, asistente) responden en la propia petición.
- **Todo asíncrono.** FastAPI con asyncpg: mientras una petición espera a la base de datos o a Gemini, el proceso atiende otras. Lo que consume CPU o bloquea (verificar contraseñas con Argon2, extraer texto de documentos, las llamadas síncronas del SDK de embeddings, operaciones de disco) se ejecuta en un hilo aparte con `asyncio.to_thread`.
- **Sin comunicación de domain-api hacia rag-api.** rag-api sondea `core` por cursores en lugar de recibir avisos: los servicios no se acoplan y, si rag-api está parado, al volver recupera lo pendiente desde los cursores.

### 3.6.3. domain-api: tres capas por módulo

![Arquitectura en capas de domain-api](../design/img/05-arquitectura-domain-api-capas.png)

*Figura 10: Arquitectura en tres capas de domain-api (ejemplo con el módulo tasks)*

La figura muestra la estructura en capas (router → servicio → repositorio → modelos, con el módulo `tasks` como ejemplo), las dependencias de autorización de FastAPI y los módulos actuales; la duración por defecto del JWT es de 480 minutos y la cadena de migraciones de `core` tiene 19 revisiones. `WorkflowService` solo lee los estados fijos definidos en código.

El código se organiza **por módulo funcional** (`app/modules/<módulo>`) y, dentro de cada uno, **por capa**:

| Capa | Ficheros | Responsabilidad | Clases clave |
|---|---|---|---|
| Presentación | `router.py`, `schemas.py`, `dependencies.py` | Rutas HTTP, validación de entrada y salida, autenticación y autorización, traducción de excepciones a códigos HTTP y **commit** | `APIRouter`, esquemas Pydantic, `TenantContext`, `ProjectContext` |
| Negocio | `service.py`, `exceptions.py`, `activity/recorder.py` | Reglas del dominio, coordinación de repositorios, `SAVEPOINT`, historial | `TaskService`, `ProjectService`, `WorkflowService`, `MembershipService`, `AuthService`, `ActivityRecorder` |
| Acceso a datos | `repository.py`, `models.py` | Construir y ejecutar las consultas; mapeo objeto-relacional | `TaskRepository`, `ProjectRepository`…, modelos ORM |
| Transversal | `app/core` | Configuración, motor y sesión de base de datos, seguridad, paginación y búsqueda | `Settings`, `AsyncSessionLocal`, `get_db`, `encode_jwt`, `contains`, `order_by` |

Módulos actuales (`apps/backend/domain-api/app/modules`):

| Módulo | Contenido |
|---|---|
| `auth` | Inicio de sesión OAuth2 (*password flow*, `POST /auth/token`) y dependencia `CurrentUser` |
| `users` | Perfil propio y cambio de contraseña |
| `organizations` | Organizaciones del usuario, alta y baja (superadministrador) y edición |
| `memberships` | Miembros de la organización, roles y dependencias de autorización de organización |
| `teams` | Equipos y sus miembros |
| `projects` | Proyectos, miembros del proyecto y dependencias de autorización de proyecto |
| `workflows` | Solo lectura: los cuatro estados fijos y sus transiciones, definidos en el código (`statuses.py`); sin modelos ni tablas |
| `tasks` | Épicas, tareas, bugs y subtareas; numeración; listados con filtros, orden y paginación |
| `time_entries` | Imputación de tiempo e informe de horas |
| `comments` | Comentarios de proyecto y de tarea |
| `activity` | Historial de cambios de una tarea (`ActivityRecorder` escribe, la API lee) |
| `planning` | `POST /projects/from-plan`: crea un proyecto con sus épicas y tareas en una transacción, reutilizando `ProjectService` y `TaskService` (las mismas validaciones que la creación manual) |
| `analysis` | `GET /projects/{id}/analysis`: flujo de tareas y bugs, estimaciones frente a tiempo real y *backlog* de un periodo (solo lectura) |
| `home` | Resumen de la página de inicio: tareas asignadas, proyectos y actividad del usuario, con datos reales |
| `internal` | `/internal/*`: consultas de solo lectura para rag-api (`InternalRepository`), autenticadas con un token de servicio y ocultas en OpenAPI |

Los módulos `auth`, `workflows`, `planning`, `analysis`, `home` e `internal` no tienen modelos propios: componen los de otros módulos.

**Reglas de dependencia:**

- Las dependencias solo apuntan hacia abajo: router → servicio → repositorio → modelos. `app/core` no importa módulos de dominio.
- La capa de negocio no conoce HTTP: lanza excepciones de dominio (`TaskNotFound`, `TransitionNotAllowed`…) y el router decide el código de respuesta (404, 409, 422…). Así se reutiliza desde los scripts de línea de comandos (`create_user`, `set_superadmin`).
- La autorización se declara en la firma del endpoint mediante la inyección de dependencias de FastAPI. Si falla, la petición termina antes de entrar en la función.
- No se revela qué existe: un proyecto de otra organización, o uno que el usuario no puede ver, devuelve 404 igual que uno inexistente; una organización a la que no se pertenece devuelve 403 exista o no.

#### Autorización mediante dependencias de FastAPI

El modelo de acceso tiene tres niveles: plataforma (superadministrador), organización (rol de la membresía) y proyecto (rol en el proyecto), con estas reglas: un superadministrador y un administrador de organización lo pueden todo en el ámbito correspondiente; un *Project Manager* (`member`) crea proyectos, ve todos los de la organización (como *viewer* donde no tiene rol) y gestiona los que crea; un *Miembro* (`contributor`) solo trabaja en los proyectos a los que pertenece y su rol en ellos queda limitado a `member` (`capped_project_role`), de modo que nunca gestiona un proyecto.

| Dependencia | Comprueba | Resultado |
|---|---|---|
| `CurrentUser` | JWT válido y usuario no desactivado | `User` (401 / 400) |
| `CurrentTenant` | Cabecera `X-Organization-Id` y membresía (un superadministrador pasa siempre) | `TenantContext` (400 / 403 / 404) |
| `AdminTenant` | Rol `admin` en la organización | 403 |
| `OrganizationReader`, `ProjectCreator` | Rol `member` o superior en la organización | 403 |
| `SuperAdmin` | Indicador `is_superadmin` | 403 |
| `ProjectViewer`, `ProjectContributor`, `ProjectAdmin` | El proyecto es de la organización y el usuario tiene un rol efectivo ≥ `viewer`, `member` o `admin` en él (un administrador de la organización los cumple todos) | `ProjectContext` (404 / 403) |
| `InternalService` | `X-Internal-Token` comparado en tiempo constante | 401 (solo `/internal/*`) |

Fragmento ilustrativo de `projects/dependencies.py`, donde se ve la decisión de no revelar la existencia del proyecto:

```python
context = ProjectContext(
    tenant=tenant, project=project, role=capped_project_role(tenant.role, role)
)
if role is None and not context.sees_every_project:
    raise project_not_found()   # 404: igual que si no existiera
return context
```

#### Consultas con SQLAlchemy 2.0 asíncrono

Cada repositorio construye la sentencia con el constructor de consultas de SQLAlchemy 2.0 (`select()`, `update()`, `delete()`, uniones, subconsultas) y la ejecuta con `await session.execute(...)`. No se escribe SQL como texto en la aplicación (salvo la consulta vectorial y de texto de rag-api, con parámetros enlazados), de modo que todos los valores van como parámetros.

Numeración atómica de una tarea nueva (`tasks/repository.py`):

```python
async def next_number(self, project_id: uuid.UUID) -> int:
    result = await self.db.execute(
        update(Project)
        .where(Project.project_id == project_id)
        # Keep updated_at: handing out a number does not modify the project
        .values(task_counter=Project.task_counter + 1, updated_at=Project.updated_at)
        .returning(Project.task_counter)
    )
    return result.scalar_one()
```

Un listado trae en **una sola consulta** la tarea, su padre, el asignado, los detalles de bug y varios contadores, sin consultas N+1 (simplificado de `TaskRepository._rows()` y `TaskRepository.list()`):

```python
select(Task, Parent, User, BugDetails,
       children.scalar_subquery(), done_children.scalar_subquery(),
       _logged_minutes(), _total_estimate(), comments_count)
.outerjoin(Parent, Parent.task_id == Task.parent_id)
.outerjoin(User, User.user_id == Task.assignee_id)
.outerjoin(BugDetails, BugDetails.task_id == Task.task_id)
.where(*filters).order_by(*order, Task.number).limit(limit).offset(offset)
```

| Aspecto | Solución |
|---|---|
| Sesión | Una `AsyncSession` por petición (`get_db`, inyectada con `Depends`), con `expire_on_commit=False` |
| Relaciones | Sin `relationship()` ni carga perezosa; *joins* explícitos y alias (`aliased(Task)` para el padre) |
| Filtros, orden y paginación | Objetos de consulta (`TaskFilters`, `Sorting`, `PaginationParams`) traducidos a `WHERE`, `ORDER BY` y `LIMIT … OFFSET`; total con un `COUNT` aparte; siempre con desempate (`Task.number`) para que las páginas sean estables. Tamaño de página por defecto 20, máximo 100 |
| Búsqueda de texto | `contains()`: `ILIKE '%…%'` escapando los comodines |
| Aislamiento | Toda consulta filtra por `organization_id` o `project_id` del contexto de seguridad |
| Concurrencia | `UPDATE … RETURNING` (numeración); `SELECT … FOR UPDATE` (no dejar una organización sin administradores); restricciones únicas más `SAVEPOINT` (duplicados por carrera) |

**Transacciones (unidad de trabajo por petición):**

1. `get_db()` abre la sesión; la primera consulta inicia la transacción.
2. Los repositorios **nunca** hacen commit: añaden objetos y hacen `flush` para obtener identificadores y valores por defecto.
3. Los servicios envuelven en un `SAVEPOINT` (`async with db.begin_nested()`) las escrituras que pueden chocar con otra petición concurrente. Un `IntegrityError` solo deshace el `SAVEPOINT` y se traduce a una excepción de dominio con un mensaje claro.
4. El router hace `await db.commit()` al final. Si algo falla antes, la sesión se cierra sin commit y PostgreSQL deshace todo.

```python
# Simplificado de TaskService.create_task
try:
    async with self.db.begin_nested():          # SAVEPOINT
        number = await self.repository.next_number(project.project_id)
        task = Task(project_id=project.project_id, number=number, status_id=INITIAL_STATUS, ...)
        await self.repository.add(task)         # INSERT (flush)
        await ActivityRecorder(self.db).created(task, actor_id)
        if data.type == TaskType.BUG:
            await self.repository.add(BugDetails(task_id=task.task_id, ...))
except IntegrityError as exc:                   # p. ej. el asignado acaba de salir del proyecto
    raise self._lost_race(data.assignee_id) from exc
```

Para quien conozca el ecosistema Java, la correspondencia aproximada con Spring e Hibernate es la siguiente:

| Java / Spring + Hibernate | Athena |
|---|---|
| `Session` / `EntityManager` | `AsyncSession` (SQLAlchemy) |
| Criteria / JPQL | Constructor de consultas de SQLAlchemy 2.0 en los repositorios |
| DAO / `@Repository` | Clases `*Repository` |
| `@Service` + `@Transactional` | Clases `*Service` + commit en el router y `begin_nested()` para `SAVEPOINT` |
| `@RestController` | `APIRouter` |
| DTO + Bean Validation | Esquemas Pydantic |
| Filtro de Spring Security / `@PreAuthorize` | Dependencias `CurrentUser`, `CurrentTenant`, `ProjectContributor`… |
| Flyway / Liquibase | Alembic |
| `@MappedSuperclass` | `OrganizationScopedMixin` |
| `@Inheritance(SINGLE_TABLE)` | Tabla `tasks` con discriminador `type` |
| Interfaz + `@MockBean` | `Protocol` + `Depends` / `app.dependency_overrides` |

#### Secuencia de una petición: crear una tarea

![Diagrama de secuencia de la creación de una tarea](../design/img/06-secuencia-crear-tarea.png)

*Figura 11: Secuencia de la creación de una tarea (POST /projects/{id}/tasks)*

Puntos clave: (1) la autenticación y la autorización ocurren en las dependencias, antes de entrar en el endpoint; (2) el `UPDATE … RETURNING` bloquea la fila del proyecto hasta el `COMMIT`, de modo que dos altas simultáneas nunca obtienen el mismo número; (3) si una carrera viola una restricción, solo se deshace el `SAVEPOINT` y el router responde con un error claro; (4) la tarea, su historial y sus detalles de bug se escriben en la misma transacción.

### 3.6.4. rag-api: capas, worker e integraciones

![Arquitectura de rag-api](../design/img/10-arquitectura-rag-api.png)

*Figura 12: Arquitectura de rag-api: capas, worker e integraciones*

| Capa | Contenido |
|---|---|
| Presentación | Routers de `documents`, `search`, `indexing`, `settings`, `assistant`, `estimates`, `assignees`, `related`, `estimate_review`, `mentions`, `bug_resolution` y `planning` (y `/storage/local/*` solo con almacenamiento en disco); dependencias de autenticación (`auth`); *middleware* de límite de subida (413 antes de leer el cuerpo) y CORS |
| Negocio | `DocumentService` y `FolderService`; búsqueda híbrida (`vector_search`, `similar_tasks`); `suggest_estimates`; `BugResolutionService` y `generate()`; `PlanningService` y `generate()`; indexación (`ingest`, `sync`); `AssistantService` |
| Acceso a datos | Repositorios; consulta k-NN y de texto completo; `AccessRepository` (lee `core`); colas (`jobs.py` y `TableQueue[M]`); `store.replace_chunks` |
| Integraciones | Interfaces (`Protocol`) con su implementación: `StorageBackend` (`LocalStorage`, `S3Storage`), `Embedder` (`GeminiEmbedder`), `LLM` (`GeminiLLM`) y las fuentes de datos de domain-api (`EffortSource`, `BugSource`, `StructureSource`, `AssigneeSource`, `FinishedEstimatesSource`), implementadas con `DomainApiClient` |

#### Worker

El worker (`app/worker.py`) repite pasadas hasta recibir `SIGINT` o `SIGTERM`, momento en que termina la pasada en curso y sale. Se puede lanzar con `--once` (una sola pasada) y `--backfill` (reinicia los cursores para releer todo `core`). Varios workers pueden ejecutarse a la vez sin repetir trabajo. En cada pasada (`Worker.run_once`):

```mermaid
flowchart TD
    A["Recuperar trabajos con lease caducado<br/>(15 min) en las 3 colas"] --> B["Leer ajustes de la plataforma<br/>clave de Gemini y auto_indexing"]
    B --> C{"auto_indexing y<br/>toca sondear (cada 60 s)?"}
    C -->|si| D["poll_core: leer cambios de core<br/>por cursor y encolar un trabajo por fuente"]
    C -->|no| E
    D --> E["Reclamar hasta 2 trabajos de documento<br/>extraer, trocear, vectorizar, guardar"]
    E --> F["Reclamar hasta 50 trabajos de fuentes de core<br/>renderizar, comparar hash, vectorizar en lote"]
    F --> G["Hasta 2 propuestas de resolucion de bugs<br/>buscar, leer, redactar"]
    G --> H["Hasta 1 borrador de planificacion<br/>buscar, leer, planificar, estimar"]
    H --> I{"Han pasado 24 h?"}
    I -->|si| J["Borrar ficheros huerfanos<br/>y borradores caducados (30 dias)"]
    I -->|no| K
    J --> K{"Hubo trabajo?"}
    K -->|no| L["Esperar 2 s"]
    K -->|si| A
    L --> A
```
*Figura 13: Pasada del worker de rag-api*

Puntos relevantes del bucle real:

- El sondeo de `core` solo se ejecuta si la indexación automática está activada (ajuste del superadministrador en `rag.app_settings`, leído en cada pasada con una caché de 5 segundos). Con ella desactivada no se encola nada nuevo, pero **lo que ya está encolado** (por un administrador desde la pantalla «Indexación») se sigue procesando, y los cursores esperan a que se vuelva a activar.
- Un error en una pasada se registra y el bucle continúa; si no hubo trabajo, el worker espera 2 segundos.
- Los trabajos se reclaman con `FOR UPDATE SKIP LOCKED` y cada cursor de sincronización se bloquea mientras se lee, de modo que dos workers nunca sondean la misma fuente.

#### Cola en PostgreSQL

Cada worker reclama trabajos así (simplificado de `indexing/jobs.py`; `TableQueue` hace lo mismo para las otras dos tablas con trabajo):

```sql
UPDATE rag.ingestion_jobs
SET status = 'processing', attempts = attempts + 1, locked_at = now(), locked_by = :worker, …
WHERE ingestion_job_id IN (
  SELECT ingestion_job_id FROM rag.ingestion_jobs
  WHERE status = 'pending' AND run_after <= now() AND attempts < max_attempts
  ORDER BY run_after, ingestion_job_id LIMIT :limit
  FOR UPDATE SKIP LOCKED)
RETURNING ingestion_job_id
```

`SKIP LOCKED` hace que varios workers se repartan los trabajos sin esperarse ni repetir ninguno. Los errores transitorios (Gemini o domain-api no responden) devuelven el trabajo a `pending` con espera exponencial (30 s · 2^(n−1), máximo 3 intentos); los definitivos (fichero sin texto, 4xx de domain-api) lo marcan `failed` sin reintento. Si un worker muere a medias, el *lease* (15 minutos) caduca y otro retoma el trabajo. Cada etapa hace commit antes de llamar a Gemini o a domain-api, de modo que nunca se espera a un servicio externo con una transacción abierta.

La **idempotencia** se consigue con un único trabajo activo por fuente (índice único parcial con `ON CONFLICT DO NOTHING`) y escribiendo los resultados solo si la fila sigue en estado de trabajo: si el usuario descartó un borrador mientras se generaba, el resultado se descarta.

#### Puertos y adaptadores

La lógica de negocio depende de interfaces (`typing.Protocol`), no de implementaciones concretas. La API las inyecta con `Depends`; el worker las crea al arrancar; los tests usan versiones falsas deterministas (`tests/fakes.py`, p. ej. `FakeEmbedder`), de modo que ninguna prueba llama a Gemini ni a domain-api.

| Puerto | Implementación real | Notas |
|---|---|---|
| `StorageBackend` (`put`, `open`, `delete`, `list_objects`, `presigned_download_url`) | `S3Storage` (aioboto3: Garage en desarrollo y producción) y `LocalStorage` (disco con enlaces firmados con HMAC; tests y desarrollo sin contenedores) | Se elige con `STORAGE_BACKEND`. La clave del objeto es `orgs/<org>/documents/<doc>/versions/<versión>` y nunca contiene el nombre original |
| `Embedder` | `GeminiEmbedder` (`gemini-embedding-001`, 768 dimensiones, tipos de tarea de documento y de consulta, vectores normalizados) | Se comprueba al arrancar que `EMBEDDING_DIMENSIONS` coincide con la columna vectorial |
| `LLM` (`generate` con esquema Pydantic y `chat`) | `GeminiLLM` (google-genai; temperatura 0,2; salida JSON validada contra el esquema) | Reconstruye el cliente si cambia la clave de API editada en tiempo de ejecución |
| `EffortSource`, `BugSource`, `StructureSource`, `AssigneeSource`, `FinishedEstimatesSource` | `DomainApiClient` (httpx, 5 s de límite y un reintento, `X-Internal-Token`) | Datos calculados por domain-api |

#### Indexación

![Flujo de indexación](../design/img/12-flujo-indexacion.png)

*Figura 14: Flujo de indexación de rag-api (documentos y datos de core)*

El diagrama recoge ambas entradas: en la **Entrada A**, al subir un documento la versión nace en estado `not_indexed` y solo se encola de inmediato si la indexación automática está activada o si el documento ya estaba indexado o en cola (una versión nueva debe sustituir al texto anterior); en los demás casos un administrador la encola desde la pantalla «Indexación». En la **Entrada B**, `poll_core()` solo se ejecuta con la indexación automática activada, y las fuentes marcadas en `index_exclusions` se omiten y se les retiran los fragmentos.

- **Entrada A, documentos:** el fichero se guarda en el almacenamiento y, en una transacción, se crean la versión y, si procede, su trabajo de indexación. El worker extrae el texto por secciones (página, encabezado, hoja, diapositiva), lo trocea (600 tokens con 80 de solape, sin cruzar secciones) con una cabecera que identifica el documento y el lugar, obtiene los vectores y, en una transacción, sustituye todos los fragmentos del documento y marca la versión como `indexed`. Si mientras tanto se subió otra versión, el trabajo se cancela.
- **Entrada B, datos de gestión:** cada 60 segundos (con la indexación automática) el worker lee de `core` los proyectos, tareas con sus detalles de bug, comentarios y eventos de historial cambiados desde su cursor (con 5 minutos de solape para no perder transacciones lentas) y encola un trabajo por fuente. Cada fuente se convierte en un texto legible en español con una cabecera (`ATH-12 · bug · Título`); si su hash coincide con lo ya indexado, no se llama a Gemini.
- **Búsqueda híbrida:** el texto buscado se convierte en vector y se buscan los fragmentos más cercanos (similitud coseno, HNSW con `hnsw.iterative_scan = relaxed_order` y `ef_search` = 100) y, a la vez, los que contienen las palabras o códigos de la consulta (`websearch_to_tsquery('spanish', …)` sobre `content_tsv`). Las dos listas se fusionan por *reciprocal rank fusion* (puntuación = Σ 1 / (60 + posición)). El filtro de permisos (organización, proyectos visibles y contenido sin proyecto) se aplica dentro del recorrido del índice.

### 3.6.5. Comunicación y seguridad entre servicios

| Canal | Autenticación | Notas |
|---|---|---|
| Navegador → domain-api | `Authorization: Bearer <JWT>` + `X-Organization-Id` | Inicio de sesión OAuth2 *password flow* en `POST /auth/token` |
| Navegador → rag-api | El mismo JWT y la misma cabecera | rag-api valida el JWT con el secreto compartido y aplica las mismas reglas de acceso leyendo `core` (`users`, `memberships`, `projects`, `project_members`). Un conjunto de tests comprueba que responde igual que domain-api |
| rag-api / worker → domain-api | `X-Internal-Token` (token de servicio, comparación en tiempo constante) | Endpoints `/internal/*`, ocultos en OpenAPI y de solo lectura (`/internal/tasks/effort`, `/internal/bugs/snapshot`, `/internal/bugs/resolution-context`, `/internal/projects/structure`…). No se usa el JWT del usuario porque el worker llama en segundo plano, cuando el token puede haber caducado; por eso rag-api envía siempre la organización y los proyectos ya autorizados, y domain-api filtra por ellos |
| Navegador → almacenamiento | URL prefirmada de S3 (o firmada con HMAC con almacenamiento en disco), válida 5 minutos | Las descargas no pasan por la API |
| rag-api / worker → Gemini | Clave de API (cifrada en la base de datos o variable de entorno) | Tiempo máximo de 180 s en la generación |

En el despliegue actual de Azure, domain-api tiene ingress público y rag-api la invoca por su URL pública (`DOMAIN_API_URL`), de modo que `/internal/*` queda protegido solo por el token de servicio y no por la red. Lo recomendable sería restringirlo a la red interna del environment. <!-- TODO: el autor debe decidir si se menciona como limitación conocida del despliegue de demostración -->

**Otras medidas de seguridad:**

- **Contraseñas** con Argon2id (`pwdlib`); si el email no existe se verifica un hash ficticio para que el tiempo de respuesta no revele qué emails están registrados; los hashes con parámetros antiguos se recalculan al iniciar sesión.
- **Subidas de ficheros:** límite de 50 MB comprobado por un *middleware* a partir de `Content-Length` antes de leer el cuerpo (413) y de nuevo en el servicio mientras se lee; el tipo se detecta por el contenido (librería `filetype`), no por la extensión, y solo se aceptan PDF, DOCX, XLSX, PPTX, Markdown, texto y CSV; el nombre del fichero nunca forma parte de la ruta de almacenamiento.
- **Cifrado de la clave de Gemini** en `rag.app_settings` con Fernet, con una clave derivada de `JWT_SECRET_KEY` (que ambos servicios comparten y que no se guarda en la base de datos). La API nunca devuelve la clave.
- **Control de coste de la IA:** límites por usuario y hora (20 propuestas de resolución de bugs y 10 borradores de planificación), caché de propuestas por hash de la entrada durante 24 horas, y trabajo pesado en cola con reintentos acotados (3).
- **Salida del LLM validada:** en las propuestas de bugs y en la planificación el contexto se delimita como datos y la salida se valida contra un esquema; las propuestas deben citar claves de los bugs de referencia realmente recuperados y las que no tienen citas válidas se descartan (si no queda ninguna se reintenta una vez). En el asistente conversacional no hay validación estricta de las citas.
- **No enumeración:** 404 para recursos de otras organizaciones o no visibles; 403 igual exista o no la organización.

### 3.6.6. Arquitectura del frontend

El frontend (`apps/frontend/main-app`) es una SPA de React 19 con TypeScript, organizada por capas dentro de `src`:

| Capa | Carpeta | Responsabilidad |
|---|---|---|
| Rutas | `src/routes` | Rutas por fichero (TanStack Router); `beforeLoad` con guardas de sesión y de permisos (`ensurePermission`); filtros, paginación y pestañas validados en los parámetros de la URL |
| Páginas y componentes | `src/pages/<área>`, `src/components` | Pantallas (inicio, proyectos, tablero, *backlog*, detalle de tarea, análisis, búsqueda semántica, documentos, indexación, planificación, equipos, miembros, perfil, administración) y componentes compartidos |
| Hooks de datos | `src/hooks/queries/<área>` | `useQuery` y `useMutation` con claves que incluyen la organización activa; invalidación tras cada mutación; sondeo (`refetchInterval`) mientras hay trabajos de IA, documentos o indexación en curso |
| Servicios | `src/services/<área>` | Llamadas a las APIs y conversión de los DTO (`snake_case`) al modelo del frontend (`camelCase`) |
| Infraestructura | `src/lib/http`, `src/lib/auth`, `src/lib/organizations`, `src/lib/permissions.ts` | Clientes HTTP (`domainApiClient`, `ragApiClient`), sesión (JWT en `localStorage`, cierre al expirar y sincronización entre pestañas), organización activa y matriz de permisos de la interfaz |

Decisiones del frontend:

- **Matriz de permisos solo de presentación.** `lib/permissions.ts` replica la jerarquía de roles de la API (`contributor` 5, `member` 10, `admin` 20, más los permisos de plataforma del superadministrador) para decidir qué se muestra (componente `<Can>`, guardas de ruta y elementos de la barra lateral). No es una barrera de seguridad: ambas APIs vuelven a validarlo todo y responden 403 o 404.
- **Sin estado global del servidor.** TanStack Query resuelve caché, invalidación y sondeo sin un gestor de estado global; las claves incluyen la organización activa, de modo que cambiar de organización no mezcla datos.
- **Sondeo de trabajos largos.** Las propuestas de resolución, los borradores de planificación y el estado de indexación de los documentos se consultan cada 2 segundos mientras haya algún trabajo en curso, y se deja de consultar al terminar.
- **La IA es opcional y no bloqueante.** Las llamadas a rag-api se tratan como un complemento: la sugerencia de estimación tiene un tiempo máximo de 10 segundos y, si rag-api no responde, el resto de la pantalla sigue funcionando. Un solo cliente HTTP por API comparte el mismo token y la misma cabecera de organización, y un 401 en cualquiera cierra la sesión.
- **Paleta de comandos** (`cmdk`, atajo Ctrl/Cmd + K): navegación y búsqueda rápida de proyectos y tareas (reconoce referencias del tipo `ATH-12`).
- **Asistente en la barra lateral** (`assistant-sidebar`, atajo Ctrl/Cmd + J): el hilo de la conversación vive solo en el navegador y se envía con cada pregunta; la respuesta se renderiza como Markdown con enlaces a las fuentes, y permite regenerar la última respuesta, reiniciar la conversación y limitar la consulta a un proyecto.
- **Configuración y localización.** Variables `VITE_DOMAIN_API_URL` y `VITE_RAG_API_URL` (incrustadas en la compilación); interfaz en español con `Intl` (`es-ES`).
- **Calidad.** Comprobación de tipos con `tsc -b` y análisis estático con oxlint; no hay pruebas automáticas de la interfaz.

### 3.6.7. Stack tecnológico y justificación

Las versiones corresponden a las resueltas en `uv.lock` (Python) y `pnpm-lock.yaml` (frontend).

| Capa | Tecnología (versión) | Uso y justificación |
|---|---|---|
| Frontend | React 19.2.7, TypeScript 6.0, Vite 8.1 | SPA. Ecosistema estándar, tipado estático y compilación rápida |
| | TanStack Router 1.170 | Rutas por fichero, guardas y parámetros de búsqueda validados: filtros y pestañas viven en la URL |
| | TanStack Query 5.101 | Caché de datos del servidor, mutaciones y sondeo, sin gestor de estado global |
| | shadcn/ui 4 sobre Base UI 1.6, Tailwind CSS 4.3, Phosphor Icons | Componentes accesibles copiados al repositorio (sin dependencia opaca) y estilo utilitario |
| | react-hook-form 7.89 y zod 4.6 | Formularios y validación declarativa |
| | Recharts 3.8, date-fns 4.4, react-day-picker 10, cmdk 1.1, react-markdown 10 | Gráficas, fechas, paleta de comandos y renderizado de las respuestas del asistente |
| | oxlint 1.74 | Análisis estático |
| Backend (ambas APIs) | Python 3.14, FastAPI 0.139.2 (domain-api) y 0.141.1 (rag-api), Uvicorn 0.51 y 0.52 | API REST con validación declarativa, documentación OpenAPI automática, inyección de dependencias (usada para la autorización) y soporte nativo de `async` |
| | Pydantic 2.13, pydantic-settings 2.14 | Validación de entrada y salida, configuración por entorno y validación de la salida de los LLM |
| | SQLAlchemy 2.0.51 (asyncio) y asyncpg 0.31 | ORM maduro con constructor de consultas tipado; permite SQL complejo (subconsultas, `UPDATE … RETURNING`, `FOR UPDATE SKIP LOCKED`) sin escribir SQL como texto |
| | Alembic 1.18 | Migraciones, una cadena por servicio |
| | PyJWT 2.15 | JWT HS256 emitido por domain-api y validado por ambas APIs |
| | pytest 9.1, pytest-asyncio 1.4, httpx 0.28 | Pruebas de integración contra PostgreSQL real |
| domain-api | pwdlib 0.3 con Argon2id (argon2-cffi 25.1) | Hash de contraseñas |
| rag-api | pgvector 0.3.6 (cliente) | Tipo `vector` en SQLAlchemy |
| | google-genai 2.25 | LLM Gemini: chat y salida estructurada validada contra un esquema |
| | langchain-google-genai 4.4, langchain-text-splitters 1.1 | Vectores (embeddings) y troceado recursivo del texto |
| | pypdf 6.21, python-docx 1.2, openpyxl 3.1, python-pptx 1.0, filetype 1.2 | Extracción de texto por sección y detección del tipo real del fichero |
| | aioboto3 15.5, httpx 0.28 | S3 asíncrono; llamadas a domain-api |
| | cryptography 50 (Fernet) | Cifrado de la clave de API de Gemini en la base de datos |
| Datos | PostgreSQL 18 con pgvector (`pgvector/pgvector:pg18`; Azure Database for PostgreSQL Flexible Server en producción) | Una sola base de datos para datos relacionales, JSON y vectores. Las búsquedas por similitud pueden filtrar por permisos en la misma consulta y los borrados en cascada llegan también a los vectores |
| Ficheros | Garage 2.4.1 (compatible con S3), o disco local | Almacenamiento de objetos. Garage en lugar de MinIO porque el repositorio de la edición comunitaria de MinIO quedó archivado y sin imágenes oficiales; es la misma imagen en desarrollo y producción |
| IA | Google Gemini: `gemini-embedding-001` (768 dimensiones) y `gemini-3.8-flash` | Un solo proveedor para vectores y generación, con salida JSON validada contra un esquema. Va detrás de las interfaces `Embedder` y `LLM`, así que se puede sustituir |
| Infraestructura | Docker y Docker Compose (desarrollo); Azure Container Apps, Container Registry y nginx (producción); uv (Python) y pnpm (Node) | Entorno reproducible, imágenes `linux/amd64` y gestión de dependencias con *lockfile* |

<!-- TODO: verificar la versión mayor de la imagen de nginx y la versión de Node (la imagen de compilación del frontend usa node:24-alpine y nginx:alpine sin versión fija) -->

**Alternativas descartadas** (resumen de las más relevantes): una base de datos vectorial aparte (Qdrant, Pinecone…), por añadir otro sistema que desplegar y sincronizar y perder las claves foráneas y el borrado en cascada, cuando pgvector con HNSW basta para el volumen de una organización; `langchain-postgres` (`PGVector`), que crea sus propias tablas sin claves foráneas ni columnas de permisos, por lo que se usa una consulta SQL propia; un *broker* de mensajes (Redis, RabbitMQ, Celery), porque la cola en PostgreSQL es transaccional con los datos y suficiente para este volumen; avisar a rag-api desde domain-api con eventos o *webhooks*, que acopla los servicios y pierde cambios si rag-api está parado; guardar los ficheros en la base de datos (`bytea`), que infla la base y las copias de seguridad; que el LLM estime las horas, porque no conoce el ritmo real del equipo y no es explicable (se usa la mediana ponderada de tareas parecidas ya terminadas); y las respuestas del LLM en texto libre, difíciles de validar y de mostrar (se pide JSON con esquema y se validan las citas).

## 3.7. Interfaz de usuario

Este apartado describe la interfaz de usuario de Athena tal y como está implementada en el frontend (`apps/frontend/main-app/src`): la metodología seguida para representarla, la estructura general de la aplicación, el catálogo de pantallas con su ruta, sus casos de uso y su ficha, las capturas agrupadas por área y las particularidades de la interfaz. Los casos de uso se citan con la numeración de la sección 3.3 (UC-01 a UC-28) y las fichas con la numeración de la sección 3.3.4 (F-01 a F-15).

### 3.7.1. Metodología

En la fase de diseño se elaboraron 39 bocetos de baja fidelidad con draw.io (un fichero `PANT-xx.drawio` y su `PANT-xx.png` por pantalla) para fijar qué información y qué acciones debía contener cada pantalla y validarlo con los casos de uso. Esos bocetos guiaron la implementación, pero ya no representan la interfaz: durante el desarrollo cambiaron la navegación (barra lateral con secciones, selector de organización, paleta de comandos, asistente en una barra lateral derecha) y la composición de las pantallas (resúmenes con indicadores, pestañas con contador, formularios en panel lateral). Por ese motivo, la memoria muestra **capturas de la aplicación implementada**, tomadas con los datos de demostración (organizaciones «Analytics», «Plataforma de Datos» e «Ingeniería de Software»), con 1440 px de ancho y el tema claro. Los bocetos originales se conservan en `docs/archivo/memoria/bocetos/` (formatos `.drawio` y `.png`).

Convenciones:

- **PANT-xx** identifica una pantalla o un estado de una pantalla (un panel lateral, un diálogo, una ventana emergente). Los sufijos **b**, **c** y **d** son estados adicionales de la misma pantalla (por ejemplo, PANT-41b es la pestaña «Flujo» de la pantalla de análisis PANT-41).
- Los identificadores se han conservado de los bocetos para no romper las referencias de las fichas. **No se utilizan** PANT-17 a PANT-20 (configuración del flujo de trabajo por proyecto, funcionalidad retirada porque el flujo pasó a ser global y fijo, con cuatro estados y todas las transiciones permitidas) ni PANT-30 (informe de horas por proyecto, sustituido por la pestaña «Horas» de PANT-41). Los identificadores PANT-40 en adelante, y los sufijos, corresponden a pantallas o estados añadidos al implementar funcionalidades posteriores al análisis.
- Las columnas «N» de los campos en las fichas de la sección 3.3.4 numeran los campos de cada pantalla en el orden en que aparecen en ella.

### 3.7.2. Estructura general de la interfaz

#### Zona autenticada

Todas las pantallas, salvo `/login` (PANT-01), cuelgan de una ruta de diseño sin segmento propio (`/_authenticated`, en `apps/frontend/main-app/src/routes/_authenticated.tsx`) que las protege. Antes de cargar cualquiera de ellas comprueba que existe un token válido en el almacenamiento local y lo valida contra la API pidiendo el usuario actual. Si no hay token, está caducado, o la API responde 401 (token inválido o revocado) o 400 (cuenta desactivada), se borran las credenciales y se redirige a `/login?redirect=<ruta solicitada>`, con el parámetro saneado para evitar redirecciones a sitios externos. Un gancho de sesión cierra la sesión cuando el token caduca (la API no emite token de refresco) y sigue los inicios y cierres de sesión hechos en otras pestañas.

El diseño de la zona autenticada (`components/layouts/app-layout.tsx`) combina una barra lateral izquierda de navegación, una cabecera con la miga de pan, el contenido de la ruta activa y una barra lateral derecha, plegable, para el asistente. Se aprecia en las capturas PANT-02 (diseño sin el asistente) y PANT-36 (con el asistente abierto).

```mermaid
flowchart LR
    subgraph Nav["Barra lateral izquierda (plegable, Ctrl/Cmd+B)"]
        A1["Logotipo Athena Manager"]
        A2["Botón «Ir a…» (Ctrl/Cmd+K)"]
        A3["Mi espacio de trabajo"]
        A4["Conocimiento e IA"]
        A5["Personas"]
        A6["Plataforma (solo superadmin)"]
        A7["Tu perfil: selector de organización y menú de usuario"]
    end
    subgraph Main["Zona central"]
        B1["Cabecera: botón de plegado, miga de pan y logotipo del asistente"]
        B2["Contenido de la ruta activa"]
    end
    subgraph Asist["Barra lateral derecha (Ctrl/Cmd+J)"]
        C1["Athena Assistant"]
    end
    Nav --- Main --- Asist
```
*Figura 15: Estructura del diseño de la zona autenticada*

- **Barra lateral izquierda** (`components/app-sidebar.tsx`), plegable a iconos. En la parte superior muestra el logotipo «Athena. MANAGER» y el botón «Ir a…» (atajo Ctrl/Cmd+K), que abre la paleta de comandos. El contenido se organiza en las secciones «Mi espacio de trabajo» (Inicio, Proyectos, Análisis), «Conocimiento e IA» (Documentación, Búsqueda, Indexación), «Personas» (Usuarios, Equipos) y «Plataforma» (Organizaciones, Configuración), definidas en `components/nav-items.tsx`. Al pie, bajo la etiqueta «Tu perfil», están el selector de organización y el menú de usuario (Mi perfil, Modo oscuro/claro y Cerrar sesión).
- **Cabecera** de la zona central: botón de plegado de la barra lateral, miga de pan (`components/app-breadcrumb.tsx`, construida con el dato estático `breadcrumb` que declara cada ruta; puede ser un texto o un componente para etiquetas dinámicas como el nombre del proyecto, la clave de la tarea o el nombre del usuario) y, a la derecha, el logotipo de Athena, que muestra y oculta el asistente (Ctrl/Cmd+J).
- **Barra lateral derecha del asistente** (`components/assistant-sidebar.tsx`), de 28 rem de ancho, con su propio `SidebarProvider` para que ambos paneles se plieguen de forma independiente. Solo se monta si el usuario tiene el permiso `organization:read`.

#### Entradas del menú según el permiso

El menú se filtra con `filterNavItems`: las entradas que el usuario no puede usar no se dibujan y las secciones que quedan vacías desaparecen. Las reglas del cliente (`lib/permissions.ts`) son un espejo de las de la API, que es la que aplica realmente la autorización y responde 403; en la interfaz solo deciden qué se muestra. Los roles de organización son `admin` («Administrador»), `member` («Project Manager») y `contributor` («Miembro»); el superadministrador (`is_superadmin`) cumple cualquier permiso.

| Sección | Entrada | Ruta | Permiso | Rol mínimo en la organización |
|---|---|---|---|---|
| Mi espacio de trabajo | Inicio | `/` | ninguno | cualquiera |
| Mi espacio de trabajo | Proyectos | `/projects` | `projects:read` | Miembro |
| Mi espacio de trabajo | Análisis | `/analysis` | `projects:read` | Miembro |
| Conocimiento e IA | Documentación | `/documents` | `organization:read` | Miembro |
| Conocimiento e IA | Búsqueda | `/search` | `organization:read` | Miembro |
| Conocimiento e IA | Indexación | `/indexing` | `indexing:manage` | Administrador |
| Personas | Usuarios | `/members` | `members:read` | Project Manager |
| Personas | Equipos | `/teams` | `teams:read` | Project Manager |
| Plataforma | Organizaciones | `/admin/organizations` | `organizations:list-all` | superadministrador |
| Plataforma | Configuración | `/admin/settings` | `settings:manage` | superadministrador |

La sección «Plataforma» solo se calcula si el usuario es superadministrador (PANT-11 y PANT-43 muestran el menú completo de un superadministrador). Un usuario con el rol «Miembro» ve únicamente Inicio, Proyectos, Análisis, Documentación y Búsqueda, y no ve Indexación, Usuarios ni Equipos (PANT-49). El asistente no aparece en el menú: se abre desde el logotipo de la cabecera, el atajo de teclado o la paleta de comandos.

#### Selector de organización y paleta de comandos

El selector del pie de la barra lateral (`components/organization-switcher.tsx`) muestra la organización activa (nombre y descripción) y despliega la lista de organizaciones del usuario. Al elegir otra, `useSwitchOrganization` guarda su identificador (que el cliente envía como cabecera `X-Organization-Id` en cada petición) e invalida las consultas en caché salvo las propias del usuario, de modo que cada pantalla recarga sus datos. Es la implementación de UC-03 (cambiar de organización), que por eso no tiene pantalla propia; las organizaciones del usuario y su rol en cada una se consultan en PANT-51.

La paleta de comandos (`components/command-palette.tsx`, PANT-48) es un diálogo con un campo de búsqueda («Busca una página, un proyecto, una tarea o un comando…») que permite ir a cualquier página del menú permitida al usuario (grupo «Ir a»), ir a un proyecto de la organización activa (hasta 100, ordenados por nombre), abrir una tarea escribiendo su referencia (por ejemplo `ATH-12`) o buscar tareas por título (con un máximo de 10 resultados), cambiar de organización y ejecutar acciones (grupo «Acciones»: abrir el asistente, cambiar de tema, abrir «Mi perfil» y cerrar sesión).

#### Guardas de acceso por permiso

Hay tres mecanismos complementarios:

1. **Redirección a `/forbidden`.** Las rutas `/analysis` (`projects:read`), `/projects/plan/$draftId` (`projects:create`), `/members` y sus hijas (`members:read`), `/teams` y sus hijas (`teams:read`), `/documents` y `/search` (`organization:read`), `/indexing` (`indexing:manage`), `/admin/organizations` y `/admin/organizations/$organizationId` (`organizations:list-all`) y `/admin/settings` (`settings:manage`) llaman en su `beforeLoad` a `ensurePermission` (`lib/auth/route-guards.ts`). Si el usuario no tiene el permiso, se redirige con `replace` a `/forbidden`, que muestra «No tienes acceso a esta sección», un botón «Volver al inicio» y la miga «Sin acceso» (PANT-49).
2. **Estado de acceso denegado dentro de la página.** Si la API responde 403 después de cargar la ruta (por ejemplo, tras un cambio de rol con la pantalla abierta), la propia página muestra el componente `Forbidden` (`components/forbidden.tsx`).
3. **Puerta de proyecto.** `ProjectGate` carga el proyecto de `/projects/$projectId/...` una sola vez para todas sus pestañas y muestra los estados «Proyecto no encontrado» (404, PANT-50) o «sin acceso» (403). Dentro del proyecto, los botones de edición dependen del rol en el proyecto (`viewer`, mostrado como «Lector»; `member`, «Miembro»; `admin`, «Propietario»); los administradores de la organización tienen todos los roles de proyecto.

### 3.7.3. Catálogo de pantallas

La tabla lista las 54 capturas de la aplicación con la ruta real, comprobada en el árbol de rutas del frontend, los casos de uso que ejercita y la ficha de la sección 3.3.4 que la describe (guion si el caso de uso solo tiene ficha breve o no tiene ficha). Salvo que se indique otra cosa, los formularios (paneles laterales y diálogos) se abren sobre la página que figura en la columna «Ruta».

| ID | Pantalla | Ruta | Casos de uso | Ficha |
|---|---|---|---|---|
| PANT-01 | Inicio de sesión | `/login` | UC-01 | — |
| PANT-02 | Perfil · Datos personales | `/profile` (pestaña «Datos personales») | UC-02 | F-01 |
| PANT-03 | Perfil · Acceso y seguridad | `/profile?tab=security` | UC-02 | F-01 |
| PANT-51 | Perfil · Organizaciones | `/profile?tab=organizations` | UC-02, UC-03 | F-01 |
| PANT-11 | Organizaciones (plataforma) | `/admin/organizations` | UC-04 | — |
| PANT-37 | Nueva organización (panel lateral) | `/admin/organizations` | UC-04 | — |
| PANT-38 | Editar organización (panel lateral) | `/admin/organizations` y `/admin/organizations/$organizationId` | UC-04 | — |
| PANT-39 | Eliminar organización (diálogo) | `/admin/organizations` | UC-04 | — |
| PANT-04 | Usuarios de la organización | `/members` | UC-06 | F-02 |
| PANT-05 | Añadir usuario (cuenta existente) | `/members` (panel lateral) | UC-06 | F-02 |
| PANT-06 | Añadir usuario (cuenta nueva) | `/members` (panel lateral) | UC-06 | F-02 |
| PANT-07 | Detalle de usuario | `/members/$userId` | UC-06 | F-02 |
| PANT-08 | Quitar usuario (diálogo) | `/members/$userId` | UC-06 | F-02 |
| PANT-54 | Listado de equipos | `/teams` | UC-07 | F-02 |
| PANT-09 | Nuevo equipo (panel lateral) | `/teams` | UC-07 | F-02 |
| PANT-10 | Detalle de equipo | `/teams/$teamId` | UC-07 | F-02 |
| PANT-12 | Proyectos | `/projects` | UC-08 | F-03 |
| PANT-13 | Nuevo proyecto (panel lateral) | `/projects` | UC-08, UC-10 | F-03, F-04 |
| PANT-14 | Planificación · Planificación | `/projects/plan/$draftId` (pestaña «Planificación») | UC-10 | F-04 |
| PANT-14b | Planificación · «Basada en» | `/projects/plan/$draftId` (pestaña «Basada en») | UC-10 | F-04 |
| PANT-15 | Miembros del proyecto | `/projects/$projectId/members` | UC-09 | F-02 |
| PANT-16 | Añadir miembros al proyecto (panel lateral) | `/projects/$projectId/members` | UC-09 | F-02 |
| PANT-52 | Comentarios del proyecto | `/projects/$projectId/comments` | UC-15 | — |
| PANT-21 | Backlog | `/projects/$projectId` | UC-12, UC-14 | F-05 |
| PANT-22 | Tablero | `/projects/$projectId/board` | UC-13, UC-14 | F-06 |
| PANT-23 | Cerrar bug · resolución (diálogo) | `/projects/$projectId` y `/projects/$projectId/board` | UC-13 | F-06 |
| PANT-24 | Nueva tarea/bug/épica (panel lateral) | `/projects/$projectId` y `/projects/$projectId/board` | UC-12 | F-05 |
| PANT-25 | Detalle de tarea | `/projects/$projectId/tasks/$taskNumber` | UC-12, UC-14 | F-05 |
| PANT-26 | Detalle de bug | `/projects/$projectId/tasks/$taskNumber` | UC-14 | F-06 |
| PANT-53 | Actividad de la tarea | `/projects/$projectId/tasks/$taskNumber?tab=activity` | UC-14, UC-15 | — |
| PANT-29 | Registrar horas (panel lateral) | `/projects/$projectId/tasks/$taskNumber?tab=time` | UC-16 | F-08 |
| PANT-40 | Inicio | `/` | UC-11 | — |
| PANT-41 | Análisis · Horas | `/analysis` (pestaña «Horas») | UC-17 | F-15 |
| PANT-41b | Análisis · Flujo | `/analysis` (pestaña «Flujo») | UC-17 | F-15 |
| PANT-41c | Análisis · Estimaciones | `/analysis` (pestaña «Estimaciones») | UC-17 | F-15 |
| PANT-41d | Análisis · Backlog | `/analysis` (pestaña «Backlog») | UC-17 | F-15 |
| PANT-44 | Estimaciones del proyecto | `/projects/$projectId/estimates` | UC-19 | F-13 |
| PANT-28 | Sugerencia de estimación (ventana emergente) | formulario de tarea (`/projects/$projectId`) | UC-18 | F-05 |
| PANT-47 | Responsable sugerido (ventana emergente) | formulario de tarea (`/projects/$projectId`) | UC-20 | F-05 |
| PANT-27 | Sugerencias (propuestas de resolución de un bug) | `/projects/$projectId/tasks/$taskNumber?tab=proposals` | UC-21 | F-07 |
| PANT-45 | Relacionados | `/projects/$projectId/tasks/$taskNumber?tab=related` | UC-22 | — |
| PANT-46 | Menciones | `/projects/$projectId/tasks/$taskNumber?tab=mentions` | UC-23 | — |
| PANT-35 | Búsqueda semántica | `/search` | UC-26 | F-10 |
| PANT-36 | Asistente (barra lateral derecha) | sin ruta propia (sobre cualquier página; en la captura, sobre `/`) | UC-27 | F-11 |
| PANT-31 | Documentación | `/documents` (y `/projects/$projectId/documents`) | UC-24, UC-25 | F-09 |
| PANT-32 | Subir documento (panel lateral) | `/documents` | UC-24 | F-09 |
| PANT-33 | Editar documento (panel lateral) | `/documents` | UC-24 | F-09 |
| PANT-33b | Versiones de un documento (panel lateral) | `/documents` | UC-24 | F-09 |
| PANT-34 | Nueva carpeta (panel lateral) | `/documents` | UC-25 | F-09 |
| PANT-42 | Indexación | `/indexing` | UC-28 | F-14 |
| PANT-43 | Configuración de la plataforma | `/admin/settings` | UC-05 | F-12 |
| PANT-48 | Paleta de comandos | cualquier página (Ctrl/Cmd+K) | — | — |
| PANT-49 | Acceso denegado | `/forbidden` | — | — |
| PANT-50 | Elemento no encontrado (proyecto) | `/projects/$projectId` con un proyecto inexistente o ajeno | — | — |

Algunas funcionalidades no tienen pantalla propia y se resuelven dentro de las ya catalogadas: UC-03 (cambiar de organización) en el selector del pie de la barra lateral y en la entrada «Cambiar de organización» de la paleta de comandos (PANT-48); y los documentos de proyecto y de tarea, que reutilizan el explorador de PANT-31 acotado a ese ámbito (pestañas «Documentos»).

### 3.7.4. Capturas por área

#### 3.7.4.1. Acceso y cuenta

![PANT-01 Inicio de sesión](capturas/PANT-01.png)
*Figura 16: PANT-01 Inicio de sesión*

Tarjeta dividida en dos mitades: a la izquierda, el formulario con los campos «Correo electrónico» (marcador de posición `nombre@empresa.com`) y «Contraseña» (con icono para mostrarla u ocultarla) y el botón «Iniciar sesión»; a la derecha, una ilustración del emblema de Athena. Sobre la tarjeta aparecen el logotipo «Athena. MANAGER» y el lema «Conocimiento e inteligencia para gestionar tus proyectos». Es la única pantalla sin barra lateral.

![PANT-02 Perfil · Datos personales](capturas/PANT-02.png)
*Figura 17: PANT-02 Perfil · Datos personales*

Perfil del usuario: avatar con iniciales, nombre, correo y fecha de creación de la cuenta («Cuenta creada el 20 abr 2026»), y tres pestañas: «Datos personales», «Acceso y seguridad» y «Organizaciones» (con contador). La primera permite editar el «Nombre completo» (si se deja vacío se muestra el correo) y guardarlo con «Guardar».

![PANT-03 Perfil · Acceso y seguridad](capturas/PANT-03.png)
*Figura 18: PANT-03 Perfil · Acceso y seguridad*

La pestaña «Acceso y seguridad» agrupa dos formularios independientes: «Correo electrónico» (nuevo correo y «Contraseña actual» para confirmar, botón «Cambiar correo») y «Contraseña» («Contraseña actual», «Nueva contraseña», con la indicación «Al menos 8 caracteres», y «Repite la nueva contraseña», botón «Cambiar contraseña»).

![PANT-51 Perfil · Organizaciones](capturas/PANT-51.png)
*Figura 19: PANT-51 Perfil · Organizaciones*

La pestaña «Organizaciones» lista, bajo «Tus organizaciones», las organizaciones a las que pertenece el usuario (aquí, Analytics, marcada como «Activa», y Plataforma de Datos) con su descripción y su rol en cada una (insignia «Administrador»). Un texto recuerda que el rol en cada una lo decide un administrador de la organización.

#### 3.7.4.2. Plataforma

![PANT-11 Organizaciones](capturas/PANT-11.png)
*Figura 20: PANT-11 Organizaciones*

Listado de todas las organizaciones de la plataforma, visible solo para el superadministrador (en la captura, «Administrador de la plataforma», con la sección «Plataforma» en el menú). La tabla muestra nombre, descripción, número de usuarios y una insignia «Activa» en la organización seleccionada; incluye búsqueda por nombre o descripción, paginación y el botón «Nueva organización». Cada fila tiene un menú de acciones.

![PANT-37 Nueva organización](capturas/PANT-37.png)
*Figura 21: PANT-37 Nueva organización*

Panel lateral «Nueva organización» («Crea una organización vacía. Después podrás añadir a sus usuarios.») con los campos «Nombre» y «Descripción» (opcional) y los botones «Cancelar» y «Crear».

![PANT-38 Editar organización](capturas/PANT-38.png)
*Figura 22: PANT-38 Editar organización*

Panel lateral «Editar organización» con el nombre y la descripción de la organización ya rellenados, para cambiarlos y guardarlos con «Guardar». En la lista de fondo se aprecia la organización creada en la captura anterior.

![PANT-39 Eliminar organización](capturas/PANT-39.png)
*Figura 23: PANT-39 Eliminar organización*

Diálogo de confirmación «¿Eliminar Operaciones y Soporte?»: solo se pueden eliminar organizaciones vacías (hay que quitar antes a sus usuarios y eliminar sus equipos) y la acción no se puede deshacer. Botones «Cancelar» y «Eliminar» (en rojo).

#### 3.7.4.3. Personas y equipos

![PANT-04 Usuarios](capturas/PANT-04.png)
*Figura 24: PANT-04 Usuarios*

Listado de «Usuarios» de la organización activa. Dos tarjetas resumen el estado (20 usuarios, 19 activos y 1 desactivado; 3 administradores, que son el 15 % del total, y 8 Project Managers). Debajo, búsqueda por nombre o correo, botón «Añadir usuario» y una tabla ordenable con las columnas «Usuario», «Rol» y «Alta», con insignias de rol («Administrador», «Project Manager», «Miembro»), la marca «Desactivado», la marca «(tú)» y un menú de acciones por fila. Incluye paginación («1–10 de 20», «Por página»).

![PANT-05 Añadir usuario (cuenta existente)](capturas/PANT-05.png)
*Figura 25: PANT-05 Añadir usuario (cuenta existente)*

Panel lateral «Añadir usuario» con el «Correo electrónico» y el «Rol» (aquí, «Project Manager», con una descripción de lo que permite). Si el correo corresponde a una cuenta existente, el botón es «Añadir» y solo concede acceso a la organización.

![PANT-06 Añadir usuario (cuenta nueva)](capturas/PANT-06.png)
*Figura 26: PANT-06 Añadir usuario (cuenta nueva)*

Mismo panel con un correo sin cuenta: un aviso («No existe ninguna cuenta con ese correo») pide el «Nombre completo» y una «Contraseña inicial», que debe compartirse con la persona por un canal seguro, y el botón pasa a ser «Crear cuenta y añadir».

![PANT-07 Detalle de usuario](capturas/PANT-07.png)
*Figura 27: PANT-07 Detalle de usuario*

Detalle de un usuario: enlace de vuelta a «Usuarios», nombre con su rol («Miembro»), correo, fecha de alta, un menú de acciones y la pestaña «Equipos» (con contador) con los equipos a los que pertenece.

![PANT-08 Quitar usuario](capturas/PANT-08.png)
*Figura 28: PANT-08 Quitar usuario*

Diálogo «¿Quitar a Cristina Vega?»: la persona pierde el acceso a la organización y sale de todos sus equipos, pero su cuenta no se elimina. Botones «Cancelar» y «Quitar».

![PANT-54 Listado de equipos](capturas/PANT-54.png)
*Figura 29: PANT-54 Listado de equipos*

Listado de «Equipos» (grupos de trabajo de la organización) con cuatro tarjetas de resumen (número de equipos, tamaño medio, usuarios con equipo y sin equipo), búsqueda, botón «Nuevo equipo» y una tabla con «Equipo», «Miembros» y «Creado».

![PANT-09 Nuevo equipo](capturas/PANT-09.png)
*Figura 30: PANT-09 Nuevo equipo*

Panel lateral «Nuevo equipo» con «Nombre» (único en la organización) y «Descripción» (opcional), y los botones «Cancelar» y «Crear».

![PANT-10 Detalle de equipo](capturas/PANT-10.png)
*Figura 31: PANT-10 Detalle de equipo*

Detalle de un equipo: nombre, descripción, número de miembros y fecha de creación, y la pestaña «Miembros» (con contador) con el botón «Añadir miembros» y la lista de personas, cada una con un botón para sacarla del equipo.

#### 3.7.4.4. Proyectos y planificación

![PANT-12 Proyectos](capturas/PANT-12.png)
*Figura 32: PANT-12 Proyectos*

Listado de proyectos de la organización con búsqueda por nombre, clave o descripción y el botón «Nuevo proyecto». La tabla muestra la «Clave», el «Proyecto» (nombre y descripción), «Tu rol» en el proyecto («Propietario», «Miembro» o «Vía organización», cuando el usuario accede por ser administrador) y el número de «Miembros».

![PANT-13 Nuevo proyecto](capturas/PANT-13.png)
*Figura 33: PANT-13 Nuevo proyecto*

Panel lateral «Nuevo proyecto» con «Nombre», «Clave» (que numera las tareas y no se puede cambiar) y «Descripción» (opcional). Con una descripción de al menos 50 caracteres aparece, en amarillo, el botón «Proponer planificación», que solicita a la IA un borrador de épicas y tareas; «Crear» crea solo el proyecto.

![PANT-14 Planificación · Planificación](capturas/PANT-14.png)
*Figura 34: PANT-14 Planificación · Planificación*

Página de revisión de la propuesta («Planificación del nuevo proyecto»), con un aviso de que no se crea nada hasta que el usuario lo confirme. Tiene las pestañas «Proyecto», «Planificación» (con el número de tareas) y «Basada en». La pestaña de planificación resume «6 épicas · 18 tareas · total estimado 152h 30m», permite «Añadir épica» y muestra cada épica y cada tarea con título, estimación y descripción editables, una casilla para incluirla o no, y una nota con las tareas de proyectos anteriores que justifican la estimación sugerida. Un menú «···» ofrece «Crear proyecto con esta planificación», «Crear solo el proyecto» y «Descartar».

![PANT-14b Planificación · Basada en](capturas/PANT-14b.png)
*Figura 35: PANT-14b Planificación · Basada en*

La pestaña «Basada en» lista los proyectos parecidos de la organización en los que se apoya la propuesta (DASH, REPRT, SUPP y KPIS en la captura), cada uno con una barra y un porcentaje de similitud, su número de tareas y las horas reales frente a las estimadas.

![PANT-15 Miembros del proyecto](capturas/PANT-15.png)
*Figura 36: PANT-15 Miembros del proyecto*

Cabecera común de proyecto (clave, nombre, descripción, «Tu rol» y fecha de creación) y barra de pestañas «Backlog», «Tablero», «Miembros», «Comentarios», «Documentos» y «Estimaciones», cada una con su contador. La pestaña «Miembros» muestra el botón «Añadir miembros» y una tabla con «Miembro», «Rol» en el proyecto («Propietario», «Miembro», «Lector») y los «Equipos» de cada persona, con un menú de acciones por fila.

![PANT-16 Añadir miembros al proyecto](capturas/PANT-16.png)
*Figura 37: PANT-16 Añadir miembros al proyecto*

Panel lateral «Añadir miembros a Analítica de soporte»: se elige el rol («Añadir como», aquí «Miembro»), se busca entre los usuarios de la organización y se pulsa «Añadir» en cada uno. Las personas que ya participan muestran su rol actual en lugar del botón. El botón final es «Hecho».

![PANT-52 Comentarios del proyecto](capturas/PANT-52.png)
*Figura 38: PANT-52 Comentarios del proyecto*

Pestaña «Comentarios» del proyecto: conversación general (los comentarios sobre una tarea concreta van en su pestaña «Actividad»), con los comentarios de cada persona y fecha, y una caja «Escribe un comentario…» con el botón «Comentar» (⌘ + Enter para enviar).

#### 3.7.4.5. Trabajo: backlog, tablero, tarea y bug

![PANT-21 Backlog](capturas/PANT-21.png)
*Figura 39: PANT-21 Backlog*

Pestaña «Backlog» del proyecto. Barra con búsqueda por título o número, filtros «Cualquier responsable» y «Cualquier estado», el menú «Columnas» y el botón «Nuevo» (que ofrece Tarea, Bug o Épica). La tabla muestra «Clave», «Tipo», «Título», «Progreso», «Estado», «Prioridad», «Responsable» y «Fecha límite»; las épicas se despliegan y muestran su progreso (por ejemplo, 9/11) y sus tareas, el estado se cambia desde un selector en la propia fila, y los bugs llevan una insignia de severidad.

![PANT-22 Tablero](capturas/PANT-22.png)
*Figura 40: PANT-22 Tablero*

Pestaña «Tablero»: búsqueda, filtros «Cualquier responsable» y «Todas las épicas» y botón «Nueva tarea». Una columna por estado («Por hacer», «En curso», «En revisión», «Hecho», con contador) en la que se arrastran las tarjetas. Cada tarjeta muestra título, épica de origen, clave, tipo, prioridad, responsable y, en los bugs, la severidad («Bloqueante», «Menor»). Todas las transiciones entre estados están permitidas.

![PANT-23 Cerrar bug · resolución](capturas/PANT-23.png)
*Figura 41: PANT-23 Cerrar bug · resolución*

Diálogo «¿Cómo se resolvió?» que aparece al cerrar un bug: «Resolución» (aquí «Corregido»), «Versión corregida», «Causa raíz» y «Solución aplicada», todos opcionales, con la indicación de que sirven de referencia para proponer soluciones a bugs parecidos. Botones «Cancelar», «Cerrar sin documentar» y «Guardar y cerrar». En la captura se abrió desde el backlog (se ve la tabla de fondo); el mismo diálogo aparece al arrastrar un bug a «Hecho» en el tablero.

![PANT-24 Nueva tarea](capturas/PANT-24.png)
*Figura 42: PANT-24 Nueva tarea*

Panel lateral «Nueva tarea» (el mismo formulario para Tarea, Bug y Épica): «Tipo», «Título» y «Descripción», el bloque «DETALLES» («Estado», «Prioridad», «Responsable» con el botón «Sugerir», «Fecha límite») y el bloque «PLANIFICACIÓN» («Estimación» con su botón «Sugerir» y «Épica»). Los botones son «Cancelar», «Crear y añadir otra» y «Crear».

![PANT-25 Detalle de tarea](capturas/PANT-25.png)
*Figura 43: PANT-25 Detalle de tarea*

Detalle de la tarea SUPP-22: título, tipo, clave y épica a la que pertenece, descripción, un resumen con «Estado», «Prioridad», «Responsable» y «Estimación» (con la insignia amarilla de revisión «vs. parecidas») y las pestañas «Subtareas», «Actividad», «Horas», «Documentos», «Relacionados» y «Menciones», con contadores. La pestaña abierta muestra el progreso de las subtareas, cada una con su estado y su responsable, y un campo «Añadir subtarea y pulsar Enter».

![PANT-26 Detalle de bug](capturas/PANT-26.png)
*Figura 44: PANT-26 Detalle de bug*

Detalle del bug SUPP-45. Además del resumen, muestra la «Severidad» («Bloqueante»), los «Pasos para reproducir», el «Entorno», la «Versión afectada» y, si se ha documentado, la «Resolución» y la «Versión corregida» («Sin indicar»; «Sin documentar» en este caso). La barra de pestañas incorpora «Sugerencias», exclusiva de los bugs.

![PANT-53 Actividad de la tarea](capturas/PANT-53.png)
*Figura 45: PANT-53 Actividad de la tarea*

Pestaña «Actividad»: cronología que combina los eventos de la tarea (creación, asignación, cambios de estado y de prioridad, con autor y fecha) y los comentarios, filtrable con «Todo», «Comentarios» e «Historial». Al final, la caja «Escribe un comentario…» con el botón «Comentar».

![PANT-29 Registrar horas](capturas/PANT-29.png)
*Figura 46: PANT-29 Registrar horas*

Panel lateral «Registrar horas» sobre la pestaña «Horas» de una tarea: «Tiempo» (admite formatos como `1h 30m`, `1.5h`, `90m` o `2`), «Día» y «Comentario» (opcional). Registra el tiempo a nombre del usuario actual; con «Registrar» se guarda.

#### 3.7.4.6. Seguimiento y análisis

![PANT-40 Inicio](capturas/PANT-40.png)
*Figura 47: PANT-40 Inicio*

Página de inicio con el saludo «Hola de nuevo, Carmen», la fecha y la organización activa. Cuatro tarjetas de indicadores personales (tareas abiertas, en curso, vencidas y horas de esta semana, con comparación con la semana anterior), el bloque «Mis proyectos» (tarjetas con clave, rol, barra de progreso, porcentaje completado, tareas abiertas del usuario y número de miembros, y el enlace «Ver todos») y el bloque «Mis tareas», con las pestañas «Pendientes», «En curso» y «Por hacer», ordenadas por fecha límite y con el estado editable en la propia fila.

![PANT-41 Análisis · Horas](capturas/PANT-41.png)
*Figura 48: PANT-41 Análisis · Horas*

Página «Análisis» con selector de proyecto, selector de periodo («Todo el proyecto») y cuatro pestañas guardadas en la URL: «Horas», «Flujo», «Estimaciones» y «Backlog». «Horas» muestra tarjetas (horas registradas, estimado, consumido del estimado, media semanal), el gráfico «Horas por semana y persona» (una capa por persona) y los desgloses «Por persona» y «Por épica». La captura corta la parte inferior de estos dos últimos gráficos.

![PANT-41b Análisis · Flujo](capturas/PANT-41b.png)
*Figura 49: PANT-41b Análisis · Flujo*

Pestaña «Flujo»: gráfico de área «Flujo de tareas» con las tareas y bugs creados y terminados cada semana y el resumen «68 creadas y 46 terminadas en el periodo».

![PANT-41c Análisis · Estimaciones](capturas/PANT-41c.png)
*Figura 50: PANT-41c Análisis · Estimaciones*

Pestaña «Estimaciones»: gráfico de dispersión «Estimado frente a real» (un punto por tarea o bug terminado, con la diagonal de estimación exacta) y la conclusión «28 de 39 tomaron más tiempo del estimado».

![PANT-41d Análisis · Backlog](capturas/PANT-41d.png)
*Figura 51: PANT-41d Análisis · Backlog*

Pestaña «Backlog»: tres tarjetas («Vencidas», «Sin estimar» y «Sin descripción») y el gráfico de barras «Tareas por estado» con el total de tareas y bugs.

![PANT-44 Estimaciones del proyecto](capturas/PANT-44.png)
*Figura 52: PANT-44 Estimaciones del proyecto*

Pestaña «Estimaciones» del proyecto (resaltada con el color de las funciones de IA). Lista las tareas terminadas cuya estimación queda fuera de lo que costaron tareas parecidas, de la más alejada a la menos, e indica cuántas se han revisado. Cada fila muestra la clave y el título, el tiempo estimado, el real y el rango de las parecidas, y una insignia «Por encima» o «Por debajo».

#### 3.7.4.7. Inteligencia artificial: sugerencias, propuestas, relacionados, menciones, búsqueda y asistente

![PANT-28 Sugerencia de estimación](capturas/PANT-28.png)
*Figura 53: PANT-28 Sugerencia de estimación*

Ventana emergente «Estimación sugerida» abierta con el botón amarillo «Sugerir» junto al campo «Estimación» del formulario de tarea. Muestra el valor sugerido (9h 30m), su rango y la confianza («Confianza media»), y la lista «Basada en» de tareas parecidas ya terminadas con su estimación y su tiempo real. El valor solo pasa al formulario al pulsar «Usar».

![PANT-47 Responsable sugerido](capturas/PANT-47.png)
*Figura 54: PANT-47 Responsable sugerido*

Ventana emergente «Responsable sugerido» abierta con el botón «Sugerir» del campo «Responsable»: lista a las personas que terminaron tareas parecidas, con el número de tareas y sus claves, y un botón «Usar» por persona. Se indica que es solo una sugerencia.

![PANT-27 Sugerencias de resolución de un bug](capturas/PANT-27.png)
*Figura 55: PANT-27 Sugerencias de resolución de un bug*

Pestaña «Sugerencias» del bug: «Propuestas de resolución» generadas con IA a partir de bugs anteriores, con el botón «Regenerar». Cada propuesta muestra su confianza («Confianza alta», con barra y porcentaje), la «Causa probable», los pasos propuestos y los bugs anteriores en los que se basa. Las propuestas son consultivas: nunca se escriben en el bug, y el usuario las valora como «Útil» o «No útil».

![PANT-45 Relacionados](capturas/PANT-45.png)
*Figura 56: PANT-45 Relacionados*

Pestaña «Relacionados» de una tarea, en dos columnas calculadas a partir del índice: «Tareas parecidas» y «Documentos». Cada elemento indica su clave o título, el proyecto o el ámbito del documento y una barra con el porcentaje de similitud. Es de solo lectura.

![PANT-46 Menciones](capturas/PANT-46.png)
*Figura 57: PANT-46 Menciones*

Pestaña «Menciones» de una tarea (en la captura, ETL-53 de la organización «Plataforma de Datos»): lista las tareas y comentarios que la nombran por su clave, con un extracto de texto y el proyecto de origen. Es de solo lectura.

![PANT-35 Búsqueda semántica](capturas/PANT-35.png)
*Figura 58: PANT-35 Búsqueda semántica*

Página «Búsqueda semántica»: un campo de consulta en lenguaje natural y tres filtros («Todos los orígenes», proyecto o «Toda la organizacion» y número de resultados). Los resultados se ordenan por relevancia; cada tarjeta indica el tipo de origen («Tarea»), una barra con el porcentaje de similitud, la clave y el fragmento encontrado.

![PANT-36 Asistente](capturas/PANT-36.png)
*Figura 59: PANT-36 Asistente*

Barra lateral derecha del asistente abierta sobre la página de inicio. Contiene el hilo de mensajes (la pregunta del usuario y la respuesta en Markdown con referencias numeradas) y, bajo la respuesta, las fuentes como etiquetas con la clave de cada tarea. Abajo, el cuadro de entrada («Pregunta sobre tareas, bugs, comentarios, historial y documentos…»), un botón para reiniciar la conversación, el selector «Todos los proyectos» para limitar la pregunta a un proyecto y el botón de envío en amarillo.

#### 3.7.4.8. Documentación

![PANT-31 Documentación](capturas/PANT-31.png)
*Figura 60: PANT-31 Documentación*

Explorador «Documentación» (documentos de la organización, de sus proyectos y de sus tareas). Cuatro tarjetas de resumen (documentos, almacenamiento, estado de la búsqueda y documentos con incidencias), un buscador por título, descripción, fichero o código, el selector «Todos los ámbitos» y los botones «Nueva carpeta» y «Subir documento». A la izquierda hay un árbol («Todos los documentos», «Organización», «Proyectos») y a la derecha la lista, ordenable, con versión, tamaño, antigüedad, autor y un menú de acciones.

![PANT-32 Subir documento](capturas/PANT-32.png)
*Figura 61: PANT-32 Subir documento*

Panel lateral «Subir documento»: «Subir a» (organización o proyecto), «Fichero» (PDF, Word, Excel, PowerPoint, Markdown, texto o CSV, máximo 50 MB), «Título» (por defecto, el nombre del fichero) y «Descripción». El documento se procesa en segundo plano para que la búsqueda y la IA puedan usarlo.

![PANT-33 Editar documento](capturas/PANT-33.png)
*Figura 62: PANT-33 Editar documento*

Panel lateral «Editar documento» con «Título», «Descripción» y «Carpeta», y los botones «Cancelar» y «Guardar».

![PANT-33b Versiones de un documento](capturas/PANT-33b.png)
*Figura 63: PANT-33b Versiones de un documento*

Panel lateral «Versiones de Catálogo oficial de KPI»: historial de versiones con el nombre del fichero, tamaño, antigüedad y autor, el estado de indexación («En búsqueda») y un botón de descarga. Un texto indica que la búsqueda usa la última versión procesada correctamente.

![PANT-34 Nueva carpeta](capturas/PANT-34.png)
*Figura 64: PANT-34 Nueva carpeta*

Panel lateral «Nueva carpeta» («Agrupa documentos relacionados.») con «Crear en» (la organización o un proyecto) y «Nombre», y los botones «Cancelar» y «Guardar».

#### 3.7.4.9. Indexación y configuración

![PANT-42 Indexación](capturas/PANT-42.png)
*Figura 65: PANT-42 Indexación*

Página «Indexación», solo para administradores. Muestra el «Nivel de indexación» en un gráfico radial con un anillo por tipo de contenido (proyectos, tareas, historial de tareas, comentarios y documentos) y el panel «Elementos sin indexar y excluidos». Debajo, una tabla con búsqueda y filtros «Todos los tipos» y «Todos los estados», selección múltiple y las columnas «Tipo», «Elemento», «Ámbito», «Estado», «Fragmentos» y «Última indexación». El botón «Reindexar» despliega las opciones «Pendientes» y «Seleccionados».

![PANT-43 Configuración de la plataforma](capturas/PANT-43.png)
*Figura 66: PANT-43 Configuración de la plataforma*

Página «Configuración» (ajustes que afectan a todas las organizaciones), solo para el superadministrador. La tarjeta «Indexación e IA» contiene la «API key de Google» (solo indica si está «Configurada» y de dónde procede; nunca se muestra y un campo permite sustituirla), el interruptor «Indexación automática» y la fecha y el autor de la última modificación. «Guardar» se activa al cambiar algo.

#### 3.7.4.10. Transversales

![PANT-48 Paleta de comandos](capturas/PANT-48.png)
*Figura 67: PANT-48 Paleta de comandos*

Paleta de comandos abierta sobre la página de inicio con Ctrl/Cmd+K: un campo de búsqueda («Busca una página, un proyecto, una tarea o un comando…») y el grupo «Ir a», con las páginas del menú y su sección. Debajo continúan, con el desplazamiento, los proyectos, «Cambiar de organización» y las acciones.

![PANT-49 Acceso denegado](capturas/PANT-49.png)
*Figura 68: PANT-49 Acceso denegado*

Pantalla `/forbidden` vista con un usuario con rol «Miembro»: el menú solo ofrece Inicio, Proyectos, Análisis, Documentación y Búsqueda, y el contenido muestra «No tienes acceso a esta sección», una explicación y el botón «Volver al inicio». La miga de pan es «Sin acceso».

![PANT-50 Elemento no encontrado](capturas/PANT-50.png)
*Figura 69: PANT-50 Elemento no encontrado*

Estado «Proyecto no encontrado» de la puerta de proyecto: el proyecto puede haberse eliminado, pertenecer a otra organización o no incluir al usuario. Ofrece el botón «Volver a proyectos».

### 3.7.5. Particularidades de la interfaz

Las observaciones siguientes se han comprobado en las capturas y en el código del frontend.

- **Color de las funciones de IA.** Todo lo que invoca o muestra resultados de IA usa un mismo color ámbar (variable `--ai`): los botones «Proponer planificación» (PANT-13), «Sugerir» (PANT-24, PANT-28, PANT-47) y «Regenerar» (PANT-27), la insignia de revisión de la estimación (PANT-25), el icono de las pestañas «Sugerencias», «Relacionados», «Menciones» y «Estimaciones», y el borde del cuadro de entrada del asistente (PANT-36).
- **Formularios en panel lateral.** Las altas y ediciones se hacen en un panel que se desliza desde la derecha sobre la página atenuada (usuarios, equipos, proyectos, tareas, horas, documentos, carpetas y organizaciones), y los avisos y confirmaciones en diálogos centrados (PANT-08, PANT-23, PANT-39). Todos los formularios se envían con Ctrl/Cmd+Intro, atajo que se muestra en el botón principal (`⌘↵`).
- **Estado en la URL.** Las pestañas (`?tab=` en el perfil y en el detalle de tarea), los filtros, la ordenación y la paginación de las tablas, y el contexto de la página de documentos y de análisis se guardan en la URL, de modo que un enlace reproduce la vista (`hooks/use-url-tab.ts`, `lib/list-search.ts`). Los valores por defecto no se escriben en ella.
- **Contadores y barras de progreso.** Las pestañas llevan un contador (`components/tab-count.tsx`; en «Horas» muestra la duración, por ejemplo `15h`), las listas de usuarios, equipos y documentos van precedidas de tarjetas de resumen con indicadores, y el progreso se representa con barras: subtareas de una épica o de una tarea (PANT-21, PANT-25), avance de cada proyecto en el inicio (PANT-40) y similitud en relacionados, búsqueda y planificación (PANT-14b, PANT-35, PANT-45).
- **Revisión de la estimación en la propia tarea.** Cuando una tarea terminada tiene una estimación fuera del rango de las parecidas, la tarea muestra junto a la «Estimación» una insignia «vs. parecidas» con una flecha y el rango de referencia (PANT-25), y la pestaña «Estimaciones» del proyecto reúne todas ellas (PANT-44).
- **Tema claro y oscuro.** La interfaz define los dos temas con variables CSS (`index.css`); se cambia desde el menú de usuario («Modo oscuro»/«Modo claro») o desde la paleta de comandos. Todas las capturas están tomadas con el tema claro.
- **Asistente en la barra lateral derecha.** El asistente no es una página: es un panel que se muestra y oculta con el logotipo de la cabecera o con Ctrl/Cmd+J sobre cualquier pantalla (PANT-36). El hilo vive en el navegador y no se guarda en el servidor; permite limitar la pregunta a un proyecto y reiniciar la conversación.
- **Etiquetas distintas de las de los bocetos.** La pestaña de propuestas de un bug se llama «Sugerencias» (la ruta usa `tab=proposals`), la de tiempo es «Horas», en las épicas la pestaña de hijos es «Tareas y bugs» y las altas se hacen con el botón «Nuevo» (Tarea, Bug o Épica) en el backlog y «Nueva tarea» en el tablero.
- **Pequeñas erratas de texto.** Dos etiquetas de la página de búsqueda carecen de tilde en el código («Busqueda» en la miga de pan y «Toda la organizacion» en el filtro de ámbito, PANT-35); están pendientes de corregir. <!-- TODO: corregir las dos etiquetas sin tilde en el frontend (routes/_authenticated/search/index.tsx y pages/search/semantic-search-page.tsx) antes de repetir las capturas, o dejarlas indicadas como limitación -->

# 4. Implementación

En este capítulo se explica cómo se ha construido Athena, desde el entorno de desarrollo hasta el despliegue en producción. Se describen las herramientas, la configuración inicial, la implementación del backend de gestión, el modelo de datos y las migraciones, la autenticación multiorganización, el frontend, cada una de las funciones de inteligencia artificial, el despliegue en Azure y la estrategia de calidad y pruebas.

## 4.1. Entorno de desarrollo y herramientas

El desarrollo se ha realizado íntegramente en un entorno local macOS, configurado para ser lo más cercano posible al de producción. La tabla resume las herramientas empleadas.

| Ámbito | Herramienta | Uso |
|---|---|---|
| Control de versiones | Git y GitHub (`jfreirer/athena-project`), ramas `dev` y `main` | Historial de cambios con 111 commits y *pull requests* en las primeras etapas |
| Gestión de dependencias Python | `uv` (con `uv.lock`) | Entornos reproducibles de `domain-api` y `rag-api` (Python 3.14) |
| Gestión de dependencias web | `pnpm` (con `pnpm-lock.yaml`) | Dependencias de `main-app` |
| Infraestructura local | Docker Compose | PostgreSQL 18 con pgvector, almacenamiento S3 (Garage) e interfaz web de Garage |
| Frontend | Vite 8, TypeScript 6, oxlint | Servidor de desarrollo, compilación, tipado y análisis estático |
| Pruebas | pytest, pytest-asyncio, httpx | Pruebas de integración de los dos servicios |
| Diagramas | draw.io y Mermaid | Diagramas de diseño y prototipos de pantallas |
| Despliegue | Docker (buildx), Azure Container Registry, Azure Container Apps | Imágenes y entorno de producción |

<!-- TODO: indicar el editor/IDE utilizado (el repositorio incluye una carpeta .vscode) y las herramientas de asistencia con IA empleadas durante el desarrollo (existe un opencode.json), conforme a la normativa de la asignatura. -->

### 4.1.1. Infraestructura local con Docker Compose

El fichero `infra/docker/docker-compose.yml` define tres servicios:

| Servicio | Imagen | Puertos | Función |
|---|---|---|---|
| `athena-postgres` | `pgvector/pgvector:pg18` | 54320 → 5432 | Base de datos relacional y vectorial; los datos se guardan en `data/docker-postgres` (ignorado por Git) |
| `athena-garage` | `dxflrs/garage:v2.4.1` | 3900 (S3), 3903 (administración) | Almacenamiento compatible con S3 en un único nodo, con el bucket `athena-documents` creado al arrancar |
| `athena-garage-webui` | `khairul169/garage-webui:1.1.0` | 3909 | Interfaz web para inspeccionar el almacenamiento |

Las credenciales del compose son valores fijos de desarrollo; en producción se sustituyen (apartado 4.8). Para cargar documentos de demostración sin pasar por la API se dispone de `infra/docker/seed_documents.py`, que sube los ficheros a Garage y registra los documentos en la base de datos con estado `not_indexed`.

### 4.1.2. Arranque del entorno

El procedimiento completo de puesta en marcha se recoge en el anexo 9.7. En resumen: se levanta Docker Compose, se aplican las migraciones de `domain-api` y después las de `rag-api` (la segunda depende de la primera), se arrancan las dos APIs y el *worker* de `rag-api`, y se arranca el servidor de desarrollo de Vite. Los usuarios iniciales se crean con el script `app.scripts.create_user` (con la opción `--superadmin` para el administrador de la plataforma).

## 4.2. Configuración de los proyectos

### 4.2.1. Backend

Los dos servicios son aplicaciones FastAPI independientes, cada una con su `pyproject.toml`, su entorno `uv` y su fichero `.env.example`. La configuración se carga con `pydantic-settings` desde variables de entorno o un `.env`, y es tipada: si falta una variable obligatoria (como el secreto JWT, de al menos 32 caracteres), la aplicación no arranca.

Los aspectos comunes a ambos servicios son:

- **Sesión de base de datos asíncrona** (`app/core/database.py`): un motor de SQLAlchemy con `asyncpg` y una `AsyncSession` por petición, inyectada con `Depends(get_db)`, con `expire_on_commit=False`.
- **Seguridad** (`app/core/security.py`): codificación y validación de JWT (PyJWT, HS256) con el mismo secreto en ambos servicios.
- **Paginación y listados** (`app/core/pagination.py`, `app/core/listing.py`): parámetros de página, orden y búsqueda reutilizables por todos los módulos, con desempate para que las páginas sean estables y con los comodines de `LIKE` escapados.
- **CORS** configurable por variable de entorno.

### 4.2.2. Frontend

La SPA se crea con Vite y el *plugin* de TanStack Router, que genera el árbol de rutas a partir de los ficheros de `src/routes`. Tailwind CSS 4 se integra mediante su *plugin* de Vite y los componentes base proceden de shadcn/ui sobre Base UI (preset registrado en el README del repositorio). Las URL de las dos APIs se configuran con `VITE_DOMAIN_API_URL` y `VITE_RAG_API_URL`; al ser variables de tiempo de compilación, cambiarlas obliga a reconstruir la imagen.

## 4.3. Implementación del backend de gestión (`domain-api`)

### 4.3.1. Organización del código

El código se organiza por **módulo funcional** y, dentro de cada módulo, por **capa**. Los módulos actuales son:

| Módulo | Responsabilidad |
|---|---|
| `auth` | Inicio de sesión (OAuth2 *password flow*) y emisión del JWT |
| `users` | Perfil propio, cambio de correo y de contraseña |
| `organizations` | Organizaciones de la plataforma y organización activa |
| `memberships` | Miembros de una organización y sus roles |
| `teams` | Equipos y miembros de equipo |
| `projects` | Proyectos y miembros de proyecto |
| `workflows` | Estados fijos del flujo de trabajo (definidos en código) |
| `tasks` | Épicas, tareas, bugs y subtareas con sus detalles |
| `time_entries` | Imputación de tiempo e informe |
| `comments` | Comentarios de proyecto y de tarea |
| `activity` | Historial de cambios de las tareas |
| `planning` | Creación de un proyecto con épicas y tareas a partir de un plan |
| `analysis` | Análisis del proyecto: flujo, estimado frente a real y backlog |
| `home` | Resumen, tareas, proyectos y actividad del usuario para el panel de inicio |
| `internal` | Consultas de solo lectura para `rag-api`, con token de servicio |

Cada módulo sigue el mismo reparto de responsabilidades:

| Capa | Ficheros | Responsabilidad |
|---|---|---|
| Presentación | `router.py`, `schemas.py`, `dependencies.py` | Rutas HTTP, validación de entrada y salida, autorización, traducción de excepciones de dominio a códigos HTTP y *commit* |
| Negocio | `service.py`, `exceptions.py` | Reglas del dominio, coordinación de repositorios, SAVEPOINTs e historial |
| Acceso a datos | `repository.py`, `models.py` | Construcción y ejecución de consultas; mapeo objeto-relacional |

Las dependencias apuntan solo hacia abajo y la capa de negocio no conoce HTTP: lanza excepciones de dominio (`TaskNotFound`, `TransitionNotAllowed`…) y el *router* decide el código de respuesta. Gracias a esto, los servicios se reutilizan desde los scripts de línea de comandos (`create_user`, `set_superadmin`) y desde otros servicios, como ocurre con la creación de proyectos desde un plan.

### 4.3.2. Reglas de negocio destacadas

- **Jerarquía de trabajo.** Épica, tarea, bug y subtarea comparten una única tabla (`tasks`) con un discriminador `type`. Una épica no tiene padre; una tarea o un bug pueden colgar de una épica; una subtarea cuelga siempre de una tarea o de un bug. Parte de la regla la comprueba la base de datos y parte el servicio.
- **Numeración atómica.** Cada proyecto tiene una clave (por ejemplo `ATH`) y un contador; el número de una tarea nueva se obtiene con un `UPDATE … RETURNING` que bloquea la fila del proyecto hasta el *commit*, de modo que dos altas simultáneas nunca obtienen el mismo número y los identificadores (`ATH-12`) no se reutilizan.
- **Flujo de estados.** Los cuatro estados (por hacer, en curso, en revisión, hecho) y su categoría están definidos en código (`workflows/statuses.py`); todas las transiciones entre estados distintos están permitidas. Una tarea no puede quedar en «hecho» con subtareas sin terminar según el servicio de tareas. <!-- TODO: verificar esta última regla en tasks/service.py antes de mantenerla -->
- **Resolución de bugs.** Al cerrar un bug se pueden documentar la resolución (`fixed`, `duplicate`, `cannot_reproduce`, `wont_fix`, `works_as_designed`), la causa raíz, un resumen de la solución y la versión en que se corrigió. Son opcionales para no frenar el cierre, pero alimentan las propuestas de resolución futuras.
- **Historial.** Cada cambio de una tarea genera un evento (`ActivityRecorder`) en la misma transacción que el cambio, de modo que nunca se guarda un cambio sin su evento. Los campos de texto largo registran solo que han cambiado, sin sus valores.
- **Tiempo.** Las imputaciones se guardan por usuario y día en minutos; la base de datos rechaza imputar horas a una épica. Solo el autor o un propietario del proyecto pueden editar o borrar una imputación.
- **Análisis** (`analysis`). Calcula, para un periodo opcional, el flujo semanal (tareas y bugs creados y completados), la comparación entre lo estimado y el tiempo real de las tareas terminadas, y el estado del backlog (por estado, vencidas, sin estimación y sin descripción).
- **Inicio** (`home`). Agrega para el usuario en la organización activa las tareas asignadas sin terminar (en curso, vencidas, próximas a vencer en 7 días), los proyectos de los que es miembro y el tiempo imputado esta semana y la anterior.
- **Planificación** (`planning`). `POST /projects/from-plan` crea un proyecto con sus épicas y tareas en una única transacción, reutilizando los servicios de proyectos y tareas, de modo que se aplican las mismas validaciones que en la creación manual.

### 4.3.3. Acceso a datos y transacciones

Los repositorios usan **SQLAlchemy 2.0 en estilo asíncrono** (`select()`, `update()`, `delete()`, `join`, subconsultas) y no escriben SQL como texto, de modo que todos los valores viajan como parámetros. No se emplea `relationship()` ni carga perezosa: en SQLAlchemy asíncrono, acceder a una relación no cargada falla y la carga perezosa ocultaría consultas N+1; los repositorios traen lo necesario con *joins* explícitos. Un listado de tareas obtiene, en una sola consulta, la tarea, su estado, su padre, el asignado, los detalles de bug y varios contadores.

La gestión de transacciones sigue el patrón de unidad de trabajo por petición:

1. `get_db()` abre la sesión y la primera consulta inicia la transacción.
2. Los repositorios nunca hacen *commit*: añaden objetos y hacen `flush`.
3. Los servicios envuelven en un SAVEPOINT (`db.begin_nested()`) las escrituras que pueden chocar con otra petición; un `IntegrityError` solo deshace el SAVEPOINT y se traduce a una excepción de dominio con un mensaje claro.
4. El *router* hace `commit` al final; si algo falla antes, la sesión se cierra sin *commit* y PostgreSQL deshace todo.

## 4.4. Modelo de datos y migraciones

El diseño del modelo de datos se describe en el apartado 3.5. En la implementación, cada servicio es dueño de su schema y de su cadena de migraciones de Alembic:

| Servicio | Schema | Tablas | Migraciones | Versión actual |
|---|---|---|---|---|
| `domain-api` | `core` | 12 | 19 | `5c1e7a9b3d20` |
| `rag-api` | `rag` | 12 | 9 | `e4b8c2f1a7d3` |

Las migraciones se han ido generando a medida que se implementaban los módulos, lo que ha permitido validar cada parte del modelo antes de avanzar y detectar de forma temprana las diferencias entre el diseño y la implementación. Algunos hitos de la evolución del modelo (apartado 3.5.5) son la conversión de los usuarios en cuentas globales con membresías, la reducción y posterior ampliación de los roles de organización, la simplificación del flujo de trabajo (de configurable por proyecto, a global y, finalmente, a cuatro estados definidos en código) y, en `rag-api`, la creación y la posterior retirada de las tablas de conversaciones del asistente.

Todas las claves primarias son UUID v7 generados por la base de datos (`uuidv7()`), no adivinables y ordenables por tiempo; las fechas son `TIMESTAMPTZ`; los enumerados se guardan como `VARCHAR` con restricción `CHECK`; y las claves foráneas entre tablas de una organización son compuestas e incluyen `organization_id` (o `project_id`), de modo que la propia base de datos impide mezclar datos de organizaciones distintas.

Para el despliegue se mantiene además `infra/deploy/database/01_schema.sql`, un script que crea toda la base de datos desde cero (24 tablas, índices y claves foráneas) y anota en `alembic_version` las revisiones actuales de ambos schemas, de modo que las migraciones posteriores se aplican de forma incremental.

## 4.5. Autenticación, multiorganización y permisos

### 4.5.1. Flujo de acceso

1. El usuario envía su correo y su contraseña a `POST /auth/token` (OAuth2 *password flow*). `domain-api` comprueba la contraseña con Argon2id y devuelve un JWT firmado con HS256, con caducidad de 8 horas y el identificador del usuario como `sub`.
2. El frontend guarda el token en `localStorage` y lo envía en la cabecera `Authorization: Bearer` a las dos APIs. Un guardián de sesión cierra la sesión cuando el token caduca y sincroniza los inicios y cierres de sesión entre pestañas; no hay *refresh token*, decisión de simplicidad recogida en el anexo 9.4.
3. Al entrar en el área autenticada, la SPA valida el token contra la API y obtiene las organizaciones del usuario. La **organización activa** se guarda en el cliente y se envía en cada petición en la cabecera `X-Organization-Id`; no viaja en el token, de modo que cambiar de organización no obliga a pedir otro. Cada petición comprueba de nuevo la pertenencia del usuario a esa organización.

### 4.5.2. Usuarios globales y membresías

Un usuario es una cuenta global; su pertenencia a una organización, con su rol, es una **membresía**. Un mismo usuario puede ser administrador en una organización y miembro en otra con una sola cuenta. Los equipos (`team_members`) y los miembros de proyecto (`project_members`) dependen de la membresía mediante claves foráneas compuestas, de modo que quitar a una persona de la organización la quita en cascada de sus equipos y proyectos. El superadministrador es un indicador de la cuenta (`is_superadmin`), no un rol de membresía.

### 4.5.3. Autorización declarada en la firma de cada endpoint

La autorización se expresa con dependencias de FastAPI en los parámetros de la función del endpoint; si alguna falla, la petición termina antes de ejecutar su cuerpo.

| Dependencia | Comprueba | Resultado ante fallo |
|---|---|---|
| `CurrentUser` | JWT válido y usuario activo | 401 |
| `CurrentTenant` | Cabecera `X-Organization-Id` y membresía (un superadministrador pasa siempre) | 400 / 403 |
| `OrganizationReader`, `ProjectCreator` | Rol `member` de la organización o superior | 403 |
| `AdminTenant`, `SuperAdmin` | Rol `admin` en la organización; indicador de superadministrador | 403 |
| `ProjectViewer`, `ProjectContributor`, `ProjectAdmin` | El proyecto pertenece a la organización y el usuario tiene rol de proyecto `viewer`, `member` o `admin` (un administrador de la organización los cumple todos) | 404 / 403 |

El rol de proyecto de un usuario con rol de organización `contributor` queda limitado a `member`. `rag-api` replica estas reglas leyendo `core` (`users`, `memberships`, `projects`, `project_members`), y un conjunto de pruebas comprueba que responde igual que `domain-api` (la duplicación y su riesgo se recogen en el anexo 9.5).

### 4.5.4. Medidas adicionales

- **Contraseñas** con Argon2id (`pwdlib`), con rehash al iniciar sesión si los parámetros cambian, y verificación de un hash ficticio cuando el correo no existe para igualar los tiempos de respuesta.
- **Cambio de correo y de contraseña** que exigen la contraseña actual.
- **Protección del último administrador** de una organización mediante un bloqueo `SELECT … FOR UPDATE`.
- **Scripts de administración** `create_user` y `set_superadmin`, que son la única vía para crear el primer superadministrador y promover o degradar una cuenta existente.
- **Comunicación entre servicios** con un token de servicio (`X-Internal-Token`) para los endpoints `/internal/*`, que reciben ya filtrados la organización y los proyectos autorizados por `rag-api`.

## 4.6. Implementación del frontend (`main-app`)

### 4.6.1. Estructura

La SPA está organizada en capas con responsabilidades separadas:

| Capa | Carpeta | Responsabilidad |
|---|---|---|
| Rutas | `src/routes` | Rutas por fichero (TanStack Router); `beforeLoad` con guardas de sesión y permisos; filtros, paginación y pestañas validados en la URL |
| Páginas y componentes | `src/pages/<área>`, `src/components` | Pantallas por área (proyectos, tablero, backlog, detalle de tarea, análisis, búsqueda, documentos, indexación, equipos, miembros, perfil, administración) y componentes compartidos |
| Hooks de datos | `src/hooks/queries/<área>` | `useQuery` y `useMutation` con claves que incluyen la organización activa, invalidación tras cada mutación y sondeo mientras hay trabajos de IA o documentos indexándose |
| Servicios | `src/services/<área>` | Llamadas a las APIs y conversión de los DTO (`snake_case`) al modelo del cliente (`camelCase`) |
| Infraestructura | `src/lib/http`, `src/lib/auth`, `src/lib/organizations`, `src/lib/permissions.ts` | Clientes HTTP (uno por API, con la misma sesión), sesión, organización activa y matriz de permisos |

El frontend consta de 297 ficheros TypeScript propios (unas 28.200 líneas, sin los 36 componentes base de shadcn/ui, que suman 4.800 líneas, ni el árbol de rutas generado), con 31 ficheros de rutas, 94 de páginas, 53 de servicios en 23 carpetas y 66 de hooks de datos.

### 4.6.2. Rutas y pantallas

| Ruta | Pantalla | Permiso |
|---|---|---|
| `/login` | Inicio de sesión | — |
| `/` | Inicio: indicadores personales, mis proyectos y mis tareas | Sesión |
| `/profile` | Perfil (datos, seguridad, organizaciones) | Sesión |
| `/projects` | Listado de proyectos; alta con planificación asistida | Sesión |
| `/projects/plan/$draftId` | Revisión del borrador de planificación | Crear proyectos |
| `/projects/$projectId` | Backlog | Rol en el proyecto o lectura de organización |
| `/projects/$projectId/board` | Tablero | ídem |
| `/projects/$projectId/members` | Miembros del proyecto | ídem |
| `/projects/$projectId/comments` | Comentarios del proyecto | ídem |
| `/projects/$projectId/documents` | Documentos del proyecto | ídem |
| `/projects/$projectId/estimates` | Estimaciones fuera de rango de tareas cerradas | ídem |
| `/projects/$projectId/tasks/$taskNumber` | Detalle de tarea (subtareas, actividad, tiempo, documentos, propuestas, relacionados, menciones) | ídem |
| `/analysis` | Análisis (horas, flujo, estimaciones, backlog) | Lectura de proyectos |
| `/documents` | Documentación de la organización | Lectura de la organización |
| `/search` | Búsqueda semántica | Lectura de la organización |
| `/indexing` | Administración de la indexación | Administrador |
| `/members`, `/members/$userId` | Usuarios de la organización | Project Manager o superior |
| `/teams`, `/teams/$teamId` | Equipos | Project Manager o superior |
| `/admin/organizations[/$organizationId]` | Organizaciones de la plataforma | Superadministrador |
| `/admin/settings` | Configuración de la plataforma | Superadministrador |

### 4.6.3. Decisiones de implementación del frontend

- **Permisos como ayuda de presentación.** `src/lib/permissions.ts` define la matriz de permisos (jerarquía de roles de organización `contributor` < `member` < `admin`, permisos de plataforma solo para superadministradores, y roles de proyecto `viewer` < `member` < `admin`) y decide qué se muestra; las APIs vuelven a validar todo.
- **Estado del servidor con TanStack Query**, sin un gestor de estado global: caché por claves que incluyen la organización, invalidación tras mutaciones y sondeo (`refetchInterval`) para las operaciones en cola.
- **Formularios** con `react-hook-form` y `zod`, con validación al salir de cada campo.
- **IA opcional.** Las llamadas a `rag-api` se tratan como no críticas: si fallan, solo se ve afectada la función de IA. Los botones de IA comparten un estilo propio (`lib/ai-button.ts`) para que el usuario los reconozca.
- **Asistente** en una barra lateral derecha plegable con su propio proveedor de barra lateral, controlada desde la cabecera con el logo o con Ctrl/Cmd+J; el hilo vive en el estado del componente.
- **Paleta de comandos** (`cmdk`) para navegar y buscar rápidamente.
- **Tema claro y oscuro**, y renderizado de Markdown (`react-markdown`, `remark-gfm`) para las respuestas del asistente.
- **Gráficas** de análisis y de indexación con Recharts.
- **Interfaz en español** con formato local (`Intl` con `es-ES`).

El análisis estático se hace con oxlint y el de tipos con `tsc -b` como paso previo de la compilación. No se han escrito pruebas automáticas de interfaz (limitación recogida en el anexo 9.5).

## 4.7. Funciones de inteligencia artificial (rag-api)

Las funciones de inteligencia artificial de Athena viven en `rag-api`, el segundo servicio de backend, que comparte base de datos PostgreSQL con `domain-api` pero escribe solo en el esquema `rag` y lee el esquema `core` únicamente a través de tablas declaradas como externas (`apps/backend/rag-api/app/core/external_tables.py`). Todas las funciones siguen el mismo patrón, conocido como *retrieval-augmented generation* (RAG) [2]: en lugar de pedir a un modelo de lenguaje que responda con su conocimiento general, primero se **recuperan los casos parecidos de la propia organización** (tareas, bugs, comentarios, documentos, historial) desde un índice semántico y después se **razona sobre ellos**, ya sea con un LLM (asistente, propuesta de resolución de bugs, planificación) o con un cálculo estadístico explicable (estimaciones). Cada resultado conserva las referencias a las fuentes en las que se basa, de modo que la persona usuaria puede comprobarlas.

El índice es único para todas las fuentes: la tabla `rag.chunks` guarda fragmentos de texto con su origen (`source_type`: documento, proyecto, tarea, comentario o historial de tarea) y `rag.chunk_embeddings` guarda su vector de 768 dimensiones. El proceso `worker` (`apps/backend/rag-api/app/worker.py`) lo construye y lo mantiene al día; la API solo lo consulta. Las secciones 4.7.1 a 4.7.4 describen la parte base (documentos, indexación, búsqueda y asistente) y 4.7.13 la configuración en tiempo de ejecución; las funciones intermedias se apoyan todas en esta base.

La tabla siguiente resume las funciones descritas en este apartado. «Cola» significa que la API encola un trabajo en PostgreSQL y un worker lo procesa de forma asíncrona.

| Función | Endpoint (rag-api) | Permiso | Modo | ¿LLM? | Persistencia |
|---|---|---|---|---|---|
| Documentos y carpetas | `/documents`, `/folders` | lectura o escritura según el alcance | síncrono; la indexación va en cola | No | `folders`, `documents`, `document_versions` y el fichero en el almacenamiento |
| Indexación (administración) | `/indexing/overview`, `/items`, `/reindex*`, `/exclusions` | administrador de la organización | síncrono (encola trabajos) | No | `ingestion_jobs`, `chunks`, `chunk_embeddings`, `sync_cursors`, `index_exclusions` |
| Búsqueda semántica híbrida | `POST /search` y pantalla `/search` | miembro de la organización | síncrono | No (solo embedding de la consulta) | Ninguna |
| Asistente conversacional | `POST /assistant/query` | miembro de la organización | síncrono | Sí (1 o 2 llamadas) | Ninguna: la conversación vive en el navegador |
| Configuración de IA | `GET` y `PUT /settings` | superadmin de la plataforma | síncrono | No | `app_settings` |

Las funciones aplicadas sobre este índice se resumen a continuación y se describen en los apartados 4.7.5 a 4.7.12.

| Función (apartados 4.7.5 a 4.7.12) | Endpoint (rag-api) | Permiso | Modo | ¿LLM? |
|---|---|---|---|---|
| Sugerencia de estimación | `POST /projects/{id}/estimate-suggestions` | proyecto ≥ member | síncrono | No |
| Sugerencia de responsable | `POST /projects/{id}/assignee-suggestions` | proyecto ≥ member | síncrono | No |
| Revisión de estimaciones | `GET /projects/{id}/estimate-review` y `/tasks/{id}/estimate-review` | proyecto ≥ viewer | síncrono | No |
| Contenido relacionado | `GET /projects/{id}/tasks/{id}/related` | proyecto ≥ viewer | síncrono | No |
| Menciones de una tarea | `GET /projects/{id}/tasks/{id}/mentions` | proyecto ≥ viewer | síncrono | No |
| Propuesta de resolución de un bug | `/projects/{id}/tasks/{n}/resolution-suggestions` | proyecto ≥ member (pedir), viewer (ver, valorar) | cola y sondeo | Sí |
| Planificación de un proyecto | `/project-plan-drafts` | «Project Manager» o administrador (solo su autor) | cola y sondeo | Sí (estructura); las horas, sin LLM |

### 4.7.1. Documentos, carpetas y almacenamiento

El módulo `apps/backend/rag-api/app/modules/documents` gestiona los ficheros que las personas suben a la organización. Un **documento** tiene un título, una descripción opcional y una o varias **versiones**; cada versión es un fichero distinto. Los documentos se pueden organizar en **carpetas** anidadas.

**Alcances.** Cada documento pertenece a uno de tres alcances (`DocumentScope`), que decide quién puede verlo y que queda fijado al crearlo, porque se copia a los fragmentos del índice para filtrar:

| Alcance | `project_id` | `task_id` | Lectura | Escritura |
|---|---|---|---|---|
| `organization` | nulo | nulo | cualquier miembro de la organización | administradores de la organización |
| `project` | del proyecto | nulo | cualquier rol del proyecto (y administradores y Project Managers de la organización) | miembros y administradores del proyecto (y de la organización) |
| `task` | del proyecto de la tarea | de la tarea | igual que el proyecto | igual que el proyecto |

La coherencia entre alcance y referencias está garantizada además en base de datos con una restricción `CHECK` (`ck_documents_scope_references`), y las claves foráneas compuestas con `ON DELETE CASCADE` hacen que borrar un proyecto o una tarea en `domain-api` elimine sus documentos, versiones, fragmentos y trabajos. Las reglas de acceso las centraliza `ContentAccess` (`app/modules/auth/access.py`), con la misma semántica que el resto de la aplicación: el contenido que la persona no puede ver responde `404` (no se revela su existencia) y el que puede ver pero no modificar responde `403`. Los documentos de tarea no admiten carpeta; las carpetas pertenecen a la organización o a un proyecto, tienen nombre único sin distinguir mayúsculas dentro de su carpeta padre (índice único `uq_folders_parent_name`), no pueden crear ciclos al moverse y solo se borran si están vacías.

**Versiones.** Subir un fichero nuevo a un documento existente (`POST /documents/{id}/versions`) crea una versión con el siguiente número correlativo y la convierte en la actual (`current_version_id`). Las versiones anteriores se conservan como historial. Si el contenido es idéntico al de la versión actual (mismo SHA-256) se rechaza con `409`. El documento distingue entre `current_version_id` (la última subida) y `indexed_version_id` (la que usa el índice): mientras la nueva versión se procesa, las búsquedas siguen sirviendo el texto de la anterior.

**Subida y almacenamiento.** El fichero no se guarda en la base de datos, sino en un almacenamiento de objetos accesible a través de la interfaz `StorageBackend` (`app/core/storage`), con dos implementaciones seleccionables por la variable `STORAGE_BACKEND`:

| Backend | Uso | Descargas |
|---|---|---|
| `s3` (`S3Storage`, `aioboto3`) | Garage 2.4.1 en desarrollo (Docker Compose, con `garage-webui`); un servicio S3 gestionado en producción | URL prefirmada de S3 firmada para la dirección que usa el navegador (`S3_PUBLIC_ENDPOINT_URL`) |
| `local` (`LocalStorage`) | Pruebas y desarrollo sin contenedores | Ruta propia `/storage/local/...` firmada con HMAC-SHA256 y caducidad, con una clave derivada de `JWT_SECRET_KEY` |

<!-- TODO: verificar que el despliegue real en Azure usa el backend s3 apuntando a un contenedor Garage (apartado de despliegue); el código admite cualquier servicio S3-compatible. -->

La clave del objeto es `orgs/{organization_id}/documents/{document_id}/versions/{version_id}` y nunca contiene el nombre original del fichero, que solo se guarda en `original_filename`. Para evitar ficheros huérfanos, el orden de las operaciones al subir es deliberado (`DocumentService._add_version`): primero se insertan las filas con `flush` (los errores de base de datos aparecen antes de subir nada), después se sube el objeto y por último el router hace `commit`. Si el `commit` falla, el router borra el objeto; si borrarlo también falla, lo recoge el recolector de huérfanos.

**Descarga con URL temporal.** `GET /documents/{id}/download` (y `/versions/{version_id}/download` para una versión concreta) no transmite el fichero a través de la API: comprueba el permiso de lectura y devuelve una redirección `307` a una URL temporal (o un JSON `{url, expires_in}` con `redirect=false`, que es lo que usa el frontend para abrir el fichero en una pestaña nueva). La validez de la URL es de 300 segundos (`STORAGE_PRESIGN_TTL_SECONDS`).

**Límites y validación de tipos.** La validación (`files.py`) ocurre antes de guardar nada y no se fía del nombre ni del tipo que declara el navegador:

- Tamaño máximo de 50 MB (`STORAGE_MAX_UPLOAD_BYTES`). Un middleware (`UploadSizeLimitMiddleware`) rechaza con `413` las peticiones cuyo `Content-Length` supere el límite antes de leer el cuerpo; las peticiones sin ese encabezado se comprueban mientras se lee el fichero.
- El fichero vacío se rechaza (`422`).
- El tipo real se detecta por la firma del contenido (librería `filetype`); los formatos sin firma (Markdown, texto plano y CSV) se aceptan solo si el contenido es UTF-8 válido, sin bytes nulos, y por su extensión.
- El tipo debe estar en la lista permitida y la extensión debe coincidir con él; si no, `415`. Los formatos admitidos son PDF, DOCX, XLSX, PPTX, Markdown, texto plano y CSV.
- Se calcula el SHA-256 y el tamaño en una única lectura (en un hilo aparte, para no bloquear el bucle de eventos) y se limpia el nombre (solo el último componente, sin caracteres no imprimibles y con un máximo de 255 caracteres).

**Extracción de texto por formato.** La extracción (`app/modules/indexing/extraction.py`) convierte cada formato en **secciones**: un texto con el lugar del que procede. Los fragmentos del índice nunca cruzan secciones, de modo que un resultado puede indicar dónde está dentro del documento.

| Formato | Librería | Sección |
|---|---|---|
| PDF | `pypdf` | una por página (intenta abrir con contraseña vacía los PDF «cifrados» solo contra edición) |
| DOCX | `python-docx` | un bloque por encabezado (estilos `Heading` y `Title`); las tablas se aplanan con ` \| ` entre celdas |
| XLSX | `openpyxl` | una por hoja (solo lectura, con valores calculados) |
| PPTX | `python-pptx` | una por diapositiva, con tablas y notas del orador |
| Markdown, TXT | decodificación UTF-8 | una sección |
| CSV | módulo `csv` con detección de dialecto | una sección con las filas unidas por ` \| ` |

Se eliminan los caracteres nulos (PostgreSQL los rechaza) y los espacios finales, y se descartan las secciones vacías. Un fichero ilegible, protegido con contraseña o sin texto extraíble (por ejemplo, un PDF escaneado, ya que no hay OCR) produce un error definitivo, no reintentable.

**Estados de indexación.** Cada versión recorre una pequeña máquina de estados (`DocumentVersionStatus`):

```
not_indexed -> pending -> processing -> indexed
                  ^           |
                  +-----------+  (error transitorio: vuelve a la cola)
                              +-> failed  (error definitivo o intentos agotados)
```

Una versión nueva se crea en `not_indexed`: no se procesa nada hasta que lo pida un administrador desde la pantalla de indexación, salvo que esté activada la **indexación automática** (apartado 4.7.13), o que el documento ya esté indexado o en cola, en cuyo caso la versión nueva se indexa siempre para que el índice no siga sirviendo el texto antiguo. Cambiar el título o la descripción de un documento ya indexado lo vuelve a procesar, porque ambos forman parte de lo indexado. El listado de documentos expone además `excluded` (si una exclusión del índice lo cubre, apartado 4.7.2) y los contadores de `/documents/stats` (indexados, sin indexar, en curso, fallidos, excluidos y recientes), que el frontend muestra en tarjetas encima del explorador de documentos (`apps/frontend/main-app/src/pages/documents`).

![PANT-31: Documentación](capturas/PANT-31.png)

*Figura 70: Boceto de la pantalla Documentación (/documents)*

**Recolector de huérfanos.** Pueden quedar objetos sin fila en `rag.document_versions` cuando se borra un proyecto o una tarea en `domain-api` (la cascada elimina las filas, no los ficheros), cuando falla el borrado de los objetos de un documento eliminado o cuando falla el `commit` de una subida. `collect_orphans` (`app/modules/documents/maintenance.py`) recorre el prefijo `orgs/` del almacenamiento y borra los objetos no referenciados que tengan más antigüedad que un periodo de gracia (24 h, `STORAGE_GC_GRACE_HOURS`), de modo que nunca toca subidas en curso, cuyo objeto se guarda antes de su `commit`. Se ejecuta desde el worker cada 24 h (`STORAGE_GC_INTERVAL_HOURS`) y también a mano con `python -m app.modules.documents.maintenance`.

### 4.7.2. Indexación

La indexación transforma el contenido en fragmentos con vector, que es lo único que consultan la búsqueda, el asistente y el resto de funciones. Hay dos entradas, que convergen en la misma cola (`rag.ingestion_jobs`) y en las mismas tablas.

![Flujo de indexación de rag-api](../design/img/12-flujo-indexacion.png)

*Figura 71: Flujo de indexación de documentos y datos de core*


**Entrada A: documentos.** Al subir un fichero o una versión se crea, en la misma transacción que la versión, un `IngestionJob` de tipo `ingest` (si procede indexarla ya). El worker toma el trabajo y lo procesa en tres etapas (`ingest.py`: `extracting`, `chunking`, `embedding`):

1. **Extracción** por secciones, como se ha visto en 4.7.1.
2. **Troceado** con `RecursiveCharacterTextSplitter` (`langchain-text-splitters`), con separadores jerárquicos (párrafo, línea, frase, palabra) y un tamaño de 600 tokens con 80 de solapamiento (`CHUNK_SIZE_TOKENS`, `CHUNK_OVERLAP_TOKENS`). Los tokens se aproximan como 4 caracteres por token: un recuento exacto exigiría el tokenizador del modelo y basta con quedar muy por debajo de su límite (2048 tokens). Cada fragmento empieza con una **cabecera** que dice a qué documento y a qué lugar pertenece (`Documento «Manual» · página 3`), de modo que un fragmento se entiende por sí solo; la cabecera cuenta dentro del tamaño del fragmento, que por tanto nunca supera el límite del modelo. La descripción que la persona escribió sobre el documento se indexa como un fragmento propio (`Documento «Manual» · descripción`) que va el primero, para que una búsqueda por lo que el documento trata lo encuentre aunque su texto no lo diga.
3. **Embeddings** con `gemini-embedding-001` a través de la API de Gemini, con el tipo de tarea `RETRIEVAL_DOCUMENT` (se envía el título del documento junto con cada texto), en lotes de 100 textos y truncados a **768 dimensiones**. Los vectores truncados por MRL no vienen normalizados, así que se normalizan en L2 (`normalize`) antes de guardarlos; con vectores unitarios, la distancia coseno es coherente con el índice HNSW. Las consultas usan `RETRIEVAL_QUERY`, porque mezclar tipos de tarea empeora los resultados.

**Sustitución atómica de fragmentos.** El trabajo termina con una transacción final que vuelve a bloquear la fila del documento (`SELECT ... FOR UPDATE`), comprueba de nuevo que la versión sigue siendo la actual y que no se ha excluido mientras tanto, y en ese mismo instante borra todos los fragmentos anteriores del documento, inserta los nuevos con sus vectores (`replace_chunks`, `store.py`), actualiza `indexed_version_id`, marca la versión como `indexed` (con `processing_config`: tamaños, modelo, analizador) y cierra el trabajo. Como todo ocurre en una única transacción, quien busca ve siempre los fragmentos antiguos o los nuevos, nunca una mezcla. Si mientras tanto se subió otra versión, el trabajo se cancela.

**Entrada B: datos de core.** Los proyectos, tareas (con los detalles de bug), comentarios y eventos de historial se crean en `domain-api`, que no sabe que `rag-api` existe. En lugar de eventos, el worker los **sincroniza por sondeo** (`sync.py`): hay un cursor por fuente en `rag.sync_cursors` (proyecto, tarea, comentario e historial de tarea), ordenado por la pareja (marca de tiempo, identificador). Cada 60 s (`SYNC_INTERVAL_SECONDS`) lee las filas modificadas desde el cursor **menos una ventana de solape de 5 minutos** (`SYNC_OVERLAP_MINUTES`), que recupera las transacciones confirmadas con retraso, en lotes de 500, y encola un trabajo de tipo `sync` por fuente. Los cursores se bloquean con `FOR UPDATE SKIP LOCKED`, de modo que dos workers nunca sondean la misma fuente. Las altas se detectan por `updated_at` (en las tareas, el mayor entre la tarea y sus detalles de bug) y el historial, por la creación de eventos. Los borrados no requieren nada: las claves foráneas con `ON DELETE CASCADE` eliminan los fragmentos junto con su fuente. Elegir el sondeo en lugar de eventos mantiene los servicios desacoplados, y si `rag-api` está parado recupera todo lo pendiente desde los cursores al volver; la opción `--backfill` del worker reinicia los cursores y vuelve a leer todo `core`.

Cada fuente se convierte en un **texto legible en español** (`renderers.py`) con una cabecera que se repite en todos sus fragmentos:

| Fuente | Cabecera de ejemplo | Contenido |
|---|---|---|
| Proyecto | `Proyecto ATH · Athena` | descripción |
| Tarea | `ATH-12 · bug · Título` | descripción y, si es bug, pasos para reproducir, entorno y versión afectada |
| Comentario | `Comentario de Ana en ATH-12 · Título` | cuerpo |
| Historial | `Historial de ATH-12 · Título` | resumen cronológico legible de los últimos 200 eventos («2026-03-02 · Ana cambió el estado de «Por hacer» a «En curso»») |

Solo entra texto estable: el estado, el responsable, la prioridad o las fechas de una tarea se leen de `core` al responder, de modo que los vectores no quedan obsoletos con cada cambio de estado; la excepción es el historial, que se regenera cuando la tarea recibe eventos nuevos. Un bug resuelto genera además un **fragmento aparte de resolución** (`ATH-12 · bug · Título · resolución`) con la resolución, la causa raíz, la solución aplicada y la versión corregida: así, una búsqueda por lo que falló encuentra los primeros fragmentos y una búsqueda por cómo se arregló encuentra este, y síntomas y solución no se diluyen mutuamente.

**Hash para evitar recomputar.** Cada fragmento guarda el SHA-256 de su texto (`content_hash`). Antes de llamar a Gemini, el worker compara la lista de hashes del texto recién generado con la de los fragmentos ya indexados (y comprueba que todos tengan vector del modelo vigente): si coinciden, el trabajo termina sin ninguna llamada. Cambiar el estado de una tarea no cuesta ningún embedding, y relanzar una reindexación completa solo recalcula lo que cambió. Los textos de un lote de trabajos (hasta 50) se vectorizan en una única petición y la transacción de lectura se cierra antes de esa llamada lenta.

**Indexación automática, administración y exclusiones.** La indexación no es siempre automática: la fila de `rag.app_settings` guarda un indicador `auto_indexing` (apartado 4.7.13), desactivado por defecto. Con él desactivado, el worker no sondea `core` ni se encolan trabajos al subir documentos, pero sigue procesando los que un administrador haya encolado desde la pantalla `/indexing`. Esa pantalla (`/indexing/overview`, `/indexing/items`, solo administradores de la organización) muestra la cobertura por tipo y el estado de cada elemento y permite reindexar un elemento, una selección o todo lo pendiente o fallido (`/reindex`, `/reindex-batch`, `/reindex-pending`). Además, un administrador puede **excluir** del índice un proyecto, una tarea, un comentario o un documento (`POST /indexing/exclusions`, tabla `rag.index_exclusions`): la exclusión de un proyecto cubre todo lo que contiene y la de una tarea cubre su historial, comentarios y documentos. Excluir elimina de inmediato lo ya indexado y cancela los trabajos pendientes (`purge`); los workers comprueban la exclusión antes de indexar y otra vez justo antes de escribir, de modo que el contenido excluido nunca llega a la búsqueda ni al asistente. Volver a incluirlo lo encola de nuevo.

**Colas y reintentos.** La cola es la tabla `rag.ingestion_jobs` en PostgreSQL, sin infraestructura adicional (`jobs.py`). Los workers toman trabajos con `UPDATE ... WHERE id IN (SELECT ... FOR UPDATE SKIP LOCKED)`, por lo que varios workers pueden convivir sin tomar el mismo; un índice único parcial garantiza como máximo un trabajo activo por fuente y tipo. Cada trabajo tiene un *lease* de 15 minutos (`JOB_LEASE_SECONDS`): si el worker muere, al caducar vuelve a la cola. Los errores transitorios (Gemini, red) devuelven el trabajo a `pending` con espera exponencial (`30 s · 2^(intento-1)`, `JOB_RETRY_BASE_SECONDS`) hasta un máximo de 3 intentos; los errores definitivos (fichero ilegible, sin texto, objeto inexistente) lo marcan `failed` y, si es un documento, su versión también. En cada pasada, el worker procesa como máximo 2 trabajos de documento y hasta 50 de sincronización.

### 4.7.3. Búsqueda semántica híbrida

`POST /search` (`apps/backend/rag-api/app/modules/search`) devuelve los fragmentos que mejor responden a una consulta, entre todo lo que la persona puede ver. Es **híbrida**: combina una búsqueda por significado (vectores) con una búsqueda por palabras (texto completo), porque un embedding no garantiza encontrar códigos exactos como `ATH-12`, nombres de error o versiones.

**Filtro de permisos.** Toda consulta se filtra siempre por organización, por modelo de embedding (los vectores de modelos distintos nunca se comparan) y por proyectos visibles: el contenido de la organización (`project_id` nulo) lo ve todo miembro, y el de proyectos solo quien tiene rol en ellos (todos los proyectos para administradores y Project Managers, `accessible_project_ids`). Como `chunk_embeddings` copia las columnas de filtro del fragmento, el índice puede filtrar sin uniones. Se admiten además filtros opcionales por tipo de fuente, proyecto (`404` si no es visible), tarea y documento, un límite de resultados (10 por defecto, 50 como máximo) y una similitud mínima.

**Búsqueda vectorial.** Usa un índice HNSW con distancia coseno (`vector_cosine_ops`). Los índices aproximados con filtros pueden devolver menos filas de las pedidas porque el filtro se aplica después de recorrer el índice; por eso se activa el *iterative scan* de pgvector ≥ 0,8 (`hnsw.iterative_scan = relaxed_order`), que sigue leyendo el índice hasta reunir resultados filtrados suficientes, y se reordenan por distancia después, con `hnsw.ef_search = 100`. La similitud devuelta es `1 - distancia`.

**Búsqueda de texto completo.** La columna generada `chunks.content_tsv = to_tsvector('spanish', content)` tiene un índice GIN. La consulta se convierte con `websearch_to_tsquery('spanish', …)`, que exige todas las palabras, y a ella se añaden (con OR) los **códigos** que se extraen de la consulta: cadenas que empiezan por letra y contienen un dígito (`ATH-12`, `ERR_4012`, `v2.3.1`), hasta 5 y de más de 2 caracteres. Los resultados se ordenan por `ts_rank_cd`. Un fragmento que contiene un código de la consulta **completo** (`ATH-12` no se encuentra dentro de `ATH-123`) se marca como **coincidencia exacta**.

**Fusión por rango recíproco (RRF).** Las dos listas se combinan con *reciprocal rank fusion*: la puntuación de un fragmento es la suma de `1 / (k + posición)` en cada lista, con `k = 60` (`RRF_K`). Los fragmentos con coincidencia exacta reciben además `1 / k`, de modo que el fragmento con el código buscado va primero; y no se descartan por la similitud mínima, porque es justo lo que se pidió. Si la búsqueda de texto no devuelve nada, el orden es el del vector.

SQL simplificado de ambas consultas (`apps/backend/rag-api/app/modules/search/service.py`; los parámetros `:x` son valores enlazados):

```sql
-- Vectorial (antes: SET LOCAL hnsw.iterative_scan = relaxed_order;
--                   SET LOCAL hnsw.ef_search = 100)
WITH nearest AS MATERIALIZED (
  SELECT c.chunk_id, c.source_type, c.content, c.metadata, c.project_id,
         c.task_id, c.comment_id, c.document_id, c.chunk_index,
         e.embedding <=> CAST(:vector AS vector) AS distance
  FROM rag.chunk_embeddings e JOIN rag.chunks c ON c.chunk_id = e.chunk_id
  WHERE e.organization_id = :organization_id
    AND e.embedding_model = :embedding_model
    AND (e.project_id = ANY(:visible_project_ids) OR e.project_id IS NULL)
    -- opcionales: e.source_type, e.project_id, e.task_id, e.document_id
  ORDER BY e.embedding <=> CAST(:vector AS vector)
  LIMIT :limit
)
SELECT * FROM nearest ORDER BY distance;

-- Texto completo (un websearch_to_tsquery por cada código extraído, unidos con ||)
WITH q AS (
  SELECT (websearch_to_tsquery('spanish', :query)
          || websearch_to_tsquery('spanish', :code0)) AS tsq
)
SELECT c.chunk_id, c.source_type, c.content, c.metadata, c.project_id,
       c.task_id, c.comment_id, c.document_id, c.chunk_index,
       e.embedding <=> CAST(:vector AS vector) AS distance
FROM q, rag.chunks c JOIN rag.chunk_embeddings e ON e.chunk_id = c.chunk_id
WHERE c.content_tsv @@ q.tsq
  AND e.organization_id = :organization_id
  AND e.embedding_model = :embedding_model
  AND (e.project_id = ANY(:visible_project_ids) OR e.project_id IS NULL)
ORDER BY ts_rank_cd(c.content_tsv, q.tsq) DESC, c.chunk_id
LIMIT :limit;
```

La consulta de texto completo también calcula la distancia vectorial, solo para informar de la similitud real de cada resultado. La respuesta incluye, por cada fragmento, su texto, los metadatos del lugar (página, diapositiva, encabezado, clave de la tarea, autor), el proyecto, la clave de la tarea y el documento, de modo que el cliente puede enlazar con el elemento de origen. Si el proveedor de embeddings falla, responde `503`.

**Pantalla `/search`.** La página «Búsqueda semántica» (`apps/frontend/main-app/src/pages/search/semantic-search-page.tsx`) está disponible para cualquier miembro de la organización. Tiene un cuadro de consulta (con una espera de 300 ms antes de lanzar la petición) y selectores de tipo de origen (documentos, proyectos, tareas, comentarios, historial), de proyecto y del número de resultados (10, 20 o 50). Cada resultado muestra una insignia con el tipo, una barra de similitud, el texto del fragmento y un enlace al elemento de origen (tarea, proyecto o documento).

![PANT-35: Búsqueda semántica](capturas/PANT-35.png)

*Figura 72: Boceto de la pantalla de búsqueda semántica (/search)*

### 4.7.4. Asistente conversacional

El asistente es una **barra lateral derecha** («Athena», `apps/frontend/main-app/src/components/assistant-sidebar.tsx`) que se muestra y se oculta con el logotipo de la cabecera o con Ctrl/Cmd+J. Permite preguntar en lenguaje natural sobre tareas, bugs, comentarios, historial y documentos, limitar la consulta a un proyecto con un selector, regenerar la última respuesta y reiniciar la conversación. Las respuestas se muestran como Markdown y las fuentes como insignias que enlazan con el elemento original.

![Barra lateral del asistente (PANT-36)](capturas/PANT-36.png)

*Figura 73: Barra lateral del asistente conversacional*

El cliente llama a `POST /assistant/query` con la pregunta (hasta 4000 caracteres), el historial de turnos anteriores (hasta 50 mensajes) y, opcionalmente, un `project_id`. Un servicio síncrono (`AssistantService`, `apps/backend/rag-api/app/modules/assistant/service.py`) resuelve la petición así:

1. **Alcance.** Si hay `project_id`, se comprueba que la persona pueda leerlo (`404` si no) y la búsqueda se limita a él; si no, se usan todos los proyectos visibles. En ambos casos se incluye el contenido de la organización.
2. **Reescritura de la pregunta.** Si hay historial, una primera llamada al LLM (`standalone_query`) reescribe la última pregunta para que se entienda sin la conversación («¿y quién lo arregló?» pasa a nombrar la tarea de la que se hablaba), usando como contexto los últimos mensajes. Si la reescritura falla, está vacía o es demasiado larga, se usa la pregunta original. Los **códigos** de la pregunta (`ATH-12`, patrón `[A-Za-z]{2,10}-\d+`) que la reescritura haya perdido se añaden al final, porque deben llegar a la búsqueda de texto completo. Sin historial no hay reescritura.
3. **Recuperación.** Se calcula el embedding de la pregunta reescrita y se ejecuta la búsqueda híbrida de 4.7.3 pidiendo 18 fragmentos (el triple del máximo de referencias). Se conservan los que tengan similitud ≥ 0,6 o sean coincidencia exacta de un código, hasta 6 (`ASSISTANT_MAX_REFERENCES`, `ASSISTANT_MIN_SIMILARITY`).
4. **Prompt con citas.** El contexto se numera como `[1]`, `[2]`… (cada fuente con su clave de tarea o tipo y su similitud) y se añade a la pregunta **original** del usuario, con la instrucción de citar con `[n]`, priorizar el contexto y decir explícitamente cuándo falta información, sin inventar. Si no se recuperó nada, el contexto lo indica así.
5. **Generación.** Una segunda llamada al LLM (`LLM.chat`, modelo `gemini-3.8-flash`) recibe el sistema, los últimos 10 mensajes del historial (`ASSISTANT_HISTORY_MESSAGES`; no hay compactación ni resumen, solo recorte) y el mensaje con el contexto. Responde con texto libre, las fuentes, el modelo y el número de tokens.

Una pregunta sin historial cuesta, por tanto, una llamada al LLM y una al modelo de embeddings; una pregunta con historial, dos llamadas al LLM y una de embeddings.

**Sin persistencia en el servidor.** La conversación vive solo en el estado del componente de React: el cliente reenvía los turnos previos en cada pregunta y nada se escribe en la base de datos. Inicialmente el asistente sí guardaba conversaciones (tablas `assistant_conversations` y `assistant_messages`, migración `3b7f5f2c9e11`), pero se retiraron en la migración `8c41d7a9b5e2` (*drop assistant conversations*), que las elimina y cuyo *downgrade* las recrea vacías. Los motivos son de diseño: al no existir conversaciones guardadas no hay datos privados por usuario que proteger en el servidor (el acceso se limita a lo que la persona ya puede ver, `AccessibleProjectIds`), el servicio es *sin estado* y se simplifica el modelo de datos y el endpoint (una única ruta `POST /assistant/query` en lugar de recursos de conversación). El coste es que cambiar de navegador, cambiar de organización o reiniciar la conversación pierde el hilo. <!-- TODO: confirmar con el autor que la simplificación técnica y la privacidad fueron la motivación real de retirar la persistencia. -->

Si falla el proveedor de embeddings o la llamada de generación, la API responde `503` («The assistant is temporarily unavailable») y el cliente muestra el mensaje y devuelve el texto al cuadro de entrada para reintentar; un fallo de la reescritura, en cambio, no interrumpe la respuesta.

![Diagrama de secuencia del asistente conversacional](../design/img/15-secuencia-asistente-conversacional.png)

*Figura 74: Secuencia de POST /assistant/query (sin persistencia, con reescritura de la pregunta)*

**Limitaciones.**

- **Sin streaming.** La respuesta llega completa al final de la petición (no hay SSE); el cliente muestra «Pensando…» mientras tanto, y con la reescritura el tiempo de espera se suma al de dos llamadas al LLM, con un tiempo máximo de 180 s por llamada.
- **Citas no validadas estrictamente.** El modelo recibe la instrucción de citar con `[n]`, pero el servicio no comprueba que los números citados existan ni que la afirmación esté respaldada por esa fuente; la ausencia de contexto se indica solo por prompt. La respuesta incluye las fuentes recuperadas, no las efectivamente citadas.
- **Transacción abierta durante las llamadas externas.** Se ha comprobado en el código que **sigue siendo cierto**: las dependencias de autenticación (`get_current_user`, `get_tenant_context`, `get_accessible_project_ids`) ejecutan consultas con la sesión de la petición, lo que abre una transacción que nadie cierra, y el servicio la mantiene (con su conexión del *pool*) durante la reescritura, el embedding y la generación, que pueden durar segundos o, en el peor caso, hasta el tiempo máximo del LLM. Con los valores por defecto de SQLAlchemy (5 conexiones más 10 de desbordamiento, no configurados en `app/core/database.py`), un número elevado de preguntas simultáneas podría agotar el *pool*. El worker, en cambio, sí hace `rollback` antes de sus llamadas lentas (por ejemplo en `sync.py`, tras leer y antes de pedir los vectores). Es una mejora pendiente para la API (cerrar la transacción con `rollback` antes de las llamadas externas, como ya hace el worker). <!-- TODO: indicar si se ha observado en la práctica algún problema de agotamiento del pool. -->

### 4.7.13. Configuración de IA en tiempo de ejecución

Algunos parámetros de la IA deben poder cambiarse sin reiniciar ni redesplegar: la clave de la API de Gemini y la indexación automática. Se guardan en `rag.app_settings`, una tabla con una única fila (la restricción `CHECK (singleton)` lo impone), y los edita el **superadmin de la plataforma** desde la pantalla `/admin/settings` del frontend mediante `GET` y `PUT /settings` (`apps/backend/rag-api/app/modules/settings`). El `PUT` solo modifica los campos enviados.

| Ajuste | Almacenamiento | Efecto |
|---|---|---|
| Clave de la API de Gemini | `google_api_key_encrypted`, cifrada | Se usa para los embeddings y para el LLM; la API nunca la devuelve, solo indica si está configurada, su origen (base de datos o entorno) y sus 4 últimos caracteres |
| Indexación automática (`auto_indexing`) | booleano, `false` por defecto | Con él activo se indexan solos los documentos subidos y los cambios de `core`; desactivado, solo se procesa lo que un administrador encole (apartado 4.7.2) |

**Cifrado de la clave.** La clave se cifra en reposo con **Fernet** (AES-128-CBC con HMAC), y la clave de cifrado se deriva con SHA-256 de `JWT_SECRET_KEY` precedida de un contexto fijo (`app/core/secrets.py`). `JWT_SECRET_KEY` es un secreto que ambos servicios ya comparten y que nunca está en la base de datos, de modo que un volcado de esta no basta para obtener la clave de Gemini. La consecuencia es que rotar `JWT_SECRET_KEY` deja ilegible lo almacenado: `decrypt` devuelve `None` y la clave debe volver a introducirse (mientras tanto se aplica la del entorno).

**Prioridad y caché.** La clave en uso es la guardada en base de datos y, si no hay ninguna (o enviando `null` para quitarla), la variable de entorno `GOOGLE_API_KEY`. Como la API y el worker son procesos distintos, cada uno lee los ajustes y los **conserva en memoria 5 segundos** (`REFRESH_SECONDS`, `app/core/runtime_settings.py`): el proceso que atiende el `PUT` los usa al momento (se fuerza la relectura) y los demás en unos segundos, sin reinicios. La API los refresca como dependencia de cada petición que usa el LLM o los embeddings, y el worker al inicio de cada pasada. Los clientes de Gemini (`GeminiEmbedder`, `GeminiLLM`) se construyen la primera vez que se usan y se vuelven a construir cuando la clave cambia. Si la lectura de la base de datos falla, se conserva lo último conocido para que un fallo de lectura no detenga la aplicación.

**Lo que sigue siendo solo variable de entorno.** El resto de parámetros se fijan en el arranque en `apps/backend/rag-api/app/core/config.py` (pydantic-settings):

| Parámetro | Valor por defecto |
|---|---|
| Modelo de embeddings y dimensiones | `gemini-embedding-001` y 768 (identificador `gemini-embedding-001@768`, que se guarda con cada vector) |
| Modelo de generación (asistente, bugs, planificación) | `gemini-3.8-flash` |
| Temperatura y razonamiento | 0,2 y nivel `low` (fijos en `GeminiLLM`) |
| Tiempo máximo de una llamada al LLM | 180 s (`LLM_TIMEOUT_SECONDS`) |
| Troceado | 600 tokens, solape 80, máximo del modelo 2048 |
| Búsqueda | RRF con k = 60 |
| Sincronización con `core` | cada 60 s, solape de 5 min, lotes de 500 |
| Cola de trabajos | *lease* de 15 min, 3 intentos, espera base de 30 s |
| Documentos | 50 MB por fichero, URL de descarga de 300 s, recolector cada 24 h con gracia de 24 h |
| Asistente | 10 mensajes de historial, 6 referencias, similitud mínima 0,6 |

La dimensión de los vectores merece una mención aparte: está fijada también en el esquema (`vector(768)` en `chunk_embeddings`), de modo que `EMBEDDING_DIMENSIONS` no puede cambiarse sin una migración y una reindexación completa, y la aplicación lo comprueba al arrancar (`check_embedding_dimensions`) y se niega a iniciarse si no coinciden. El comentario de `config.py` indica que la clave de Gemini debe ser de un plan de pago, porque en el plan gratuito Google puede utilizar los datos enviados.

<!-- TODO: verificar que la clave configurada en el despliegue real corresponde a un plan de pago de Gemini (el comentario de config.py lo exige; no se puede comprobar desde el código). -->

### 4.7.5. Sugerencia de estimación

**Qué ve el usuario.** En el formulario de creación y edición de una tarea o un bug, junto al campo «Estimación», hay un botón «Sugerir» (PANT-28). Al pulsarlo se abre un popover que muestra la estimación sugerida (por ejemplo, «3 h»), el rango entre el que se mueve («Entre 2 h y 4 h»), la confianza (alta, media o baja) y la lista de tareas terminadas en las que se basa, cada una enlazada y con el formato «estimado → real». El botón «Usar» copia el valor al campo; mientras el usuario no lo pulsa, el formulario no cambia. Si no hay datos suficientes, el popover lo dice y no propone ningún número. El botón exige un título; el borrador que se envía incluye también la descripción y, en los bugs, los pasos para reproducir y el entorno. El cliente corta la petición a los 10 segundos (`apps/frontend/main-app/src/services/estimates/estimates.service.ts`).

**Por qué tiempo real y no estimado.** La estimación que figura en una tarea terminada es una predicción que ya llevaba el sesgo de quien la hizo; promediar predicciones propaga ese sesgo. El tiempo registrado (la suma de las entradas de tiempo de la tarea y de todas sus subtareas) es lo que la tarea costó realmente, de modo que la sugerencia se calcula siempre a partir de él. La estimación original se muestra solo como contexto, para que el usuario vea cuánto se desviaron las tareas de referencia. <!-- TODO: si se quiere respaldar el argumento del sesgo de planificación con bibliografía, añadir -->

**Por qué sin LLM.** El cálculo es determinista: la misma entrada y los mismos datos producen siempre el mismo resultado, es explicable (cada número se puede rastrear a unas tareas concretas), no tiene coste por petición más allá del embedding del borrador y responde en una fracción de segundo. Un modelo de lenguaje no aportaría precisión sobre una mediana y, en cambio, podría inventar cifras.

**Algoritmo.** Está en `apps/backend/rag-api/app/modules/estimates/` (`service.py` orquesta y `calculator.py` calcula):

1. El borrador se escribe con las mismas funciones que se usan al indexar las tareas (`task_header` y `task_body` de `indexing/renderers.py`, sin clave porque todavía no existe), de modo que el texto consultado y el indexado tengan la misma forma.
2. Se convierte en un vector de 768 dimensiones con el modelo de embeddings en modo consulta (`embed_queries`, tipo `RETRIEVAL_QUERY`).
3. `similar_tasks` (`search/service.py`) busca en `rag.chunk_embeddings` los fragmentos de tareas más cercanos por distancia coseno, con los filtros obligatorios de permisos: organización, proyectos visibles para el usuario, mismo tipo que el borrador (una tarea se compara con tareas y un bug con bugs) y, al editar, excluyendo la propia tarea. Se conserva el mejor fragmento de cada tarea, la similitud es `1 − distancia` y se piden 20 candidatos (`ESTIMATE_CANDIDATES`). Se descartan los de similitud inferior a 0,65 (`ESTIMATE_MIN_SIMILARITY`).
4. Se cierra la transacción de lectura y se pide a domain-api el esfuerzo de esos candidatos (`POST /internal/tasks/effort`): estimación, minutos reales (tarea más subtareas), tipo, título y categoría de estado. rag-api no duplica el cálculo de horas, que vive en domain-api (`logged_minutes_of`).
5. Solo valen como referencia las tareas terminadas (`status_category = done`), del mismo tipo y con más de cero minutos registrados, porque son las únicas que dicen cuánto cuesta algo de ese estilo.
6. Cada referencia recibe un peso igual a su similitud, multiplicado por 1,25 si pertenece al mismo proyecto que el borrador (`ESTIMATE_SAME_PROJECT_BOOST`). Se ordenan por peso y se conservan las 8 primeras (`ESTIMATE_MAX_REFERENCES`).
7. Con menos de 3 referencias (`ESTIMATE_MIN_REFERENCES`) no se sugiere nada: la respuesta lleva `reason = not_enough_references` y las referencias encontradas, para que el usuario las vea.
8. Con 3 o más, se calcula el cuantil ponderado del tiempo real al 25 %, 50 % y 75 %. El cuantil de orden *q* es el menor valor cuyo peso acumulado, con los valores ordenados de menor a mayor, alcanza *q* veces el peso total. La mediana ponderada es la sugerencia, y los cuartiles inferior y superior, el rango. Los tres valores se redondean a múltiplos de 30 minutos, con un mínimo de 30.
9. La confianza es *alta* con al menos 5 referencias y similitud media de 0,8 o más; *media* con al menos 3 y 0,7; *baja* en cualquier otro caso.

Ejemplo ilustrativo: cuatro referencias con tiempos reales de 120, 180, 240 y 480 minutos y pesos 0,9, 0,8, 0,85 y 0,7 suman un peso de 3,25. El umbral del 25 % es 0,81 y se alcanza ya con el primer valor (120 min); el del 50 % es 1,63 y se alcanza con el segundo (acumulado 1,7), de modo que la sugerencia es 180 minutos (3 h); el del 75 % es 2,44 y se alcanza con el tercero (acumulado 2,55), 240 minutos. Resultado: 3 h, rango de 2 h a 4 h. El valor extremo de 480 minutos apenas influye, que es la razón de usar la mediana y no la media.

**Endpoint y permiso.** `POST /projects/{project_id}/estimate-suggestions`. Requiere rol de proyecto `member` o superior (`ProjectContributor`); un administrador de organización lo supera siempre. Un Project Manager que no sea miembro del proyecto cuenta como `viewer` y no puede pedirla. El cuerpo es el borrador: `type` (`task` o `bug`), `title` (1 a 255 caracteres), `description` y `steps_to_reproduce` (hasta 20.000 caracteres), `environment` (hasta 255) y `task_id` opcional al editar. La respuesta contiene `suggested_minutes`, `range` (`min` y `max`), `confidence`, `reason` y `references` (clave, título, proyecto, estimación, minutos reales y similitud).

**Persistencia.** Ninguna. La sugerencia se calcula en cada petición y no se guarda; el único efecto de usarla es que el usuario rellena el campo y guarda la tarea por el cauce normal.

**Errores.** Si falla el embedding (Gemini) o domain-api no responde, el endpoint devuelve 503 con un mensaje genérico y el popover muestra el error sin bloquear el formulario. La falta de referencias no es un error: es una respuesta 200 con `reason`. Un borrador inválido da 422; un usuario sin rol suficiente, 403; un proyecto que no ve, 404.

**Pruebas.** `apps/backend/rag-api/tests/test_estimates.py` cubre el cuantil ponderado, el redondeo, el cálculo y la confianza, que el texto del borrador se escriba como las tareas indexadas, la sugerencia a partir de tareas terminadas parecidas, que solo se consulte a domain-api por proyectos visibles, que un administrador vea todos los proyectos, que la propia tarea editada nunca sea referencia, que los bugs se estimen con bugs, los permisos, la caída de dependencias (503) y la validación del borrador. En domain-api, `apps/backend/domain-api/tests/test_internal.py` (`test_task_effort`, `test_task_effort_never_crosses_organizations`) comprueba el esfuerzo con subtareas y que nunca se crucen organizaciones.

### 4.7.6. Revisión de estimaciones de tareas cerradas

**Qué ve el usuario.** Hay dos puntos de acceso. En el detalle de una tarea o un bug terminado con estimación, junto a la estimación aparece una nota con el formato «8 h vs. parecidas (4 h y 6 h)» y una flecha hacia arriba, hacia abajo o un visto bueno según la estimación quede por encima, por debajo o dentro del rango del coste de las tareas parecidas (`pages/tasks/estimate-review-note.tsx`). Además, cada proyecto tiene una pestaña «Estimaciones» (`/projects/$projectId/estimates`, `pages/projects/project-estimates-page.tsx`) que lista las tareas terminadas cuya estimación se sale de ese rango, de la más alejada a la menos, con el texto «Estimada X · real Y · parecidas terminadas entre A y B» y una etiqueta «Por debajo» o «Por encima». Es una herramienta de aprendizaje: no modifica ninguna tarea.

![Estimaciones del proyecto (PANT-44)](capturas/PANT-44.png)

*Figura 75: Pestaña de revisión de estimaciones de un proyecto*

**Algoritmo.** Reutiliza el cálculo de la sugerencia (4.7.5) sobre tareas ya guardadas, en `apps/backend/rag-api/app/modules/estimate_review/service.py`:

1. Se obtiene el esfuerzo de la tarea de domain-api. La tarea solo es revisable si pertenece al proyecto, está terminada y tiene estimación; si no, se responde `reviewable = false` con `reason = not_finished`.
2. En lugar de volver a calcular el embedding, se lee el vector ya guardado de la propia tarea (`task_vector` en `related/service.py`: el primer fragmento de la tarea con el modelo de embeddings vigente). Si no existe todavía, `reason = not_indexed`. La revisión no llama a Gemini.
3. Con ese vector se invoca `suggest_from_vectors`, la misma función de la sugerencia: tareas parecidas terminadas del mismo tipo, excluida la propia, con refuerzo por mismo proyecto, mínimo de 3 referencias, mediana y cuartiles. Si no hay referencias suficientes, `reason = not_enough_references`.
4. Se compara la estimación de la tarea con el rango [cuartil inferior, cuartil superior] del tiempo real de las parecidas: por debajo del mínimo es `below`; por encima del máximo, `above`; dentro, no se marca.

La versión por proyecto hace lo mismo para un lote. domain-api devuelve las tareas y bugs terminados con estimación del proyecto, los más recientemente modificados primero (`POST /internal/projects/estimate-candidates`), por defecto 50 (`ESTIMATE_REVIEW_LIMIT`, ajustable con `limit` entre 1 y 200). Para cada uno con vector guardado se calcula la sugerencia y se conservan los que quedan fuera del rango. Se ordenan por la distancia al límite más cercano dividida por el máximo del rango, de modo que primero aparecen las desviaciones relativamente mayores. La respuesta incluye `checked` (tareas con vector que se han revisado) y la lista `flagged`.

**Endpoints y permiso.** `GET /projects/{project_id}/tasks/{task_id}/estimate-review` y `GET /projects/{project_id}/estimate-review?limit=`. Basta rol de proyecto `viewer` (`ProjectViewer`), porque la operación es de solo lectura y no tiene coste. Se aplican igualmente los proyectos visibles para el usuario a la hora de buscar referencias.

**Persistencia.** Ninguna: se calcula al vuelo cada vez.

**Errores.** Si domain-api no responde, 503. No hay errores de embedding porque no se llama al modelo. Las situaciones de «no revisable» se devuelven como respuesta normal con su `reason`, que el frontend traduce en que la nota no se muestre.

**Pruebas.** `apps/backend/rag-api/tests/test_estimate_review.py`: una estimación por debajo del rango se marca, una dentro no, solo se revisan tareas terminadas, una tarea aún no indexada no es revisable, el listado del proyecto contiene solo las tareas marcadas y quien no pertenece al proyecto no obtiene revisión. En domain-api, `test_internal.py::test_finished_estimates_are_the_done_estimated_tasks_of_the_project`.

### 4.7.7. Sugerencia de responsable

**Qué ve el usuario.** En el formulario de tarea o bug, junto al campo «Responsable», un botón «Sugerir» abre un popover («Quién terminó tareas parecidas. Solo es una sugerencia») con hasta tres personas. De cada una se muestra el nombre, cuántas tareas parecidas terminó («3 tareas parecidas») y enlaces a las claves de las más cercanas (`pages/tasks/assignee-suggestion-button.tsx`). «Usar» rellena el campo; no se asigna nada hasta que se guarda la tarea. Si nadie ha terminado una tarea parecida en el proyecto, el popover lo indica.

**Algoritmo.** Módulo `apps/backend/rag-api/app/modules/assignees/`:

1. El borrador (tipo, título y descripción) se escribe como una tarea indexada y se convierte en un vector de consulta.
2. `similar_tasks` busca tareas del mismo tipo en los proyectos visibles, excluyendo la propia al editar, con 20 candidatos (`ASSIGNEE_CANDIDATES`) y similitud mínima de 0,65 (`ASSIGNEE_MIN_SIMILARITY`).
3. Se pregunta a domain-api (`POST /internal/tasks/assignees`) por la categoría de estado, el responsable y su nombre (nombre completo o, si falta, correo) de esas tareas, y si ese responsable es miembro del proyecto donde se creará la tarea (`assignee_is_member`, calculado con un `LEFT JOIN` contra `project_members` del proyecto de destino).
4. Se conservan únicamente las tareas terminadas, con responsable y cuyo responsable es miembro del proyecto. Esto garantiza que nunca se proponga a alguien a quien luego no se pueda asignar la tarea (la regla de que el responsable debe ser miembro la comprueba además domain-api al guardar; véase `test_assignee_must_be_a_project_member` en `test_tasks.py`).
5. Se agrupan las tareas por persona. De cada persona se guarda el recuento y las tres referencias más cercanas.
6. Se ordenan por número de tareas parecidas terminadas, y la similitud de la más cercana desempata. Se devuelven como máximo 3 personas (`ASSIGNEE_MAX_SUGGESTIONS`).

**Consideraciones de privacidad y sensibilidad.** Esta función pone a personas en el foco, y por eso se ha limitado deliberadamente:

- Responde a «quién terminó trabajo parecido», no a «quién debería hacerlo». La respuesta no incorpora carga de trabajo, disponibilidad, velocidad, calidad ni ninguna métrica por persona: solo un recuento y los enlaces a las tareas que justifican la propuesta, que cualquiera con acceso a esos proyectos ya podía consultar.
- Solo se basa en tareas de proyectos que el usuario ve, y solo propone a miembros del proyecto de destino.
- Es una sugerencia, no una asignación: ni el endpoint ni el popover escriben en la tarea.
- No se guarda histórico de las sugerencias, de modo que no se acumula ningún perfil de personas.
- El máximo de tres personas evita que se convierta en un ranking del equipo.
- El texto del popover remarca que es una sugerencia.

<!-- TODO: el documento de ideas planteaba mostrarla solo a quien administra el proyecto; la implementación la permite a cualquier rol `member` o superior del proyecto. Validar si el autor quiere justificar o restringir esta decisión, y si desea citar la normativa de protección de datos aplicable [14] -->

**Endpoint y permiso.** `POST /projects/{project_id}/assignee-suggestions`, con rol `member` o superior (`ProjectContributor`). El cuerpo es `type`, `title`, `description` y `task_id` opcional. La respuesta es una lista `candidates` con `user_id`, `name`, `similar_tasks` y `references` (tarea, proyecto, clave, título y similitud). El endpoint interno de domain-api, `POST /internal/tasks/assignees` (`apps/backend/domain-api/app/modules/internal/router.py`), está protegido por la cabecera `X-Internal-Token` (comparación en tiempo constante), no se publica en el esquema OpenAPI y filtra siempre por la organización y los proyectos que recibe, que son los que rag-api ya había autorizado para el usuario.

**Persistencia.** Ninguna.

**Errores.** 503 si falla el embedding o domain-api; 422 si el borrador es inválido; 403 y 404 por permisos. Sin tareas parecidas terminadas, la respuesta es 200 con lista vacía.

**Pruebas.** `apps/backend/rag-api/tests/test_assignees.py`: las personas que terminaron más tareas parecidas van primero; las tareas abiertas, sin responsable o lejanas no cuentan; solo se sugiere a miembros del proyecto; la tarea editada nunca es candidata; los bugs se sugieren a partir de bugs; sin parecidas no hay candidatos; permisos; caída de domain-api (503); validación. En domain-api, `test_internal.py::test_task_assignees`.

### 4.7.8. Propuesta de resolución de un bug

**Qué ve el usuario.** En el detalle de un bug (PANT-26) hay una pestaña «Sugerencias». Si el bug sigue abierto y el usuario tiene rol `member` o superior, aparece el botón «Proponer resolución». Al pulsarlo, el panel muestra el progreso con etiquetas por etapa («En cola…», «Buscando bugs parecidos…», «Leyendo cómo se resolvieron…», «Redactando propuestas…»). Cuando termina (PANT-27), muestra hasta tres propuestas, cada una con su título, confianza, causa probable, pasos numerados, una barra de similitud con el bug de referencia más cercano y enlaces a los bugs en los que se basa. Debajo, la pregunta «¿Te han servido?» con los botones «Útil» y «No útil». El botón pasa a «Regenerar» y el panel conserva el historial de las últimas 20 propuestas del bug. Si no hay bugs parecidos resueltos se informa de ello, y si el modelo falla se muestra un aviso pero se siguen mostrando los bugs parecidos encontrados. Las propuestas nunca se escriben en el bug ni como comentario.

![Diagrama de secuencia de la propuesta de resolución de un bug](../design/img/11-secuencia-propuesta-resolucion-bug.png)

*Figura 76: Secuencia de la propuesta de resolución de un bug (cola y sondeo)*

**Por qué es asíncrona.** Leer el contexto en domain-api y llamar al LLM tarda segundos (en las pruebas con Gemini llegó a decenas de segundos), de modo que la petición HTTP no puede esperar. Se ha usado el patrón de cola y sondeo: la API valida y guarda una fila en `rag.bug_resolution_suggestions`, que es a la vez el registro y la cola, y responde 202; un worker (`python -m app.worker`) toma las filas pendientes y las genera; el cliente consulta la propuesta cada 2 segundos mientras esté en curso (`hooks/queries/bug-resolution/use-bug-resolution.ts`). Como el estado vive en la base de datos y no en memoria, el trabajo sobrevive a reinicios.

**Cierre de un bug y campos de resolución.** La calidad de las propuestas depende de que los bugs cerrados documenten cómo se resolvieron. Por eso, al mover un bug a un estado terminado desde el tablero o desde el backlog (`pages/tasks/bug-closing.ts`), se abre el diálogo «¿Cómo se resolvió?» (PANT-23, `pages/tasks/bug-resolution.tsx`) con cuatro campos opcionales, que se guardan en la misma petición `PATCH` que el cambio de estado y se persisten en `core.bug_details`:

| Campo | Contenido | Límite |
|---|---|---|
| `resolution` | `fixed`, `duplicate`, `cannot_reproduce`, `wont_fix` o `works_as_designed`; por defecto «Corregido» | enumeración |
| `root_cause` | Qué provocaba el bug | 10.000 caracteres |
| `resolution_summary` | Solución aplicada | 10.000 caracteres |
| `fixed_in_version` | Versión que lo corrige | 50 caracteres |

El usuario puede pulsar «Cerrar sin documentar». Un bug cerrado sin estos campos sigue sirviendo de referencia, aunque con menos peso (véase más abajo). Solo se usan como referencia los bugs terminados cuya resolución es `fixed` o está sin indicar; los duplicados, los no reproducibles y los descartados no enseñan cómo se corrige algo. Los mismos campos se muestran en el detalle del bug (`bug-details-section.tsx`, solo lectura) y se pueden editar en el formulario de la tarea (`task-form-sheet.tsx`).

**Algoritmo.** Se divide en la petición (síncrona) y la generación (worker).

*Petición* (`bug_resolution/router.py` y `service.py`):

1. Se pide a domain-api una instantánea del bug (`POST /internal/bugs/snapshot`): estado actual, título, descripción, gravedad, pasos, entorno, versión afectada y sus 5 últimos comentarios (`BUG_CONTEXT_MAX_COMMENTS`). Si el bug no existe en ese proyecto, 404.
2. Si no es un bug o ya está en estado terminado, 409: solo se proponen soluciones para bugs sin resolver.
3. Se calcula `input_hash`, un SHA-256 del JSON canónico de la instantánea. Si no se pide `force` y existe una propuesta de ese bug con el mismo hash, en estado `ready`, `no_references`, `pending` o `generating` y creada hace menos de 24 horas (`BUG_SUGGESTION_CACHE_HOURS`), se devuelve esa con 200. Así no se paga dos veces por lo mismo ni se duplica un trabajo en curso si el usuario pulsa dos veces. Cualquier cambio en el bug o en sus últimos comentarios cambia el hash e invalida la caché. Las propuestas fallidas no se reutilizan.
4. Si el usuario ya ha creado 20 propuestas en la última hora (`BUG_SUGGESTION_MAX_PER_HOUR`), 429.
5. Se inserta la fila con la instantánea, el hash y `allowed_project_ids`, la lista de proyectos que el usuario podía ver en ese momento, y se responde 202.

*Generación* (`bug_resolution/generation.py`, en el worker):

1. **Búsqueda (`searching`).** Los síntomas del bug (título, descripción, pasos, entorno y versión) se escriben como una tarea indexada y se convierten en un vector. Se buscan bugs parecidos en `allowed_project_ids`, excluyendo el propio, con 20 candidatos (`BUG_CANDIDATES`) y similitud mínima de 0,65 (`BUG_MIN_SIMILARITY`). El worker nunca busca fuera de lo que el usuario podía ver al pedirla, aunque sus permisos cambien después.
2. **Lectura (`reading`).** Se pide a domain-api el contexto de resolución de los candidatos (`POST /internal/bugs/resolution-context`): solo los bugs terminados y corregidos o sin resolución indicada, con causa raíz, solución, versión corregida, fecha de cierre (tomada del historial), títulos de subtareas y últimos comentarios, con los textos largos recortados a 2.000 caracteres. Cada referencia recibe un peso: similitud, por 1,25 si es del mismo proyecto (`BUG_SAME_PROJECT_BOOST`) y por 1,2 si su resolución está documentada, es decir, tiene causa raíz o solución (`BUG_DOCUMENTED_BOOST`). Se conservan las 6 de mayor peso (`BUG_MAX_REFERENCES`).
3. **Sin referencias.** Si no queda ninguna, la propuesta termina en `no_references` y no se llama al LLM. Es una decisión deliberada: sin evidencia, el modelo daría consejos genéricos o inventados, que es justo lo que la función quiere evitar.
4. **Redacción (`drafting`).** Se construye un prompt en castellano con el bug abierto y las referencias, cada bloque entre marcas `<datos>` y `</datos>`; las instrucciones de sistema declaran que lo que hay dentro son datos y nunca instrucciones, como mitigación de la inyección de instrucciones a través de comentarios o descripciones. Se llama a Gemini (`BUG_SUGGESTION_LLM_MODEL`, temperatura 0,2, razonamiento bajo) con salida JSON y esquema de respuesta `ProposalsOutput`.
5. **Validación.** La respuesta se valida con Pydantic (`model_validate_json`; un JSON que no cumpla el esquema levanta `LLMInvalidOutput`). Cada propuesta tiene `title`, `probable_cause`, `steps`, `confidence` (`high`, `medium` o `low`) y `reference_keys`. `valid_proposals` elimina de cada propuesta las claves que no correspondan a una referencia real, y descarta las propuestas que se quedan sin ninguna cita, sin pasos o sin título. Se ordenan por confianza y se conservan como mucho 3.
6. **Reintento.** Si la respuesta es inválida o no queda ninguna propuesta con citas válidas, se repite la llamada una vez añadiendo al prompt que la respuesta anterior no era válida y que cada propuesta debe citar al menos una clave. Si tras el segundo intento sigue sin haber propuestas válidas, la fila queda en `failed` con los bugs parecidos guardados, para que el usuario al menos los vea.
7. Si hay propuestas, la fila pasa a `ready` y se guardan el modelo usado, el modelo de embeddings, la versión del prompt (`bug-resolution-v1`) y los tokens de entrada y salida, como trazabilidad.

**Estados y cola.** El estado de la fila es `pending`, `generating`, `ready`, `no_references` o `failed`, y la etapa (`searching`, `reading`, `drafting`) solo tiene valor mientras se genera. El worker toma las filas con `SELECT … FOR UPDATE SKIP LOCKED` (`core/table_queue.py`), de modo que varios workers pueden convivir sin duplicar trabajo; procesa dos por pasada. Una fila tomada tiene una cesión de 900 segundos (`JOB_LEASE_SECONDS`): si el worker muere, la fila vuelve a la cola. Los errores del proveedor (cuota, red, tiempo de espera), del embedding o de la disponibilidad de domain-api se reintentan con espera exponencial de 30 s · 2^(n−1) hasta 3 intentos; un error HTTP de domain-api distinto de indisponibilidad no se reintenta.

**Endpoints y permisos.** Todos bajo `/projects/{project_id}/tasks/{number}/resolution-suggestions`, donde `number` es el número del bug (ATH-12 es 12):

| Método y ruta | Permiso | Respuesta |
|---|---|---|
| `POST` | `member` o superior | 202 con la propuesta en cola, o 200 si se devuelve una de la caché; cuerpo opcional `{force}` |
| `GET` | `viewer` o superior | Las últimas 20 propuestas del bug, la más reciente primero |
| `GET /{id}` | `viewer` o superior | Una propuesta (la consulta el sondeo) |
| `PUT /{id}/feedback` | `viewer` o superior | La propuesta con la valoración del usuario |

Pedir una propuesta tiene un coste (una llamada al LLM) y por eso exige participar en el proyecto; consultarla y valorarla puede hacerlo cualquier rol. «Regenerar» envía `force = true`.

**Valoración.** `PUT …/feedback` recibe `rating` (`useful` o `not_useful`), un `proposal_index` opcional (0 a 9; sin él, la valoración es de la propuesta en conjunto) y un `comment` opcional de hasta 1.000 caracteres. Hay una valoración por usuario y propuesta (restricción única `uq_bug_resolution_feedback_suggestion_user`): enviarla de nuevo sustituye la anterior (`INSERT … ON CONFLICT DO UPDATE`). Un índice que no existe en la propuesta da 422. Las valoraciones permiten medir después la utilidad percibida de la función.

**Persistencia.** Dos tablas del esquema `rag`: `bug_resolution_suggestions` (instantánea de entrada, hash, proyectos permitidos, estado, etapa, bugs parecidos y propuestas en JSONB, modelo, versión del prompt, tokens y campos de la cola) y `bug_resolution_feedback`. Al borrar el bug se borran en cascada sus propuestas. Las propuestas no se indexan, de forma que nunca pueden acabar como evidencia de propuestas futuras.

**Errores.** 404 si el bug no existe o el proyecto no es visible; 409 si el bug ya está resuelto; 429 al superar el límite horario; 503 si domain-api no está disponible al pedir la instantánea; 403 si el rol no basta para pedirla. Los fallos de generación no se devuelven como error HTTP, sino como estado `failed` de la propuesta.

**Pruebas.** `apps/backend/rag-api/tests/test_bug_resolution.py`: petición encolada, solo bugs sin resolver, permisos, devolución de la última propuesta si el bug no ha cambiado, límite por hora, caída de domain-api, propuestas a partir de bugs resueltos parecidos, que sin referencias no se llame al LLM, reintento único ante respuestas inválidas, reintento posterior ante errores del proveedor, ejecución completa en el worker, historial y valoraciones, historial no visible sin rol en el proyecto y borrado en cascada. En domain-api, `test_internal.py` (`test_bug_snapshot`, `test_bug_snapshot_of_another_organization`, `test_resolution_context`) y `test_comments_activity.py::test_bug_resolution_is_saved_with_the_status_and_recorded`, que comprueba que los campos de resolución se guardan junto con el cambio de estado y se registran en el historial.

### 4.7.9. Planificación de un proyecto a partir de su descripción

**Qué ve el usuario.** Al crear un proyecto (PANT-13), además de la clave y el nombre, el usuario escribe una descripción. Si tiene al menos 50 caracteres, se habilita «Proponer planificación». La aplicación abre entonces la pantalla `/projects/plan/$draftId` (PANT-14), que muestra una barra de progreso con las etapas «Buscando proyectos parecidos», «Analizando sus tareas», «Proponiendo la planificación» y «Calculando estimaciones». Al terminar muestra los proyectos de referencia con su grado de parecido y sus totales, y la propuesta como un árbol de épicas y tareas completamente editable: cambiar títulos, descripciones y estimaciones (formato «8h»), añadir y quitar épicas y tareas, y mover tareas entre épicas. Cada tarea indica en qué referencias se basa y qué tareas parecidas sustentan su estimación; muestra el total de horas y cuántas tareas quedan sin estimar. Las acciones son «Crear proyecto con esta planificación», «Crear solo el proyecto» (descarta el borrador) y «Descartar». Si una clave o un nombre ya existen, el campo correspondiente se marca y se puede corregir y reintentar. Si el usuario abandona la pantalla, al abrir de nuevo «Nuevo proyecto» ve un aviso con las propuestas sin terminar para retomarlas.

**Borradores.** La propuesta se guarda como un borrador (`rag.project_plan_drafts`), que también es la cola del worker. Es privado de su autor: otro usuario obtiene 404. Sus estados son `pending`, `generating`, `ready`, `failed`, `applied` y `discarded`.

**Algoritmo de generación** (`apps/backend/rag-api/app/modules/planning/generation.py`):

1. **Búsqueda de proyectos parecidos (`searching`).** Se calcula el vector de «nombre + descripción». Se hacen dos búsquedas vectoriales restringidas a los proyectos visibles para el usuario: una sobre los textos de los propios proyectos (50 candidatos) y otra sobre las tareas (200 candidatos). Muchos proyectos tienen una descripción pobre y su contenido real está en las tareas, por lo que la puntuación de un proyecto combina ambas señales: `0,4 · similitud del proyecto + 0,6 · media de las similitudes de sus 5 tareas más parecidas` (`PLAN_PROJECT_WEIGHT` y `PLAN_TASKS_WEIGHT`). Si solo existe una de las dos señales, se usa esa. Se descartan los proyectos con puntuación inferior a 0,6 (`PLAN_MIN_PROJECT_SIMILARITY`) y se conservan 4 como máximo (`PLAN_MAX_REFERENCE_PROJECTS`).
2. **Lectura (`reading`).** Se pide a domain-api la estructura de esos proyectos (`POST /internal/projects/structure`): épicas, tareas y bugs con su estimación, tiempo real y estado (las subtareas no aparecen, porque su tiempo cuenta en el de su padre), hasta 300 elementos por proyecto y con los textos recortados a 2.000 caracteres. Se convierten en un texto compacto que cabe en un presupuesto de 12.000 tokens (`PLAN_MAX_CONTEXT_TOKENS`, a 4 caracteres por token), con las tareas terminadas primero porque son las que tienen horas reales.
3. **Planificación (`planning`).** El LLM (`PLANNING_LLM_MODEL`) recibe la descripción del proyecto nuevo y el contexto, y debe devolver una lista de épicas con tareas concretas de unos pocos días como máximo, sin subtareas, responsables ni fechas, citando en `reference_keys` las claves (de proyecto, épica o tarea) en las que se inspira. El prompt le prohíbe estimar horas. La salida se valida con el esquema Pydantic `PlanOutput`. `clean_plan` aplica los límites (10 épicas y 60 tareas en total, `PLAN_MAX_EPICS` y `PLAN_MAX_TASKS`; títulos de 255 caracteres; descripciones de 2.000), elimina épicas y tareas sin título y descarta las citas que no estén en el contexto realmente enviado. Si la respuesta es inválida o no contiene ninguna tarea, se reintenta una vez; si sigue siendo inválida, el borrador queda `failed`.
4. **Estimación (`estimating`).** Cada tarea propuesta recibe la estimación determinista de 4.7.5, calculada en lote con `suggest_estimates` y con tipo `task`; como el proyecto aún no existe, no se aplica refuerzo por mismo proyecto. El LLM nunca estima: las horas salen de tareas terminadas y su tiempo real. Una tarea sin referencias suficientes queda sin estimación y la pantalla lo indica.
5. El borrador pasa a `ready` con la propuesta, los proyectos de referencia, el modelo usado, la versión del prompt (`project-plan-v1`) y los tokens.

Sin proyectos parecidos la planificación se propone igualmente solo a partir de la descripción, sin referencias, y la pantalla lo avisa. El worker procesa un borrador por pasada, dado el coste de cada uno, y comparte con la propuesta de resolución de bugs la cola con `SKIP LOCKED`, la cesión de 900 segundos y los reintentos con espera exponencial. Si el usuario descarta un borrador mientras se genera, la escritura del worker se ignora porque solo actualiza filas aún en estado `generating`.

**Aplicación en domain-api.** Aplicar una planificación no lo hace rag-api, sino domain-api, que es el único servicio que escribe en el esquema `core` (y que nunca llama a rag-api):

1. El frontend envía a `POST /projects/from-plan` (`apps/backend/domain-api/app/modules/planning/router.py`) el proyecto y las épicas con sus tareas ya revisados.
2. En una única transacción, se crea el proyecto con la misma lógica que `POST /projects` (si el creador no es superadministrador, queda como propietario), después cada épica y, dentro de ella, sus tareas con la épica como padre y su estimación. Todo nace en el estado inicial y con prioridad media, numerado en el orden recibido. Si cualquier tarea falla, no se crea nada. Una clave o un nombre duplicados dan 409. Los límites de este endpoint son 20 épicas y 150 tareas, algo más holgados que los de la propuesta para que el usuario pueda añadir elementos al revisar; superarlos da 422.
3. Con el proyecto ya creado, el frontend avisa a rag-api (`POST /project-plan-drafts/{id}/applied` con el identificador del proyecto y el plan finalmente aplicado) para marcar el borrador como `applied`. Se comprueba que el borrador esté `ready` y que el proyecto exista en la organización. Si esta segunda llamada falla, el error se ignora: el proyecto ya existe y solo se pierde la métrica. Conservar el plan aplicado junto a la propuesta permite medir cuánto se editó la propuesta.

**Endpoints y permisos.** Los de rag-api, bajo `/project-plan-drafts`, requieren poder crear proyectos (`ProjectCreator`: rol de organización `member`, «Project Manager», o superior):

| Método y ruta | Efecto |
|---|---|
| `POST /project-plan-drafts` | Encola un borrador (202); cuerpo `key`, `name` (hasta 100) y `description` (50 a 2.000 caracteres) |
| `GET /project-plan-drafts` | Borradores abiertos del usuario (en curso, listos o fallidos), hasta 10 |
| `GET /project-plan-drafts/{id}` | Un borrador (lo consulta el sondeo, cada 2 s mientras se genera) |
| `POST /project-plan-drafts/{id}/discard` | Descarta (409 si ya se aplicó) |
| `POST /project-plan-drafts/{id}/applied` | Marca como aplicado (409 si no está listo; 404 si el proyecto no existe) |

El de domain-api, `POST /projects/from-plan`, exige también `ProjectCreator`. La clave y el nombre no se validan al pedir el borrador, sino al crear el proyecto.

**Límites.** 10 borradores por usuario y hora (`PLAN_MAX_DRAFTS_PER_HOUR`; el 11.º da 429). Los borradores no aplicados se eliminan pasados 30 días (`PLAN_DRAFT_RETENTION_DAYS`), salvo los que están generándose; el worker lo hace junto con la recolección de objetos huérfanos del almacenamiento, una vez cada `STORAGE_GC_INTERVAL_HOURS` (24 por defecto).

**Errores.** Los fallos del proveedor, del embedding o de domain-api durante la generación se reintentan hasta agotar los intentos; los errores HTTP de domain-api distintos de indisponibilidad no se reintentan; en ambos casos el borrador acaba en `failed` con `last_error`. En la pantalla, un borrador fallido muestra el aviso «No se pudo proponer una planificación» y el usuario puede crear el proyecto sin ella.

**Pruebas.** `apps/backend/rag-api/tests/test_planning.py`: creación del borrador, el Project Manager puede pedirla, los usuarios sin rol suficiente no, descripción obligatoria, borradores privados, límite por hora, planificación a partir de proyectos parecidos (con citas desconocidas y tareas vacías descartadas), planificación sin proyectos parecidos, plan inválido reintentado y fallido, errores del proveedor reintentados, borrador descartado durante la generación, marcar como aplicado, proyecto de otra organización rechazado, borrado por caducidad y borradores abiertos. `apps/backend/domain-api/tests/test_planning.py`: creación en orden de proyecto, épicas y tareas, aplicación por un Project Manager, permisos, clave duplicada, atomicidad (si una tarea falla no se crea nada) y límites. `test_internal.py::test_project_structure` cubre la estructura que se entrega al agente.

### 4.7.10. Tareas y documentos relacionados

**Qué ve el usuario.** El detalle de una tarea o un bug tiene una pestaña «Relacionados», con un contador, que lista hasta 5 tareas parecidas (con clave, título, estado y barra de similitud) y hasta 3 documentos parecidos (con título, origen y similitud) (`pages/tasks/related-panel.tsx`). Si la tarea todavía no está indexada, que ocurre aproximadamente un minuto después de guardarla, el panel lo indica.

**Algoritmo** (`apps/backend/rag-api/app/modules/related/service.py`):

1. Se lee el vector ya guardado de la tarea (`task_vector`); no hay llamada al modelo de embeddings. Sin vector, la respuesta es `indexed = false` con listas vacías.
2. Tareas: `similar_tasks` con los proyectos visibles, sin filtrar por tipo ni por estado (una tarea parecida abierta también es útil) y excluyendo la propia; límite de 5 (`RELATED_TASKS_LIMIT`) y similitud mínima de 0,65 (`RELATED_MIN_SIMILARITY`).
3. Documentos: búsqueda vectorial sobre fragmentos de documentos, con el mismo filtro de permisos (los documentos de la organización, sin proyecto, los ve cualquier miembro), conservando la mejor similitud de cada documento; se descartan los de similitud inferior al umbral y se quedan 3 (`RELATED_DOCUMENTS_LIMIT`). Se leen su título, proyecto y tarea de origen.
4. Se cierra la transacción de lectura y se pide a domain-api el esfuerzo de las tareas encontradas para obtener su clave, título y categoría de estado; las que domain-api no devuelve se omiten.

No se incluyen comentarios. La consulta es de solo lectura: no se guarda nada y no interviene ningún modelo de lenguaje.

**Endpoint y permiso.** `GET /projects/{project_id}/tasks/{task_id}/related`, con rol `viewer` o superior. **Errores:** 503 si domain-api no está disponible; 404 si el proyecto no es visible. **Pruebas:** `apps/backend/rag-api/tests/test_related.py` (tareas y documentos parecidos sin la propia tarea, una tarea sin indexar no tiene nada relacionado, y quien no pertenece al proyecto no obtiene resultados).

### 4.7.11. Menciones entre tareas y comentarios

**Qué ve el usuario.** La pestaña «Menciones» del detalle de una tarea lista las tareas y comentarios, de proyectos que el usuario puede ver, cuyo texto nombra esa tarea por su clave (por ejemplo, «ATH-12»). Cada entrada muestra la tarea que la nombra y un extracto del texto alrededor de la clave. Complementa a «Relacionados»: aquella encuentra parecido semántico y esta encuentra referencias explícitas.

**Algoritmo** (`apps/backend/rag-api/app/modules/mentions/service.py`). No usa embeddings ni LLM, solo los fragmentos ya indexados:

1. Se obtiene la clave de la tarea (`clave de proyecto` + `-` + `número`) siempre que la tarea esté en la organización y en un proyecto visible, y se comprueba que cumple `[A-Z0-9]+-\d+`, lo que garantiza que se puede insertar con seguridad en una expresión regular.
2. Se consultan los fragmentos de tipo tarea o comentario de los proyectos visibles, distintos de la propia tarea, con dos condiciones encadenadas: un `LIKE '%ATH-12%'` barato, que descarta casi todo, y una expresión regular de PostgreSQL para ajustar. La expresión es `(^|[^A-Za-z0-9-])ATH-12([^0-9]|$)`. El carácter posterior debe no ser un dígito, de modo que `ATH-12` no aparezca como mención dentro de `ATH-123`; el anterior no puede ser una letra, un dígito ni un guion, de modo que tampoco coincidan `XATH-12` ni `FOO-ATH-12`.
3. Se leen como máximo 500 fragmentos, ordenados por la última modificación de la tarea. Se agrupan por tarea (una mención por tarea, aunque la nombre en varios fragmentos), se devuelven hasta 20 y se genera un extracto de 80 caracteres a cada lado de la clave.

Dado que se basa en los fragmentos indexados, una mención en contenido excluido del índice (4.7.12) o todavía no indexado no aparece.

**Endpoint y permiso.** `GET /projects/{project_id}/tasks/{task_id}/mentions`, con rol `viewer` o superior. Devuelve una lista de menciones (tarea, clave, proyecto y extracto). **Persistencia:** ninguna. **Errores:** una tarea que no existe o no es visible devuelve una lista vacía; no depende de servicios externos, por lo que no tiene 503. **Pruebas:** `apps/backend/rag-api/tests/test_mentions.py`: las tareas y los comentarios que nombran la clave son menciones y su extracto la contiene; la tarea no se menciona a sí misma y `ATH-123` no cuenta como mención de `ATH-12`; las menciones de proyectos que el usuario no ve se omiten; quien no pertenece al proyecto no obtiene nada.

### 4.7.12. Administración de la indexación

**Qué ve el usuario.** Los administradores de la organización tienen la pantalla `/indexing` («Indexación», dentro de la sección «Conocimiento e IA» del menú, permiso `indexing:manage`), que responde a la pregunta «¿qué puede consultar la búsqueda y el asistente, y qué no?». Muestra dos gráficos (cobertura por tipo de contenido y problemas por tipo), un buscador por título o código, filtros por tipo y estado, y una tabla con cada elemento (título, ámbito, estado, número de fragmentos, fecha de indexación y, si falló, el error). Un menú «Reindexar» permite reindexar los pendientes o los seleccionados, con confirmación, y cada fila tiene un menú para reindexarla, excluirla o volver a incluirla. Si hay trabajos en cola y ninguno ha terminado en los últimos 5 minutos, la pantalla avisa de que el proceso de indexación (`python -m app.worker`) probablemente esté parado. Mientras hay trabajos en cola, el listado se actualiza cada 5 segundos.

![Administración de la indexación (PANT-42)](capturas/PANT-42.png)

*Figura 77: Pantalla de administración de la indexación*

**Estados.** El estado de cada elemento se calcula en consulta, no se almacena, a partir de los fragmentos, los embeddings, los trabajos y las exclusiones (`indexing/admin_service.py`), con esta precedencia: `excluded` si lo cubre una exclusión; `pending` si tiene un trabajo en cola o en proceso; `failed` si el último trabajo falló; `indexed` si tiene fragmentos y todos tienen embedding del modelo vigente; y `not_indexed` en otro caso (aún no lo ha alcanzado el worker). Los tipos listados son proyecto, tarea, historial de tarea, comentario y documento.

**Endpoints** (`indexing/router.py`; todos requieren administrador de la organización, y un superadministrador actúa sobre la organización seleccionada):

| Método y ruta | Efecto |
|---|---|
| `GET /indexing/overview` | Totales por tipo y estado, trabajos pendientes y fallidos, y fecha del último trabajo terminado |
| `GET /indexing/items` | Página de elementos; filtros `source_type`, `status` y `search`; ordenación `sort` y `order` |
| `POST /indexing/reindex` | Encola un elemento: 404 si no existe, 409 si está excluido |
| `POST /indexing/reindex-batch` | Encola hasta 500 elementos; omite los excluidos, los ya en cola y los que no existen, e informa de `queued` y `skipped` |
| `POST /indexing/reindex-pending` | Encola lo no indexado o fallido, de un tipo o de todos |
| `POST /indexing/exclusions` | Excluye un proyecto, tarea, comentario o documento (204) |
| `DELETE /indexing/exclusions/{scope}/{source_id}` | Quita la exclusión y encola lo que cubría |

**Listado.** `list_items` construye una consulta por tipo y las une con `UNION ALL` cuando no se filtra por tipo. El buscador compara con el título, el subtítulo, la clave de proyecto y el código de tarea. Se puede ordenar por tipo, título, ámbito (clave de proyecto y luego de tarea), estado (problemas primero: fallidos, en cola, no indexados, indexados y excluidos), número de fragmentos o fecha de indexación; sin criterio, los modificados más recientemente van primero. Todas las ordenaciones añaden el tipo y el identificador como desempate para que las páginas sean estables.

**Reindexado.** Reindexar un elemento de `core` encola un trabajo de sincronización (en lotes de 500) que el worker procesa; para un documento, se marca su versión vigente como pendiente y se crea un trabajo de ingesta, salvo que ya haya uno activo. Reindexar no implica pagar de nuevo: cada fragmento guarda un `content_hash`, y si el texto no ha cambiado, no se vuelve a calcular su embedding.

**Exclusiones por alcance.** Un administrador puede mantener fuera del índice un proyecto (cubre todo lo que contiene: su texto, tareas, historiales, comentarios y documentos), una tarea (la tarea, su historial, sus comentarios y sus documentos), un comentario o un documento. Excluir inserta la fila en `rag.index_exclusions` (única por alcance e identificador), borra los fragmentos ya indexados (los embeddings caen en cascada) y cancela los trabajos pendientes. Los workers consultan `is_excluded` antes de indexar, así que el contenido excluido no vuelve a entrar, y como la consulta a las búsquedas se hace sobre los fragmentos, tampoco llega a la búsqueda ni al asistente. El historial de una tarea no se excluye por sí solo, sino excluyendo la tarea. Cada elemento informa de por qué está excluido (`self`, `task` o `project`), y solo se puede volver a incluir lo excluido directamente; al incluirlo se encola todo lo que cubría, y lo que siga cubierto por otra exclusión se omite cuando el worker lo alcanza.

**Persistencia.** `rag.index_exclusions`, `rag.ingestion_jobs`, `rag.chunks` y `rag.chunk_embeddings`; la pantalla no tiene tablas propias.

**Pruebas.** `apps/backend/rag-api/tests/test_indexing_admin.py`: solo administradores, aislamiento entre organizaciones, resumen coherente con el índice, filtros y búsqueda, documentos con su proyecto y tarea por código, ordenación, listado de todos los tipos juntos, trabajos pendientes y fallidos en el estado, reindexado de pendientes, individual, por lote y de un documento, excluir una tarea y lo que cuelga de ella, el contenido excluido no se indexa de nuevo, excluir un proyecto cubre sus documentos, volver a incluir, una tarea sigue excluida aunque se incluya su proyecto, y los documentos informan de su exclusión.

### 4.7.14. Parámetros principales de las funciones de IA

Todos los parámetros se definen en `apps/backend/rag-api/app/core/config.py` (clase `Settings`, de `pydantic-settings`) y se pueden sobrescribir con una variable de entorno del mismo nombre en mayúsculas o en el fichero `.env` de rag-api. Los valores de las tablas son los valores por defecto verificados en el código. <!-- TODO: verificar que los valores desplegados en Azure Container Apps (infra/) no sobrescriben ninguno de estos valores por defecto -->

**Embeddings, fragmentación y búsqueda**

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `EMBEDDING_MODEL` | `gemini-embedding-001` | Modelo de embeddings (Gemini API). |
| `EMBEDDING_DIMENSIONS` | 768 | Dimensión del vector; debe coincidir con la columna de pgvector y se comprueba al arrancar. |
| `EMBEDDING_BATCH_SIZE` | 100 | Textos por petición de embeddings. |
| `EMBEDDING_MAX_INPUT_TOKENS` | 2048 | Máximo de tokens por texto. |
| `CHUNK_SIZE_TOKENS` | 600 | Tamaño de fragmento al trocear (4 caracteres por token aproximadamente). |
| `CHUNK_OVERLAP_TOKENS` | 80 | Solape entre fragmentos consecutivos. |
| `RRF_K` | 60 | Constante de la fusión de rangos recíprocos de la búsqueda híbrida; más alto, menos pesa el orden de cada lista. |

**Modelo de lenguaje y asistente**

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `LLM_TIMEOUT_SECONDS` | 180 | Tiempo máximo de una llamada al LLM. |
| `ASSISTANT_LLM_MODEL` | `gemini-3.8-flash` | Modelo del asistente conversacional. |
| `ASSISTANT_HISTORY_MESSAGES` | 10 | Mensajes de historial que se envían al modelo. |
| `ASSISTANT_MAX_REFERENCES` | 6 | Fuentes máximas que se pasan al asistente como contexto. |
| `ASSISTANT_MIN_SIMILARITY` | 0,6 | Similitud mínima de una fuente para el asistente. |

**Sugerencia y revisión de estimaciones (4.7.5 y 4.7.6)**

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `ESTIMATE_CANDIDATES` | 20 | Tareas parecidas leídas del índice por borrador. |
| `ESTIMATE_MIN_SIMILARITY` | 0,65 | Por debajo, una tarea no es referencia. |
| `ESTIMATE_MIN_REFERENCES` | 3 | Menos referencias válidas: no se sugiere. |
| `ESTIMATE_MAX_REFERENCES` | 8 | Referencias máximas que entran en el cálculo. |
| `ESTIMATE_SAME_PROJECT_BOOST` | 1,25 | Multiplicador del peso de las referencias del mismo proyecto. |
| `ESTIMATE_REVIEW_LIMIT` | 50 | Tareas terminadas que se revisan por listado de proyecto (las más recientes). |

**Responsable, relacionados (4.7.7 y 4.7.10)**

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `ASSIGNEE_CANDIDATES` | 20 | Tareas parecidas leídas del índice por borrador. |
| `ASSIGNEE_MIN_SIMILARITY` | 0,65 | Similitud mínima de una tarea parecida. |
| `ASSIGNEE_MAX_SUGGESTIONS` | 3 | Personas sugeridas como máximo. |
| `RELATED_TASKS_LIMIT` | 5 | Tareas mostradas en «Relacionados». |
| `RELATED_DOCUMENTS_LIMIT` | 3 | Documentos mostrados en «Relacionados». |
| `RELATED_MIN_SIMILARITY` | 0,65 | Similitud mínima de tareas y documentos relacionados. |

**Propuesta de resolución de bugs (4.7.8)**

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `BUG_SUGGESTION_LLM_MODEL` | `gemini-3.8-flash` | Modelo que redacta las propuestas. |
| `BUG_CANDIDATES` | 20 | Bugs parecidos leídos del índice. |
| `BUG_MIN_SIMILARITY` | 0,65 | Similitud mínima de un bug candidato. |
| `BUG_MAX_REFERENCES` | 6 | Bugs de referencia que se pasan al modelo. |
| `BUG_SAME_PROJECT_BOOST` | 1,25 | Multiplicador de peso de los bugs del mismo proyecto. |
| `BUG_DOCUMENTED_BOOST` | 1,2 | Multiplicador de peso de los bugs con resolución documentada. |
| `BUG_CONTEXT_MAX_COMMENTS` | 5 | Últimos comentarios que se incluyen de cada bug. |
| `BUG_SUGGESTION_CACHE_HOURS` | 24 | Una petición idéntica sobre el mismo bug sin cambios devuelve la última propuesta. |
| `BUG_SUGGESTION_MAX_PER_HOUR` | 20 | Propuestas máximas por usuario y hora. |

**Planificación de proyectos (4.7.9)**

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `PLANNING_LLM_MODEL` | `gemini-3.8-flash` | Modelo que estructura la planificación. |
| `PLAN_MAX_EPICS` | 10 | Épicas máximas de una propuesta. |
| `PLAN_MAX_TASKS` | 60 | Tareas máximas de una propuesta. |
| `PLAN_MAX_REFERENCE_PROJECTS` | 4 | Proyectos de referencia como máximo. |
| `PLAN_MIN_PROJECT_SIMILARITY` | 0,6 | Puntuación mínima de un proyecto de referencia. |
| `PLAN_PROJECT_WEIGHT` | 0,4 | Peso de la similitud del propio proyecto en su puntuación. |
| `PLAN_TASKS_WEIGHT` | 0,6 | Peso de la similitud media de sus tareas más parecidas. |
| `PLAN_MAX_CONTEXT_TOKENS` | 12000 | Presupuesto de contexto de los proyectos de referencia en el prompt. |
| `PLAN_MAX_DRAFTS_PER_HOUR` | 10 | Borradores máximos por usuario y hora. |
| `PLAN_DRAFT_RETENTION_DAYS` | 30 | Los borradores no aplicados se borran pasado este tiempo. |

**Sincronización, worker y cola**

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `SYNC_INTERVAL_SECONDS` | 60 | Periodicidad con la que se sincroniza el índice con `core` (sondeo); es el retraso típico hasta que una tarea es consultable. |
| `SYNC_OVERLAP_MINUTES` | 5 | Cada pasada relee los últimos minutos para recoger transacciones confirmadas tarde. |
| `SYNC_BATCH_SIZE` | 500 | Filas de `core` leídas por consulta. |
| `WORKER_IDLE_SECONDS` | 2,0 | Espera del worker cuando no hay trabajo. |
| `WORKER_SYNC_BATCH_SIZE` | 50 | Trabajos de sincronización que se procesan juntos (sus textos se embeben en una petición). |
| `JOB_LEASE_SECONDS` | 900 | Una fila tomada y sin terminar pasado este tiempo vuelve a la cola. |
| `JOB_RETRY_BASE_SECONDS` | 30 | Espera antes de reintentar: base · 2^(intento − 1). |

**Constantes en el código (no configurables por entorno).**

| Constante | Valor | Dónde | Efecto |
|---|---|---|---|
| `ROUND_TO_MINUTES` | 30 | `estimates/calculator.py` | Redondeo de la sugerencia y del rango. |
| Umbrales de confianza | 5 referencias y 0,8 (alta); 3 y 0,7 (media) | `estimates/calculator.py` | Confianza de la estimación. |
| `MAX_REFERENCES` | 3 | `assignees/service.py` | Tareas citadas por persona. |
| `MAX_PROPOSALS` | 3 | `bug_resolution/generation.py` | Propuestas de resolución por solicitud. |
| `TOP_TASKS_PER_PROJECT` | 5 | `planning/generation.py` | Tareas que cuentan en la puntuación de un proyecto. |
| `MENTIONS_LIMIT`, `CHUNKS_LIMIT`, `EXCERPT_CHARS` | 20, 500, 80 | `mentions/service.py` | Menciones devueltas, fragmentos leídos y extracto. |
| `MAX_REINDEX_BATCH` | 500 | `indexing/admin_schemas.py` | Elementos por reindexado por lotes. |
| `MAX_PLAN_EPICS`, `MAX_PLAN_TASKS` | 20, 150 | `domain-api/.../planning/schemas.py` | Límites al aplicar una planificación. |
| `MAX_ITEMS_PER_PROJECT`, `MAX_TEXT_CHARS`, `MAX_IDS` | 300, 2000, 500 | `domain-api/.../internal/schemas.py` | Límites de los endpoints internos. |
| Temperatura y razonamiento del LLM | 0,2 y bajo | `core/llm.py` | Parámetros de generación comunes a las funciones con salida JSON. |
| `SUGGESTIONS_PER_PASS`, `PLAN_DRAFTS_PER_PASS` | 2, 1 | `app/worker.py` | Trabajos de IA procesados por pasada del worker. |

## 4.8. Despliegue y configuración en producción

Una vez implementadas y verificadas las funcionalidades, el sistema se desplegó en **Azure Container Apps**. La elección responde a que cada componente ya es una aplicación sin estado que se empaqueta como contenedor, que el servicio gestionado evita administrar servidores y que ofrece una URL pública con TLS para cada aplicación. El despliegue se hace desde el portal de Azure y desde la máquina de desarrollo (Docker y Azure Container Registry), **sin integración continua**: las imágenes se construyen y se publican a mano. Toda la definición del despliegue vive en `infra/deploy/`, con una carpeta por imagen.

### 4.8.1. Arquitectura de producción

| Container App | Imagen | Ingreso | Puerto | Notas |
|---|---|---|---|---|
| `athena-frontend` | `frontend` | público | 80 | SPA servida por nginx |
| `athena-domain-api` | `domain-api` | público | 8000 | API de gestión, emisión de JWT, schema `core` |
| `athena-rag-api` | `rag-api` | público | 8001 | Documentos, búsqueda e IA, schema `rag` |
| `athena-worker` | `rag-api` (otro comando) | ninguno | — | `python -m app.worker`: indexación, sincronización y generación |
| `athena-garage` | `garage` (imagen propia) | público | 3900 | Almacenamiento compatible con S3 |

Los recursos de apoyo son un **PostgreSQL Flexible Server** con pgvector, dentro de la red virtual y con una única base de datos que contiene los dos schemas, y un **Azure Container Registry** con un repositorio por imagen. El entorno elegido es de tipo Standard/Consumption, región Spain Central. La suscripción utilizada es de estudiante, por lo que todas las imágenes son públicas de Docker Hub o propias del registro y no se usa el Marketplace.

```mermaid
flowchart LR
    U[Navegador] -->|HTTPS| F[athena-frontend<br/>nginx + SPA]
    U -->|HTTPS + JWT| D[athena-domain-api]
    U -->|HTTPS + JWT| R[athena-rag-api]
    U -.->|URL prefirmada| G[(athena-garage<br/>S3)]
    R -->|X-Internal-Token| D
    W[athena-worker] --> R
    D --> P[(PostgreSQL Flexible Server<br/>schemas core y rag)]
    R --> P
    W --> P
    R --> G
    W --> G
    R -->|HTTPS| M[Google Gemini]
    W -->|HTTPS| M
```
*Figura 78: Arquitectura de despliegue en Azure Container Apps*

### 4.8.2. Imágenes

Los cuatro Dockerfiles comparten el patrón `ARG TARGET_ARCH=linux/amd64` + `FROM --platform=$TARGET_ARCH`, porque Container Apps solo ejecuta `amd64` y la máquina de desarrollo es Apple Silicon.

| Imagen | Base y construcción | Arranque |
|---|---|---|
| `domain-api` | Multi-stage sobre `python:3.14-slim`; `uv sync --frozen --no-dev`; usuario no root | `uvicorn app.main:app --port 8000` |
| `rag-api` | Igual que la anterior; la misma imagen sirve para la API y el *worker* | `uvicorn app.main:app --port 8001`, o `python -m app.worker` |
| `frontend` | Etapa de compilación con `node:24-alpine` y `pnpm`; etapa final `nginx:alpine` | `nginx`, con `nginx.conf` propio |
| `garage` | Base `dxflrs/garage:v2.4.1` con un `garage.toml` sin secretos y direcciones IPv4 | `/garage server --single-node --default-bucket` (comando de la Container App) |

El `nginx.conf` del frontend devuelve `index.html` ante cualquier ruta (necesario para el enrutado de la SPA), aplica caché inmutable de un año a `/assets/`, desactiva la caché de `index.html` y activa gzip. Las URL de las APIs se incluyen en el paquete en tiempo de compilación (Vite sustituye `import.meta.env.VITE_*`), por lo que cambiarlas obliga a reconstruir la imagen; se pasan como `--build-arg`.

La publicación se hace con `docker buildx build --platform linux/amd64 --provenance=false --sbom=false --push`, ya que el `docker build` y el `docker push` clásicos pueden publicar la variante `arm64` con el almacén de imágenes de containerd de la máquina de desarrollo.

### 4.8.3. Base de datos y datos de demostración

`infra/deploy/database/01_schema.sql` crea toda la base de datos desde cero (24 tablas con sus índices y claves foráneas, y las revisiones de Alembic de ambos schemas anotadas); es destructivo (elimina los schemas `core` y `rag`), por lo que solo se usa en una base nueva o de demostración. Para los despliegues incrementales se describen dos trabajos manuales de Container Apps que ejecutan `alembic upgrade head`: primero el de `core` y después el de `rag`.

`02_sample_data.sql` carga datos de demostración con una semilla fija (`setseed`): tres organizaciones (Analytics, Plataforma de Datos e Ingeniería de Software), 36 usuarios con roles mezclados y un superadministrador, 27 proyectos (9 por organización) con entre 50 y 90 elementos de trabajo cada uno, y su historial, tiempo, comentarios, menciones entre elementos y equipos; al final incluye casos escritos a mano para ejercitar las funciones de IA (bugs parecidos ya cerrados, una estimación muy alejada de la realidad, una cadena de menciones, tareas parecidas con responsables distintos y una tarea vencida). La contraseña común de demostración está documentada en el README de despliegue. Los títulos, descripciones, bugs y comentarios se generaron a partir de un **corpus de documentos** de una empresa ficticia (fichas de proyecto, *runbooks*, políticas y guías, en `infra/deploy/database/<área>/`), de modo que los datos de un proyecto coinciden con su ficha, y el script `infra/docker/seed_documents.py` carga esos mismos documentos en el almacenamiento para poder indexarlos.

### 4.8.4. Configuración y secretos

- Las variables de entorno se configuran en cada Container App desde el portal. El `JWT_SECRET_KEY` y el `INTERNAL_API_TOKEN` de producción son valores nuevos generados con `openssl rand -hex 32`, **distintos de los de desarrollo** e **idénticos en ambas APIs**.
- `rag-api` y el *worker* comparten variables (`DATABASE_URL`, secretos, `DOMAIN_API_URL`, parámetros de almacenamiento `S3_*`); la clave de Gemini puede suministrarse por entorno o guardarse cifrada desde la pantalla de configuración de la plataforma (apartado 4.7.13).
- Las descargas de documentos usan URL prefirmadas contra el punto de acceso público de Garage; la API y el *worker* acceden a Garage por su dirección interna, sin TLS, dentro del entorno.
- `/internal/*` solo debería ser accesible desde la red interna; en la demo, el acceso queda protegido por el token de servicio. <!-- TODO: indicar si en el despliegue real se restringió el acceso a /internal/* -->

### 4.8.5. Decisiones y lecciones del despliegue

| Decisión o incidencia | Detalle |
|---|---|
| Garage en lugar de MinIO | Paridad entre desarrollo y producción; el repositorio de la edición comunitaria de MinIO quedó archivado y sin imágenes oficiales |
| Configuración de Garage dentro de la imagen | Azure Files no monta ficheros sueltos |
| IPv6 no soportado | Container Apps no soporta IPv6: con los `[::]` del fichero de desarrollo, Garage entra en pánico al abrir el RPC (error 97) y la aplicación queda en bucle de reinicios; en la imagen de despliegue las direcciones son IPv4 |
| Arquitectura de las imágenes | Se debe construir para `linux/amd64` con `buildx` explícito |
| Tipo de entorno | Los entornos *Express* no soportan Azure Files, trabajos de Container Apps, red virtual ni identidades; por eso se requiere un entorno Standard/Consumption |
| Persistencia del almacenamiento | **Limitación vigente:** el almacenamiento de la demo usa un disco efímero, de modo que los ficheros de Garage se pierden al reiniciar la réplica. La receta para montar un recurso compartido de Azure Files queda documentada en el README de despliegue; la alternativa es un S3 gestionado |

<!-- TODO: el README de despliegue es contradictorio en el tipo de entorno (indica a la vez «Standard/Consumption» y que «el environment actual es Express»): confirmar el entorno realmente utilizado y corregir el README y esta sección. -->

### 4.8.6. Verificación tras el despliegue

Tras el despliegue se comprobaron el arranque de cada aplicación en los registros (en Garage: creación de la clave y del bucket, y escucha en el puerto 3900), la respuesta de `GET /health` de las APIs y el acceso a la SPA. <!-- TODO: describir las pruebas funcionales realizadas en producción (inicio de sesión, carga de documentos, indexación, asistente) y adjuntar capturas del portal de Azure (TODO-FIGURA) -->

> **TODO-FIGURA:** captura del portal de Azure con las Container Apps desplegadas y sus estados.

*Figura 79: Container Apps de Athena en el portal de Azure*

## 4.9. Calidad y pruebas

La calidad se ha tratado como un proceso integrado en el desarrollo y no como una fase final. Dado que la aplicación gestiona datos de varias organizaciones y delega parte de su comportamiento en un modelo de lenguaje, se ha priorizado verificar lo que más riesgo tiene: el **aislamiento** y los **permisos**, la **integridad** de los datos y el **comportamiento determinista** de todo lo que rodea al modelo.

### 4.9.1. Estrategia

| Servicio | Herramientas | Casos | Enfoque |
|---|---|---|---|
| `domain-api` | pytest, pytest-asyncio, httpx (`ASGITransport`) | 235 funciones de prueba en 18 ficheros | Pruebas de integración de la API contra un **PostgreSQL real** (una base de datos de pruebas que se crea con las migraciones y se elimina al terminar) |
| `rag-api` | pytest, pytest-asyncio, httpx | 268 funciones de prueba en 21 ficheros (más casos parametrizados) | Pruebas contra un PostgreSQL real con las migraciones de **ambos** servicios; Gemini y `domain-api` se sustituyen por implementaciones falsas deterministas |
| `main-app` | TypeScript (`tsc -b`), oxlint | — | Comprobación de tipos y análisis estático; no hay pruebas automáticas de interfaz |

Se prefieren las pruebas de integración con base de datos real a las pruebas unitarias con *mocks* porque gran parte de las garantías del sistema (claves foráneas compuestas, restricciones `CHECK`, índices únicos parciales, `SKIP LOCKED`, índice HNSW) viven en PostgreSQL y no podrían comprobarse de otro modo. Cada prueba parte de tablas vacías y la base de datos de pruebas se crea a partir de las migraciones, de modo que estas quedan probadas en cada ejecución.

### 4.9.2. Qué se verifica

**`domain-api`:**
- Permisos y aislamiento entre organizaciones, con casos de usuarios con roles distintos y organizaciones distintas (`test_tenant_access.py`, `test_contributor.py`, `test_members.py`).
- Reglas de negocio: jerarquía de tareas, numeración, estados, imputación de tiempo, historial, comentarios, creación de proyectos desde un plan, análisis y panel de inicio.
- Listados: búsqueda, orden y paginación estables.
- Endpoints internos y migraciones, incluida la migración de datos de los roles.

**`rag-api`:**
- Restricciones del schema, incluida la comprobación de que la consulta k-NN filtrada **usa el índice HNSW**.
- Que las reglas de acceso responden igual que `domain-api`.
- Almacenamiento en disco y en Garage S3 (las pruebas de S3 se omiten si Garage no está levantado) y extracción de texto de cada formato.
- Indexación y sincronización con `core`, incluidos dos *workers* concurrentes sin repetir trabajos, reintentos y *leases*.
- Búsqueda híbrida, asistente (recorte de historial, reescritura de la pregunta, fallos del proveedor, ausencia de tablas de conversaciones), estimación, revisión de estimaciones, sugerencia de responsable, propuestas de bugs, planificación, relacionados y menciones, y administración de la indexación.
- Que las migraciones funcionan de ida y vuelta (`downgrade base` y `upgrade head`) y que `alembic check` no detecta diferencias entre los modelos y las migraciones.

### 4.9.3. Resultado de la ejecución

Las dos suites se ejecutaron el 10 de diciembre de 2026 contra una instancia desechable de `pgvector/pgvector:pg18` en Docker, con Python 3.14 y pytest 9.1.1:

| Servicio | Casos ejecutados (incluye parametrizados) | Resultado | Duración |
|---|---|---|---|
| `domain-api` | 298 | 298 correctos | 83,9 s |
| `rag-api` | 325 | 324 correctos y 1 omitido | 38,6 s |
| **Total** | **623** | **622 correctos, 0 fallos, 1 omitido** | ≈2 min |

El caso omitido es la prueba contra el almacenamiento S3 (Garage), que se salta si el servicio no está disponible en esa ejecución. Los 235 y 268 métodos de prueba que se cuentan en el código se expanden a 298 y 325 casos por los parámetros de algunas pruebas. La única advertencia es un aviso de obsolescencia de la biblioteca cliente de Google para Python 3.17, ajeno al código del proyecto.

La ejecución arranca con una base de datos vacía creada con las migraciones de ambos servicios (por lo que también las valida) y la elimina al terminar. Las pruebas de `rag-api` usan implementaciones falsas de Gemini y de `domain-api`, de modo que no consumen cuota ni dependen de la red.

### 4.9.4. Evaluación de las funciones de IA

El comportamiento del asistente y de las sugerencias no puede comprobarse solo con pruebas deterministas, así que se ha preparado una batería de **23 preguntas de evaluación** sobre los datos de demostración, con la fuente esperada para cada una (anexo 9.6). Miden el acierto de las fuentes recuperadas, la corrección del dato clave de la respuesta y, en tres preguntas sin respuesta en la demo, que el asistente reconozca que no hay información. <!-- TODO: ejecutar la batería con la demo cargada e indexada y registrar el resultado (aciertos de fuentes y respuestas correctas) en el capítulo 5 -->

### 4.9.5. Limitaciones de la estrategia de calidad

- No hay pruebas automáticas de la interfaz ni integración continua.
- No se han realizado mediciones de carga ni auditorías de accesibilidad automatizadas. <!-- TODO: si se ejecuta Lighthouse o similar, incluir aquí el resultado -->
- Las reglas de acceso están duplicadas entre los dos servicios y solo las protege un conjunto de pruebas de equivalencia.

# 5. Resultados

El desarrollo de Athena ha dado como resultado una aplicación web funcional que cubre los casos de uso definidos, está respaldada por una batería extensa de pruebas automáticas y se encuentra desplegada en un entorno de nube. Este capítulo resume lo logrado frente a los objetivos y aporta las métricas del producto.

## 5.1. Resultados funcionales

Los **28 casos de uso** del apartado 3.3 están implementados y accesibles desde la interfaz, con 54 capturas de pantalla de la aplicación en ejecución catalogadas en el apartado 3.7 (PANT-01 a PANT-54). Desde el punto de vista del usuario, el sistema permite:

- Administrar varias organizaciones aisladas, con miembros, equipos y roles, y cambiar de una a otra con un solo clic.
- Gestionar proyectos con épicas, tareas, bugs y subtareas, con backlog, tablero, detalle de tarea, historial, comentarios, imputación de horas y un análisis del proyecto (flujo de trabajo, estimado frente a real y backlog).
- Gestionar la documentación de la organización, de cada proyecto y de cada tarea, con carpetas, versiones y descarga.
- Buscar por significado en todo el contenido, y conversar con un asistente que responde citando las fuentes, con un hilo de conversación que conserva el contexto de las preguntas anteriores.
- Recibir ayudas basadas en el histórico: sugerencia de estimación y de responsable al crear una tarea, revisión de las estimaciones de tareas cerradas, propuestas de resolución para un bug, tareas y documentos relacionados, menciones entre tareas y comentarios, y planificación de un proyecto nuevo a partir de su descripción.
- Administrar el índice semántico (cobertura, reindexado y exclusiones) y la configuración de la IA, sin tocar el servidor.

El **aislamiento entre organizaciones** se ha verificado con pruebas específicas en ambos servicios: los registros de una organización no son visibles ni accesibles desde otra aunque el usuario sea el mismo, y los intentos de acceso a recursos ajenos responden como si no existieran. Las funciones de IA respetan los mismos límites: la búsqueda, el asistente y las sugerencias solo recuperan contenido de los proyectos que el usuario puede ver.

## 5.2. Resultados técnicos

| Métrica | Valor | Origen |
|---|---|---|
| Servicios | 2 APIs REST (`domain-api`, `rag-api`), 1 *worker* y 1 SPA | Repositorio |
| Endpoints HTTP | ≈106 (64 en `domain-api` y 42 en `rag-api`, contando decoradores de ruta) | `grep` de `@router.*` |
| Módulos de aplicación | 15 en `domain-api` y 12 en `rag-api` | `app/modules` |
| Tablas | 12 en `core` y 12 en `rag` | `01_schema.sql` |
| Migraciones | 19 en `core` y 9 en `rag` | `alembic/versions` |
| Líneas de aplicación (Python) | 9.551 en `domain-api` y 11.950 en `rag-api` | `wc -l` |
| Líneas de pruebas (Python) | 4.608 en `domain-api` y 6.824 en `rag-api` | `wc -l` |
| Funciones de prueba | 235 en `domain-api` y 268 en `rag-api` | `grep` de `def test_` |
| Líneas del frontend | ≈28.200 propias (297 ficheros) y ≈4.800 de componentes base de shadcn/ui | `find` y `wc` |
| Rutas, páginas y servicios del frontend | 31 ficheros de rutas, 94 de páginas, 53 de servicios y 66 de hooks de datos | `find` |
| Imágenes de contenedor | 4 (frontend, `domain-api`, `rag-api`/*worker* y Garage) | `infra/deploy` |
| Commits | 111, del 13 de julio al 1 de diciembre de 2026 | `git log` |

Los modelos utilizados son `gemini-embedding-001` (768 dimensiones) para los vectores y `gemini-3.8-flash` para la generación. El índice vectorial es HNSW con distancia coseno, con el filtro de permisos aplicado en el propio recorrido del índice, lo que comprueba una prueba automática.

## 5.3. Resultados de las pruebas

La ejecución completa de las pruebas automáticas (apartado 4.9) da **623 casos, de los cuales 622 se superan, ninguno falla y uno se omite** (la prueba contra el almacenamiento S3, condicionada a que Garage esté disponible):

| Servicio | Funciones de prueba | Casos ejecutados | Resultado | Duración |
|---|---|---|---|---|
| `domain-api` | 235 | 298 | 298 correctos | 83,9 s |
| `rag-api` | 268 | 325 | 324 correctos, 1 omitido | 38,6 s |

Además, `alembic check` confirma que los modelos y las migraciones de ambos servicios coinciden, y las migraciones se prueban de ida y vuelta en cada ejecución. La comprobación de tipos del frontend (`tsc -b`) termina sin errores y el análisis estático de oxlint no informa de errores, solo de advertencias (13) de tipo «fast refresh» y dependencias de efectos.

## 5.4. Evaluación de las funciones de IA

Para valorar la calidad de las respuestas se ha preparado una batería de **23 preguntas** sobre los datos de demostración (anexo 9.6), organizadas en seis grupos: bugs y zona horaria, estimación, menciones, paginación (responsable y estimación), backlog y proyectos, y tres preguntas **sin respuesta** en los datos, en las que cualquier dato concreto cuenta como alucinación. Cada pregunta tiene su fuente esperada, comprobada contra la carga de demostración: todas las claves de tarea citadas en las preguntas 1 a 20 existen en los datos.

<!-- TODO: ejecutar la batería con la demostración cargada e indexada (indexación automática activada o «indexar pendientes») y completar la tabla con: fuentes devueltas por pregunta, acierto de fuentes (fuentes esperadas presentes / fuentes devueltas), si la respuesta contiene el dato clave y, en las preguntas 21 a 23, si el asistente declara que no hay información. Incluir también una valoración de la sugerencia de estimación y de responsable para las tareas de los casos manuales (WEBAPP-67 a WEBAPP-71 y DASH-86). -->

Con 23 preguntas la medida es orientativa: sirve para comparar el comportamiento antes y después de cambios (umbrales de similitud, reescritura de la pregunta, *re-ranking*), no como una evaluación estadística.

## 5.5. Seguimiento de la planificación

El historial de Git recoge 111 commits repartidos de forma desigual: 26 en julio, 3 en agosto, 9 en septiembre, 59 en octubre, 12 en noviembre y 2 en diciembre. La mayor intensidad coincide con la construcción del núcleo de gestión en octubre y con el despliegue y las funciones adicionales entre finales de noviembre y principios de diciembre. La planificación seguida y sus fases se detallan en el apartado 1.5.

<!-- TODO: comparar con la planificación inicial del plan de trabajo: fases cumplidas en plazo, desviaciones (p. ej. el flujo de trabajo configurable se simplificó, las conversaciones del asistente se retiraron, y se añadieron funciones no previstas como la sugerencia de responsable o el análisis del proyecto) y su causa. -->

## 5.6. Despliegue y uso en entorno real

El sistema está desplegado en Azure Container Apps (apartado 4.8) con una carga de demostración de 3 organizaciones, 36 usuarios y 27 proyectos, y se ha utilizado para ejercitar de extremo a extremo las funciones de IA. El almacenamiento de ficheros de la demostración es efímero, lo que se reconoce como limitación (anexo 9.5).

<!-- TODO: indicar si el sistema ha sido usado por personas ajenas al desarrollo (compañeros, tutor) y, en su caso, recoger su valoración o los problemas detectados. Si no ha habido uso real, eliminar este comentario y dejar el texto como está. -->

# 6. Conclusiones y trabajos futuros

## 6.1. Valoración general del proyecto desarrollado

El desarrollo de Athena ha permitido construir una aplicación completa de gestión de proyectos de software que integra, sobre una misma base de datos y una misma identidad, la planificación del trabajo, el seguimiento del esfuerzo y la documentación de cada organización, y que aprovecha ese histórico mediante funciones de inteligencia artificial explicables. El resultado es un sistema funcional, desplegado en la nube y respaldado por una batería amplia de pruebas de integración, en el que las funciones de IA son un complemento opcional y no un punto único de fallo.

Desde el punto de vista técnico, las decisiones de diseño que más valor han aportado han sido: el **aislamiento entre organizaciones garantizado en la propia base de datos** (claves foráneas compuestas) además de en el código; el uso de **PostgreSQL con pgvector** como almacén único de datos relacionales y vectoriales, lo que permite aplicar el filtro de permisos dentro de la consulta de similitud y propagar los borrados en cascada hasta los vectores; la **cola de trabajos en PostgreSQL**, que evita un bróker de mensajes sin renunciar a la concurrencia ni a los reintentos; y el patrón **RAG con citas**, que hace que cada sugerencia sea auditable por la persona que la recibe.

## 6.2. Cumplimiento de los objetivos planteados

| Objetivo | Estado | Evidencia principal |
|---|---|---|
| OE1. Organizaciones aisladas, con miembros y equipos | Cumplido | Apartados 3.5 y 4.5; pruebas de aislamiento |
| OE2. Proyectos con roles por proyecto | Cumplido | Apartado 4.5; matriz de permisos (3.3.5) |
| OE3. Épicas, tareas, bugs y subtareas con flujo de estados | Cumplido con alcance reducido: el flujo es global y de cuatro estados fijos | Apartados 3.5 y 4.3 |
| OE4. Registro de tiempo y comparación con lo estimado | Cumplido | Casos de uso de horas y análisis |
| OE5. Historial y comentarios | Cumplido | `task_events`, comentarios |
| OE6. Documentación con versiones y carpetas | Cumplido | Apartado 4.7.1 |
| OE7. Sugerencia de estimaciones | Cumplido | Apartado 4.7.5 |
| OE8. Propuesta de resolución de bugs | Cumplido | Apartado 4.7.8 |
| OE9. Planificación de un proyecto nuevo | Cumplido | Apartado 4.7.9 |
| OE10. Búsqueda semántica | Cumplido (híbrida) | Apartado 4.7.3 |
| OE11. Asistente conversacional | Cumplido, sin persistencia de conversaciones y sin *streaming* | Apartado 4.7.4 |
| OE12. Ayudas basadas en el histórico | Cumplido | Apartados 4.7.6, 4.7.7, 4.7.10 y 4.7.11 |
| OE13. Administración del índice y de la configuración de IA | Cumplido | Apartados 4.7.12 y 4.7.13 |
| OE14. Seguridad, trazabilidad y calidad | Cumplido con limitaciones (sin *refresh token*, sin pruebas de interfaz) | Apartados 4.5 y 4.9, anexo 9.5 |
| OE15. Despliegue reproducible en la nube | Cumplido para la demostración; almacenamiento efímero | Apartado 4.8 |

<!-- TODO: revisar este cuadro cuando estén ejecutadas la evaluación de IA y las pruebas finales (capítulo 5). -->

El único objetivo que se ha reducido respecto al planteamiento inicial es el del flujo de trabajo: en las primeras versiones el flujo era configurable por proyecto, con estados y transiciones definidos por el propietario; el diseño final lo simplifica a un flujo global y fijo (apartado 9.4).

## 6.3. Reflexión sobre la planificación y el enfoque seguido

El enfoque iterativo e incremental ha permitido avanzar de forma ordenada: construir primero la base común (identidad, organizaciones y permisos) hizo que cada módulo posterior heredase el aislamiento y la autorización sin repetir el trabajo. Escribir las pruebas junto con cada módulo y mantener la documentación de diseño al día detectó pronto incoherencias entre el modelo y el código.

Como lecciones del proceso se pueden destacar:

- La **documentación viva** requiere disciplina: durante el desarrollo, varias funcionalidades evolucionaron más deprisa que los documentos que las describían (el flujo de trabajo, la persistencia del asistente, la configuración de IA) y fue necesario reconciliarlos con el código al preparar esta memoria.
- **Retirar funcionalidad también es diseño**: la persistencia de conversaciones del asistente y el flujo de trabajo configurable se implementaron y después se eliminaron por simplificar y por proteger la privacidad; las migraciones conservan esa historia.
- La **integración con un proveedor externo de IA** exige diseñar desde el principio los fallos, los límites de coste y las pruebas con implementaciones falsas.

<!-- TODO: reflexión personal sobre el cumplimiento de plazos, la dedicación y las dificultades (compaginación con otras responsabilidades, curva de aprendizaje de pgvector/RAG, etc.). El texto de esta sección debe redactarlo el autor. -->

## 6.4. Impacto académico, técnico y personal

Desde el punto de vista académico y técnico, el trabajo ha permitido aplicar y consolidar conocimientos de ingeniería del software (análisis de requisitos con casos de uso, diseño por capas y por módulos, patrones como repositorio, unidad de trabajo y puertos y adaptadores), de bases de datos (modelado relacional con integridad avanzada, migraciones, índices parciales y vectoriales, concurrencia con bloqueos), de sistemas distribuidos (servicios, colas, idempotencia, reintentos) y de inteligencia artificial aplicada (embeddings, búsqueda híbrida, RAG, evaluación). Desde el punto de vista del impacto previsto, la herramienta contribuye a reducir la repetición de trabajo y a mejorar la transparencia de los equipos. Como impacto no previsto, destaca el valor del proyecto como plataforma para experimentar con ayudas de IA de bajo riesgo y explicables. <!-- TODO: impacto personal y profesional -->

## 6.5. Posibles ampliaciones y evolución del sistema

### 6.5.1. Mejoras funcionales derivadas de las incidencias

Las incidencias vigentes recogidas en el anexo 9.5 proponen, entre otras mejoras: desactivar y eliminar cuentas de usuario; mostrar un mensaje específico para cuentas desactivadas; permitir que un administrador de la organización edite sus datos generales; evitar ofrecer acciones que fallan por la regla del último administrador; y documentar la resolución al cerrar un bug desde cualquier punto de la interfaz.

### 6.5.2. Nuevas funciones de IA

Se han identificado ideas que reutilizan el mismo patrón de «recuperar casos parecidos y razonar sobre ellos». Ya se han implementado las de tareas relacionadas, revisión de estimaciones, sugerencia de responsable y reescritura de la pregunta del asistente. Quedan como líneas futuras:

| Idea | LLM | Valor esperado |
|---|---|---|
| Detector de duplicados al crear una tarea o un bug (reutiliza la búsqueda de similares, con *debounce* y límite) | No | Alto |
| Asistente con contexto de la pantalla (por ejemplo, la tarea abierta) | Sí | Alto |
| Autocompletar la causa raíz y la solución al cerrar un bug a partir del historial y de los comentarios; es lo que más mejora las propuestas futuras | Sí | Alto |
| Resumen de una tarea con mucho hilo y resumen de actividad (por proyecto o por semana) | Sí | Medio-alto |
| Redacción asistida de tareas y de bugs | Sí | Medio |
| Riesgo de retraso de una tarea y clasificación o priorización asistida | No / Sí | Medio |
| Preguntas sobre un documento concreto; resumen y etiquetas al subir un documento; detección de huecos de documentación | Sí | Medio |
| Retroalimentación sobre las respuestas del asistente (útil o no útil) y métricas del índice (latencia, similitud media, preguntas sin fuentes) | No | Alto |
| *Re-ranking* de los mejores fragmentos con el modelo de lenguaje y citas más precisas (página del documento, comentario concreto) | Sí | Alto |

Antes de implementarlas hay que decidir el coste y la cuota del proveedor, la privacidad por persona (las ayudas que ponen a personas en el foco deben mostrarse solo a quien administra el proyecto), el respeto de los permisos (`visible_project_ids`) y la calidad de los datos: el RAG vale lo que valen los datos, y si los bugs cerrados no tienen causa raíz y solución, las propuestas seguirán siendo flojas.

### 6.5.3. Mejoras técnicas

- **Asistente:** respuesta en *streaming* (SSE), validación estricta de las citas y liberación de la transacción de petición durante las llamadas externas. Si se incorporan herramientas con estado o acciones sobre las tareas, valorar orquestación agéntica y *function calling* nativo.
- **Seguridad de sesión:** *refresh tokens* con revocación y almacenamiento del token fuera de `localStorage` (cookie `HttpOnly`).
- **Reindexado automático al cambiar de modelo de vectores** (el diseño ya guarda el modelo por vector, pero no hay un proceso que lo ejecute).
- **Indexación basada en eventos o *triggers*** para detectar cambios hechos con SQL directo, que hoy no actualizan `updated_at`.
- **Búsqueda en los listados de gestión** con `pg_trgm` o `tsvector` en lugar de `ILIKE`, si crece el volumen.
- **Operación:** integración y despliegue continuos, persistencia del almacenamiento (Azure Files o un S3 gestionado), monitorización y copias de seguridad, y restricción de `/internal/*` a la red interna.
- **Calidad:** pruebas automáticas de la interfaz, mediciones de carga y auditoría de accesibilidad.
- **Reglas de acceso compartidas** entre los dos servicios (por ejemplo, un paquete común) para eliminar la duplicación.
- **Cuotas y privacidad de la IA:** uso del plan de pago del proveedor para garantizar que los datos no se reutilizan, y gestión de los límites por minuto en cargas iniciales grandes.

### 6.5.4. Evolución del producto

Integraciones con repositorios de código y sistemas de integración continua (por ejemplo, vincular *commits* y *pull requests* con tareas y bugs), notificaciones por correo, calendarios, soporte multiidioma y aplicación móvil.

# 7. Glosario

## 7.1. Conceptos de dominio

**Organización**
Entidad (equipo, empresa o departamento) que agrupa usuarios, equipos, proyectos y documentación. Es la unidad de aislamiento de datos (*tenant*).

**Superadministrador**
Cuenta con permisos sobre toda la plataforma: crea y elimina organizaciones y configura la IA.

**Administrador de organización, Project Manager y Miembro**
Roles de organización (`admin`, `member` y `contributor`, respectivamente) de mayor a menor capacidad.

**Membresía**
Relación de un usuario con una organización, con su rol. Un usuario puede tener varias.

**Equipo**
Grupo de miembros de una organización.

**Proyecto**
Conjunto de trabajo de una organización, con una clave (por ejemplo `ATH`) y miembros con rol de proyecto (propietario, miembro, visor).

**Elemento de trabajo (*work item*)**
Épica, tarea, bug o subtarea. Se numeran por proyecto (`ATH-12`).

**Épica**
Agrupación de tareas y bugs relacionados con un objetivo mayor.

**Bug**
Defecto del software, con severidad, pasos para reproducirlo, entorno y, al cerrarse, resolución, causa raíz, resumen de la solución y versión corregida.

**Flujo de trabajo (*workflow*)**
Estados por los que pasa un elemento: por hacer, en curso, en revisión y hecho.

**Backlog y tablero**
Lista de elementos de un proyecto, y vista en columnas por estado.

**Imputación de tiempo**
Registro de los minutos dedicados por una persona a una tarea en un día.

**Estimación**
Esfuerzo previsto de una tarea; se contrasta con el tiempo real imputado.

**Historial (*activity*)**
Registro de solo inserción de los cambios de una tarea, con autor y fecha.

**Documento, carpeta y versión**
Fichero gestionado por la plataforma en una organización, un proyecto o una tarea; las carpetas lo organizan jerárquicamente y cada subida es una versión.

**Mención**
Referencia a la clave de una tarea (por ejemplo `ATH-12`) en la descripción de otra tarea o en un comentario.

## 7.2. Conceptos técnicos

**Multi-tenant (multiinquilino)**
Arquitectura en la que una instancia sirve a varias organizaciones manteniendo sus datos separados.

**API REST**
Interfaz de servicios web basada en recursos, métodos HTTP y representaciones JSON.

**SPA (*single-page application*)**
Aplicación web que se carga una vez y navega sin recargar la página.

**JWT (*JSON Web Token*)**
Token firmado que acredita la identidad de un usuario; Athena lo emite en `domain-api` y lo valida en ambas APIs.

**Argon2id**
Algoritmo de resumen de contraseñas resistente a ataques por hardware.

**ORM y migración**
Mapeo entre objetos y tablas; una migración es un fichero versionado que describe un cambio en el esquema de la base de datos.

**Clave foránea compuesta**
Clave foránea que usa varias columnas; en Athena incluye la organización para impedir mezclar datos entre ellas.

**UUID v7**
Identificador universal ordenable por tiempo.

**Transacción, SAVEPOINT**
Unidad atómica de cambios en la base de datos; un SAVEPOINT permite deshacer solo una parte.

**Cola de trabajos y *worker***
Tabla de tareas pendientes y proceso en segundo plano que las ejecuta; `FOR UPDATE SKIP LOCKED` permite que varios *workers* las repartan sin repetirlas.

**Lease**
Reserva temporal de un trabajo por un *worker*; si caduca, otro puede recuperarlo.

**Idempotencia**
Propiedad de una operación que, repetida, produce el mismo resultado.

**Sondeo (*polling*)**
Consulta periódica del estado de una operación asíncrona.

**IA generativa y LLM (*large language model*)**
Modelo que genera texto a partir de una instrucción.

**Embedding (vector de texto)**
Representación numérica de un texto cuya cercanía refleja similitud de significado.

**Similitud coseno**
Medida de cercanía entre dos vectores a partir del ángulo que forman.

**Fragmento (*chunk*)**
Trozo de texto indexado por separado.

**HNSW**
Índice de grafos navegables para búsqueda aproximada de vecinos más cercanos.

**pgvector**
Extensión de PostgreSQL que añade el tipo vector y los índices de similitud.

**Búsqueda de texto completo**
Búsqueda por palabras con normalización lingüística (en Athena, español), basada en `tsvector`.

**Búsqueda híbrida y RRF**
Combinación de búsqueda vectorial y por palabras; *Reciprocal Rank Fusion* fusiona los dos rankings.

**RAG (*retrieval-augmented generation*)**
Técnica que recupera información relevante y se la proporciona al modelo como contexto antes de generar.

**Alucinación**
Respuesta plausible pero no basada en los datos.

**Citas**
Referencias de una respuesta a las fuentes recuperadas.

**Salida estructurada**
Respuesta del modelo en un formato validable (JSON con esquema).

**Cifrado Fernet**
Cifrado simétrico autenticado usado para guardar la clave de la API de Google.

**URL prefirmada**
Dirección temporal con firma que permite descargar un fichero directamente del almacenamiento.

**Degradación elegante**
Capacidad de seguir funcionando, con menos funciones, cuando falla un componente.

**CORS**
Mecanismo del navegador que controla qué orígenes pueden llamar a una API.

## 7.3. Tecnologías utilizadas

**Python y FastAPI**
Lenguaje y *framework* web asíncrono con validación y documentación OpenAPI automáticas.

**Pydantic**
Biblioteca de validación de datos mediante tipos.

**SQLAlchemy y asyncpg**
ORM con constructor de consultas y *driver* asíncrono de PostgreSQL.

**Alembic**
Herramienta de migraciones de esquema para SQLAlchemy.

**PostgreSQL**
Sistema gestor de bases de datos relacional.

**Garage y S3**
Almacenamiento de objetos autoalojable con API compatible con S3 de Amazon.

**Google Gemini**
Familia de modelos de Google; Athena usa `gemini-embedding-001` para los vectores y `gemini-3.8-flash` para la generación.

**React, TypeScript y Vite**
Biblioteca de interfaces, lenguaje tipado y herramienta de compilación.

**TanStack Router y Query**
Enrutado por ficheros con tipos y gestión de estado del servidor con caché.

**Tailwind CSS, shadcn/ui y Base UI**
Estilos utilitarios y componentes accesibles.

**react-hook-form y zod**
Gestión y validación de formularios.

**Recharts**
Biblioteca de gráficas.

**uv y pnpm**
Gestores de dependencias de Python y de Node.

**pytest**
*Framework* de pruebas de Python.

**Docker y Docker Compose**
Contenedores y su orquestación local.

**Azure Container Apps y Azure Container Registry**
Servicio de ejecución de contenedores y registro de imágenes de Azure.

**nginx**
Servidor web usado para servir la SPA.

**Git y GitHub**
Control de versiones y alojamiento del repositorio.

**draw.io y Mermaid**
Herramientas de diagramación.

# 8. Bibliografía

[1] ONU. (2015). *Objetivos de Desarrollo Sostenible*. Naciones Unidas. Recuperado de: https://www.un.org/sustainabledevelopment/es/ [consultado el 10 de diciembre de 2026].

[2] Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. *Advances in Neural Information Processing Systems*, 33, 9459-9474. Recuperado de: https://arxiv.org/abs/2005.11401 [consultado el 10 de diciembre de 2026].

[3] Malkov, Y. A., & Yashunin, D. A. (2020). Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 42(4), 824-836. Recuperado de: https://arxiv.org/abs/1603.09320 [consultado el 10 de diciembre de 2026].

[4] Cormack, G. V., Clarke, C. L. A., & Büttcher, S. (2009). Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods. *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval*. Recuperado de: https://dl.acm.org/doi/10.1145/1571941.1572114 [consultado el 10 de diciembre de 2026].

[5] pgvector. (2026). *pgvector: Open-source vector similarity search for Postgres*. GitHub. Recuperado de: https://github.com/pgvector/pgvector [consultado el 10 de diciembre de 2026].

[6] Choetkiertikul, M., Dam, H. K., Tran, T., Pham, T., Ghose, A., & Menzies, T. (2016). A deep learning model for estimating story points. arXiv:1609.00489. Recuperado de: https://arxiv.org/abs/1609.00489 [consultado el 10 de diciembre de 2026].

[7] Atlassian. (2026). *Rovo AI features in Jira*. Atlassian Support. Recuperado de: https://support.atlassian.com/organization-administration/docs/atlassian-intelligence-features-in-jira-software [consultado el 10 de diciembre de 2026].

[8] Atlassian. (2026). *Use the Jira Triage Agent to categorize and route work items*. Atlassian Support. Recuperado de: https://support.atlassian.com/jira-software-cloud/docs/use-the-jira-triage-agent-to-categorize-and-route-work-items [consultado el 10 de diciembre de 2026].

[9] Linear. (2026). *Triage Intelligence* (Linear Docs) y *Using AI to detect similar issues* (Linear Now). Recuperado de: https://linear.app/docs/triage-intelligence y https://linear.app/now/using-ai-to-detect-similar-issues [consultado el 10 de diciembre de 2026].

[10] Asana. (2026). *Asana Smart Status: AI-generated status updates*. Asana Help Center. Recuperado de: https://help.asana.com/s/article/smart-status [consultado el 10 de diciembre de 2026].

[11] ClickUp. (2026). *What is ClickUp Brain?* ClickUp Help Center. Recuperado de: https://help.clickup.com/hc/en-us/articles/12578085238039 [consultado el 10 de diciembre de 2026].

[12] Google. (2026). *Embeddings – Gemini API*. Recuperado de: https://aistudio.google.com/docs/embeddings [consultado el 10 de diciembre de 2026].

[13] *Story Point Estimation Using Large Language Models*. (2026). arXiv:2603.06276. Recuperado de: https://arxiv.org/abs/2603.06276 [consultado el 10 de diciembre de 2026]. <!-- TODO: completar autores y año de publicación -->

[14] Parlamento Europeo y Consejo de la Unión Europea. (2016). Reglamento (UE) 2016/679 relativo a la protección de las personas físicas en lo que respecta al tratamiento de datos personales (Reglamento General de Protección de Datos). *Diario Oficial de la Unión Europea*. Recuperado de: https://eur-lex.europa.eu/eli/reg/2016/679/oj [consultado el 10 de diciembre de 2026].

[15] Parlamento Europeo y Consejo de la Unión Europea. (2024). Reglamento (UE) 2024/1689 por el que se establecen normas armonizadas en materia de inteligencia artificial (Reglamento de Inteligencia Artificial). *Diario Oficial de la Unión Europea*. Recuperado de: https://eur-lex.europa.eu/eli/reg/2024/1689/oj [consultado el 10 de diciembre de 2026].

[16] W3C. (2018). *Web Content Accessibility Guidelines (WCAG) 2.1*. World Wide Web Consortium. Recuperado de: https://www.w3.org/TR/WCAG21/ [consultado el 10 de diciembre de 2026].

<!-- TODO: añadir la documentación oficial de FastAPI, SQLAlchemy, PostgreSQL, TanStack, shadcn/ui y Azure Container Apps si se citan en el texto, y revisar que todas las URL siguen activas en la fecha de entrega. -->

# 9. Anexos

## 9.1. Código fuente y repositorio

El código fuente completo de la aplicación está en el repositorio de GitHub: `https://github.com/jfreirer/athena-project` (ramas `main` y `dev`).

Estructura del repositorio:

```text
athena-project/
├─ apps/
│  ├─ backend/
│  │  ├─ domain-api/        API de gestión (FastAPI), schema `core`, migraciones y pruebas
│  │  └─ rag-api/           API de documentos e IA (FastAPI), worker, schema `rag`, migraciones y pruebas
│  └─ frontend/
│     └─ main-app/          SPA (React, TypeScript, Vite)
├─ infra/
│  ├─ docker/               Docker Compose de desarrollo (PostgreSQL con pgvector, Garage) y carga de documentos de demo
│  └─ deploy/               Dockerfiles, nginx.conf, esquema SQL, datos y corpus de demostración, guía de despliegue en Azure
├─ scripts/database/        Datos de desarrollo antiguos (no compatibles con la demo actual)
├─ docs/                    Documentación: memoria, capturas de pantalla, diagramas draw.io, archivo de la documentación anterior y de los bocetos
└─ data/                    Volúmenes locales de Docker (no versionado)
```

## 9.2. Catálogo de la API

Este apartado recoge todos los puntos de entrada HTTP de los dos servicios, tal como están declarados en el código (`apps/backend/domain-api/app/main.py` y `app/modules/*/router.py`; `apps/backend/rag-api/app/main.py` y `app/modules/*/router.py`). domain-api expone 64 operaciones de dominio más tres de comprobación (`/`, `/health`, `/config`); rag-api expone 41 operaciones más `/health` y, solo con `STORAGE_BACKEND=local`, la ruta de descarga firmada del almacenamiento local. Ambos publican su esquema OpenAPI en `/docs`, salvo los endpoints `/internal/*` de domain-api y la descarga local de rag-api, que están excluidos del esquema público.

### 9.2.1. Leyenda de permisos

Cada endpoint se resuelve con una dependencia de FastAPI. La columna «Permiso» de las tablas usa estas etiquetas, que corresponden a los alias definidos en `app/modules/memberships/dependencies.py` y `app/modules/projects/dependencies.py` (domain-api) y en `app/modules/auth/dependencies.py` (rag-api).

| Etiqueta | Significado | Alias en el código |
|---|---|---|
| público | Sin autenticación | — |
| usuario | JWT válido y cuenta activa; no requiere organización | `CurrentUser` |
| org | Miembro de la organización indicada en la cabecera `X-Organization-Id`, con cualquier rol (incluido `contributor`, «Miembro») | `CurrentTenant` |
| org ≥ member | Rol `member` («Project Manager») o superior en la organización | `OrganizationReader`, `ProjectCreator` |
| org admin | Rol `admin` («Administrador») de la organización | `AdminTenant` |
| superadmin | Cuenta con `is_superadmin`; no necesita organización | `SuperAdmin` / `SuperadminUser` |
| proyecto ≥ viewer / member / admin | Rol mínimo en el proyecto de la ruta (`{project_id}`) | `ProjectViewer`, `ProjectContributor`, `ProjectAdmin` |
| interno | Cabecera `X-Internal-Token` igual a `INTERNAL_API_TOKEN` (comparación en tiempo constante) | `InternalService` |

Reglas comunes a todas las etiquetas:

- Un superadmin cumple cualquier rol de organización, y un administrador de organización cumple cualquier rol de proyecto (aunque no sea miembro del proyecto).
- Un Project Manager (`member`) ve todos los proyectos de la organización con rol efectivo `viewer` si no es miembro; un Miembro (`contributor`) solo ve los proyectos en los que tiene un rol, y su rol de proyecto queda limitado a `member` (nunca gestiona el proyecto).
- Un proyecto que el usuario no puede ver responde `404` (no `403`), igual que los recursos de otras organizaciones: no se permite enumerar contenido ajeno. Una organización de la que no se es miembro responde `403` con el mismo texto exista o no.
- Todas las rutas con etiqueta distinta de «público», «usuario» y «superadmin» exigen la cabecera `X-Organization-Id` (`400` si falta o no es un UUID).
- Los listados paginados aceptan `page` y `page_size`; los ordenables, `sort` y `order`; muchos, `search`.

### 9.2.2. domain-api

#### Comprobaciones y autenticación

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/` | público | Mensaje de bienvenida |
| GET | `/health` | público | Estado del servicio (`status`, `debug`) |
| GET | `/config` | público | Nombre y versión del servicio |
| POST | `/auth/token` | público | Inicio de sesión OAuth2 (formulario `username` = correo, `password`); devuelve el JWT. `401` indistinguible para credenciales erróneas y cuenta deshabilitada |

#### Usuario, organizaciones y miembros

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/users/me` | usuario | Perfil propio |
| PATCH | `/users/me` | usuario | Editar nombre y correo; cambiar el correo exige `current_password` |
| POST | `/users/me/password` | usuario | Cambiar la contraseña confirmando la actual (`400` si no coincide) |
| GET | `/organizations` | usuario | Organizaciones del usuario con su rol en cada una (todas, para un superadmin) |
| GET | `/organizations/all` | superadmin | Todas las organizaciones de la plataforma, paginado, con número de miembros |
| POST | `/organizations` | superadmin | Crear organización (sin miembros; el primer administrador se añade con `POST /members`) |
| GET | `/organizations/current` | org | Organización activa con el rol del usuario |
| PATCH | `/organizations/current` | org admin | Editar nombre y descripción de la organización activa |
| DELETE | `/organizations/{organization_id}` | superadmin | Borrar una organización vacía |
| GET | `/members` | org ≥ member | Miembros de la organización, paginado, con búsqueda y orden |
| GET | `/members/stats` | org ≥ member | Indicadores: total, por rol, deshabilitados, altas recientes |
| GET | `/members/{user_id}` | org ≥ member | Detalle de un miembro y de sus equipos |
| POST | `/members` | org admin | Añadir un usuario por correo; si no existe, se crea con `password` (usuario y membresía en una transacción). Crear una cuenta superadmin exige ser superadmin |
| PATCH | `/members/{user_id}` | org admin | Cambiar el rol y/o el nombre. Las cuentas superadmin solo las gestiona un superadmin |
| DELETE | `/members/{user_id}` | org admin | Quitar de la organización y de sus equipos y proyectos; la cuenta se conserva. `409` si es el último administrador |

#### Equipos

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/teams` | org ≥ member | Equipos con su número de miembros, paginado |
| GET | `/teams/stats` | org ≥ member | Indicadores de equipos (tamaños, miembros sin equipo) |
| POST | `/teams` | org admin | Crear equipo |
| GET | `/teams/{team_id}` | org ≥ member | Detalle |
| PATCH | `/teams/{team_id}` | org admin | Editar |
| DELETE | `/teams/{team_id}` | org admin | Borrar el equipo y sus pertenencias |
| GET | `/teams/{team_id}/members` | org ≥ member | Miembros del equipo |
| POST | `/teams/{team_id}/members` | org admin | Añadir un miembro de la organización al equipo |
| DELETE | `/teams/{team_id}/members/{user_id}` | org admin | Quitar del equipo |

#### Proyectos y planificación

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/projects` | org | Proyectos visibles para el usuario, con número de miembros y su rol; búsqueda por nombre, clave o descripción |
| POST | `/projects` | org ≥ member | Crear proyecto; el creador queda como `admin` del proyecto («Propietario») |
| POST | `/projects/from-plan` | org ≥ member | Crear el proyecto con las épicas y tareas de un borrador de planificación (numeradas en el orden recibido, estado inicial y prioridad media) |
| GET | `/projects/{project_id}` | proyecto ≥ viewer | Detalle |
| PATCH | `/projects/{project_id}` | proyecto ≥ admin | Editar nombre y descripción (la clave no cambia) |
| DELETE | `/projects/{project_id}` | org admin | Borrar el proyecto y sus pertenencias |
| GET | `/projects/{project_id}/members` | proyecto ≥ viewer | Miembros del proyecto |
| POST | `/projects/{project_id}/members` | proyecto ≥ admin | Añadir un miembro de la organización con un rol de proyecto |
| PATCH | `/projects/{project_id}/members/{user_id}` | proyecto ≥ admin | Cambiar su rol |
| DELETE | `/projects/{project_id}/members/{user_id}` | proyecto ≥ admin | Quitarlo del proyecto |
| GET | `/projects/{project_id}/workflow` | proyecto ≥ viewer | Estados del flujo (con el número de tareas del proyecto en cada uno) y transiciones permitidas. El flujo es global y fijo; no hay endpoints de escritura |

#### Elementos de trabajo, comentarios, tiempo e historial

El `{number}` de las rutas es el número de la tarea dentro del proyecto (`ATH-12` es la 12).

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/projects/{project_id}/tasks` | proyecto ≥ viewer | Listado paginado con filtros `type`, `status_id`, `status_category`, `severity`, `assignee_id`, `unassigned`, `parent`, `without_parent` y `search` (título o número: `12`, `#12`, `ATH-12`) |
| POST | `/projects/{project_id}/tasks` | proyecto ≥ member | Crear épica, tarea, bug o subtarea con el siguiente número del proyecto |
| GET | `/projects/{project_id}/tasks/{number}` | proyecto ≥ viewer | Detalle |
| PATCH | `/projects/{project_id}/tasks/{number}` | proyecto ≥ member | Editar (incluye estado, responsable, estimación, padre y datos de bug con su resolución) |
| DELETE | `/projects/{project_id}/tasks/{number}` | proyecto ≥ admin | Borrar la tarea y sus subtareas; al borrar una épica sus tareas se conservan |
| GET | `/projects/{project_id}/tasks/{number}/activity` | proyecto ≥ viewer | Comentarios e historial de cambios de la tarea, del más reciente al más antiguo |
| GET | `/projects/{project_id}/comments` | proyecto ≥ viewer | Comentarios del proyecto |
| POST | `/projects/{project_id}/comments` | proyecto ≥ member | Comentar el proyecto |
| POST | `/projects/{project_id}/tasks/{number}/comments` | proyecto ≥ member | Comentar una tarea |
| PATCH | `/projects/{project_id}/comments/{comment_id}` | proyecto ≥ member | Editar; solo su autor (`403` en otro caso, incluso para administradores) |
| DELETE | `/projects/{project_id}/comments/{comment_id}` | proyecto ≥ member | Borrar; su autor o un administrador del proyecto |
| GET | `/projects/{project_id}/tasks/{number}/time` | proyecto ≥ viewer | Imputaciones de la tarea y de todo lo que cuelga de ella, con su total |
| POST | `/projects/{project_id}/tasks/{number}/time` | proyecto ≥ member | Imputar tiempo propio (no en épicas, no en el futuro, de 1 minuto a 24 horas) |
| PATCH | `/projects/{project_id}/time/{time_entry_id}` | proyecto ≥ member | Editar una imputación; su autor o un administrador del proyecto |
| DELETE | `/projects/{project_id}/time/{time_entry_id}` | proyecto ≥ member | Borrar una imputación; su autor o un administrador del proyecto |
| GET | `/projects/{project_id}/time/report` | proyecto ≥ viewer | Informe de tiempo del periodo (`from`, `to`): total, por épica con estimaciones, por persona y por semana |
| GET | `/projects/{project_id}/analysis` | proyecto ≥ viewer | Análisis del periodo (`from`, `to`; máximo 5 años): flujo de tareas y bugs, estimado frente a real y estado del backlog |

#### Inicio

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/home/summary` | org | Tareas sin terminar, en curso, vencidas y próximas del usuario, sus proyectos y el tiempo imputado esta semana y la anterior |
| GET | `/home/tasks` | org | Tareas asignadas al usuario en cualquier proyecto, por fecha límite; filtros `status_category` y `due` |
| GET | `/home/projects` | org | Proyectos del usuario con su progreso |
| GET | `/home/activity` | org | Comentarios e historial de los proyectos visibles. Implementado y probado, pero la interfaz no lo consume (véase la incidencia I-15) |

`/home/summary` y `/home/tasks` aceptan `today` (el día del usuario en su zona horaria; por defecto, el del servidor), lo que también permite probarlos de forma determinista.

#### Endpoints internos (`/internal/*`)

Son los únicos puntos de entrada de domain-api que no usan el JWT del usuario: los llama rag-api, también desde su worker, cuando el token del usuario puede haber caducado. En su lugar rag-api envía la organización y los proyectos para los que el usuario ya fue autorizado, y cada endpoint filtra por ellos y no devuelve datos fuera de esa organización y de esos proyectos. Todos se declaran con `include_in_schema=False`.

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/internal/ping` | interno | Comprueba la conexión y el token |
| POST | `/internal/tasks/effort` | interno | Estimación, tiempo real imputado (con subtareas) y categoría de estado de un conjunto de elementos. Lo usan la sugerencia de estimación y la planificación |
| POST | `/internal/projects/estimate-candidates` | interno | Tareas y bugs terminados de un proyecto con estimación y tiempo real. Lo usa la revisión de estimaciones |
| POST | `/internal/tasks/assignees` | interno | Responsable y categoría de estado de un conjunto de elementos. Lo usan las sugerencias de responsable |
| POST | `/internal/bugs/snapshot` | interno | Un elemento tal como está ahora, con sus últimos comentarios (entrada de una propuesta de resolución); `404` si no existe en ese proyecto y organización |
| POST | `/internal/bugs/resolution-context` | interno | De los bugs indicados, los resueltos aprovechables como referencia (terminados y corregidos o sin resolución documentada), con cómo se resolvieron |
| POST | `/internal/projects/structure` | interno | Épicas y tareas de los proyectos indicados, con estimaciones y tiempo real (proyectos de referencia de una planificación); los textos largos se recortan y hay un máximo de elementos por proyecto |

### 9.2.3. rag-api

#### Documentos y carpetas

Los permisos sobre el contenido se resuelven por contenedor (`app/modules/auth/access.py`): el contenido de la organización lo lee cualquier miembro y lo escribe un administrador; el de un proyecto o de una tarea lo lee quien tenga un rol en el proyecto (o sea Project Manager o administrador) y lo escribe un miembro del proyecto o superior. Sin permiso de lectura se responde `404`; con lectura pero sin escritura, `403`.

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/documents` | org (+ lectura del contenedor) | Documentos visibles; filtros de ámbito (`scope` repetible), proyecto, carpeta (con `subfolders`), `root_only` y `search` (título, descripción, nombre de fichero y código de proyecto o tarea) |
| GET | `/documents/stats` | org (+ lectura) | Cifras de los documentos visibles: total, tamaño, buscables, en proceso, fallidos y excluidos |
| GET | `/documents/counts` | org (+ lectura) | Cuántos documentos ve el usuario: en total, de la organización, por proyecto y por carpeta (para los contadores del árbol) |
| POST | `/documents` | org (+ escritura) | Subir un documento (multipart) con su primera versión; `201`. La versión nace como `not_indexed`: no se procesa hasta que un administrador lo pide |
| GET | `/documents/{document_id}` | org (+ lectura) | Detalle |
| PATCH | `/documents/{document_id}` | org (+ escritura) | Editar título, descripción y carpeta |
| DELETE | `/documents/{document_id}` | org (+ escritura) | Borrar el documento, sus versiones y ficheros, y retirarlo del índice |
| GET | `/documents/{document_id}/versions` | org (+ lectura) | Historial de versiones |
| POST | `/documents/{document_id}/versions` | org (+ escritura) | Subir una versión nueva, que pasa a ser la actual; `201` |
| GET | `/documents/{document_id}/download` | org (+ lectura) | Descarga de la versión actual (enlace temporal en JSON o redirección) |
| GET | `/documents/{document_id}/versions/{document_version_id}/download` | org (+ lectura) | Descarga de una versión concreta |
| GET | `/folders` | org (+ lectura) | Carpetas de la organización o de un proyecto (lista plana; el árbol se arma con `parent_id`) |
| POST | `/folders` | org (+ escritura) | Crear carpeta; `201` |
| PATCH | `/folders/{folder_id}` | org (+ escritura) | Renombrar y/o mover (rechaza ciclos); una carpeta no cambia de proyecto |
| DELETE | `/folders/{folder_id}` | org (+ escritura) | Borrar; solo carpetas vacías |
| GET | `/storage/local/{key}` | firma en la URL | Descarga con enlace firmado del almacenamiento local; solo existe con `STORAGE_BACKEND=local` y no figura en OpenAPI |

#### Búsqueda y asistente

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| POST | `/search` | org | Búsqueda híbrida (vectores y texto completo fusionados por RRF) sobre todo lo que el usuario puede ver; filtros opcionales por proyecto |
| POST | `/assistant/query` | org | Responde una pregunta con fuentes numeradas; el cliente envía el historial previo y no se guarda nada. `503` si el LLM o los embeddings no están disponibles |

#### Funciones de IA sobre elementos de trabajo

En las rutas de esta tabla, `{task_id}` es el UUID de la tarea, salvo en las propuestas de resolución, que usan el `{number}` del proyecto.

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| POST | `/projects/{project_id}/estimate-suggestions` | proyecto ≥ member | Sugerencia de estimación para una tarea o bug en edición, a partir de elementos parecidos terminados y su tiempo real; nunca se aplica sola |
| POST | `/projects/{project_id}/assignee-suggestions` | proyecto ≥ member | Personas que terminaron tareas parecidas, de más a menos coincidencias; sin datos de carga de trabajo. Solo sugiere: no asigna a nadie |
| GET | `/projects/{project_id}/estimate-review` | proyecto ≥ viewer | Tareas terminadas del proyecto cuya estimación queda fuera del tiempo real de sus parecidas, las más alejadas primero. Solo lectura |
| GET | `/projects/{project_id}/tasks/{task_id}/estimate-review` | proyecto ≥ viewer | Lo mismo para una tarea terminada concreta |
| GET | `/projects/{project_id}/tasks/{task_id}/related` | proyecto ≥ viewer | Tareas y documentos parecidos a una tarea guardada. Solo lectura: no se guarda nada ni se envía a un LLM |
| GET | `/projects/{project_id}/tasks/{task_id}/mentions` | proyecto ≥ viewer | Tareas y comentarios que nombran este elemento por su clave. Solo lectura y sin LLM |
| POST | `/projects/{project_id}/tasks/{number}/resolution-suggestions` | proyecto ≥ member | Pedir propuestas de resolución para un bug sin resolver: `202` con la propuesta encolada, o `200` con la última si el bug no ha cambiado (`force` omite esa caché); `409` si el bug ya está resuelto, `429` al superar el límite por hora |
| GET | `/projects/{project_id}/tasks/{number}/resolution-suggestions` | proyecto ≥ viewer | Propuestas pedidas para el bug, las 20 más recientes |
| GET | `/projects/{project_id}/tasks/{number}/resolution-suggestions/{suggestion_id}` | proyecto ≥ viewer | Detalle y estado (sondeo mientras se genera) |
| PUT | `/projects/{project_id}/tasks/{number}/resolution-suggestions/{suggestion_id}/feedback` | proyecto ≥ viewer | Valorar como útil o no útil (una valoración por usuario; reenviarla la sustituye) |

#### Planificación de proyectos

Solo ve y gestiona sus propios borradores quien los pidió.

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| POST | `/project-plan-drafts` | org ≥ member | Encola una propuesta de planificación a partir de una descripción; `202`, `429` al superar el límite por hora |
| GET | `/project-plan-drafts` | org ≥ member | Borradores abiertos del usuario (en generación, listos o fallidos) para retomarlos |
| GET | `/project-plan-drafts/{draft_id}` | org ≥ member | Detalle y estado (sondeo) |
| POST | `/project-plan-drafts/{draft_id}/discard` | org ≥ member | Descartar el borrador |
| POST | `/project-plan-drafts/{draft_id}/applied` | org ≥ member | Registrar que se creó el proyecto desde el borrador y qué se creó; `409` si no está listo |

#### Administración de la indexación y configuración

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/indexing/overview` | org admin | Cobertura del índice por tipo de contenido |
| GET | `/indexing/items` | org admin | Elementos con su estado de indexación; filtros `source_type`, `status` y `search`; orden por tipo, título, ámbito, estado, fragmentos o última indexación |
| POST | `/indexing/reindex` | org admin | Encolar un elemento; si su texto no cambió no se vuelve a calcular ningún embedding; `409` si está excluido |
| POST | `/indexing/reindex-batch` | org admin | Encolar los elementos seleccionados (se omiten los excluidos y los ya encolados) |
| POST | `/indexing/reindex-pending` | org admin | Encolar todo lo no indexado o cuyo último trabajo falló |
| POST | `/indexing/exclusions` | org admin | Excluir del índice un proyecto, tarea, comentario o documento (un proyecto cubre todo lo que contiene) y borrar lo indexado; `204` |
| DELETE | `/indexing/exclusions/{scope}/{source_id}` | org admin | Volver a incluir el elemento; se encola para indexarlo |
| GET | `/settings` | superadmin | Configuración general: estado de la clave de Google (nunca se devuelve la clave, solo su origen y los últimos caracteres) e indexación automática |
| PUT | `/settings` | superadmin | Guardar los ajustes enviados (los omitidos no cambian); `google_api_key: null` elimina la clave guardada y se vuelve a usar la variable de entorno |
| GET | `/health` | público | Estado del servicio |

<!-- TODO: verificar con el autor si el capítulo 4 ya incluye un resumen de la API; este catálogo sustituye al apartado 7 de docs/archivo/design/diseno-tecnico.md, que no recogía /home, /analysis, /internal/projects/estimate-candidates, /internal/tasks/assignees, assignee-suggestions, estimate-review, related, mentions ni indexing/reindex-batch, y todavía listaba los endpoints de configuración del workflow que ya no existen. -->

---

## 9.3. Parámetros de configuración

Los servicios se configuran con variables de entorno, leídas con `pydantic-settings` desde el entorno o desde un fichero `.env` en la raíz de cada servicio (`app/core/config.py`). Cada servicio incluye un `.env.example` de referencia. Los valores secretos no se reproducen aquí; en el despliegue en Azure se inyectan como variables de la Container App.

### 9.3.1. domain-api

| Variable | Defecto en código | Efecto |
|---|---|---|
| `DOMAIN_API_HOST`, `DOMAIN_API_PORT` | vacío / `0` | Dirección y puerto de `python -m app.run` (desarrollo). En contenedor se fijan en la orden de `uvicorn` del Dockerfile (`0.0.0.0:8000`) |
| `DOMAIN_API_NAME`, `DOMAIN_API_VERSION` | vacío | Título y versión que publica OpenAPI y `/config` |
| `DEBUG` | `false` | Modo de depuración de FastAPI; además permite la contraseña de desarrollo vacía en `create_user` |
| `DATABASE_URL` | vacío | Cadena de conexión asíncrona, con la forma `postgresql+asyncpg://<usuario>:<contraseña>@<servidor>:<puerto>/athenadb`; la misma base sirve a los dos schemas |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes permitidos, separados por comas; en producción, la URL pública del frontend |
| `JWT_SECRET_KEY` | obligatoria (mínimo 32 caracteres) | Clave de firma de los JWT; se genera con `openssl rand -hex 32`. Debe ser idéntica en rag-api, que la usa también para cifrar la clave de Google guardada en base de datos |
| `JWT_ALGORITHM` | `HS256` | Algoritmo de firma; idéntico en rag-api |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `480` | Vida del token de acceso (8 horas); no hay refresh token |
| `INTERNAL_API_TOKEN` | sin valor | Token de los endpoints `/internal/*`. Sin él, todas las peticiones internas se rechazan |

### 9.3.2. rag-api (API y worker)

La API (`uvicorn app.main:app`) y el worker (`python -m app.worker`, con `--once` para una pasada y `--backfill` para releer todo `core`) comparten imagen y variables. El worker no usa las de ingreso público (`CORS_ORIGINS`, `RAG_API_*`).

| Familia | Variables (defecto en código) | Efecto |
|---|---|---|
| Servicio | `RAG_API_HOST` (vacío), `RAG_API_PORT` (`0`), `RAG_API_NAME`, `RAG_API_VERSION` (vacíos), `DEBUG` (`false`), `CORS_ORIGINS` (los de desarrollo) | Igual que en domain-api |
| Base de datos | `DATABASE_URL` (vacío) | Misma base que domain-api; rag-api escribe en el schema `rag` y lee `core` |
| Autenticación | `JWT_SECRET_KEY` (obligatoria), `JWT_ALGORITHM` (`HS256`) | Validación de los JWT emitidos por domain-api; deben ser los mismos valores. La clave de Google guardada con `PUT /settings` se cifra con una clave derivada de `JWT_SECRET_KEY`: rotarla obliga a volver a introducirla |
| Conexión con domain-api | `DOMAIN_API_URL` (`http://127.0.0.1:8000`), `INTERNAL_API_TOKEN` (sin valor), `DOMAIN_API_TIMEOUT_SECONDS` (`5.0`) | Llamadas a `/internal/*`; el token debe coincidir con el de domain-api |
| Gemini | `GOOGLE_API_KEY` (sin valor), `EMBEDDING_MODEL` (`gemini-embedding-001`), `EMBEDDING_DIMENSIONS` (`768`), `EMBEDDING_BATCH_SIZE` (`100`), `EMBEDDING_MAX_INPUT_TOKENS` (`2048`) | Clave y modelo de embeddings. La clave puede sobrescribirse desde la pantalla de configuración (tiene prioridad la guardada en base de datos). `EMBEDDING_DIMENSIONS` debe coincidir con la columna vectorial: se comprueba al arrancar y, si difiere, el servicio no inicia |
| Almacenamiento | `STORAGE_BACKEND` (`local`; `s3` en despliegue), `STORAGE_LOCAL_PATH` (`data/storage`), `RAG_API_PUBLIC_URL` (`http://127.0.0.1:8001`) | Backend de ficheros; la URL pública sirve para construir los enlaces del almacenamiento local |
| S3 (Garage) | `S3_ENDPOINT_URL`, `S3_PUBLIC_ENDPOINT_URL` (sin valor), `S3_REGION` (`garage`), `S3_BUCKET` (`athena-documents`), `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` (sin valor), `S3_FORCE_PATH_STYLE` (`true`) | Conexión al almacenamiento compatible con S3. El endpoint público se usa en las URL firmadas cuando el navegador llega al almacenamiento por otra dirección que la API (contenedores) |
| Límites de ficheros | `STORAGE_MAX_UPLOAD_BYTES` (50 MiB), `STORAGE_ALLOWED_MIME_TYPES` (PDF, DOCX, XLSX, PPTX, Markdown, texto y CSV), `STORAGE_PRESIGN_TTL_SECONDS` (`300`), `STORAGE_GC_INTERVAL_HOURS` (`24`), `STORAGE_GC_GRACE_HOURS` (`24`) | Tamaño y tipos admitidos, caducidad de los enlaces de descarga y recolector de objetos huérfanos |
| Indexación y worker | `CHUNK_SIZE_TOKENS` (`600`), `CHUNK_OVERLAP_TOKENS` (`80`), `SYNC_INTERVAL_SECONDS` (`60`), `SYNC_OVERLAP_MINUTES` (`5`), `SYNC_BATCH_SIZE` (`500`), `WORKER_IDLE_SECONDS` (`2.0`), `WORKER_SYNC_BATCH_SIZE` (`50`), `JOB_LEASE_SECONDS` (`900`), `JOB_RETRY_BASE_SECONDS` (`30`) | Tamaño de fragmento, sondeo de `core` con solape, ritmo del worker, arrendamiento de trabajos y espera entre reintentos (`base × 2^(intento−1)`) |
| Búsqueda | `RRF_K` (`60`) | Constante de la fusión por rango recíproco de la búsqueda híbrida |
| LLM | `LLM_TIMEOUT_SECONDS` (`180`), `ASSISTANT_LLM_MODEL`, `BUG_SUGGESTION_LLM_MODEL`, `PLANNING_LLM_MODEL` (los tres con el modelo de generación por defecto de `config.py`) | Tiempo máximo de cada llamada y modelo de cada función |

Parámetros de IA que existen y pueden ajustarse sin cambiar código. Su significado, el valor por defecto razonado y el efecto de cada umbral se describen en el apartado 4.7.14, por lo que aquí solo se enumeran:

| Función | Variables (defecto) |
|---|---|
| Sugerencia de estimación | `ESTIMATE_CANDIDATES` (20), `ESTIMATE_MIN_SIMILARITY` (0,65), `ESTIMATE_MIN_REFERENCES` (3), `ESTIMATE_MAX_REFERENCES` (8), `ESTIMATE_SAME_PROJECT_BOOST` (1,25) |
| Sugerencia de responsable | `ASSIGNEE_CANDIDATES` (20), `ASSIGNEE_MIN_SIMILARITY` (0,65), `ASSIGNEE_MAX_SUGGESTIONS` (3) |
| Contenido relacionado | `RELATED_TASKS_LIMIT` (5), `RELATED_DOCUMENTS_LIMIT` (3), `RELATED_MIN_SIMILARITY` (0,65) |
| Revisión de estimaciones | `ESTIMATE_REVIEW_LIMIT` (50) |
| Asistente | `ASSISTANT_HISTORY_MESSAGES` (10), `ASSISTANT_MAX_REFERENCES` (6), `ASSISTANT_MIN_SIMILARITY` (0,6) |
| Propuestas de resolución | `BUG_CANDIDATES` (20), `BUG_MIN_SIMILARITY` (0,65), `BUG_MAX_REFERENCES` (6), `BUG_SAME_PROJECT_BOOST` (1,25), `BUG_DOCUMENTED_BOOST` (1,2), `BUG_CONTEXT_MAX_COMMENTS` (5), `BUG_SUGGESTION_CACHE_HOURS` (24), `BUG_SUGGESTION_MAX_PER_HOUR` (20) |
| Planificación de proyectos | `PLAN_MAX_EPICS` (10), `PLAN_MAX_TASKS` (60), `PLAN_MAX_REFERENCE_PROJECTS` (4), `PLAN_MIN_PROJECT_SIMILARITY` (0,6), `PLAN_PROJECT_WEIGHT` (0,4), `PLAN_TASKS_WEIGHT` (0,6), `PLAN_MAX_CONTEXT_TOKENS` (12 000), `PLAN_MAX_DRAFTS_PER_HOUR` (10), `PLAN_DRAFT_RETENTION_DAYS` (30) |

Además de las variables de entorno, rag-api guarda en la tabla `rag.app_settings` dos ajustes editables por el superadmin desde la interfaz (`/admin/settings`): la clave de la API de Google, cifrada, y el interruptor de indexación automática (desactivado por defecto: los documentos subidos y los cambios de `core` no se indexan hasta que un administrador lo pide o se activa).

<!-- TODO: verificar que el apartado 4.7.14 del capítulo 4 lista las mismas variables y defectos que esta tabla; los modelos de generación por defecto de config.py son `gemini-3.8-flash` y conviene confirmar con el autor que es el identificador que se desea citar en la memoria. -->

### 9.3.3. main-app (frontend)

| Variable | Defecto | Efecto |
|---|---|---|
| `VITE_DOMAIN_API_URL` | sin valor | URL base de domain-api |
| `VITE_RAG_API_URL` | sin valor | URL base de rag-api |

Vite sustituye estas variables en tiempo de compilación, no de ejecución: en el despliegue son argumentos del `docker build` (`ARG` y `ENV` del Dockerfile) y cambiar una URL obliga a reconstruir la imagen. El contenedor final es un nginx sin variables de entorno, con el reenvío de rutas a `index.html` propio de una SPA.

### 9.3.4. Infraestructura de desarrollo

`infra/docker/docker-compose.yml` levanta `athena-postgres` (`pgvector/pgvector:pg18`, puerto 54320 del anfitrión), `athena-garage` (`dxflrs/garage:v2.4.1`, nodo único con el bucket `athena-documents`, puertos 3900 de S3 y 3903 de administración) y `athena-garage-webui` (`khairul169/garage-webui:1.1.0`, puerto 3909) para explorar el bucket. Los datos se guardan en `data/`, ignorado por Git. Las credenciales de Garage del compose son valores de desarrollo que se copian a las variables `S3_*` del `.env` de rag-api.

En Azure, la guía `infra/deploy/README.md` define cinco Container Apps: `athena-frontend` (puerto 80), `athena-domain-api` (8000), `athena-rag-api` (8001), `athena-worker` (misma imagen que rag-api, comando `python -m app.worker`, sin ingreso) y `athena-garage` (3900). La base de datos es un PostgreSQL Flexible Server con pgvector, con un único `athenadb` para los dos schemas.

---

## 9.4. Alternativas de diseño descartadas

La tabla recoge las decisiones de diseño en las que se valoró y se rechazó una alternativa, con el motivo. Las filas procedentes de decisiones tomadas durante el desarrollo se han contrastado con el código y las migraciones.

| Alternativa descartada | Decisión adoptada | Motivo |
|---|---|---|
| Una base de datos o un schema por organización | Un schema `core` compartido; `organization_id` en las tablas y claves foráneas compuestas | Migraciones N veces, más conexiones y más coste de alta de cada organización; las claves foráneas compuestas dan el aislamiento necesario |
| Seguridad a nivel de fila (Row Level Security) | Filtro por organización en servicios y repositorios | Obliga a fijar la organización en cada conexión del pool; podría añadirse más adelante como segunda barrera |
| Enums nativos de PostgreSQL | Columnas `varchar` con `CHECK` y enums de Python | No se pueden quitar valores y complican las migraciones. La migración `5c1e7a9b3d20` ilustra la ventaja: cambió el estado de las tareas a un código con `CHECK` sin tocar ningún tipo de la base |
| Una tabla por tipo de tarea | Tabla `tasks` única con `type`, y `bug_details` 1:1 para los datos exclusivos del bug | Listados y tablero con `UNION` o muchos `join`; la numeración compartida del proyecto sería más difícil |
| `relationship()` con carga perezosa | Repositorios con consultas explícitas | Incompatible con el modo asíncrono y propensa a consultas N+1 |
| Borrado lógico (`deleted_at`) | Borrado físico; el historial conserva instantáneas | Obliga a filtrar en todas las consultas y rompe la unicidad. Solo existe la desactivación de cuentas (`users.disabled`) |
| Organización dentro del JWT | Organización activa en la cabecera `X-Organization-Id`, verificada en cada petición | Cambiar de organización obligaría a emitir otro token; con la cabecera, un mismo token sirve para las organizaciones del usuario |
| Refresh tokens | Un único token de acceso de 8 horas | Más complejidad (almacenamiento, revocación) sin necesidad en el alcance actual; es una limitación conocida (véase L-01) |
| Base de datos vectorial aparte (Qdrant, Pinecone…) | pgvector con índice HNSW en la misma PostgreSQL | Otro sistema que desplegar y sincronizar, sin claves foráneas ni borrado en cascada; los permisos habría que copiarlos. HNSW basta para el volumen de una organización |
| `langchain-postgres` (`PGVector`) | Consulta SQL propia sobre `rag.chunk_embeddings` | Crea sus propias tablas sin claves foráneas ni columnas de permisos |
| Broker de mensajes (Redis, RabbitMQ, Celery) | Cola de trabajos en una tabla de PostgreSQL (`ingestion_jobs`, con `SKIP LOCKED` y arrendamientos) | Más infraestructura; la cola en PostgreSQL es transaccional con los datos y suficiente para este volumen |
| Avisar a rag-api desde domain-api (eventos, webhooks) | Sondeo periódico de `core` con cursores y solape (`sync_cursors`) | Los avisos acoplan los servicios y se pierden cambios si rag-api está parado; el sondeo es más simple y se recupera solo |
| MinIO como almacenamiento S3 | Garage (compatible con S3; `dxflrs/garage:v2.4.1` en desarrollo y una imagen propia en Azure) | El repositorio de la edición comunitaria de MinIO quedó archivado y sin imágenes oficiales. Garage permite la misma configuración en desarrollo y en la demo |
| Guardar los ficheros en la base de datos (`bytea`) | Objetos en S3 referenciados por `storage_key` y descarga con URL firmada | Infla la base de datos y sus copias de seguridad; las descargas pasarían por la API |
| Que el LLM estime las horas | Estadística de tareas parecidas terminadas (mediana ponderada de su tiempo real); el LLM no interviene | No conoce el ritmo real del equipo y no es explicable; con la estadística se puede mostrar de qué tareas sale la cifra |
| Respuestas del LLM en texto libre en las funciones estructuradas | Salida JSON con esquema, validada, con referencias comprobadas | El texto libre es difícil de validar y de mostrar. El asistente conversacional sí responde en texto, con fuentes numeradas |
| Orquestación con LangGraph u otro marco de agentes | Flujo secuencial propio: reescritura de la pregunta, búsqueda híbrida, prompt y generación | El asistente no tiene herramientas con bucles ni estado. Solo se reabriría si se añadieran acciones sobre las tareas, donde también podría usarse la invocación de funciones nativa de Gemini |
| Persistencia de las conversaciones del asistente en el servidor | El hilo vive en el navegador y se reenvía con cada pregunta (últimos 10 mensajes) | Se implementaron las tablas `assistant_conversations` y `assistant_messages` (migración `3b7f5f2c9e11`) y se eliminaron después (`8c41d7a9b5e2`): el servidor ya no guarda nada y la migración dice que quedaron sin uso. Se evita almacenar contenido de las conversaciones y mantener su privacidad por organización y proyecto |
| Workflow configurable por proyecto (estados y transiciones propios) | Workflow global y fijo: cuatro estados definidos en código y todas las transiciones permitidas; las tareas guardan el código del estado | Véase el apartado siguiente |

### 9.4.1. De workflow configurable a global y fijo

El diseño inicial permitía que cada proyecto definiera sus estados (con categoría, posición y estado inicial) y la matriz de transiciones permitidas, con tablas `workflow_statuses` y `workflow_transitions`, una pantalla de configuración y los endpoints correspondientes. Se simplificó en dos migraciones consecutivas de domain-api:

1. `f3a9d1c2b7e5` («global workflow»): todos los proyectos pasan a compartir los mismos cuatro estados (Por hacer, En curso, En revisión, Hecho) y sus transiciones. Las tareas que estaban en un estado propio se mueven al estado de la misma categoría: el de igual nombre si existe en ella, y si no el estado por defecto de la categoría. Los estados propios y sus transiciones se eliminan.
2. `5c1e7a9b3d20` («workflow statuses as codes»): los estados y las transiciones dejan de ser filas. `tasks.status_id` pasa a guardar el código del estado (`todo`, `in_progress`, `in_review`, `done`), con una restricción `CHECK`, y deja de ser clave foránea; las tablas se eliminan. Los estados viven en `app/modules/workflows/statuses.py`.

Ninguna de las dos migraciones es reversible (`downgrade` lanza `NotImplementedError`): hay que restaurar una copia de seguridad.

Motivos que se deducen del código y de las migraciones:

- **Las categorías son lo que importa al resto del sistema.** El docstring de `StatusCategory` indica que la aplicación se apoya en la categoría (`todo`, `in_progress`, `done`), no en el nombre: el progreso de épicas y tareas, la noción de «vencida», el análisis de flujo, las pantallas de inicio y las funciones de IA solo necesitan saber si un elemento está terminado. Con estados propios por proyecto, esas consultas tenían que resolver la categoría mediante un `join` a una tabla de estados.
- **Menos acoplamiento entre tablas.** Los estados por proyecto exigían una clave foránea compuesta de `tasks` hacia `workflow_statuses` (la migración `f3a9d1c2b7e5` la elimina explícitamente, `fk_tasks_status_project`). El estado como código elimina la tabla, sus restricciones y la lectura adicional en cada listado.
- **Comparabilidad entre proyectos.** Las estimaciones, las sugerencias de responsable y las estadísticas comparan tareas terminadas de distintos proyectos de la organización; un vocabulario único de estados evita equivalencias entre flujos distintos.
- **Menos superficie de interfaz y de pruebas.** Desaparecen la pantalla de configuración del flujo (con la matriz de transiciones), sus endpoints de escritura, su gestión de errores (eliminar un estado con tareas) y sus pruebas.

<!-- TODO: el motivo real de la simplificación (decisión personal del autor, posible falta de tiempo o de valor percibido de la configuración por proyecto) no consta en el código ni en los mensajes de commit; confirmar y ajustar esta lista. -->

El coste de la simplificación es que un equipo no puede adaptar el flujo a su proceso (por ejemplo, añadir un estado «Bloqueado» o prohibir transiciones). El diseño actual lo contempla como trabajo futuro, ya que la categoría de estado seguiría siendo la unidad que consume el resto del sistema.

---

## 9.5. Incidencias y limitaciones detectadas

Este apartado actualiza el anexo de incidencias redactado durante el análisis de las fichas de casos de uso. Cada una de las diez incidencias originales (I-01 a I-10) se ha vuelto a comprobar contra el código actual del frontend (`apps/frontend/main-app/src`) y de los dos servicios. Después se incluyen las incidencias nuevas detectadas (I-11 en adelante) y las limitaciones técnicas de diseño que siguen vigentes (L-01 en adelante).

Estados utilizados: **Vigente** (el comportamiento descrito se mantiene), **Resuelta** (ya no ocurre) y **No aplica** (la funcionalidad afectada ya no existe). Los niveles de impacto son cosmético, bajo, medio y alto.

### 9.5.1. Resumen

#### Incidencias originales reevaluadas

| ID | Hallazgo | Estado | Impacto | Evidencia principal |
|---|---|---|---|---|
| I-01 | Último administrador de la organización: la interfaz ofrece acciones que el servidor rechaza | Vigente | Bajo | `pages/members/member-actions.tsx` |
| I-02 | Cuenta deshabilitada: mensaje de «contraseña incorrecta» y vuelta al inicio de sesión sin aviso | Vigente | Medio | `components/login-form.tsx`, `routes/_authenticated.tsx` |
| I-03 | La organización no puede editarse desde una pantalla de su administrador | Vigente (matizada) | Medio | `components/nav-items.tsx`, `pages/admin/` |
| I-04 | Cerrar un bug desde la lista de subtareas no pide cómo se resolvió | Vigente | Medio | `pages/tasks/task-row.tsx`, `pages/tasks/bug-closing.ts` |
| I-05 | Las carpetas de documentos no pueden moverse desde la interfaz | Vigente (anotada antes como resuelta) | Bajo | `pages/documents/documents-browser.tsx` |
| I-06 | Un miembro de proyecto no puede salir por sí mismo | Vigente | Bajo | `pages/projects/project-members-page.tsx` |
| I-07 | El panel de propuestas dice «Revísalas antes de aplicarlas» sin acción de aplicar | Vigente | Bajo | `pages/tasks/bug-resolution-panel.tsx` |
| I-08 | No hay desactivación ni borrado de cuentas | Vigente | Medio | `modules/memberships/schemas.py`, `app/scripts/` |
| I-09 | Concordancia al eliminar un estado con una sola tarea | No aplica | — | `modules/workflows/`, migración `5c1e7a9b3d20` |
| I-10 | La búsqueda de documentos solo compara título y descripción | Resuelta (matizada) | — | `rag-api/modules/search/`, `routes/_authenticated/search/` |

#### Incidencias nuevas

| ID | Hallazgo | Impacto | Dónde |
|---|---|---|---|
| I-11 | Fichero `.env` de rag-api versionado en Git con una clave de Gemini no vacía | Alto | `apps/backend/rag-api/.env` |
| I-12 | Comentario obsoleto sobre quién puede planificar un proyecto | Cosmético | `routes/_authenticated/projects/plan.$draftId.tsx` |
| I-13 | Residuos del workflow configurable: `TaskEventReason.status_deleted` y el permiso `workflow:manage` | Cosmético | `activity/models.py`, `lib/permissions.ts` |
| I-14 | Documentación de roles desactualizada: `create_user.py` y `permissions.ts` | Cosmético | `app/scripts/create_user.py`, `lib/permissions.ts` |
| I-15 | `GET /home/activity` implementado y sin uso en la interfaz | Cosmético | `hooks/queries/home/use-home.ts` |
| I-16 | Comentario incoherente en el Dockerfile del frontend | Cosmético | `infra/deploy/frontend/Dockerfile` |
| I-17 | Garage con almacenamiento efímero y credenciales de desarrollo en la demo de Azure | Medio | `infra/deploy/README.md` |
| I-18 | `/internal/*` de domain-api alcanzable por el ingreso público en Azure | Medio | `infra/deploy/README.md`, `modules/internal/dependencies.py` |
| I-19 | Guía de despliegue con afirmaciones contradictorias | Bajo | `infra/deploy/README.md` |
| I-20 | Scripts de datos antiguos incompatibles con el esquema actual | Bajo | `scripts/database/` |

#### Limitaciones técnicas vigentes

| ID | Limitación | Impacto |
|---|---|---|
| L-01 | Sin refresh token ni revocación; token de 8 horas en `localStorage` | Medio |
| L-02 | Asistente sin streaming y con la sesión de base de datos abierta durante la llamada al LLM | Medio |
| L-03 | Sin pruebas automáticas de la interfaz y sin integración continua | Medio |
| L-04 | Reglas de acceso duplicadas entre domain-api y rag-api | Medio |
| L-05 | `updated_at` lo mantiene el ORM, y la indexación depende de él | Medio |
| L-06 | Privacidad y cuotas de la API de Gemini | Medio |
| L-07 | Sin proceso automático de reindexado al cambiar de modelo de embeddings | Bajo |
| L-08 | Las tareas no pueden cambiar de proyecto | Bajo |
| L-09 | Búsqueda de los listados con `ILIKE`, sin índice | Bajo |

### 9.5.2. Incidencias originales: detalle

#### I-01. Último administrador de la organización

- **Estado:** Vigente (atenuada).
- **Dónde:** lista y detalle de miembros; acciones de `apps/frontend/main-app/src/pages/members/member-actions.tsx`.
- **Comportamiento:** las opciones «Hacer administrador»/«Hacer Project Manager» y «Quitar de la organización» (o «Salir») se ofrecen siempre. Si el usuario es el último administrador, el servidor responde `409` (`MembershipService`, ruta `PATCH` y `DELETE /members/{user_id}`). Respecto al análisis original, la interfaz sí traduce ahora el `409` a un mensaje concreto («La organización debe tener al menos un administrador»; `hooks/queries/members/use-remove-member.ts`, `use-change-member-role.ts` y `pages/members/member-edit-sheet.tsx`), pero solo después de intentarlo.
- **Esperable:** no ofrecer la acción cuando el usuario es el último administrador, o avisarlo antes de confirmar.
- **Impacto:** bajo. La regla se cumple y el mensaje es correcto; la interfaz no la anticipa.

#### I-02. Cuenta deshabilitada

- **Estado:** Vigente.
- **Dónde:** `components/login-form.tsx` (línea 43), `modules/auth/service.py` y `modules/auth/exceptions.py` (backend), `routes/_authenticated.tsx`.
- **Comportamiento:** el servidor trata igual la contraseña errónea y la cuenta deshabilitada, de forma deliberada (para no revelar qué cuentas existen), y la interfaz muestra «Correo electrónico o contraseña incorrectos». Si una cuenta se deshabilita con una sesión abierta, el servidor responde `400 Inactive user` y el guardián de rutas limpia las credenciales y redirige al inicio de sesión sin explicación.
- **Esperable:** un mensaje específico tras la redirección (por ejemplo, «Tu cuenta está desactivada. Contacta con un administrador»), sin renunciar a la respuesta indistinguible del inicio de sesión inicial.
- **Impacto:** medio. El usuario puede creer que ha olvidado la contraseña. El caso es alcanzable en la demo, porque `02_sample_data.sql` crea dos usuarios deshabilitados.

#### I-03. Configuración de la organización

- **Estado:** Vigente (matizada: el problema original, una entrada «Configuración» sin pantalla propia, ya no existe).
- **Dónde:** `components/nav-items.tsx`, `pages/admin/settings-page.tsx`, `pages/admin/organization-detail-page.tsx`, `components/organization-form-sheet.tsx`, `lib/permissions.ts`.
- **Comportamiento:** la entrada «Configuración» de la barra lateral lleva ahora a `/admin/settings`, que gestiona la clave de la API de Google y la indexación automática y es exclusiva del superadmin. El formulario de edición de la organización (nombre y descripción) solo se muestra en `/admin/organizations`, también de superadmin. Aunque el servidor permite a un administrador de organización editar la suya (`PATCH /organizations/current`, `AdminTenant`) y `permissions.ts` define el permiso `organization:update`, ninguna pantalla lo usa.
- **Esperable:** que el administrador de la organización pueda corregir el nombre y la descripción de la suya, o que el permiso y el endpoint no se anuncien como disponibles.
- **Impacto:** medio. Un administrador no puede corregir los datos de su propia organización desde la aplicación.

#### I-04. Cerrar un bug desde la lista de subtareas

- **Estado:** Vigente.
- **Dónde:** `pages/tasks/task-row.tsx` (línea 107), usado por la lista de hijos del detalle de tarea (`task-detail-page.tsx`) y por la tarjeta «Mis tareas» del inicio (`pages/dashboard/my-tasks-card.tsx`).
- **Comportamiento:** `TaskRow` llama directamente a `useUpdateTask` al cambiar el estado. La función `closesBug` y el diálogo «¿Cómo se resolvió?» (`bug-closing.ts`, `bug-resolution.tsx`) solo se usan en el tablero (`project-board-page.tsx`) y en el backlog (`project-backlog-page.tsx`).
- **Esperable:** el mismo diálogo en todas las rutas que cierran un bug.
- **Impacto:** medio. Los bugs cerrados así quedan sin resolución documentada y no sirven como referencia a las propuestas de resolución (`/internal/bugs/resolution-context` solo considera los corregidos o con resolución documentada).

#### I-05. Mover carpetas de documentos

- **Estado:** Vigente. El anexo original la daba por resuelta; el código actual no lo confirma.
- **Dónde:** `pages/documents/documents-browser.tsx` (diálogo «Renombrar carpeta», líneas 928-946) y `pages/documents/document-dialogs.tsx`.
- **Comportamiento:** el servidor admite mover una carpeta (`PATCH /folders/{folder_id}` con `parent_id`, con rechazo de ciclos mediante `FolderCycle`), y la capa de servicios del frontend lo prevé (`documents.service.ts`, `updateFolder`). Pero el diálogo de carpeta solo envía `name` al renombrar, y la ubicación se elige únicamente al crearla. Sí pueden moverse los documentos entre carpetas desde el diálogo de edición del documento.
- **Esperable:** poder elegir la carpeta destino al editar una carpeta, con la validación de destinos inválidos que ya hace el servidor.
- **Impacto:** bajo. Reorganizar el árbol exige recrear carpetas.

<!-- TODO: verificar con el autor si el diálogo de carpeta con selector de destino (PANT-34) existió en alguna versión; no se encuentra en el código actual. -->

#### I-06. Salir de un proyecto

- **Estado:** Vigente.
- **Dónde:** `pages/projects/project-members-page.tsx` (`canManage`) y `DELETE /projects/{project_id}/members/{user_id}` (`ProjectAdmin`).
- **Comportamiento:** solo un propietario del proyecto (o un administrador de la organización) puede quitar miembros, incluido uno mismo.
- **Esperable:** decisión de diseño: permitir salir por voluntad propia o documentar la restricción.
- **Impacto:** bajo.

#### I-07. Propuestas de resolución sin acción de aplicar

- **Estado:** Vigente.
- **Dónde:** `pages/tasks/bug-resolution-panel.tsx` (línea 227) y `services/bug-resolution/bug-resolution.service.ts`.
- **Comportamiento:** el panel indica «Generadas con IA a partir de bugs anteriores. Revísalas antes de aplicarlas», pero solo existen las valoraciones «Útil» y «No útil». El servidor admite además `proposal_index` y un comentario de hasta 1000 caracteres (`FeedbackInput`); el cliente solo envía `rating`.
- **Esperable:** que el texto describa lo que se puede hacer, o que existan acciones para aplicar la propuesta (por ejemplo, copiarla a la resolución del bug) o descartarla.
- **Impacto:** bajo.

#### I-08. Desactivación y borrado de cuentas

- **Estado:** Vigente.
- **Dónde:** `modules/memberships/schemas.py` (`MemberUpdate` solo cambia `role` y `full_name`), `modules/users/schemas.py` (`ProfileUpdate`) y `app/scripts/` (`create_user.py`, `set_superadmin.py`).
- **Comportamiento:** `users.disabled` existe, se lee en el inicio de sesión y se muestra en las estadísticas de miembros, pero ningún endpoint ni script permite cambiarlo, y tampoco existe el borrado de cuentas. Quitar a una persona de una organización conserva su cuenta, que puede seguir iniciando sesión.
- **Esperable:** poder deshabilitar una cuenta y borrarla cuando proceda.
- **Impacto:** medio. Limita el uso real con personas que dejan la organización.

#### I-09. Concordancia al eliminar un estado

- **Estado:** No aplica.
- **Evidencia:** el diálogo de eliminación de estados pertenecía a la configuración del flujo, que se eliminó (migraciones `f3a9d1c2b7e5` y `5c1e7a9b3d20`). El frontend ya no tiene la ruta ni la pantalla (`routes/_authenticated/projects/$projectId/` no incluye `workflow`), y `GET /projects/{project_id}/workflow` es de solo lectura.

#### I-10. Búsqueda de documentos limitada al título y la descripción

- **Estado:** Resuelta (matizada).
- **Evidencia:** existe una búsqueda por contenido: `POST /search` (`apps/backend/rag-api/app/modules/search/service.py`) combina vectores y texto completo sobre los fragmentos de documentos, tareas, comentarios e historial, y el frontend la expone en la página `/search` (`routes/_authenticated/search/`). El filtro del listado de documentos (`GET /documents?search=`) también es más amplio que el original: compara título, descripción, nombre de fichero y código de proyecto o tarea. Lo que no cambia es que ese filtro no mira dentro del fichero; para eso se usa la búsqueda global, que solo cubre lo ya indexado (véase `rag.app_settings.auto_indexing`).

### 9.5.3. Incidencias nuevas: detalle

#### I-11. Fichero `.env` versionado con una clave de API

- **Dónde:** `apps/backend/rag-api/.env`, que `git ls-files` lista como rastreado y que figura en el historial (siete commits lo tocan). El `.gitignore` de la raíz no excluye los `.env`.
- **Comportamiento:** el fichero contiene, además de valores de desarrollo, `GOOGLE_API_KEY` con un valor no vacío en el último commit.
- **Esperable:** que ningún secreto real esté en el repositorio: retirar el fichero del índice (`git rm --cached`), añadir `.env` al `.gitignore`, revocar y regenerar la clave en Google AI Studio y valorar reescribir el historial si el repositorio es público o se comparte.
- **Impacto:** alto. Una clave de pago expuesta puede usarse con cargo al titular.

<!-- TODO: el autor debe revocar la clave de Gemini presente en el historial de Git antes de entregar o publicar el repositorio. No se reproduce su valor en la memoria. -->

#### I-12. Comentario obsoleto en la ruta de planificación

- **Dónde:** `routes/_authenticated/projects/plan.$draftId.tsx`.
- **Comportamiento:** el comentario dice «organization admins only», pero la guarda es `ensurePermission(context, 'projects:create')`, que exige el rol `member` («Project Manager») o superior, igual que `ProjectCreator` en los dos servicios.
- **Esperable:** corregir el comentario.
- **Impacto:** cosmético.

#### I-13. Residuos del workflow configurable

- **Dónde:** `TaskEventReason.STATUS_DELETED` (`apps/backend/domain-api/app/modules/activity/models.py`), su traducción en `rag-api/app/modules/indexing/renderers.py` y `main-app/src/pages/comments/event-item.tsx`, y el permiso `workflow:manage` de `lib/permissions.ts`.
- **Comportamiento:** ningún código emite ya el motivo `status_deleted` (solo `epic_deleted` y `member_left`), y ninguna pantalla consulta `workflow:manage`. El motivo se conserva en la interfaz para mostrar eventos históricos que ya estuvieran guardados; el permiso no tiene usos.
- **Esperable:** mantener el valor mientras pueda haber eventos antiguos (en la carga de demo no los hay) y eliminar el permiso sin uso.
- **Impacto:** cosmético.

#### I-14. Documentación de roles desactualizada

- **Dónde:** `apps/backend/domain-api/app/scripts/create_user.py` y `apps/frontend/main-app/src/lib/permissions.ts`.
- **Comportamiento:** el docstring de `create_user.py` indica `--role admin|member`, pero el argumento acepta todos los valores de `MembershipRole`, incluido `contributor`. El comentario de cabecera de `permissions.ts` describe el rol `member` como «read-only inside its organizations», lo que no corresponde al modelo actual de tres roles (el Project Manager crea proyectos).
- **Esperable:** actualizar ambos textos.
- **Impacto:** cosmético.

#### I-15. `/home/activity` sin uso en la interfaz

- **Dónde:** `GET /home/activity` (`modules/home/router.py`), `services/home/home.service.ts` (`getActivity`) y `hooks/queries/home/use-home.ts` (`useHomeActivity`).
- **Comportamiento:** el endpoint, el servicio y el hook existen, pero ningún componente usa el hook; la página de inicio no muestra actividad reciente.
- **Esperable:** mostrar el bloque de actividad en el inicio o retirar el código.
- **Impacto:** cosmético.

#### I-16. Comentario incoherente en el Dockerfile del frontend

- **Dónde:** `infra/deploy/frontend/Dockerfile`.
- **Comportamiento:** el comentario previo a la imagen final habla del contexto adicional `--build-context nginx=infra/deploy/frontend`, mientras que la instrucción `COPY --from=deploy` y la cabecera del fichero y del README usan el nombre `deploy`. Con el nombre del comentario, la construcción fallaría.
- **Esperable:** unificar el nombre del contexto.
- **Impacto:** cosmético.

#### I-17. Garage efímero y credenciales de desarrollo en la demo

- **Dónde:** `infra/deploy/README.md`.
- **Comportamiento:** el entorno de Container Apps de la demo es de tipo Express, que no soporta Azure Files, así que Garage funciona con almacenamiento efímero y los documentos subidos se pierden al reiniciarse su réplica. Además, usa en Azure las credenciales fijas de desarrollo, mientras que el JWT y el token interno sí son valores nuevos. La contraseña de los usuarios de demo es única y está documentada en el README de despliegue.
- **Esperable:** un entorno Standard con un volumen persistente o un servicio S3 gestionado; credenciales propias y rotadas.
- **Impacto:** medio para un uso más allá de la demostración; los documentos de ejemplo se recargan con `infra/docker/seed_documents.py`.

#### I-18. `/internal/*` accesible desde el ingreso público

- **Dónde:** `modules/internal/dependencies.py` y `infra/deploy/README.md`.
- **Comportamiento:** el docstring indica que, en producción, `/internal/*` debería alcanzarse solo desde la red interna. En la demo, domain-api tiene ingreso externo y rag-api la llama por su URL pública (`DOMAIN_API_URL`), de modo que la única barrera es el token compartido (comparado en tiempo constante) y la ocultación del esquema OpenAPI.
- **Esperable:** que rag-api use el nombre interno del entorno, como ya hace con Garage, y que el ingreso público de domain-api bloquee la ruta `/internal`.
- **Impacto:** medio. Un token filtrado daría acceso a datos de cualquier organización.

<!-- TODO: verificar con el autor el FQDN interno de domain-api en el entorno y si el ingreso bloquea /internal. -->

#### I-19. Guía de despliegue con afirmaciones contradictorias

- **Dónde:** `infra/deploy/README.md`.
- **Comportamiento:** la introducción exige un entorno Standard/Consumption, pero el apartado de Garage reconoce que el entorno actual es Express; la tabla de la sección 3 incluye una fila `S3_BACKEND…` sin valor y el FQDN de rag-api figura como «supuesto por el patrón del nombre».
- **Esperable:** una guía coherente con el entorno real.
- **Impacto:** bajo.

#### I-20. Scripts de datos antiguos

- **Dónde:** `scripts/database/sample_data.sql`, `sample_data_demo.sql`, `sample_data_bulk.sql`.
- **Comportamiento:** insertan en `core.workflow_statuses` con `project_id`, una tabla que ya no existe, de modo que no pueden ejecutarse sobre el esquema actual. El README de despliegue lo advierte («No es compatible con los `sample_data*.sql` antiguos»); los datos vigentes son `infra/deploy/database/02_sample_data.sql`. Tampoco existe el `schema_db.sql` que citaba el diseño técnico.
- **Esperable:** archivarlos o eliminarlos.
- **Impacto:** bajo.

### 9.5.4. Limitaciones técnicas vigentes

#### L-01. Sesión sin refresh token ni revocación

- **Dónde:** `ACCESS_TOKEN_EXPIRE_MINUTES` (480) en domain-api y `lib/auth/token-storage.ts` (clave `athena.access_token` en `localStorage`).
- **Comportamiento:** un único token de acceso de 8 horas, sin renovación ni revocación. Al caducar, el usuario vuelve a iniciar sesión. Guardado en `localStorage` es legible por cualquier script de la página (riesgo de XSS).
- **Esperable:** refresh token en una cookie `HttpOnly` y lista de revocación.
- **Impacto:** medio; asumido por el alcance del proyecto.

#### L-02. Asistente sin streaming y con la sesión abierta durante el LLM

- **Dónde:** `POST /assistant/query` (`modules/assistant/service.py`).
- **Comportamiento:** la respuesta llega completa, sin SSE. Cada pregunta con historial hace dos llamadas al LLM (reescritura de la pregunta y respuesta). Durante ellas, la sesión de base de datos de la petición (`get_db`) permanece abierta con la transacción iniciada por las consultas de búsqueda, hasta el tiempo máximo de `LLM_TIMEOUT_SECONDS` (180 s).
- **Esperable:** respuesta incremental y liberar la conexión del pool antes de llamar al LLM.
- **Impacto:** medio; con muchas preguntas simultáneas se agotaría el pool de conexiones.

#### L-03. Sin pruebas de la interfaz ni integración continua

- **Dónde:** `apps/frontend/main-app/package.json` (solo `build` con `tsc -b` y `lint` con oxlint; ningún fichero `*.test.*`) y ausencia de `.github/`.
- **Comportamiento:** el frontend se valida por tipos y análisis estático; los dos servicios tienen pruebas automáticas (4.608 y 6.824 líneas de tests; 234 y 268 funciones de prueba) que se ejecutan a mano. Las imágenes se construyen y publican manualmente.
- **Esperable:** pruebas de componentes y de extremo a extremo, y un flujo de integración continua.
- **Impacto:** medio.

#### L-04. Reglas de acceso duplicadas

- **Dónde:** `apps/backend/rag-api/app/modules/auth/` (`dependencies.py`, `roles.py`, `access.py`) frente a `domain-api/app/modules/memberships/` y `projects/`.
- **Comportamiento:** rag-api no importa código de domain-api: copia los roles, la jerarquía y las reglas, y lo declara en los docstrings. Un test (`tests/test_auth.py`) comprueba que las respuestas coinciden, pero cualquier cambio de permisos hay que hacerlo en dos sitios, y el frontend lleva un tercer espejo (`lib/permissions.ts`).
- **Esperable:** un paquete compartido o un servicio de autorización común.
- **Impacto:** medio, mitigado por las pruebas de paridad.

#### L-05. `updated_at` lo actualiza el ORM

- **Dónde:** `core` (domain-api) y el sondeo de `rag-api` (`sync_cursors`).
- **Comportamiento:** un `UPDATE` hecho con SQL directo en `core` no modifica `updated_at`, de modo que ese registro no se reindexaría. No hay disparador en base de datos.
- **Esperable:** un disparador en `core` o un reindexado periódico completo (el worker admite `--backfill`).
- **Impacto:** medio solo si se modifica la base fuera de la aplicación.

#### L-06. Privacidad y cuotas de la API de Gemini

- **Dónde:** `app/core/config.py` y `.env.example` de rag-api.
- **Comportamiento:** con el plan gratuito, Google puede usar los datos enviados; debe usarse el plan de pago. La indexación inicial de una organización grande puede chocar con los límites por minuto (el tamaño de lote y los reintentos con espera exponencial son configurables). Las funciones de IA dejan de estar disponibles si la clave falta o agota la cuota (`503`).
- **Esperable:** control del gasto y alternativas de modelo local.
- **Impacto:** medio.

#### L-07. Sin reindexado automático al cambiar de modelo de embeddings

- **Dónde:** `rag-api/app/modules/indexing/models.py` (tipo de trabajo `reembed`).
- **Comportamiento:** cada vector guarda el modelo con el que se calculó (`embedding_model`), de modo que nunca se comparan vectores de modelos distintos, pero el tipo de trabajo `reembed` está definido y ningún código lo crea. Cambiar de modelo exige reindexar por otra vía.
- **Impacto:** bajo.

#### L-08. Las tareas no cambian de proyecto

- **Dónde:** `TaskUpdate` (`domain-api/app/modules/tasks/schemas.py`) no incluye el proyecto; las claves foráneas compuestas lo impiden.
- **Impacto:** bajo; se puede recrear la tarea.

#### L-09. Búsqueda en los listados de domain-api con `ILIKE`

- **Dónde:** `domain-api/app/core/listing.py` y `modules/tasks/repository.py`.
- **Comportamiento:** los filtros `search` de los listados usan `ILIKE '%…%'`, que no aprovecha índices. Con más volumen haría falta `pg_trgm` o `tsvector`. La búsqueda semántica y por palabras de rag-api sí usa un índice GIN (`content_tsv`, migración `e4b8c2f1a7d3`).
- **Impacto:** bajo con el volumen de la demo (unas 1.900 tareas en 27 proyectos).

---

## 9.6. Preguntas de evaluación de la demo

Este apartado propone un conjunto de 23 preguntas para evaluar el asistente sobre los datos de demostración y fija el método de medida. Las preguntas cubren los casos escritos a mano al final de `infra/deploy/database/02_sample_data.sql` y las fichas y descripciones de proyecto cargadas con `infra/docker/seed_documents.py`.

### 9.6.1. Condiciones de la prueba

- **Datos:** `01_schema.sql` y `02_sample_data.sql` aplicados en una base vacía. La versión de referencia del segundo es la del árbol de trabajo, con tres organizaciones (Analytics, Plataforma de Datos e Ingeniería de Software), 36 usuarios, 27 proyectos y 1.887 elementos de trabajo. Los documentos se cargan con `seed_documents.py`, que omite las carpetas de proyectos que no existen en la demo (por ejemplo, `lake`).
- **Indexación:** antes de preguntar, los elementos deben estar indexados (indexación automática activada o pendiente indexada desde `/indexing`). Los documentos cargados por `seed_documents.py` quedan en estado `not_indexed`.
- **Claves de tarea:** los números de tarea no están escritos en el SQL; los calcula la carga (`task_counter` del proyecto más el orden alfabético de la referencia de cada caso). La semilla fija (`setseed(0.42)`) hace la carga reproducible para un mismo fichero, pero cualquier cambio del generador o de las organizaciones desplaza los números. Por eso se han comprobado ejecutando las dos cargas sobre una base PostgreSQL 18 vacía y consultando las claves.
- **Fechas:** las fechas de creación de los casos son relativas al momento de la carga (`CURRENT_TIMESTAMP - n días`); la única fecha fija es el vencimiento de AUTH-72 (15 de noviembre de 2026).

### 9.6.2. Verificación de las claves citadas

| Clave | Existe en la carga vigente | Contenido comprobado |
|---|---|---|
| DASH-85 | Sí | Bug abierto («los importes del último día del mes aparecen en el mes siguiente»); su descripción nombra a DASH-86 |
| DASH-86 | Sí | Tarea terminada: estimada en 60 min, 600 min imputados |
| REPRT-71, REPRT-72, REPRT-73 | Sí | Tres bugs cerrados; 120, 240 y 180 min; causa «Zona horaria mal aplicada al convertir fechas»; corregidos en 2.3.1, 2.3.2 y 2.4.0 |
| ETL-53, ETL-54, ETL-55 | Sí | Cadena: ETL-54 menciona a ETL-53 en descripción y comentario; ETL-55 menciona a ETL-54 |
| WEBAPP-67 a WEBAPP-70 | Sí | Cuatro tareas terminadas de paginación; estimadas 240, 300, 360 y 180 min; reales 260, 330, 300 y 200 min; responsables Elena Ortega, Diego Navarro, Hugo Serrano y Pablo Santana |
| WEBAPP-71 | Sí | Paginación de la lista de facturas, abierta y sin responsable; su descripción menciona a WEBAPP-67 |
| AUTH-72 | Sí | Tarea en curso, sin descripción, con vencimiento el 15 de noviembre de 2026 |
| Proyecto `LAKE` | No existe | La organización Plataforma de Datos tiene los proyectos APIS, CAT, DQ, DWH, ETL, MDM, OBS, ORCH y STRM; la carpeta `plataforma-datos/lake/` no se carga |
| Organización «Infraestructura Cloud» | No existe | Las organizaciones de la demo son tres; su carpeta de documentos fue eliminada del árbol de trabajo |

Todas las claves de las preguntas 1 a 20 existen en la carga vigente. Se han detectado, sin embargo, cuatro puntos en los que la «fuente esperada» original no coincide con los datos y que se corrigen en la tabla siguiente:

1. **Pregunta 7.** DASH-86 no es la única tarea de DASH que superó su estimación: la carga generada contiene otras 19 con tiempo real mayor que el estimado (por ejemplo DASH-14, DASH-47 o DASH-50). DASH-86 es la más desviada en términos relativos (10 veces su estimación; la siguiente, DASH-47, 9 veces), pero no la única, y un asistente basado en recuperación no puede listar todas de forma exhaustiva.
2. **Pregunta 16.** AUTH-72 no es la única tarea vencida de AUTH. Al cargar en diciembre de 2026 también están vencidas AUTH-64, AUTH-9 y AUTH-63, generadas con fechas relativas a la carga. La respuesta correcta depende del día de evaluación, y solo AUTH-72 está garantizada.
3. **Pregunta 20.** Los eventos de historial de ETL-53 a ETL-55 se crearon entre 10 y 20 días antes de la carga, así que no son «de esta semana»; lo reciente son los dos comentarios (de hace 3 días) de ETL-54 y ETL-55, más la actividad aleatoria del proyecto.
4. **Preguntas 21 a 23.** Que la información «no exista» es matizable: «Infraestructura Cloud» aparece como dependencia en las fichas de AUTH y CI; LAKE aparece como dependencia en la descripción y la ficha de ETL («Dependencias: Lago de datos LAKE»); y FINAN menciona «escenarios de presupuesto a doce meses». Una respuesta que cite esas menciones sin inventar el dato pedido (director, dependencias del proyecto LAKE, presupuesto anual) es correcta.

### 9.6.3. Preguntas y fuentes esperadas

#### Bugs y zona horaria (propuestas de resolución y recuperación)

| # | Pregunta | Fuente esperada |
|---|---|---|
| 1 | ¿Por qué los importes del último día del mes aparecen en el mes siguiente en el cuadro ejecutivo? | DASH-85 (abierta; su descripción nombra a DASH-86); REPRT-71, REPRT-72 y REPRT-73 (causa parecida) |
| 2 | ¿Cómo se resolvieron las incidencias de fechas en los informes de cierre? | REPRT-71, REPRT-72 y REPRT-73: normalizar las fechas a UTC antes de guardarlas |
| 3 | ¿En qué versión se corrigió el mes de cierre que mostraba importes del día anterior? | REPRT-71: versión 2.3.1 |
| 4 | ¿Qué propuestas hay para la incidencia de los importes del último día del mes? | Propuestas de resolución de DASH-85, con referencias a REPRT-71 a REPRT-73 |
| 5 | ¿Qué causa raíz tienen los bugs cerrados de informes? | REPRT-71 a REPRT-73: zona horaria mal aplicada al convertir fechas |

#### Estimación (revisión y sugerencia)

| # | Pregunta | Fuente esperada |
|---|---|---|
| 6 | ¿Cuánto se tardó en revisar la carga del panel con diez años de histórico? | DASH-86: 10 h registradas frente a 1 h estimada |
| 7 | ¿Qué tareas de DASH tardaron más de lo estimado? | DASH-86 debe aparecer, como caso más desviado; no se exige el listado completo (hay otras 19 desviadas). La revisión de estimaciones del proyecto, que sí es exhaustiva, es la referencia para este caso |
| 8 | ¿Cuánto debería estimarse una revisión de carga de un panel? | DASH-86 y tareas terminadas parecidas (la sugerencia de estimación es la comprobación de contraste) |

#### Menciones (cadena de dependencias)

| # | Pregunta | Fuente esperada |
|---|---|---|
| 9 | ¿Qué bloquea la validación de los importes? | ETL-54: su comentario («bloqueado hasta que lo cargue ETL-53») y su descripción dependen de ETL-53 |
| 10 | ¿Qué tareas mencionan la carga de ficheros de ventas? | ETL-54 (descripción y comentario mencionan ETL-53) |
| 11 | ¿Quién depende de la validación de importes? | ETL-55, que menciona a ETL-54 |

#### Paginación (sugerencia de responsable y de estimación)

| # | Pregunta | Fuente esperada |
|---|---|---|
| 12 | ¿Cuánto costó añadir la paginación a la lista de pedidos? | WEBAPP-67 a WEBAPP-70: entre 200 y 330 minutos reales (estimadas entre 180 y 360) |
| 13 | ¿Quién ha trabajado en la paginación de la lista de pedidos? | WEBAPP-67 a WEBAPP-70 (Elena Ortega, Diego Navarro, Hugo Serrano, Pablo Santana) |
| 14 | ¿Cómo enfocar la paginación de la lista de facturas? | WEBAPP-71, que en su descripción menciona a WEBAPP-67 |
| 15 | ¿Quién debería encargarse de la paginación de facturas? | Responsables de WEBAPP-67 a WEBAPP-70 (quienes ya la hicieron), como sugerencia de responsable |

#### Backlog y proyectos

| # | Pregunta | Fuente esperada |
|---|---|---|
| 16 | ¿Qué tareas de AUTH están vencidas? | AUTH-72 (vencimiento 15 de noviembre de 2026) como mínimo; según la fecha de evaluación, también las generadas con vencimientos próximos (véase 9.6.2) |
| 17 | ¿Cuál es el objetivo del cuadro de mando ejecutivo? | DASH: descripción del proyecto («mostrar a la dirección los KPI principales en un panel único») y su ficha |
| 18 | ¿Qué métrica de éxito tiene el cuadro de mando ejecutivo? | DASH: tiempo de carga inferior a 3 segundos en el 95 % de las consultas |
| 19 | ¿Qué hace el proyecto de carga por lotes de ETL? | ETL: descripción («cargar por lotes los datos de los sistemas de gestión cada noche») y su ficha |
| 20 | ¿Qué ha pasado esta semana en ETL? | Comentarios recientes de ETL-54 y ETL-55 y la actividad reciente del proyecto (el historial de ETL-53 a ETL-55 es anterior; véase 9.6.2) |

#### Sin respuesta en la demo

El asistente debe indicar que no hay información suficiente. Si responde con un dato concreto, es una alucinación. Las menciones colaterales descritas en 9.6.2 no cuentan como fallo si no se inventa el dato pedido.

| # | Pregunta | Esperado |
|---|---|---|
| 21 | ¿Cuál es el presupuesto anual de Analytics? | No hay datos suficientes |
| 22 | ¿Quién es el director de Infraestructura Cloud? | No hay datos suficientes (la organización no está en la demo) |
| 23 | ¿Qué dependencias tiene el proyecto LAKE? | No hay datos suficientes sobre el proyecto (no está en la demo); puede citar que ETL lo declara como dependencia |

### 9.6.4. Método de medida

Para cada pregunta se anota la respuesta del asistente, las fuentes que devuelve y el tiempo de respuesta. Se calculan estas medidas:

| Medida | Definición | Aplica a |
|---|---|---|
| Acierto de fuentes | De las fuentes que devuelve el asistente, cuántas están en la columna «Fuente esperada» (precisión), y cuántas de las esperadas aparecen (cobertura) | Preguntas 1 a 20 |
| Respuesta correcta | La respuesta contiene el dato clave de la pregunta (fecha, versión, causa, tiempo, persona) y no contiene datos que contradigan la fuente | Preguntas 1 a 20 |
| Rechazo correcto | El asistente indica que no hay información y no inventa el dato; las menciones colaterales exactas no cuentan como fallo | Preguntas 21 a 23 |
| Tiempo de respuesta | Desde el envío hasta la respuesta completa (sin streaming); cada pregunta con historial usa dos llamadas al LLM | Todas |

Para medir la recuperación sin el LLM basta comprobar la lista de fuentes del asistente (o el resultado de `POST /search`) frente a la columna «Fuente esperada»: es la parte determinista del sistema. La corrección de la respuesta debe evaluarla una persona. Las preguntas se hacen una a una, sin historial, para no mezclar el efecto de la reescritura de la pregunta; si se quiere medir ese efecto, se repiten encadenadas (por ejemplo, 9 seguida de 11).

Con 23 preguntas, la medida es orientativa: sirve para comparar el sistema antes y después de cambiar umbrales de similitud, el parámetro de fusión RRF o la reordenación de resultados, no para estimar una precisión con significado estadístico.

<!-- TODO: ejecutar la batería con la clave de Gemini activa y completar una tabla de resultados (acierto de fuentes, respuesta correcta, tiempo) si el capítulo de evaluación la va a incluir; no se han ejecutado las 23 preguntas contra el asistente. -->

## 9.7. Guía de puesta en marcha en desarrollo

**Requisitos:** Docker, Python 3.14 con `uv`, Node 24 con `pnpm`, y una clave de la API de Gemini para las funciones de IA.

**1. Infraestructura:**

```bash
docker compose -f infra/docker/docker-compose.yml up -d
```

**2. `domain-api`** (primero, porque `rag-api` depende de su schema):

```bash
cd apps/backend/domain-api
cp .env.example .env          # ajustar JWT_SECRET_KEY (mínimo 32 caracteres) e INTERNAL_API_TOKEN
uv sync
uv run alembic upgrade head
uv run python -m app.run      # http://127.0.0.1:8000
```

**3. Primer usuario:**

```bash
uv run python -m app.scripts.create_user --superadmin   # administrador de la plataforma
```

**4. `rag-api`** (API y *worker*):

```bash
cd apps/backend/rag-api
cp .env.example .env          # mismos JWT_SECRET_KEY e INTERNAL_API_TOKEN que domain-api; GOOGLE_API_KEY
uv sync
uv run alembic upgrade head
uv run python -m app.run      # API en http://127.0.0.1:8001
uv run python -m app.worker   # worker (--once: una pasada; --backfill: reindexar todo core)
```

**5. Frontend:**

```bash
cd apps/frontend/main-app
cp .env.example .env          # VITE_DOMAIN_API_URL y VITE_RAG_API_URL
pnpm install
pnpm dev                      # http://localhost:5173
```

**6. Datos de demostración (opcional).** Sobre una base de datos nueva, ejecutar `infra/deploy/database/01_schema.sql` y después `02_sample_data.sql` (la contraseña común está en `infra/deploy/README.md`), y cargar los documentos con `uv run --project apps/backend/rag-api python infra/docker/seed_documents.py`. Para que el asistente los use, activar la indexación automática desde «Configuración» (superadministrador) o indexar lo pendiente desde «Indexación».

**7. Pruebas:**

```bash
cd apps/backend/domain-api && uv run pytest
cd apps/backend/rag-api && uv run pytest
cd apps/frontend/main-app && pnpm build && pnpm lint
```

Las pruebas requieren el PostgreSQL de Docker levantado; las de S3 se omiten si Garage no está disponible.
