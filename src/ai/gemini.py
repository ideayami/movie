import json
import os

from google import genai
from google.genai import errors, types


class FreeQuotaExhausted(RuntimeError):
    """Gemini free-tier quota (HTTP 429). No paid fallback is attempted."""


def _extract_json(text: str) -> dict:
    text = text.strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Gemini response did not contain JSON.")
    return json.loads(text[start:end + 1])


def _build_prompt(settings: dict) -> str:
    seconds = int(settings["target_seconds"])
    # Japanese TTS reads roughly 6 characters per second.
    low, high = int(seconds * 6 * 0.9), int(seconds * 6 * 1.1)
    return f'''
あなたは日本語YouTube Shortsの構成作家です。
ジャンル: {settings["topic"]}
長さ: 約{seconds}秒（ナレーションは日本語で{low}〜{high}文字程度）
視聴者が最後まで見たくなるように、冒頭1文で興味を引き、事実確認できる内容だけを書いてください。
必ずJSONだけを返してください。形式:
{{
 "title": "タイトル（40字以内）",
 "description": "概要欄テキスト",
 "narration": "読み上げ用の日本語ナレーション。{low}〜{high}文字。絵文字・記号・括弧書きは使わない",
 "video_prompt": "English visual prompt describing one coherent cinematic scene, no text, no logos, safe for general audiences"
}}
'''


def generate_script(settings: dict) -> dict:
    # Models are tried in the order given in settings.yaml. A model that is
    # unavailable to this API key (400/403/404) is skipped; a quota error (429)
    # stops the run. Never link a billing account to the Google project.
    models = settings.get("gemini_models") or []
    if not models:
        raise RuntimeError("settings.yaml: gemini_models is empty.")

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = _build_prompt(settings)
    config = types.GenerateContentConfig(
        temperature=0.8,
        response_mime_type="application/json",
        max_output_tokens=1200,
    )

    response, last_error = None, None
    for model in models:
        try:
            response = client.models.generate_content(
                model=model, contents=prompt, config=config
            )
            print(f"Gemini model used: {model}")
            break
        except errors.ClientError as exc:
            if exc.code == 429:
                raise FreeQuotaExhausted(
                    f"Gemini free quota exhausted on {model}; stopping."
                ) from exc
            if exc.code in (400, 403, 404):
                print(f"Gemini model {model} unavailable ({exc.code}); trying next.")
                last_error = exc
                continue
            raise
    if response is None:
        raise RuntimeError(
            f"No Gemini model in gemini_models was usable. Last error: {last_error}. "
            "Run scripts/check_gemini.py to see which models this key can use."
        )

    data = _extract_json(response.text or "")
    for key in ("title", "description", "narration", "video_prompt"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"Missing script field: {key}")
    return data
