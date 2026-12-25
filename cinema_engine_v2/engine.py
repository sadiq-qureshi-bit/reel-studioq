import argparse
import asyncio
import json
import math
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import edge_tts

# Independent frame-by-frame 2D animation engine. No avatar-video platform.
WIDTH, HEIGHT, FPS = 576, 1024, 24
WHITE=(244,246,249); CYAN=(42,213,238); YELLOW=(255,220,65); RED=(255,63,74)
FONT_REG="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_COND="/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
_FONT_CACHE={}; _BG_CACHE={}

def font(size,bold=True,condensed=False):
    key=(size,bold,condensed)
    if key not in _FONT_CACHE:
        p=FONT_COND if condensed else (FONT_BOLD if bold else FONT_REG)
        if not os.path.exists(p): p=FONT_BOLD if os.path.exists(FONT_BOLD) else FONT_REG
        _FONT_CACHE[key]=ImageFont.truetype(p,size)
    return _FONT_CACHE[key]

def smooth(x):
    x=max(0.0,min(1.0,x))
    return x*x*(3-2*x)

def ease_out(x):
    x=max(0.0,min(1.0,x))
    return 1-(1-x)**3

def bg(kind):
    if kind in _BG_CACHE: return _BG_CACHE[kind].copy()
    top=np.array([7,9,24],dtype=np.float32); bottom=np.array([20,18,43],dtype=np.float32)
    if kind in ("forest","creature"):
        top=np.array([3,11,13],dtype=np.float32); bottom=np.array([8,27,29],dtype=np.float32)
    if kind in ("door","knock"):
        top=np.array([10,9,26],dtype=np.float32); bottom=np.array([32,21,38],dtype=np.float32)
    y=np.linspace(0,1,HEIGHT,dtype=np.float32)[:,None,None]
    arr=np.repeat(top[None,None,:]*(1-y)+bottom[None,None,:]*y,WIDTH,axis=1)
    yy,xx=np.mgrid[0:HEIGHT,0:WIDTH]
    glow=np.exp(-(((xx-WIDTH*.5)/(WIDTH*.52))**2+((yy-HEIGHT*.68)/(HEIGHT*.52))**2)*2.2)
    arr+=glow[:,:,None]*np.array([7,9,16],dtype=np.float32)
    vignette=np.clip(1-(((xx-WIDTH/2)/(WIDTH*.8))**2+((yy-HEIGHT/2)/(HEIGHT*.85))**2)*.48,.4,1)
    arr*=vignette[:,:,None]
    _BG_CACHE[kind]=Image.fromarray(np.uint8(np.clip(arr,0,255)),"RGB")
    return _BG_CACHE[kind].copy()

def stroke(draw,pts,color,width):
    pts=[(int(x),int(y)) for x,y in pts]; w=max(1,int(width))
    draw.line(pts,fill=color,width=w,joint="curve")
    r=max(1,int(w/2))
    for x,y in (pts[0],pts[-1]): draw.ellipse((x-r,y-r,x+r,y+r),fill=color)

