"""初回に1回だけ実行: このAPIキーで settings.yaml の gemini_models が使えるか確認する。

PowerShell:
    $env:GEMINI_API_KEY="..."
    python scripts/check_gemini.py
"""
import os
import sys
from pathlib import Path

import yaml
from google import genai
from google.genai import errors

settings = yaml.safe_load(Path("config/settings.yaml").read_text(encoding="utf-8"))
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

print("== このキーで見える flash-lite / flash 系モデル ==")
for model in client.models.list():
    name = model.name.removeprefix("models/")
    if "flash" in name:
        print(" ", name)

print("\n== settings.yaml の gemini_models を1回ずつ呼び出し ==")
ok = False
for name in settings["gemini_models"]:
    try:
        reply = client.models.generate_content(model=name, contents="「OK」とだけ答えて")
        print(f"  OK   {name}: {(reply.text or '').strip()[:20]}")
        ok = True
    except errors.APIError as exc:
        print(f"  NG   {name}: {exc.code} {exc.status}")

print("\n※ 無料枠で使えるかは Google AI Studio の Rate limits 画面で確認してください。")
sys.exit(0 if ok else 1)
