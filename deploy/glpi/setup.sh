#!/usr/bin/env bash
# One-time GLPI setup for Atlas (option B, ADR-029). Idempotent. Prints no secrets.
#  1. Generate ~/.config/pov/glpi.env (DB + admin + service-account passwords) if missing.
#  2. Start MariaDB + GLPI 11.0.14 on 127.0.0.1:8720 (first start installs the schema).
#  3. Replace the default admin password; disable the default tech/normal/post-only accounts.
#  4. Create the `atlas-svc` service account with the Technician profile, plus read access to sites and categories.
#  5. Enable the REST API. Allow the Docker bridge, because the port is only published on 127.0.0.1.
# Then load the data: python scripts/glpi_seed.py
set -euo pipefail
cd "$(dirname "$0")/../.."
ENVF=$HOME/.config/pov/glpi.env
rnd() { head -c 48 /dev/urandom | base64 | tr -dc A-Za-z0-9 | head -c 32; }
if [ ! -f "$ENVF" ]; then
  umask 077
  printf "MARIADB_ROOT_PASSWORD=%s\nGLPI_DB_PASSWORD=%s\nGLPI_ADMIN_PASSWORD=%s\nGLPI_ATLAS_PASSWORD=%s\n" \
    "$(rnd)" "$(rnd)" "$(rnd)" "$(rnd)" >"$ENVF"
fi
docker compose --env-file "$ENVF" -f deploy/glpi/compose.yaml up -d
for _ in $(seq 1 90); do curl -fs -o /dev/null http://127.0.0.1:8720/ && break; sleep 5; done
sql() { docker exec -i --env-file "$ENVF" pov-glpi-db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" glpi'; }
docker exec --env-file "$ENVF" pov-glpi sh -c '
  bin/console user:reset_password glpi -p "$GLPI_ADMIN_PASSWORD" -n -q
  bin/console user:create atlas-svc -p "$GLPI_ATLAS_PASSWORD" -n -q 2>/dev/null || true'
for u in tech normal post-only; do docker exec pov-glpi bin/console user:disable "$u" -n -q || true; done
docker exec pov-glpi bin/console user:grant atlas-svc -p 6 -e 0 -r -n -q || true  # 6 = Technician
for kv in "enable_api 1" "enable_api_login_credentials 1" "url_base_api http://127.0.0.1:8720/apirest.php"; do
  docker exec pov-glpi bin/console config:set $kv -n -q
done
sql <<'Q'
UPDATE glpi_apiclients SET name='local host via the Docker bridge (port bound to 127.0.0.1)',
  ipv4_range_start=2886729728, ipv4_range_end=2887778303 WHERE id=1;  -- 172.16.0.0/12
UPDATE glpi_profilerights SET rights = rights | 1 WHERE profiles_id=6 AND name IN ('location','itilcategory');
Q
docker exec pov-glpi bin/console cache:clear -n -q || true
echo "GLPI ready on http://127.0.0.1:8720 (admin user: glpi; password in $ENVF)"
