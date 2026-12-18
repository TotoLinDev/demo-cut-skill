# Edit commands · 从剪辑点到成片

Run from the skill directory with Python 3, FFmpeg and ffprobe on PATH. Substitute your own local media. Use short clips for analysis. No cloud service is required.

## 1 · Find audio cues

The cue finder adapts SplitLah’s original four-band onset detector. It reads the first audio track into memory and prints up to three nearby attacks per target. It leaves the source untouched.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy scipy
.venv/bin/python cues.py master.mp4 23 35 81.96 84.56 94.82 --fps 25 --radius 0.43
```

用原片实测，23 秒附近最强的候选是 22.76 秒，原剪辑选了 22.96 秒。两者相差 5 帧。优先保证点击动作完整。81.96 秒对应第 2049 帧，84.56 秒对应第 2114 帧，从零开始计数。混音里的旁白也会触发检测，有独立音乐轨时优先用它。

## 2 · Encode a silent insert

The original renderer piped RGB frames to FFmpeg using these settings. This shell equivalent expects 50 consecutive raw RGB24 frames in insert.rgb for a two-second patch. It produces the insert only.

```sh
ffmpeg -n -f rawvideo -pixel_format rgb24 -video_size 1920x1080 -framerate 25 -i insert.rgb -an -c:v libx264 -preset fast -crf 15 -pix_fmt yuv420p transition.mp4
```

## 3 · Reuse a locked mix and inspect

These are reusable shell examples. Start with a full-length silent picture edit and an equal-length AAC master starting at the same time. Burned-in captions must already be in the picture. This mapping excludes separate subtitles and cover art.

```sh
ffmpeg -n -i picture.mp4 -i master.mp4 -map 0:v:0 -map 1:a:0 -c copy -movflags +faststart review.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration review.mp4
ffmpeg -n -i review.mp4 -vf "select='eq(n,2349)+eq(n,2350)+eq(n,2399)+eq(n,2400)',scale=640:-2,tile=2x2" -frames:v 1 boundaries.jpg
```

The frame numbers above are specific to the 94–96 s patch at 25 fps. For another interval [a,b), use the frame before a, the first frame at a, the last before b and the first at b. Check that audio and picture still end together.
