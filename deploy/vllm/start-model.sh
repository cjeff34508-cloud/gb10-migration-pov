#!/usr/bin/env bash
# Target-state model (step 4.1, ADR-006): Qwen3.6-35B-A3B-FP8 on vLLM, bound to 127.0.0.1:8710, served as
# "qwen3.6-35b-a3b" (atlas/config.py GB10_MODEL). Every Atlas workload routes here when ATLAS_PROVIDER=gb10.
# GPU use needs PM approval. Stop with deploy/vllm/stop-model.sh; verify with deploy/vllm/probe.sh.
#
#   MODELS_DIR     Hugging Face cache (default ~/models/hf, ADR-002), mounted read-only; HF_HUB_OFFLINE=1, so a
#                  start never downloads (place the weights first)
#   MAX_NUM_SEQS   concurrent sequences (default 32: the load profile peaks at 40 W1 chats; tuned in step 4.5)
#   SPEC_TOKENS    MTP draft tokens (default 0 = off; see below)
#   MIN_FREE_GIB   memory watchdog: stop the container if MemAvailable drops below this (default 15)
#
# Memory budget (end-product config, PM 2026-12-05: a box dedicated to Atlas; <= ~76 GiB of 121):
#   weights (FP8, 128x128 blocks)                         ~35 GiB
#   KV pool, pinned by --kv-cache-memory                   24 GiB  (fp8; only 10 of 40 layers are full attention:
#                                                                   ~10 KiB/token -> ~2.5M tokens of context in total:
#                                                                   8 long W4 incidents at once plus the 40-chat peak)
#   activations, CUDA graphs, linear-attention state      a few GiB
# --kv-cache-memory bounds the footprint; --gpu-memory-utilization alone lets vLLM fill the rest with KV.
#
# Flags that are required on this GPU (sm_121), measured on this box before this project:
#   --moe-backend triton + VLLM_USE_DEEP_GEMM=0  the automatic choice (DeepGEMM) fails after the weight load
#   --default-chat-template-kwargs enable_thinking=true  set explicitly, so reasoning never leaks into `content`;
#                                                 the gateway turns thinking off per request where the workload does
#   --reasoning-parser qwen3, --tool-call-parser qwen3_coder  structured tool_calls (W3) and a clean reasoning split
#   --structured-outputs-config disable_any_whitespace  guided JSON may not emit free whitespace: under batch load the
#                                   model otherwise loops on tabs/newlines until max_tokens (3% of W2 tickets, first
#                                   GB10 run 2026-12-05). Server-wide: this vLLM reads it from the server config only
#   --enable-prompt-tokens-details  reports prefix-cache hits (cached_tokens), the local equivalent of Claude's
#                                   cache_read_input_tokens (W1 prompt caching)
set -euo pipefail

NAME=pov-vllm
IMAGE=vllm/vllm-openai:v0.27.1
MODEL=Qwen/Qwen3.6-35B-A3B-FP8
SERVED=qwen3.6-35b-a3b
MODELS_DIR=${MODELS_DIR:-$HOME/models/hf}
CACHE_DIR=${CACHE_DIR:-$HOME/models/flashinfer}
MAX_NUM_SEQS=${MAX_NUM_SEQS:-32}
SPEC_TOKENS=${SPEC_TOKENS:-0}  # MTP off: with it, guided JSON broke in 4.2% of W2 replies under load vs 0.35% without, for ~5% decode speed (json_stress.py, 2026-12-05)
MIN_FREE_GIB=${MIN_FREE_GIB:-15}

[ -d "$MODELS_DIR/hub/models--Qwen--Qwen3.6-35B-A3B-FP8/snapshots" ] || {
  echo "weights not found under $MODELS_DIR (ADR-002); place them first" >&2; exit 1; }

# Box safety tools (ADR-001): used when installed, skipped with a warning otherwise.
if command -v one-model-guard >/dev/null; then
  one-model-guard "$NAME" || { echo "one-model-guard: another model holds the GPU; not starting" >&2; exit 75; }
else
  echo "warning: one-model-guard not installed; check the GPU is free yourself" >&2
fi
if command -v mem-guard >/dev/null; then MIN_FREE_GB=70 mem-guard || exit 1; fi

SPEC=()
[ "$SPEC_TOKENS" -gt 0 ] && SPEC=(--speculative-config "{\"method\":\"mtp\",\"num_speculative_tokens\":$SPEC_TOKENS}")

mkdir -p "$CACHE_DIR"
docker rm -f "$NAME" >/dev/null 2>&1 || true
# A just-stopped --rm container is removed asynchronously; starting before it is gone fails with exit 125
# ("name already in use"), as the 4.5 recovery drill found (2026-12-06).
for _ in $(seq 1 60); do docker inspect "$NAME" >/dev/null 2>&1 || break; sleep 1; done
docker run -d --rm --name "$NAME" --gpus all --ipc=host \
  -p 127.0.0.1:8710:8000 \
  -v "$MODELS_DIR":/models/hf:ro -v "$CACHE_DIR":/root/.cache/flashinfer \
  -e HF_HOME=/models/hf -e HF_HUB_OFFLINE=1 -e VLLM_USE_DEEP_GEMM=0 \
  -e MAX_JOBS=4 -e NVCC_THREADS=2 -e FLASHINFER_NVCC_THREADS=2 \
  -e VLLM_NO_USAGE_STATS=1 -e DO_NOT_TRACK=1 \
  "$IMAGE" \
  --model "$MODEL" --served-model-name "$SERVED" \
  --max-model-len 262144 --max-num-seqs "$MAX_NUM_SEQS" \
  --gpu-memory-utilization 0.65 --kv-cache-memory=25769803776 --kv-cache-dtype fp8 \
  --enable-prefix-caching --enable-prompt-tokens-details \
  --default-chat-template-kwargs '{"enable_thinking": true}' \
  --reasoning-parser qwen3 --enable-auto-tool-choice --tool-call-parser qwen3_coder \
  --moe-backend triton "${SPEC[@]}" \
  --structured-outputs-config '{"backend": "xgrammar", "disable_any_whitespace": true}' \
  --limit-mm-per-prompt '{"image":0,"video":0}' \
  --host 0.0.0.0 --port 8000 >/dev/null

# Memory watchdog: stops the container if free memory falls below MIN_FREE_GIB.
mkdir -p "$HOME/.cache"
nohup bash -c "while docker inspect $NAME >/dev/null 2>&1; do
  free=\$(awk '/MemAvailable/{print int(\$2/1048576)}' /proc/meminfo)
  if [ \"\$free\" -lt $MIN_FREE_GIB ]; then echo \"\$(date -Is) MemAvailable \${free} GiB < $MIN_FREE_GIB: stopping $NAME\"; docker stop $NAME; fi
  sleep 5; done" >"$HOME/.cache/pov-vllm-watchdog.log" 2>&1 &

echo "starting $NAME on 127.0.0.1:8710 (ready in ~5-8 min: weight load, CUDA graphs, kernel compile on first start)"
for _ in $(seq 1 180); do
  curl -sf http://127.0.0.1:8710/v1/models >/dev/null && { echo ready; exit 0; }
  docker inspect "$NAME" >/dev/null 2>&1 || { echo "container exited; see: docker logs $NAME" >&2; exit 1; }
  sleep 5
done
echo "not ready after 15 min; see: docker logs $NAME" >&2
exit 1
