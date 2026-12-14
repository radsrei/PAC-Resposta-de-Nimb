#!/usr/bin/env bash
# CI-08 (em execução): com os containers de pé (docker compose up -d em deploy/),
# confere que só o Caddy responde no host e que API/Ollama ficam na rede interna.
#
#   bash deploy/ci/check-exposed-ports.sh
#
# Portas do web no host: 80/443 por padrão. No CI elas são remapeadas
# (docker-compose.ci.yml) e informadas por WEB_HTTP_PORT / WEB_HTTPS_PORT.
set -euo pipefail
cd "$(dirname "$0")/.."

HTTP_PORT="${WEB_HTTP_PORT:-80}"
HTTPS_PORT="${WEB_HTTPS_PORT:-443}"
BASE="http://localhost:${HTTP_PORT}"

fail=0
ok()   { echo "  ok    $*"; }
bad()  { echo "  FALHA $*"; fail=1; }

echo "==> Aguardando o /api/health pelo Caddy (porta ${HTTP_PORT})"
for _ in $(seq 1 40); do
  curl -fsS --max-time 3 "$BASE/api/health" >/dev/null 2>&1 && break
  sleep 3
done
curl -fsS --max-time 5 "$BASE/api/health" | grep -q '"status":"ok"' \
  && ok "health respondeu pelo Caddy" || bad "health não respondeu pelo Caddy"

echo "==> Portas publicadas no host (esperado: só web ${HTTP_PORT} e ${HTTPS_PORT})"
published="$(docker compose ps --format json \
  | jq -s -r 'if (.[0]|type)=="array" then .[0] else . end
              | .[] | .Service as $s | (.Publishers // [])[]
              | select(.PublishedPort > 0) | "\($s):\(.PublishedPort)"' \
  | sort -u | tr '\n' ' ')"
echo "  publicadas: ${published:-nenhuma}"
expected="$(printf 'web:%s\n' "$HTTP_PORT" "$HTTPS_PORT" | sort -u | tr '\n' ' ')"
[ "$published" = "$expected" ] && ok "somente web:${HTTP_PORT} e web:${HTTPS_PORT}" || bad "portas inesperadas: $published (esperado: $expected)"

echo "==> Portas internas não podem responder no host"
for port in 8000 11434; do
  if curl -s -o /dev/null --max-time 3 "http://localhost:$port/"; then
    bad "porta $port acessível pelo host"
  else
    ok "porta $port fechada no host"
  fi
done

echo "==> Proteções do Caddy"
headers="$(curl -sS -D - -o /dev/null "$BASE/")"
echo "$headers" | grep -qi '^x-content-type-options: nosniff' && ok "nosniff" || bad "sem X-Content-Type-Options"
echo "$headers" | grep -qi '^server:' && bad "cabeçalho Server exposto" || ok "sem cabeçalho Server"

code="$(head -c 200000 /dev/zero | tr '\0' ' ' \
  | curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' \
         --data-binary @- "$BASE/api/auth/google")"
[ "$code" = "413" ] && ok "corpo > 128 KB recusado (413)" || bad "corpo grande respondeu $code (esperado 413)"

code="$(curl -s -o /dev/null -w '%{http_code}' "$BASE/api/auth/me")"
[ "$code" = "401" ] && ok "/api/auth/me sem login = 401" || bad "/api/auth/me sem login respondeu $code"

exit $fail