def human(draw,x,foot,t,action="walk",scale=1.0,color=WHITE):
    # Eli: consistent round-headed protagonist, readable face and dark teal hoodie.
    s=scale; moving=action in ("walk","run")
    stride=(38 if action=="run" else 25)*s
    phase=math.sin(t*6.4); bob=(math.sin(t*6.4+.4)*4*s if moving else math.sin(t*2.1)*1.7*s)
    hx=x+math.sin(t*1.2)*2*s; hy=foot-187*s+bob; r=21*s
    ink=(8,13,25,255); hoodie=(20,53,67,255); seam=(83,139,153,255)
    # hoodie torso with shoulder shape and hem
    draw.rounded_rectangle((hx-22*s,foot-151*s+bob,hx+22*s,foot-72*s+bob),
        radius=int(12*s),fill=hoodie,outline=color,width=max(2,int(3*s)))
    draw.arc((hx-14*s,foot-160*s+bob,hx+14*s,foot-128*s+bob),180,360,fill=seam,width=max(2,int(2*s)))
    draw.line((hx,foot-137*s+bob,hx,foot-83*s+bob),fill=seam,width=max(1,int(2*s)))
    # neck and clearly defined face
    draw.rectangle((hx-6*s,hy+15*s,hx+6*s,foot-148*s+bob),fill=(222,226,231,255))
    draw.ellipse((hx-r,hy-r,hx+r,hy+r),fill=(245,247,250,255),outline=(186,197,208,255),width=max(1,int(2*s)))
    eye_y=hy-2*s
    draw.ellipse((hx-9*s,eye_y-2*s,hx-5*s,eye_y+3*s),fill=ink)
    draw.ellipse((hx+5*s,eye_y-2*s,hx+9*s,eye_y+3*s),fill=ink)
    draw.arc((hx-8*s,hy+3*s,hx+8*s,hy+13*s),10,170,fill=(65,75,88,255),width=max(1,int(2*s)))
    draw.arc((hx-12*s,hy-12*s,hx-2*s,hy-5*s),190,330,fill=(65,75,88,255),width=max(1,int(2*s)))
    draw.arc((hx+2*s,hy-12*s,hx+12*s,hy-5*s),210,350,fill=(65,75,88,255),width=max(1,int(2*s)))
    sh=(hx,foot-143*s+bob); hip=(hx,foot-75*s+bob)
    # articulated limbs with joint dots and consistent rounded strokes
    if moving:
        legs=[(hx-stride*phase,foot-37*s),(hx-stride*1.35*phase,foot)]
        legs2=[(hx+stride*phase,foot-35*s),(hx+stride*1.35*phase,foot)]
        stroke(draw,[hip,legs[0],legs[1]],color,9*s); stroke(draw,[hip,legs2[0],legs2[1]],color,9*s)
        a=(hx-28*s,foot-116*s+phase*9*s); b=(hx+29*s,foot-112*s-phase*9*s)
        stroke(draw,[sh,a,(a[0]-12*s,a[1]+24*s)],color,8*s)
        stroke(draw,[sh,b,(b[0]+12*s,b[1]+24*s)],color,8*s)
    elif action=="shush":
        stroke(draw,[hip,(hx-20*s,foot-35*s),(hx-23*s,foot)],color,9*s)
        stroke(draw,[hip,(hx+21*s,foot-35*s),(hx+25*s,foot)],color,9*s)
        stroke(draw,[sh,(hx-39*s,foot-112*s)],color,8*s)
        stroke(draw,[sh,(hx+24*s,foot-119*s),(hx+5*s,foot-168*s)],color,8*s)
    elif action in ("reach","knock"):
        stroke(draw,[hip,(hx-20*s,foot-35*s),(hx-24*s,foot)],color,9*s)
        stroke(draw,[hip,(hx+21*s,foot-35*s),(hx+25*s,foot)],color,9*s)
        reach=(hx+69*s,foot-164*s+math.sin(t*3)*7*s)
        stroke(draw,[sh,(hx+43*s,foot-130*s),reach],color,8*s)
        stroke(draw,[sh,(hx-43*s,foot-112*s)],color,8*s)
    elif action=="listen":
        stroke(draw,[hip,(hx-20*s,foot-35*s),(hx-24*s,foot)],color,9*s)
        stroke(draw,[hip,(hx+20*s,foot-35*s),(hx+24*s,foot)],color,9*s)
        stroke(draw,[sh,(hx-45*s,foot-114*s),(hx-40*s,foot-88*s)],color,8*s)
        stroke(draw,[sh,(hx+27*s,foot-122*s),(hx+8*s,foot-169*s)],color,8*s)
    else:
        stroke(draw,[hip,(hx-20*s,foot-35*s),(hx-24*s,foot)],color,9*s)
        stroke(draw,[hip,(hx+20*s,foot-35*s),(hx+24*s,foot)],color,9*s)
        stroke(draw,[sh,(hx-43*s,foot-111*s)],color,8*s)
        stroke(draw,[sh,(hx+43*s,foot-111*s)],color,8*s)
    # subtle elbow and knee joints make poses read as articulated animation
    for px,py in [(hx,foot-143*s+bob),(hx,foot-75*s+bob)]:
        draw.ellipse((px-4*s,py-4*s,px+4*s,py+4*s),fill=color)

