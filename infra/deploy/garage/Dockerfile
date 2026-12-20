# Garage para Athena en producción: la imagen oficial de Docker Hub con la
# configuración horneada (Azure Files solo puede montar directorios, no ficheros
# sueltos, así que el garage.toml no se puede montar como en docker-compose).
#
# La configuración es la copia del garage.toml de desarrollo
# (infra/docker/garage/garage.toml), con UNA excepción deliberada: los bind addr
# son 0.0.0.0 (IPv4) porque el environment de Container Apps no soporta IPv6.
# Los datos (meta/ y data/) viven en un file share de Azure Files
# montado en /var/lib/garage, no en esta imagen.
#
# --platform en el FROM fija la arquitectura del resultado: Container Apps solo
# ejecuta linux/amd64 y en macOS con Apple Silicon el build por defecto sería arm64.
# Se va a través de un ARG (y no una constante en el FROM) para evitar el warning
# FromPlatformFlagConstDisallowed; cambiar solo si algún día el destino fuese otro.
ARG TARGET_ARCH=linux/amd64
FROM --platform=$TARGET_ARCH dxflrs/garage:v2.4.1

COPY garage.toml /etc/garage.toml
