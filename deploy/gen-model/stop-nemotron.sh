#!/usr/bin/env bash
# Stop the data-generation model and free the GPU.
docker stop -t 30 pov-gen-nemotron 2>/dev/null && echo stopped || echo "not running"