def creature(draw,x,foot,t,scale=1.0):
    # The double is deliberately taller, narrower and asymmetrical than Eli.
    s=scale; sway=math.sin(t*1.05)*11*s; lean=math.sin(t*.7)*5*s
    head=(x+sway,foot-232*s); ink=(1,5,9,255)
    draw.ellipse((head[0]-23*s,head[1]-39*s,head[0]+24*s,head[1]+30*s),fill=ink)
    # uneven shoulders and a narrow, elongated torso
    sh=(x+sway,foot-188*s); hip=(x-lean,foot-78*s)
    stroke(draw,[sh,(x-8*s,foot-137*s),hip],ink,17*s)
    stroke(draw,[sh,(x-47*s+sway,foot-151*s),(x-91*s,foot-112*s),(x-104*s,foot-73*s)],ink,12*s)
    stroke(draw,[sh,(x+42*s+sway,foot-151*s),(x+77*s,foot-184*s),(x+91*s,foot-205*s)],ink,12*s)
    stroke(draw,[hip,(x-35*s,foot-35*s),(x-72*s,foot)],ink,14*s)
    stroke(draw,[hip,(x+28*s,foot-39*s),(x+59*s,foot)],ink,14*s)
    # unmistakable pale-green eyes, tiny nose slit and a changing black mouth
    ey=head[1]-5*s; glow=(117,255,186,255)
    for ex in (head[0]-10*s,head[0]+9*s):
        draw.ellipse((ex-5*s,ey-5*s,ex+5*s,ey+5*s),fill=glow)
        draw.ellipse((ex-2*s,ey-3*s,ex+2*s,ey+3*s),fill=(225,255,239,255))
    draw.line((head[0],head[1]+3*s,head[0]-2*s,head[1]+13*s),fill=(29,76,64,255),width=max(1,int(2*s)))
    mouth_y=head[1]+18*s+math.sin(t*1.6)*1.5*s
    draw.arc((head[0]-7*s,mouth_y-2*s,head[0]+8*s,mouth_y+9*s),5,175,fill=(71,111,91,255),width=max(1,int(2*s)))

def roundbox(draw,box,radius,fill,outline=None,width=1):
    draw.rounded_rectangle(tuple(int(v) for v in box),radius=int(radius),fill=fill,outline=outline,width=width)

def phone(im,t,mode="lock"):
    ph=Image.new("RGBA",(360,760),(0,0,0,0)); p=ImageDraw.Draw(ph)
    roundbox(p,(15,10,345,750),48,(2,7,12,255),(65,91,104,255),5)
    roundbox(p,(28,24,332,738),38,(8,39,45,255),(20,49,55,255),2)
    roundbox(p,(125,29,230,42),8,(0,5,8,255))
    p.text((58,65),"Monday, October 19",font=font(14,False),fill=(225,235,235))
    p.text((58,98),"3:12",font=font(61),fill=WHITE)
    p.text((59,169),"AT&T  •  LTE",font=font(12),fill=(165,188,188))
    if mode=="lock":
        roundbox(p,(48,220,312,294),15,(42,78,73,245))
        roundbox(p,(60,234,88,262),8,(40,205,112,255))
        p.text((99,231),"Mike 48",font=font(13),fill=WHITE)
        p.text((99,253),"Are you awake?",font=font(14,False),fill=WHITE)
        p.text((60,672),"Swipe up to open",font=font(13,False),fill=(165,187,190))
    else:
        p.text((55,210),"Mike 48",font=font(16),fill=(225,239,238))
        p.line((45,242,315,242),fill=(45,77,83),width=2)
        messages=[("Are you awake?",0),("Don't open your door.",0),("Someone's been standing",0),("outside it for an hour.",0),("There's no one here.",1),("Yes there is.",0),("He's not standing anymore.",0),("He's crouching.",0),("Right below your peephole.",0)]
        y=262
        for txt,mine in messages:
            f=font(13,False); tw=p.textbbox((0,0),txt,font=f)[2]
            x=310-tw-22 if mine else 48; bw=min(255,tw+26)
            roundbox(p,(x,y,x+bw,y+42),13,(18,107,194,255) if mine else (44,48,57,255))
            p.text((x+12,y+11),txt,font=f,fill=WHITE); y+=51
        roundbox(p,(47,700,314,732),14,(32,43,48,255))
        p.text((60,708),"iMessage",font=font(12,False),fill=(159,174,180))
    ph=ph.rotate(4 if mode=="lock" else -5,resample=Image.Resampling.BICUBIC,expand=True)
    im.alpha_composite(ph,(100 if mode=="lock" else 180,120))

