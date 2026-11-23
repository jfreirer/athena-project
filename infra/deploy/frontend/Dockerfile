# Frontend de Athena (SPA Vite): build con pnpm y serve con nginx.
# Las URLs de las APIs son variables de entorno del build (ARG -> ENV): Vite las
# inlina en el bundle durante el build, así que en runtime no se puede cambiar la
# URL sin rebuild (limitación inherente a una SPA estática).
#
# El contexto de build son las fuentes del frontend (desde la raíz del repo):
#   docker buildx build -f infra/deploy/frontend/Dockerfile --build-arg VITE_* \
#     --build-context deploy=infra/deploy/frontend apps/frontend/main-app
# (el VITE_* se pasa con --build-arg; ver el comando completo en infra/deploy/README.md)
ARG TARGET_ARCH=linux/amd64

FROM --platform=$TARGET_ARCH node:24-alpine AS build

WORKDIR /app

# pnpm: corepack viene en la imagen de Node; versión fija para reproducibilidad
RUN corepack enable && corepack prepare pnpm@10 --activate

# Copiar manifiesto + lock: la instalación va a su propia capa cacheable
COPY package.json pnpm-lock.yaml ./

RUN pnpm install --frozen-lockfile

# El resto del código y el build con las URLs de las APIs como build args
COPY index.html vite.config.ts tsconfig.json tsconfig.app.json tsconfig.node.json components.json ./
COPY public ./public
COPY src ./src

ARG VITE_DOMAIN_API_URL
ARG VITE_RAG_API_URL
ENV VITE_DOMAIN_API_URL=$VITE_DOMAIN_API_URL \
    VITE_RAG_API_URL=$VITE_RAG_API_URL

RUN pnpm build

# --- Imagen final: nginx sirve el SPA -------------------------------------------

# El Dockerfile vive en infra/deploy/frontend pero el contexto son las fuentes del
# front: el nginx.conf llega por un contexto adicional de buildx (--build-context
# nginx=infra/deploy/frontend, incluido en el comando del README de deploy).
FROM --platform=$TARGET_ARCH nginx:alpine

COPY --from=deploy nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
