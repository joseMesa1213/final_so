#!/usr/bin/env bash
# Corre el verificador de punta a punta de la demo y, mientras tanto, muestrea
# cada 5 s la CPU y la memoria de cada contenedor (cgroups, vía `podman stats`).
# Uso: trabajo-so/scripts/medir.sh <etiqueta>   (p. ej. base u refactor)
# Requiere la demo levantada (cd demo && docker compose up -d).
set -euo pipefail
ETIQUETA=${1:?uso: medir.sh <etiqueta>}
RAIZ=$(cd "$(dirname "$0")/../.." && pwd)
SALIDA="$RAIZ/trabajo-so/resultados/$ETIQUETA"
mkdir -p "$SALIDA"

# Muestreo de recursos en segundo plano
(
  echo "ts,contenedor,cpu_pct,mem_uso,mem_pct"
  while true; do
    podman stats --no-stream --format '{{.Name}},{{.CPUPerc}},{{.MemUsage}},{{.MemPerc}}' \
      | sed "s/^/$(date +%s),/"
    sleep 5
  done
) > "$SALIDA/recursos.csv" &
MUESTREO=$!
trap 'kill $MUESTREO 2>/dev/null || true' EXIT

cd "$RAIZ/demo"
INICIO=$(date +%s)
set +e
docker compose -f docker-compose.yml -f ../trabajo-so/compose/verify.podman.yml run --rm verify \
  > "$SALIDA/verify.log" 2>&1
CODIGO=$?
set -e
echo "verify: código de salida $CODIGO, $(( $(date +%s) - INICIO )) s" | tee "$SALIDA/resumen.txt"
cp -f report/report.json report/report.html "$SALIDA/" 2>/dev/null || true
exit $CODIGO
