#!/usr/bin/env bash
# One-shot after the PM-approved reboot of 2026-12-05 (box update + ADR-026 serving config). Run by
# pov-resume.service as root; disables itself first, so it never runs on a later boot.
# Then, as user pov: start the GB10 model (new config) -> probe 7/7 -> guided-JSON stress test -> step 4.3 runs
# (3 repeats) -> Qwen judging of the baseline and GB10 runs (local, $0) -> W2 bake-off, 1 repeat per Gemini model (free tier). Log: logs/resume-after-reboot.log
set -u
REPO=/home/pov/gb10-migration-pov
LOG=$REPO/logs/resume-after-reboot.log
exec >>"$LOG" 2>&1
echo "$(date -Is) resume: start (kernel $(uname -r), driver $(nvidia-smi --query-gpu=driver_version --format=csv,noheader 2>/dev/null))"
systemctl disable pov-resume.service

for _ in $(seq 1 60); do docker info >/dev/null 2>&1 && break; sleep 5; done
gpu_ok() { docker run --rm --gpus all --entrypoint nvidia-smi vllm/vllm-openai:v0.27.1 -L >/dev/null 2>&1; }
if ! gpu_ok; then
  echo "$(date -Is) docker cannot see the GPU: regenerating the CDI spec"
  nvidia-ctk cdi generate --output=/var/run/cdi/nvidia.yaml && systemctl restart docker && sleep 10
  gpu_ok || { echo "$(date -Is) GPU still not visible in docker: stopping"; exit 1; }
fi
for _ in $(seq 1 60); do [ -z "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader)" ] && break; sleep 5; done
[ -z "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader)" ] || { echo "$(date -Is) GPU busy: stopping"; exit 1; }

docker start pov-pgvector >/dev/null  # W1 retrieval (W6 index); container restart policies are off on this box
for _ in $(seq 1 30); do [ "$(docker inspect -f '{{.State.Health.Status}}' pov-pgvector 2>/dev/null)" = healthy ] && break; sleep 2; done
echo "$(date -Is) pgvector: $(docker inspect -f '{{.State.Health.Status}}' pov-pgvector 2>/dev/null)"

runuser -u pov -- bash -c "
  cd $REPO && export PYTHONPATH=.
  deploy/vllm/start-model.sh || exit 1
  .venv/bin/python deploy/vllm/probe.py > logs/probe-after-reboot.log 2>&1; echo \"\$(date -Is) probe exit \$?\"
  .venv/bin/python scripts/json_stress.py --rounds 3 > logs/json-stress-after-reboot.log 2>&1
  .venv/bin/python scripts/gb10_runs.py > logs/gb10-runs-2.log 2>&1; echo \"\$(date -Is) gb10 runs exit \$?\"
  .venv/bin/python scripts/qwen_judge.py --no-check > logs/qwen-judge.log 2>&1; echo \"\$(date -Is) qwen judge exit \$?\"
  .venv/bin/python scripts/bakeoff_w2.py --repeats 1 > logs/bakeoff-w2-2.log 2>&1; echo \"\$(date -Is) bake-off exit \$?\"
"
echo "$(date -Is) resume: done"
