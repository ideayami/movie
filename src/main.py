import os
import sys
from datetime import datetime, timezone

from src.ai.gemini import generate_script
from src.generators.huggingface_cogvideo import generate_video
from src.video.pipeline import create_short
from src.youtube.uploader import upload_video
from src.utils.config import load_settings
from src.utils.history import load_history, save_history


def main():
    settings = load_settings()
    history = load_history()

    # One upload per UTC day (the 09:00 JST cron runs at 00:00 UTC).
    # Set FORCE_RUN=true (workflow_dispatch "force" input) to test again the same day.
    day_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    force = os.getenv("FORCE_RUN", "").lower() in {"1", "true", "yes"}
    if not force and any(item.get("day") == day_key for item in history["posted"]):
        print(f"Already posted for UTC day {day_key}; stopping. (FORCE_RUN=true overrides)")
        return

    for name in ("GEMINI_API_KEY", "YOUTUBE_CLIENT_ID",
                 "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"):
        if not os.getenv(name):
            raise RuntimeError(f"{name} is not configured.")

    print("[1/5] Generating script with a free-tier Gemini model...")
    script = generate_script(settings)

    print("[2/5] Requesting one video from Hugging Face ZeroGPU...")
    source_video = generate_video(script["video_prompt"], settings)

    print("[3/5] Creating narrated vertical Short...")
    output = create_short(source_video, script, settings)

    print("[4/5] Uploading to YouTube...")
    video_id = upload_video(output, script, settings)

    print("[5/5] Saving history...")
    history["posted"].append({
        "day": day_key,
        "video_id": video_id,
        "title": script["title"],
    })
    save_history(history)
    print(f"Completed: https://www.youtube.com/watch?v={video_id}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
