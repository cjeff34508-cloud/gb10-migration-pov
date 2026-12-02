#!/usr/bin/env bash
# GPU embeddings for full W6 re-indexes (ADR-014): BAAI/bge-m3 on vLLM, 127.0.0.1:8712, OpenAI /v1/embeddings.
# Only in a window when no LLM holds the GPU (one-model rule): the guard refuses otherwise and the pipeline
# stays on the CPU embedder. Stop with deploy/embed-gpu/stop-bge-m3.sh as soon as the re-index finishes.
set -euo pipefail
NAME=pov-embed-gpu
IMAGE=vllm/vllm-openai:v0.27.1
MODELS_DIR=${MODELS_DIR:-$HOME/models/hf}   # same cache as the CPU embedder (models--BAAI--bge-m3)

if command -v one-model-guard >/dev/null; then
  one-model-guard "$NAME" || { echo "GPU busy: use the CPU embedder (ATLAS_EMBEDDER=bge-m3)" >&2; exit 75; }
else
  echo "warning: one-model-guard not installed; check the GPU is free yourself" >&2
fi
if command -v mem-guard >/dev/null; then MIN_FREE_GB=30 mem-guard || exit 1; fi
docker rm -f "$NAME" >/dev/null 2>&1 || true

docker run -d --rm --name "$NAME" --gpus all --ipc=host \
  -p 127.0.0.1:8712:8000 \
  -v "$MODELS_DIR":/models/hf:ro -e HF_HUB_CACHE=/models/hf -e HF_HUB_OFFLINE=1 \
  -e VLLM_NO_USAGE_STATS=1 -e DO_NOT_TRACK=1 \
  "$IMAGE" \
  --model BAAI/bge-m3 --served-model-name bge-m3 --runner pooling \
  --dtype bfloat16 --max-model-len 8192 --gpu-memory-utilization 0.15 \
  --host 0.0.0.0 --port 8000 >/dev/null

echo "starting $NAME on 127.0.0.1:8712"
for _ in $(seq 1 90); do
  curl -sf http://127.0.0.1:8712/v1/models >/dev/null && { echo ready; exit 0; }
  docker inspect "$NAME" >/dev/null 2>&1 || { echo "container exited; see: docker logs $NAME" >&2; exit 1; }
  sleep 5
done
echo "not ready after 7.5 min; see: docker logs $NAME" >&2
exit 1
