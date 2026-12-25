# Floor 14 — independent animation engine

This renderer was rebuilt after frame-by-frame inspection of the user's reference upload.

## Visual direction
- Vertical 9:16 composition, 576x1024 source rendered at 30 fps and delivered at 1080x1920.
- Slim ivory stick figure with charcoal outline, circular expressive face, bent limbs, amber rim accent, small backpack and red wrist detail.
- Illustrated bedroom, emergency phone alert, high-rise exterior, overhead street, tiled bathroom, living room, power blackout and flashlight-lit hallway.
- Top-left day/time/floor HUD; white uppercase captions with lime active-word emphasis; red rule banners and underline.
- Vignette/spotlight, short fades, scene flicker and a glitch-style title card.
- Original synthesized suspense drone, alert, siren, elevator chime, water, scrape, thud, power-down, footsteps, knocks and latch sounds, mixed under synthesized narration.

## Render
GitHub Actions runs automatically when this folder changes. The active story is:
`cinema_engine_v2/stories/floor-14.json`

The MP4 artifact is named `floor-14-the-second-visitor`.

Local run:
```bash
python -m pip install -r cinema_engine_v2/requirements.txt
python cinema_engine_v2/engine.py --project cinema_engine_v2/stories/floor-14.json --output dist/Floor_14_The_Second_Visitor.mp4
```

This is original procedural 2D animation, not a generative video model. It recreates the reference's visual language and edit grammar while using a new story, original character art, narration and sound design.
