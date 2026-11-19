import os
import time
from pathlib import Path

from gradio_client import Client

QUOTA_HINTS = ("quota", "gpu", "402", "429", "exceeded", "no gpu")


def _as_path(result):
    """Normalise the various shapes gradio_client may return for a video."""
    if isinstance(result, (tuple, list)):
        for item in result:
            found = _as_path(item)
            if found:
                return found
        return None
    if isinstance(result, dict):
        for key in ("video", "path", "name", "value"):
            if key in result:
                found = _as_path(result[key])
                if found:
                    return found
        return None
    if isinstance(result, str) and result:
        return result
    return None


def generate_video(prompt: str, settings: dict) -> Path:
    space_id = settings["hf_space_id"]
    token = os.getenv("HF_TOKEN") or None

    # One call only. Never fall back to a paid endpoint.
    try:
        client = Client(space_id, token=token, httpx_kwargs={"timeout": 900})
        result = client.predict(
            prompt=prompt,
            num_inference_steps=int(settings.get("hf_num_inference_steps", 30)),
            num_frames=int(settings.get("hf_num_frames", 49)),
            guidance_scale=float(settings.get("hf_guidance_scale", 6.0)),
            negative_prompt="low quality, blurry, text, watermark, logo, distorted",
            seed=int(time.time()) % 2_000_000_000,
            api_name="/generate",
        )
    except Exception as exc:  # noqa: BLE001 - re-raised with a clearer message
        text = str(exc).lower()
        if any(hint in text for hint in QUOTA_HINTS):
            raise RuntimeError(
                "Hugging Face ZeroGPU free quota appears to be exhausted "
                f"(stopping, no paid fallback): {exc}"
            ) from exc
        raise

    video = _as_path(result)
    if not video:
        raise RuntimeError(f"Space returned no video path: {result!r}")
    path = Path(video)
    if not path.exists():
        raise RuntimeError(f"Generated video file not found: {path}")
    if path.stat().st_size < 10_000:
        raise RuntimeError("Generated video is unexpectedly small.")
    return path
