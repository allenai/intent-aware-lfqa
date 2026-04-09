#!/bin/bash
# Start an SGLang server for a fine-tuned or base model.
# This provides an OpenAI-compatible API that inference_sglang.py connects to.
#
# Requirements:
#   pip install sglang[all]
#
# Usage:
#   bash sft/sglang_server.sh

MODEL_PATH="<your_model_path>"   # e.g., Qwen/Qwen3-8B or a HuggingFace model ID
PORT=8008
NUM_DP=2   # data-parallel replicas (= number of GPUs for DP)
NUM_TP=1   # tensor-parallel shards per replica

python -m sglang.launch_server \
    --model-path "${MODEL_PATH}" \
    --host 0.0.0.0 \
    --port "${PORT}" \
    --dp "${NUM_DP}" \
    --tp "${NUM_TP}"
