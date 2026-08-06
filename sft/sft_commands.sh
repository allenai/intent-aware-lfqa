#!/bin/bash
# Fine-tuning commands using open-instruct.
# See: https://github.com/allenai/open-instruct
#
# Requirements:
#   - Clone open-instruct and install dependencies
#   - Set up WandB (optional but recommended for tracking)
#
# Four model variants are trained (see paper Table 2):
#   - baseline:        plain ScholarQA output, no intent tags
#   - intent-implicit: intent baked into writing style (no visible tags)   [sft_default_command]
#   - intent-explicit: with explicit <bpit>/<bcit> intent annotations       [sft_mix_command]
#   - multiview:       multi-view intent (combined cit + pit signals)
#
# Replace all <PLACEHOLDERS> with your own values before running.
# The --dataset_mixer_list arguments point to the released HuggingFace
# datasets (see the Model & Dataset Variants table in the README).

sft_mix_command = """
uv run python mason.py --cluster <CLUSTER> --workspace <WORKSPACE> --priority normal --image <DOCKER_IMAGE> --pure_docker_mode --preemptible --num_nodes 1 --budget <BUDGET> --gpus 8 -- accelerate launch --mixed_precision bf16 --num_processes 8 --use_deepspeed --deepspeed_config_file configs/ds_configs/stage3_no_offloading_accelerate.conf --deepspeed_multinode_launcher standard open_instruct/finetune.py --model_name_or_path Qwen/Qwen3-8B --tokenizer_name Qwen/Qwen3-8B --use_slow_tokenizer --use_flash_attn --max_seq_length 23000 --per_device_train_batch_size 1 --gradient_accumulation_steps 4 --learning_rate 5e-06 --lr_scheduler_type linear --warmup_ratio 0.03 --weight_decay 0.0 --num_train_epochs 80 --output_dir <OUTPUT_DIR>/qwen3_8b_sft_mix --with_tracking --report_to wandb --logging_steps 1 --reduce_loss sum --model_revision main --dataset_mixer_list allenai/intent-aware-lfqa-intent-explicit 1.0 --dataset_mix_dir <OUTPUT_DIR>/qwen3_8b_sft_mix --exp_name qwen3_8b_sft_mix --seed 42 --gradient_checkpointing --try_launch_beaker_eval_jobs False --wandb_entity <WANDB_ENTITY> --wandb_project <WANDB_PROJECT> --use_liger_kernel --keep_last_n_checkpoints 5 --checkpointing_steps epoch
"""

sft_baseline_command = """
uv run python mason.py --cluster <CLUSTER> --workspace <WORKSPACE> --priority normal --image <DOCKER_IMAGE> --pure_docker_mode --preemptible --num_nodes 1 --budget <BUDGET> --gpus 8 -- accelerate launch --mixed_precision bf16 --num_processes 8 --use_deepspeed --deepspeed_config_file configs/ds_configs/stage3_no_offloading_accelerate.conf --deepspeed_multinode_launcher standard open_instruct/finetune.py --model_name_or_path Qwen/Qwen3-8B --tokenizer_name Qwen/Qwen3-8B --use_slow_tokenizer --use_flash_attn --max_seq_length 23000 --per_device_train_batch_size 1 --gradient_accumulation_steps 4 --learning_rate 5e-06 --lr_scheduler_type linear --warmup_ratio 0.03 --weight_decay 0.0 --num_train_epochs 80 --output_dir <OUTPUT_DIR>/qwen3_8b_sft_baseline --with_tracking --report_to wandb --logging_steps 1 --reduce_loss sum --model_revision main --dataset_mixer_list allenai/intent-aware-lfqa-baseline 1.0 --dataset_mix_dir <OUTPUT_DIR>/qwen3_8b_sft_baseline --exp_name qwen3_8b_sft_baseline --seed 42 --gradient_checkpointing --try_launch_beaker_eval_jobs False --wandb_entity <WANDB_ENTITY> --wandb_project <WANDB_PROJECT> --use_liger_kernel --keep_last_n_checkpoints 5 --checkpointing_steps epoch
"""

sft_default_command = """
uv run python mason.py --cluster <CLUSTER> --workspace <WORKSPACE> --priority normal --image <DOCKER_IMAGE> --pure_docker_mode --preemptible --num_nodes 1 --budget <BUDGET> --gpus 8 -- accelerate launch --mixed_precision bf16 --num_processes 8 --use_deepspeed --deepspeed_config_file configs/ds_configs/stage3_no_offloading_accelerate.conf --deepspeed_multinode_launcher standard open_instruct/finetune.py --model_name_or_path Qwen/Qwen3-8B --tokenizer_name Qwen/Qwen3-8B --use_slow_tokenizer --use_flash_attn --max_seq_length 23000 --per_device_train_batch_size 1 --gradient_accumulation_steps 4 --learning_rate 5e-06 --lr_scheduler_type linear --warmup_ratio 0.03 --weight_decay 0.0 --num_train_epochs 80 --output_dir <OUTPUT_DIR>/qwen3_8b_sft_default --with_tracking --report_to wandb --logging_steps 1 --reduce_loss sum --model_revision main --dataset_mixer_list allenai/intent-aware-lfqa-intent-implicit 1.0 --dataset_mix_dir <OUTPUT_DIR>/qwen3_8b_sft_default --exp_name qwen3_8b_sft_default --seed 42 --gradient_checkpointing --try_launch_beaker_eval_jobs False --wandb_entity <WANDB_ENTITY> --wandb_project <WANDB_PROJECT> --use_liger_kernel --keep_last_n_checkpoints 5 --checkpointing_steps epoch
"""

sft_multiview_command = """
uv run python mason.py --cluster <CLUSTER> --workspace <WORKSPACE> --priority normal --image <DOCKER_IMAGE> --pure_docker_mode --preemptible --num_nodes 1 --budget <BUDGET> --gpus 8 -- accelerate launch --mixed_precision bf16 --num_processes 8 --use_deepspeed --deepspeed_config_file configs/ds_configs/stage3_no_offloading_accelerate.conf --deepspeed_multinode_launcher standard open_instruct/finetune.py --model_name_or_path Qwen/Qwen3-8B --tokenizer_name Qwen/Qwen3-8B --use_slow_tokenizer --use_flash_attn --max_seq_length 23000 --per_device_train_batch_size 1 --gradient_accumulation_steps 4 --learning_rate 5e-06 --lr_scheduler_type linear --warmup_ratio 0.03 --weight_decay 0.0 --num_train_epochs 20 --output_dir <OUTPUT_DIR>/qwen3_8b_sft_multiview --with_tracking --report_to wandb --logging_steps 1 --reduce_loss sum --model_revision main --dataset_mixer_list allenai/intent-aware-lfqa-multiview 1.0 --dataset_mix_dir <OUTPUT_DIR>/qwen3_8b_sft_multiview --exp_name qwen3_8b_sft_multiview --seed 42 --gradient_checkpointing --try_launch_beaker_eval_jobs False --wandb_entity <WANDB_ENTITY> --wandb_project <WANDB_PROJECT> --use_liger_kernel --keep_last_n_checkpoints 5 --checkpointing_steps epoch
"""
