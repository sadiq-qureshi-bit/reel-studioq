# Reel Studio Q

A GitHub Actions-powered vertical horror animation renderer. No HeyGen dependency.

## How it works
1. Edit `story/night-03.json` to change the story, scenes, narration, and captions.
2. Open **Actions → Render Horror Short → Run workflow**.
3. Download the generated MP4 from the workflow run's **Artifacts** section.

The workflow uses Python, Pillow, Edge TTS, and FFmpeg. It creates a vertical 1080×1920 H.264 video with animated characters, scene lighting, captions, narration, and a procedural suspense bed.

## Local run
```bash
pip install -r requirements.txt
python renderer/render.py --story story/night-03.json --output output/night-03.mp4
```

The GitHub Actions workflow is the intended free rendering path. GitHub-hosted runner availability and execution limits apply.
