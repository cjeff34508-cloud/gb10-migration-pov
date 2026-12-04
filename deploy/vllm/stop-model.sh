#!/usr/bin/env bash
# Stop the target-state model and free the GPU (the watchdog exits with the container).
docker stop -t 60 pov-vllm 2>/dev/null && echo stopped || echo "not running"