def door(draw,t,close=False,knock=False):
    x1,x2=(150,430) if close else (190,390); y1,y2=(115,850) if close else (160,810)
    shade=(55,36,41) if knock else (54,44,51)
    roundbox(draw,(x1,y1,x2,y2),6,shade,(91,65,66),5)
    draw.rectangle((x1+20,y1+20,x2-20,y1+250),outline=(98,75,77),width=3)
    draw.rectangle((x1+20,y1+290,x2-20,y2-30),outline=(98,75,77),width=3)
    draw.ellipse((x2-42,y1+360,x2-20,y1+382),fill=(220,184,105))
    draw.ellipse((x1+18,y1+80,x1+27,y1+89),fill=(8,10,18))
    draw.polygon([(x1-80,y2),(x2+60,y2),(WIDTH,y2+100),(0,y2+100)],fill=(49,39,53))
    if knock:
        pulse=.5+.5*math.sin(t*15)
        for j in range(3):
            r=18+j*14+int(pulse*4)
            draw.arc((x2-58-r,y1+350-r,x2-58+r,y1+350+r),200,330,fill=(255,90,78),width=3)

def hallway(draw,t):
    draw.polygon([(0,590),(WIDTH,590),(WIDTH,HEIGHT),(0,HEIGHT)],fill=(17,16,36))
    draw.polygon([(0,0),(WIDTH,0),(450,580),(120,580)],fill=(13,14,33))
    draw.polygon([(0,590),(120,580),(205,HEIGHT),(0,HEIGHT)],fill=(24,19,43))
    draw.polygon([(WIDTH,590),(450,580),(375,HEIGHT),(WIDTH,HEIGHT)],fill=(26,20,45))
    for j in range(7):
        y=620+j*58; spread=145+j*31
        draw.line((WIDTH//2-spread,y,WIDTH//2+spread,y),fill=(35,30,57),width=2)
    draw.rectangle((24,190,93,560),fill=(20,22,49),outline=(43,42,78),width=4)
    door(draw,t)

def caption(draw,text,accent,local,red=False,y=790):
    if not text: return
    words=text.upper().split()
    # A compact, translucent subtitle plate keeps text clear without covering faces.
    max_width=WIDTH-64; gap=10
    f=font(32,True,True)
    measured=[draw.textbbox((0,0),w,font=f,stroke_width=1)[2] for w in words]
    rows=[]; row=[]; rw=0
    for word,w in zip(words,measured):
        if row and rw+w+gap>max_width:
            rows.append(row); row=[]; rw=0
        row.append((word,w)); rw+=w+gap
    if row: rows.append(row)
    # Highlight sweeps through the sentence as the shot progresses.
    active=min(len(words)-1,max(0,int((local/.95)%max(1,len(words)))))
    flat_index=0; line_h=43; plate_h=len(rows)*line_h+24
    top=int(y-plate_h/2)
    panel=Image.new("RGBA",(WIDTH,HEIGHT),(0,0,0,0)); pd=ImageDraw.Draw(panel)
    roundbox(pd,(22,top,WIDTH-22,top+plate_h),16,(3,8,19,190),(62,93,119,155),2)
    draw._image.alpha_composite(panel) if hasattr(draw,"_image") else None
    # draw plate directly on the existing RGBA draw surface
    draw.rounded_rectangle((22,top,WIDTH-22,top+plate_h),radius=16,fill=(3,8,19,190),outline=(62,93,119,155),width=2)
    for ridx,items in enumerate(rows):
        linew=sum(w for _,w in items)+gap*(len(items)-1)
        x=(WIDTH-linew)//2
        for word,w in items:
            is_active=(flat_index==active)
            col=RED if red else (CYAN if is_active else (YELLOW if word in set((accent or "").upper().split()) else WHITE))
            yy=top+12+ridx*line_h
            if is_active:
                draw.rounded_rectangle((x-5,yy-2,x+w+5,yy+37),radius=7,fill=(15,62,79,220))
            draw.text((x,yy),word,font=f,fill=col,stroke_width=2,stroke_fill=(0,0,0,255))
            x+=w+gap; flat_index+=1

def grain(im,sec):
    arr=np.asarray(im).astype(np.int16)
    rng=np.random.default_rng(int(sec*FPS)+7)
    arr=np.clip(arr+rng.normal(0,1.7,(HEIGHT,WIDTH,1)),0,255).astype(np.uint8)
    return Image.fromarray(arr,"RGB")

def frame(project,sec):
    scenes=project["scenes"]
    sc=next((s for s in scenes if s["start"]<=sec<s["end"]),scenes[-1])
    local=sec-sc["start"]; span=max(.01,sc["end"]-sc["start"]); progress=local/span; kind=sc["kind"]
    im=bg(kind).convert("RGBA"); d=ImageDraw.Draw(im,"RGBA")
    flicker=.82+.18*math.sin(sec*17) if sc.get("flicker") else 1.0
    if kind in ("hallway","door","knock","hero"):
        light=Image.new("RGBA",(WIDTH,HEIGHT),(0,0,0,0)); ld=ImageDraw.Draw(light)
        ld.ellipse((165,320,465,1040),fill=(70,70,137,int(36*flicker)))
        im=Image.alpha_composite(im,light.filter(ImageFilter.GaussianBlur(75))); d=ImageDraw.Draw(im,"RGBA")
    if kind=="phone_lock":
        phone(im,sec,"lock"); d=ImageDraw.Draw(im,"RGBA")
    elif kind=="phone_chat":
        phone(im,sec,"chat"); d=ImageDraw.Draw(im,"RGBA")
    elif kind=="hallway":
        hallway(d,sec); human(d,175+int(ease_out(progress)*70),830,sec,sc.get("action","walk"),.88)
        if progress>.42: creature(d,450,830,sec,.83)
    elif kind=="creature":
        hallway(d,sec); creature(d,365,820,sec,1.12); human(d,125,850,sec,"listen",.8)
    elif kind in ("door","knock"):
        hallway(d,sec); door(d,sec,True,kind=="knock")
        if kind=="door": human(d,108,875,sec,sc.get("action","listen"),.73)
        if kind=="knock": caption(d,"KNOCK.","KNOCK",local,True,520)
    elif kind=="hero":
        hallway(d,sec); human(d,270,880,sec,sc.get("action","shush"),1.25); creature(d,478,870,sec,.92)
    elif kind=="choice":
        phone(im,sec,"chat"); d=ImageDraw.Draw(im,"RGBA")
        roundbox(d,(58,825,275,882),24,(0,116,225,255))
        roundbox(d,(300,825,518,882),24,(235,105,47,255))
        d.text((105,843),"TEXT",font=font(21),fill=WHITE); d.text((348,843),"VOICE",font=font(21),fill=WHITE)
    elif kind=="end":
        d.rectangle((0,0,WIDTH,HEIGHT),fill=(3,5,12,255))
        roundbox(d,(46,342,530,420),18,(19,51,58,255),(46,105,110),2)
        d.ellipse((67,365,93,391),fill=(53,218,128))
        d.text((108,354),"Mike 48",font=font(17),fill=WHITE)
        d.text((108,380),"See you tomorrow night. 3:33.",font=font(16,False),fill=(216,231,231))
        title="NIGHT 3"; f=font(76,True,True); tw=d.textbbox((0,0),title,font=f,stroke_width=2)[2]
        d.text(((WIDTH-tw)//2,570),title,font=f,fill=WHITE,stroke_width=3,stroke_fill=(0,0,0))
        sub="TO BE CONTINUED"; sf=font(22); sw=d.textbbox((0,0),sub,font=sf)[2]
        d.text(((WIDTH-sw)//2,675),sub,font=sf,fill=CYAN)
        roundbox(d,(120,740,456,800),28,(0,104,226,255))
        label="FOLLOW FOR NIGHT 4"; lf=font(17); lw=d.textbbox((0,0),label,font=lf)[2]
        d.text(((WIDTH-lw)//2,760),label,font=lf,fill=WHITE)
    if kind not in ("phone_lock","phone_chat","end"):
        roundbox(d,(230,34,347,76),18,(13,13,30,210),(54,49,82,170),2)
        d.text((252,44),"3:13 AM",font=font(17),fill=(237,238,246))
        d.text((362,48),"◖  ▰",font=font(14),fill=(202,214,224))
    if kind not in ("end","knock"):
        caption(d,sc.get("caption",""),sc.get("accent",""),local,False,sc.get("caption_y",790))
    fade=min(1.0,smooth(local/.18),smooth((span-local)/.16))
    if fade<1: im=Image.alpha_composite(im,Image.new("RGBA",(WIDTH,HEIGHT),(0,0,0,int((1-fade)*255))))
    return grain(im.convert("RGB"),sec)

def sound_bed(path,duration,cues):
    sr=24000; n=int(sr*duration); t=np.arange(n,dtype=np.float32)/sr
    pulse=.55+.45*np.sin(2*np.pi*.065*t)
    data=(.036*np.sin(2*np.pi*43*t)+.016*np.sin(2*np.pi*61.7*t)+.004*np.sin(2*np.pi*(170+11*np.sin(2*np.pi*.08*t))*t))*pulse
    for cue in cues:
        when=float(cue["time"]); start=int(when*sr)
        if cue["type"]=="knock":
            for j in range(3):
                a=start+int(j*.42*sr); length=int(.22*sr)
                if a+length<n:
                    q=np.arange(length)/sr; data[a:a+length]+=.22*np.sin(2*np.pi*(74-24*q)*q)*np.exp(-q*19)
        elif cue["type"] in ("buzz","hit"):
            length=min(int((1.2 if cue["type"]=="buzz" else .65)*sr),n-start)
            if length>0:
                q=np.arange(length)/sr
                if cue["type"]=="buzz": data[start:start+length]+=.035*np.sin(2*np.pi*58*q)*np.sin(2*np.pi*7*q)
                else: data[start:start+length]+=.11*np.sin(2*np.pi*(90-60*q)*q)*np.exp(-q*7)
    pcm=np.int16(np.clip(data,-.95,.95)*32767)
    with wave.open(str(path),"wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm.tobytes())

async def make_voice(text,voice,rate,pitch,path):
    await edge_tts.Communicate(text,voice,rate=rate,pitch=pitch).save(str(path))

def render(project_path,output_path):
    project=json.loads(Path(project_path).read_text(encoding="utf-8"))
    duration=float(project["duration_seconds"]); fps=int(project.get("fps",FPS)); output=Path(output_path)
    output.parent.mkdir(parents=True,exist_ok=True); total=int(duration*fps); vc=project.get("voice",{})
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp=Path(tmpdir); voice=tmp/"narration.mp3"; bed=tmp/"sound.wav"; audio=tmp/"mix.m4a"
        asyncio.run(make_voice(project["narration"],vc.get("name","en-US-GuyNeural"),vc.get("rate","-7%"),vc.get("pitch","-3Hz"),voice))
        sound_bed(bed,duration,project.get("sound_cues",[]))
        subprocess.run(["ffmpeg","-y","-i",str(voice),"-i",str(bed),"-filter_complex",
          "[0:a]volume=1.0[v];[1:a]volume=0.48[b];[v][b]amix=inputs=2:duration=longest:dropout_transition=2,apad=pad_dur=2,alimiter=limit=0.94[a]",
          "-map","[a]","-t",str(duration),"-c:a","aac","-b:a","192k",str(audio)],
          check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{WIDTH}x{HEIGHT}","-r",str(fps),"-i","-",
          "-i",str(audio),"-vf","scale=1080:1920:flags=lanczos","-c:v","libx264","-preset","veryfast",
          "-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",str(output)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            for i in range(total):
                proc.stdin.write(frame(project,i/fps).tobytes())
                if i%240==0: print("Rendered frame {}/{}".format(i,total),flush=True)
            proc.stdin.close(); err=proc.stderr.read().decode("utf-8",errors="replace"); code=proc.wait()
            if code: raise RuntimeError("FFmpeg render failed: "+err[-3000:])
        except Exception:
            if proc.poll() is None: proc.kill()
            raise
    print("VIDEO_READY={} SIZE_BYTES={}".format(output,output.stat().st_size),flush=True)

def main():
    ap=argparse.ArgumentParser(description="Independent reference-inspired 2D horror renderer")
    ap.add_argument("--project",default="cinema_engine_v2/stories/night-03.json")
    ap.add_argument("--output",default="dist/Night_3_The_Other_Side.mp4")
    args=ap.parse_args(); render(args.project,args.output)

if __name__=="__main__": main()
