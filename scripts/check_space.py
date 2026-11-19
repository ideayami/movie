"""初回に1回だけ実行: HF Space が稼働していて /generate の引数名が合っているか確認する。
GPUは使いません（view_api は定義を読むだけ）。

PowerShell:
    $env:HF_TOKEN="hf_..."
    python scripts/check_space.py
"""
import os
from pathlib import Path

import yaml
from gradio_client import Client

settings = yaml.safe_load(Path("config/settings.yaml").read_text(encoding="utf-8"))
client = Client(settings["hf_space_id"], token=os.getenv("HF_TOKEN") or None)
client.view_api()
print("\n上の `/generate` に prompt, num_inference_steps, num_frames, guidance_scale,")
print("negative_prompt, seed があること。違う場合は src/generators/huggingface_cogvideo.py を合わせてください。")
