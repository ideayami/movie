# Implementation notes

## Current video Space
- Space ID: `kaidjuric/cogvideox-5b-text-to-video`
- API: `/generate`
- Arguments documented by the Space maintainer: `prompt`, `num_inference_steps`, `num_frames`, `guidance_scale`, `negative_prompt`, `seed`
- Result expected: local MP4 path
- Free visitor quota: approximately 5 minutes/day; one clip is reported to take 90–150 seconds, excluding cold start and queue wait.

## Important limitation
The selected video is approximately six seconds and landscape (720x480). The editor creates a vertical Short by placing the source over a blurred portrait background and looping it under the narration. This is a functional MVP, not a cinematic 24-second multi-shot film.

## Future improvements
- Test a second public ZeroGPU Space only after confirming its current status and API.
- Generate a storyboard and multiple short clips only if the daily GPU quota allows.
- Add a review gate before changing privacy status from private.
- Add a notification step when the workflow is blocked by free quota.
