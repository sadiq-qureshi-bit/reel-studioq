import argparse, asyncio, json, math, os, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import edge_tts

W, H = 720, 1280
FPS = 24
BG = (5, 10, 18)

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"
    ]
    for p in candidates:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def centered(draw, y, text, fnt, fill, stroke=2):
    box = draw.textbbox((0,0), text, font=fnt, stroke_width=stroke)
    x = (W - (box[2]-box[0]))//2
    draw.text((x,y), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=(0,0,0,230))

def glow_layer(color, radius=55):
    layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer)
    d.ellipse((W//2-130, H//2-230, W//2+130, H//2+230), fill=(*color,65))
    return layer.filter(ImageFilter.GaussianBlur(radius))

def stick(draw, x, y, scale=1.0, color=(232,240,246), pose="stand", phase=0):
    r=int(35*scale); lw=max(5,int(11*scale))
    bob=math.sin(phase*2.0)*7*scale
    head_y=y-150*scale+bob
    draw.ellipse((x-r,head_y-r,x+r,head_y+r),fill=color)
    neck=(x,y-112*scale+bob); hip=(x,y-18*scale+bob)
    draw.line((neck,hip),fill=color,width=lw)
    if pose=="run":
        draw.line((hip,(x-45*scale,y+42*scale)),fill=color,width=lw)
        draw.line((hip,(x+48*scale,y+22*scale)),fill=color,width=lw)
        draw.line((neck,(x-50*scale,y-55*scale)),fill=color,width=lw)
        draw.line((neck,(x+55*scale,y-85*scale)),fill=color,width=lw)
    elif pose=="reach":
        draw.line((hip,(x-28*scale,y+80*scale)),fill=color,width=lw)
        draw.line((hip,(x+32*scale,y+80*scale)),fill=color,width=lw)
        draw.line((neck,(x-65*scale,y-20*scale)),fill=color,width=lw)
        draw.line((neck,(x+72*scale,y-140*scale)),fill=color,width=lw)
    else:
        draw.line((hip,(x-35*scale,y+85*scale)),fill=color,width=lw)
        draw.line((hip,(x+35*scale,y+85*scale)),fill=color,width=lw)
        draw.line((neck,(x-55*scale,y-35*scale)),fill=color,width=lw)
        draw.line((neck,(x+55*scale,y-35*scale)),fill=color,width=lw)

def background(scene, t):
    im=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(im)
    loc=scene["location"]
    # subtle floor and architectural lines
    if loc in ("bedroom","hallway","door","window"):
        for i in range(8):
            yy=760+i*65
            d.line((0,yy,W,yy),fill=(11+i,22+i,32+i),width=2)
        d.rectangle((65,150,655,1020),outline=(18,39,52),width=5)
        if loc in ("hallway","door"):
            d.rectangle((215,120,505,960),fill=(8,17,27),outline=(30,58,72),width=5)
            d.ellipse((475,525,495,545),fill=(86,171,177))
        if loc=="window":
            d.rectangle((115,170,605,650),fill=(4,13,24),outline=(34,70,83),width=8)
            for x in (270,440): d.line((x,175,x,645),fill=(28,55,69),width=5)
            d.line((120,410,600,410),fill=(28,55,69),width=5)
    if loc=="phone":
        d.rounded_rectangle((165,170,555,1040),radius=48,fill=(2,5,10),outline=(75,115,126),width=8)
        d.rounded_rectangle((185,210,535,1000),radius=25,fill=(8,20,29))
        d.rounded_rectangle((300,225,420,240),radius=8,fill=(40,62,70))
    return im

def draw_phone(draw, scene, t):
    loc=scene["location"]
    if loc=="phone":
        draw.text((225,300),"ELI'S PHONE",font=font(22,True),fill=(115,207,211))
        draw.text((225,365),"UNKNOWN",font=font(28,True),fill=(230,240,245))
        draw.rounded_rectangle((215,430,505,590),radius=20,fill=(18,47,58))
        draw.text((240,455),"Do not open",font=font(26,True),fill=(240,245,247))
        draw.text((240,500),"the door.",font=font(26,True),fill=(240,245,247))
        draw.text((225,700),"●  RECORDING",font=font(23,True),fill=(255,90,90))
        for i in range(25):
            x=225+i*11; h=10+int(24*abs(math.sin(i*1.7+t*3)))
            draw.line((x,790-h,x,790+h),fill=(74,201,194),width=4)
    else:
        draw.rounded_rectangle((520,820,625,1010),radius=18,fill=(3,8,14),outline=(65,105,116),width=4)
        draw.text((536,850),"3:07",font=font(23,True),fill=(225,245,245))
        draw.text((538,900),"●",font=font(25,True),fill=(90,210,198))

def frame(story, sec):
    scene=next((s for s in story["scenes"] if s["start"]<=sec<s["end"]),story["scenes"][-1])
    local=sec-scene["start"]; progress=local/max(.1,scene["end"]-scene["start"])
    im=background(scene,sec).convert("RGBA")
    tint=(20,95,112) if scene["light"]=="phone" else (12,45,70)
    if scene["light"]!="none":
        im=Image.alpha_composite(im,glow_layer(tint,65))
    d=ImageDraw.Draw(im)
    # subtle drifting particles
    for i in range(32):
        x=int((i*83+sec*13)%W); y=int((i*151+sec*27)%H)
        d.ellipse((x,y,x+2,y+2),fill=(70,125,137,95))
    if scene["location"]=="black":
        pass
    else:
        cx=350+int(math.sin(sec*.7)*12)
        pose="reach" if scene["action"] in ("reach","turn") else ("run" if scene["action"]=="wake" else "stand")
        stick(d,cx,850,1.15,(229,238,241),pose,sec)
        # shadow double emerges separately, with luminous eyes
        shadow_x=510-int(progress*75) if scene["action"] in ("tap","turn","reflection") else 575
        if scene["action"] in ("camera","reflection","turn","tap"):
            stick(d,shadow_x,850,.98,(20,34,45),"stand",sec+1)
            ey=850-150*.98
            d.ellipse((shadow_x-18,ey-4,shadow_x-6,ey+5),fill=(88,238,220))
            d.ellipse((shadow_x+7,ey-4,shadow_x+19,ey+5),fill=(88,238,220))
        draw_phone(d,scene,sec)
    # cinematic top HUD
    d.rounded_rectangle((34,38,205,82),radius=18,fill=(8,22,31,220),outline=(54,116,126,180),width=2)
    d.text((52,49),"ELI  /  03:07",font=font(17,True),fill=(135,220,216))
    # captions with highlighted accent
    caption=scene["caption"]
    centered(d,1060,caption,font(30,True),(240,246,248),3)
    # bottom progress indicator
    d.rounded_rectangle((45,1198,675,1205),radius=4,fill=(30,53,62))
    d.rounded_rectangle((45,1198,45+int(630*sec/story["duration_seconds"]),1205),radius=4,fill=(69,207,198))
    if scene["location"]=="black":
        centered(d,540,"NIGHT 3",font(72,True),(235,248,249),5)
        centered(d,640,"THE OTHER ELI",font(25,True),(94,205,198),2)
    return im.convert("RGB")

async def make_voice(text, voice, rate, pitch, out):
    communicate=edge_tts.Communicate(text,voice,rate=rate,pitch=pitch)
    await communicate.save(str(out))

def make_ambience(path, duration):
    sr=24000; n=int(sr*duration); t=np.arange(n)/sr
    # Low cinematic drone + slow pulsing high texture, softly mixed under narration
    drone=.055*np.sin(2*np.pi*48*t)+.022*np.sin(2*np.pi*73*t)
    pulse=(.5+.5*np.sin(2*np.pi*.11*t))
    shimmer=.008*np.sin(2*np.pi*(180+12*np.sin(2*np.pi*.07*t))*t)
    data=np.clip((drone+shimmer)*pulse,-.9,.9)
    pcm=(data*32767).astype(np.int16)
    with wave.open(str(path),"wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm.tobytes())

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--story",default="story/night-03.json")
    ap.add_argument("--output",default="output/night-03.mp4")
    args=ap.parse_args()
    story=json.loads(Path(args.story).read_text(encoding="utf-8"))
    duration=int(story["duration_seconds"]); fps=int(story.get("fps",FPS))
    output=Path(args.output); output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); voice=td/"voice.mp3"; ambience=td/"ambience.wav"; mixed=td/"mix.m4a"
        v=story.get("voice",{})
        asyncio.run(make_voice(story["narration"],v.get("name","en-US-GuyNeural"),v.get("rate","-8%"),v.get("pitch","-4Hz"),voice))
        make_ambience(ambience,duration)
        subprocess.run(["ffmpeg","-y","-i",str(voice),"-i",str(ambience),"-filter_complex","[0:a]volume=1.0[v];[1:a]volume=0.34[a];[v][a]amix=inputs=2:duration=longest:dropout_transition=2,alimiter=limit=0.95[out]","-map","[out]","-c:a","aac","-b:a","160k",str(mixed)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(fps),"-i","-","-i",str(mixed),"-c:v","libx264","-preset","ultrafast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",str(output)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        total=duration*fps
        for i in range(total):
            sec=i/fps
            proc.stdin.write(frame(story,sec).tobytes())
            if i%240==0: print(f"Rendered {i}/{total} frames",flush=True)
        proc.stdin.close()
        code=proc.wait()
        if code: raise RuntimeError(f"FFmpeg exited with {code}")
    print(f"Created {output} ({output.stat().st_size} bytes)")

if __name__=="__main__": main()
