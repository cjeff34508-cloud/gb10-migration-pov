#!/usr/bin/env bash
# Data-generation model for ADR-011: Nemotron 3.5 Lightning 30B-A3B (NVFP4) on vLLM, bound to 127.0.0.1:8711.
# Used only to (re)generate the synthetic Halcyon dataset; the committed dataset means nobody needs it to run the PoV.
# GPU use needs PM approval. Stop with deploy/gen-model/stop-nemotron.sh.
#
#   MODELS_DIR   Hugging Face cache for weights (default: ~/models/hf; downloaded on first start, needs HF_TOKEN)
#   MIN_FREE_GIB memory watchdog: the container is stopped if MemAvailable drops below this (default 15)
set -euo pipefail

NAME=pov-gen-nemotron
IMAGE=vllm/vllm-openai:v0.27.1
MODEL=nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4
DRAFT=nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4-DSpark
MODELS_DIR=${MODELS_DIR:-$HOME/models/hf}
MIN_FREE_GIB=${MIN_FREE_GIB:-15}
SECRETS=${SECRETS:-$HOME/.config/pov/secrets.env}

# Box safety tools (ADR-001): used when installed, skipped with a warning otherwise.
if command -v one-model-guard >/dev/null; then
  one-model-guard "$NAME" || { echo "one-model-guard: another model holds the GPU; not starting" >&2; exit 75; }
else
  echo "warning: one-model-guard not installed; check the GPU is free yourself" >&2
fi
if command -v mem-guard >/dev/null; then MIN_FREE_GB=70 mem-guard || exit 1; fi

HF_TOKEN=${HF_TOKEN:-$(grep -s '^HF_TOKEN=' "$SECRETS" | cut -d= -f2- || true)}
mkdir -p "$MODELS_DIR"
docker rm -f "$NAME" >/dev/null 2>&1 || true

docker run -d --rm --name "$NAME" --gpus all --ipc=host \
  -p 127.0.0.1:8711:8000 \
  -v "$MODELS_DIR":/models/hf -e HF_HOME=/models/hf -e HF_TOKEN="$HF_TOKEN" \
  -e VLLM_NO_USAGE_STATS=1 -e DO_NOT_TRACK=1 \
  "$IMAGE" \
  --model "$MODEL" --served-model-name nemotron-3.5-lightning \
  --moe-backend marlin --kv-cache-dtype fp8 \
  --max-model-len 131072 --max-num-seqs 8 --enable-prefix-caching \
  --gpu-memory-utilization 0.6 --kv-cache-memory=25769803776 \
  --speculative_config.model "$DRAFT" --speculative_config.num_speculative_tokens 3 \
  --mamba-backend flashinfer --mamba-cache-mode align \
  --reasoning-parser nemotron_v3 \
  --host 0.0.0.0 --port 8000 >/dev/null

# Memory watchdog: stops the container if free memory falls below MIN_FREE_GIB.
nohup bash -c "while docker inspect $NAME >/dev/null 2>&1; do
  free=\$(awk '/MemAvailable/{print int(\$2/1048576)}' /proc/meminfo)
  if [ \"\$free\" -lt $MIN_FREE_GIB ]; then echo \"\$(date -Is) MemAvailable \${free} GiB < $MIN_FREE_GIB: stopping $NAME\"; docker stop $NAME; fi
  sleep 5; done" >"$HOME/.cache/pov-gen-watchdog.log" 2>&1 &

echo "starting $NAME on 127.0.0.1:8711 (ready in ~4-5 min; first start downloads weights)"
for _ in $(seq 1 120); do
  curl -sf http://127.0.0.1:8711/v1/models >/dev/null && { echo ready; exit 0; }
  docker inspect "$NAME" >/dev/null 2>&1 || { echo "container exited; see: docker logs $NAME" >&2; exit 1; }
  sleep 5
done
echo "not ready after 10 min; see: docker logs $NAME" >&2
exit 1
