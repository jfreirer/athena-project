# ATHENA PROJECT MANAGER

## REPOSITORY SCHEMA
```
repo/
├─ apps/
│  ├─ frontend/
│  │  ├─ src/
│  │  ├─ public/
│  │  ├─ package.json
│  │  └─ vite.config.ts
│  │
│  ├─ api/
│  │  ├─ app/
│  │  │  ├─ main.py
│  │  │  ├─ api/
│  │  │  ├─ core/
│  │  │  ├─ models/
│  │  │  ├─ schemas/
│  │  │  ├─ services/
│  │  │  └─ dependencies/
│  │  ├─ tests/
│  │  ├─ pyproject.toml
│  │  └─ Dockerfile
│  │
│  ├─ worker/
│  │  ├─ app/
│  │  ├─ tests/
│  │  ├─ pyproject.toml
│  │  └─ Dockerfile
│  │
│  └─ rag-service/
│     ├─ app/
│     ├─ tests/
│     ├─ pyproject.toml
│     └─ Dockerfile
│
├─ packages/
│  ├─ shared-types/
│  ├─ ui/
│  ├─ config/
│  └─ utils/
│
├─ infra/
│  ├─ docker/
│  ├─ nginx/
│  ├─ compose/
│  └─ k8s/
│
├─ docs/
├─ scripts/
├─ .github/
└─ README.md
````

* apps/frontend: React + TypeScript.
* apps/api: tu backend principal en FastAPI.
* apps/worker: procesos asíncronos, colas, jobs, tareas programadas.
* apps/rag-service: microservicio específico para RAG si quieres separarlo de la API principal.
* packages/: código compartido entre partes del repo.
* infra/: todo lo de despliegue, Docker, Nginx, Kubernetes, compose, etc.

1. Cada servicio debe ser independiente

Cada microservicio debería poder:

* instalar dependencias por separado,
* levantarse solo,
* testearse solo,
* desplegarse solo.

Eso significa que dentro de cada servicio conviene tener:

* su propio pyproject.toml si es Python,
* su propio Dockerfile,
* sus propios tests.

2. El frontend no debería mezclar código con el backend. Evita algo como:
```
src/
backend/
frontend/
```

en la raíz, porque acaba creciendo sin límites. Mejor separar por dominios de ejecución:

* apps/frontend
* apps/api

3. El código compartido debe vivir en packages/

Si frontend y backend comparten contratos, tipos o utilidades, no copies y pegues.

Ejemplos útiles:

* tipos compartidos de API,
* validaciones comunes,
* clientes generados de OpenAPI,
* componentes UI reutilizables,
* helpers de fecha, paginación, etc.

Estructura interna recomendada para FastAPI

Dentro de apps/api/app/:
```
app/
├─ main.py
├─ api/
│  ├─ v1/
│  │  ├─ routes/
│  │  └─ __init__.py
├─ core/
│  ├─ config.py
│  ├─ security.py
│  └─ logging.py
├─ models/
├─ schemas/
├─ services/
├─ repositories/
├─ dependencies/
└─ utils/
````

Regla práctica:

* routes o api: endpoints HTTP.
* schemas: Pydantic request/response.
* models: modelos ORM o dominio.
* services: lógica de negocio.
* repositories: acceso a datos.
* core: configuración transversal.
* dependencies: dependencias reutilizables de FastAPI.

Si vas a usar microservicios de verdad

Entonces cada uno debería tener su propia frontera:

* api: expone endpoints al frontend.
* rag-service: embeddings, retrieval, ranking, tools.
* worker: consume colas y ejecuta procesos largos.
* quizá más adelante: notifications-service, reports-service, etc.

En ese caso el frontend no debería hablar directamente con todos, sino con la API principal o con un gateway.

Recomendación práctica para empezar

Si todavía estás en fase inicial, yo haría esto:
```
repo/
├─ apps/
│  ├─ frontend/
│  ├─ api/
│  └─ worker/
├─ packages/
│  └─ shared/
├─ infra/
├─ docs/
└─ docker-compose.yml
```

Y dejaría rag-service como carpeta separada solo cuando realmente lo necesites.

Así reduces complejidad al principio, pero sin bloquearte para escalar.

Regla útil de decisión

Si algo:

* se despliega por separado,
* escala por separado,
* tiene dependencias distintas,
* o tiene responsabilidades muy distintas,

entonces merece su propia carpeta dentro de apps/.

Si algo solo se reutiliza, va en packages/.

Si algo es infraestructura o despliegue, va en infra/.
