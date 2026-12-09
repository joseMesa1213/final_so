#!/usr/bin/env bash
# Una corrida completa y comparable: stack limpio con el código de <ref>, espera fija y medición.
#
# Uso: trabajo-so/scripts/corrida.sh <etiqueta> [ref-git]
#   sin ref: usa el árbol de trabajo actual del repositorio.
#   con ref (p. ej. base-original): construye la demo desde una copia temporal de ese commit.
# ESPERA_S (por defecto 300): segundos de espera tras quedar sana la API, para que todas las corridas
# midan el sistema con el mismo tiempo de calentamiento.
set -euo pipefail
ETIQUETA=${1:?uso: corrida.sh <etiqueta> [ref-git]}
REF=${2:-}
RAIZ=$(cd "$(dirname "$0")/../.." && pwd)
ESPERA=${ESPERA_S:-300}

if [ -n "$REF" ]; then
  ARBOL=$(mktemp -d)
  git -C "$RAIZ" worktree add -q --detach "$ARBOL" "$REF"
  trap 'git -C "$RAIZ" worktree remove --force "$ARBOL"' EXIT
  # El código original no lleva la opción z en sus montajes: con SELinux hay que etiquetar a mano.
  if command -v selinuxenabled >/dev/null && selinuxenabled; then
    chcon -t container_file_t "$ARBOL"/infra/caddy/Caddyfile "$ARBOL"/infra/mosquitto/mosquitto.conf \
      "$ARBOL"/infra/mosquitto/acl
  fi
else
  ARBOL=$RAIZ
fi

cd "$ARBOL/demo"
echo "[$(date +%T)] $ETIQUETA: stack limpio desde $(git -C "$ARBOL" rev-parse --short HEAD)"
docker compose down -v >/dev/null 2>&1 || true
docker compose up -d --build >/dev/null 2>&1
# verify va en un perfil: «up --build» no lo reconstruye, así que se construye aparte
docker compose --profile verify build verify >/dev/null 2>&1
for _ in $(seq 1 60); do
  case "$(docker compose ps api --format '{{.Status}}')" in *healthy*) break ;; esac
  sleep 5
done
echo "[$(date +%T)] $ETIQUETA: API sana; espera de $ESPERA s"
sleep "$ESPERA"
DEMO_DIR="$ARBOL/demo" "$RAIZ/trabajo-so/scripts/medir.sh" "$ETIQUETA"
