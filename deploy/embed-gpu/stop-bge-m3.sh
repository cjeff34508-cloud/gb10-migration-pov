#!/usr/bin/env bash
# Stop the GPU embedder and free the GPU.
docker stop -t 30 pov-embed-gpu 2>/dev/null && echo stopped || echo "not running"
