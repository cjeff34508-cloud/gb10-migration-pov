#!/usr/bin/env bash
# Fetch the public stand-in corpus for W6 (git-ignored, pinned commit). Re-runnable; replaces data/public/.
#   Kubernetes documentation (kubernetes/website, content/en/docs: concepts, tasks, tutorials, setup), CC BY 4.0.
# Audience it-staff: a platform-team reference, not for warehouse employees (PM decision at CP-2 prep, 2026-12-01).
# Ubuntu Server docs were considered but dropped: the repository states no licence (checked 2026-12-01).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT="$ROOT/data/public"
K8S_COMMIT=5cea26e314a6a876863a65456c7599f6480b3a95   # kubernetes/website main, 2026-12-01
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

git -C "$TMP" init -q k8s
git -C "$TMP/k8s" remote add origin https://github.com/kubernetes/website.git
git -C "$TMP/k8s" fetch -q --depth 1 --filter=blob:none origin "$K8S_COMMIT"
git -C "$TMP/k8s" sparse-checkout set --no-cone /content/en/docs/concepts /content/en/docs/tasks \
  /content/en/docs/tutorials /content/en/docs/setup /LICENSE
git -C "$TMP/k8s" checkout -q FETCH_HEAD

rm -rf "$OUT"; mkdir -p "$OUT/kubernetes"
cp -r "$TMP/k8s/content/en/docs/." "$OUT/kubernetes/"
cp "$TMP/k8s/LICENSE" "$OUT/kubernetes/LICENSE"
cat > "$OUT/MANIFEST.json" <<JSON
{"kubernetes": {"license": "CC BY 4.0", "audience": "it-staff", "attribution": "Kubernetes Documentation, The Kubernetes Authors",
  "url": "https://github.com/kubernetes/website/tree/$K8S_COMMIT/content/en/docs", "commit": "$K8S_COMMIT"}}
JSON
echo "public corpus: $(find "$OUT" -name '*.md' | wc -l) markdown files in $OUT"
