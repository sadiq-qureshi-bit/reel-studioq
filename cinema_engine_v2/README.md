# Cinema Engine v2

A separately authored animation system, independent of the repository's earlier renderer and independent of HeyGen.

The visual target is the uploaded vertical reference: dark navy/violet rooms, white round-headed stick figure acting, a separate long-limbed shadow creature, phone lock-screen and chat close-ups, corridor/door shots, bold uppercase captions and original suspense sound design.

Render on GitHub: open Actions, select Cinema Studio v2 — Reference Match, then Run workflow. The finished MP4 is uploaded as a workflow artifact. Changes under this folder also start a render automatically.

Local run: install FFmpeg, then install cinema_engine_v2/requirements.txt and run python cinema_engine_v2/engine.py --project cinema_engine_v2/stories/night-03.json --output dist/Night_3_The_Other_Side.mp4.

Customize the narration, shot timings, captions, actions and audio cue positions in the story JSON. The style JSON documents the target visual rules.

This is procedural 2D animation, not a video-generation model. It renders original character motion, scene composition, animated text, phone interfaces, narration and sound design frame by frame.
