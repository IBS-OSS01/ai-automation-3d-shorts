# AI and Automation: daily 3D Shorts with Nexo the robot

Makes three real-3D YouTube Shorts a day for the AI and Automation channel and uploads it.
Same idea as Little Trunk Tales, but rendered in **Blender** (free) instead of 2D drawings.

| Step | Tool |
|---|---|
| Script | Google Gemini API (free key), Pollinations text as backup |
| Voice | Microsoft Edge voices (edge-tts), `en-US-AndrewNeural` |
| 3D scene | Blender 5 as a Python package (`bpy`), Cycles renderer on the CPU |
| Captions, music, mix | pycairo + FFmpeg, music is generated in code (no copyright issues) |
| Upload | YouTube Data API, not made for kids, marked as AI-generated |
| Schedule | 3 Shorts a day, public at 8 AM, 1 PM and 5 PM US Eastern (each run starts about 3 hours early) |

What is in each video: Nexo (a glossy 3D robot) flies in, waves, reads a hook, then explains 3 points
while 3D glass cards flip in above him, his LED mouth moves with the voice, and the camera slowly
pushes in. Ends with a 3D Subscribe button. Word-by-word captions sit at the bottom.

Files:
- `agent/scene3d.py`: the Blender scene (robot, neon studio, cards, camera) and per-frame animation
- `make_short.py`: voice, timeline, Blender render, captions and final MP4
- `agent/writer.py`: Gemini script writer (accuracy rules are in the prompt)
- `daily.py`: the daily run (write, render, upload, remember in history.json)
- `config.json`: formats, topics, voice, render quality, upload settings

Run locally (Python 3.13 + FFmpeg):

    pip install -r requirements.txt
    python make_short.py samples/ai_automations.json output/test.mp4

Render time: about 3 to 6 seconds per frame on a 4 core CPU at 720 px, so a 30 second Short takes
roughly 35 to 70 minutes. Lower `render.res` or `render.samples` in config.json to go faster.
