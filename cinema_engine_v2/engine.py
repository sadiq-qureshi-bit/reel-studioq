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

# Floor 14 animation system: layered 2D illustrated rooms + outlined stick-figure acting.
W, H, FPS = 576, 1024, 30
WHITE = (246, 244, 235)
INK = (18, 18, 23)
LIME = (198, 255, 51)
RED = (222, 38, 37)
GOLD = (237, 172, 91)
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_COND = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
FCACHE = {}

def font(size, bold=True, condensed=False):
    key = (size, bold, condensed)
    if key not in FCACHE:
        p = FONT_COND if condensed else (FONT_BOLD if bold else FONT_REG)
        if not os.path.exists(p):
            p = FONT_BOLD if os.path.exists(FONT_BOLD) else FONT_REG
        FCACHE[key] = ImageFont.truetype(p, size)
    return FCACHE[key]

def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))

def smooth(v):
    v = clamp(v)
    return v * v * (3 - 2 * v)

def ease_out(v):
    v = clamp(v)
    return 1 - (1 - v) ** 3

def gradient(top, bottom):
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = np.array(top, dtype=np.float32)
    b = np.array(bottom, dtype=np.float32)
    arr = a[None, None, :] * (1-y) + b[None, None, :] * y
    arr = np.repeat(arr, W, axis=1)
    yy, xx = np.mgrid[0:H, 0:W]
    vign = np.clip(1 - (((xx-W/2)/(W*.82))**2 + ((yy-H/2)/(H*.88))**2)*.48, .42, 1)
    arr *= vign[:, :, None]
    return Image.fromarray(np.uint8(np.clip(arr, 0, 255)), "RGB")

def rr(d, box, radius, fill, outline=None, width=1):
    d.rounded_rectangle(tuple(int(v) for v in box), radius=max(1, int(radius)),
                        fill=fill, outline=outline, width=max(1, int(width)))

def line(d, pts, fill, width):
    pts = [(int(x), int(y)) for x, y in pts]
    w = max(1, int(width))
    d.line(pts, fill=fill, width=w, joint="curve")
    r = max(1, w//2)
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x-r, y-r, x+r, y+r), fill=fill)

def centered(d, text, y, f, fill, stroke=0, stroke_fill=(0,0,0)):
    box = d.textbbox((0,0), text, font=f, stroke_width=stroke)
    x = (W - (box[2]-box[0]))//2
    d.text((x, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)

def city_skyline(d, horizon, night=False, seed=14, glow=True):
    rng = np.random.default_rng(seed)
    sky = (9, 14, 29) if night else (70, 49, 62)
    d.rectangle((0, 0, W, horizon), fill=sky)
    if not night:
        for i in range(5):
            x = i*145-45
            d.ellipse((x, 100+i*13, x+260, 360+i*5), fill=(111, 61, 56))
        d.rectangle((0, horizon-160, W, horizon), fill=(48, 43, 58))
    else:
        d.ellipse((430, 96, 486, 152), fill=(225, 229, 224))
    x = -8
    while x < W:
        bw = int(rng.integers(35, 82))
        bh = int(rng.integers(145, 365))
        y = horizon-bh
        base = int(rng.integers(20, 48))
        col = (base, base+3, base+13)
        d.rectangle((x, y, x+bw, horizon), fill=col, outline=(67, 65, 77), width=2)
        for wy in range(y+12, horizon-8, 20):
            for wx in range(x+8, x+bw-6, 13):
                if rng.random() > .33:
                    c = (227, 177, 98) if rng.random() > .2 else (95, 130, 155)
                    if night and rng.random() > .45:
                        c = (35, 40, 55)
                    d.rectangle((wx, wy, wx+4, wy+7), fill=c)
        x += bw-2
    if glow and not night:
        d.rectangle((0, horizon-3, W, horizon+3), fill=(204, 129, 78))

def room_base(im, wall=(105, 95, 91), floor=(62, 48, 44), split=700):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, split), fill=wall)
    d.rectangle((0, split, W, H), fill=floor)
    d.rectangle((0, split-14, W, split+3), fill=(178, 164, 146))
    for y in range(split+38, H, 43):
        d.line((0, y, W, y), fill=(floor[0]+11, floor[1]+10, floor[2]+9), width=2)
    for x in range(-100, W+120, 145):
        d.line((x, split, x+65, H), fill=(floor[0]+10, floor[1]+8, floor[2]+8), width=2)

def actor(d, x, foot, t, pose="idle", scale=1.0, face="worried", impostor=False,
          backpack=True, prop_red=True):
    # Reference-style faceless-to-expressive stick person: round head, tubular limbs, dark ink outline.
    s = scale
    bob = math.sin(t*2.3)*2.0*s
    x = x + (math.sin(t*1.4)*1.5*s if pose in ("idle","listen") else 0)
    head = (x, foot-190*s+bob)
    radius = 22*s
    body_col = (14, 15, 20, 255) if impostor else (245, 244, 235, 255)
    edge = (12, 14, 20, 255)
    warm = (214, 151, 79, 255)
    # Backpack behind shoulders.
    if backpack and not impostor:
        rr(d, (x-31*s, foot-146*s+bob, x-12*s, foot-84*s+bob), 7*s,
           (75, 59, 48), (17, 18, 23), max(2, 3*s))
        d.line((x-29*s, foot-137*s+bob, x-16*s, foot-127*s+bob), fill=(158,115,72), width=max(1,int(2*s)))
    # Joint targets.
    sh = (x, foot-145*s+bob)
    hip = (x, foot-70*s+bob)
    phase = math.sin(t*7.0)
    if pose in ("walk", "run"):
        f = 1.7 if pose == "run" else 1.0
        leg_l = [(x-13*s, foot-34*s), (x-28*s-22*s*phase*f, foot-2*s)]
        leg_r = [(x+13*s, foot-34*s), (x+28*s+22*s*phase*f, foot-2*s)]
        arm_l = [(x-31*s, foot-118*s+phase*13*s*f), (x-42*s, foot-91*s+phase*17*s*f)]
        arm_r = [(x+31*s, foot-118*s-phase*13*s*f), (x+44*s, foot-92*s-phase*17*s*f)]
    elif pose == "point":
        leg_l=[(x-14*s,foot-35*s),(x-19*s,foot-2*s)]
        leg_r=[(x+14*s,foot-35*s),(x+20*s,foot-2*s)]
        arm_l=[(x-33*s,foot-119*s),(x-39*s,foot-91*s)]
        arm_r=[(x+48*s,foot-148*s),(x+82*s,foot-170*s)]
    elif pose == "push":
        leg_l=[(x-19*s,foot-33*s),(x-31*s,foot-2*s)]
        leg_r=[(x+18*s,foot-33*s),(x+32*s,foot-2*s)]
        arm_l=[(x-42*s,foot-126*s),(x-71*s,foot-141*s)]
        arm_r=[(x+40*s,foot-128*s),(x+70*s,foot-140*s)]
    elif pose == "flashlight":
        leg_l=[(x-14*s,foot-35*s),(x-21*s,foot-2*s)]
        leg_r=[(x+14*s,foot-35*s),(x+21*s,foot-2*s)]
        arm_l=[(x-34*s,foot-116*s),(x-44*s,foot-93*s)]
        arm_r=[(x+43*s,foot-133*s),(x+66*s,foot-161*s)]
    elif pose == "cover":
        leg_l=[(x-14*s,foot-35*s),(x-22*s,foot-2*s)]
        leg_r=[(x+14*s,foot-35*s),(x+22*s,foot-2*s)]
        arm_l=[(x-31*s,foot-132*s),(x-13*s,foot-167*s)]
        arm_r=[(x+31*s,foot-132*s),(x+12*s,foot-167*s)]
    elif pose == "crouch":
        hip=(x,foot-62*s+bob)
        leg_l=[(x-25*s,foot-23*s),(x-47*s,foot-3*s)]
        leg_r=[(x+23*s,foot-25*s),(x+48*s,foot-3*s)]
        arm_l=[(x-30*s,foot-109*s),(x-47*s,foot-83*s)]
        arm_r=[(x+30*s,foot-111*s),(x+48*s,foot-85*s)]
    else:
        leg_l=[(x-14*s,foot-34*s),(x-21*s,foot-2*s)]
        leg_r=[(x+14*s,foot-34*s),(x+21*s,foot-2*s)]
        arm_l=[(x-31*s,foot-116*s),(x-39*s,foot-91*s)]
        arm_r=[(x+31*s,foot-116*s),(x+39*s,foot-91*s)]
    # Torso, with slight taper.
    torso=[(x-11*s,foot-148*s+bob),(x+11*s,foot-148*s+bob),
           (x+8*s,foot-70*s+bob),(x-8*s,foot-70*s+bob)]
    d.polygon(torso, fill=body_col, outline=edge)
    line(d, [sh, (x,foot-111*s+bob), hip], edge, 13*s)
    line(d, [sh, (x,foot-111*s+bob), hip], body_col, 8*s)
    # Arms and legs with heavy charcoal outline and warm edge light.
    for pts in ([sh, arm_l[0], arm_l[1]], [sh, arm_r[0], arm_r[1]],
                [hip, leg_l[0], leg_l[1]], [hip, leg_r[0], leg_r[1]]):
        line(d, pts, edge, 13*s)
        line(d, pts, body_col, 8*s)
        if not impostor:
            line(d, pts, warm, 2*s)
    # Hands as simple circular ends.
    for px, py in (arm_l[1], arm_r[1]):
        d.ellipse((px-5*s,py-5*s,px+5*s,py+5*s), fill=body_col, outline=edge, width=max(1,int(2*s)))
    # Shoes.
    for px, py, direction in ((leg_l[1][0],leg_l[1][1],-1),(leg_r[1][0],leg_r[1][1],1)):
        rr(d,(px-5*s,py-8*s,px+12*s,py+4*s),5*s,(30,31,35),(10,12,16),max(1,2*s))
    # Red wrist wrap/strap, a recurring color accent in the reference figure.
    if prop_red and not impostor:
        rr(d,(x+13*s,foot-91*s+bob,x+26*s,foot-80*s+bob),4*s,(178,48,43),(43,18,18),1*s)
    # Head with charcoal rim and warm outer edge.
    d.ellipse((head[0]-radius-3*s,head[1]-radius-3*s,head[0]+radius+3*s,head[1]+radius+3*s),
              outline=warm if not impostor else (30,38,45), width=max(2,int(3*s)))
    d.ellipse((head[0]-radius,head[1]-radius,head[0]+radius,head[1]+radius),
              fill=body_col, outline=edge, width=max(3,int(4*s)))
    if face != "blank" and not impostor:
        ey=head[1]-2*s
        for ex in (head[0]-8*s, head[0]+8*s):
            d.ellipse((ex-5*s,ey-6*s,ex+5*s,ey+6*s), fill=(247,246,236), outline=(18,18,24), width=max(2,int(2*s)))
            d.ellipse((ex-2*s,ey-2*s,ex+2*s,ey+3*s), fill=(15,16,20))
        if face in ("worried","afraid"):
            d.arc((head[0]-8*s,head[1]+5*s,head[0]+8*s,head[1]+18*s), 185, 355,
                  fill=(18,18,24), width=max(2,int(2.5*s)))
            if face=="afraid":
                d.line((head[0]-13*s,head[1]-12*s,head[0]-5*s,head[1]-9*s),fill=edge,width=max(2,int(2*s)))
                d.line((head[0]+5*s,head[1]-9*s,head[0]+13*s,head[1]-12*s),fill=edge,width=max(2,int(2*s)))
        elif face=="neutral":
            d.line((head[0]-5*s,head[1]+12*s,head[0]+5*s,head[1]+12*s),fill=edge,width=max(2,int(2*s)))
    return head

def draw_bedroom(sec, local):
    im=gradient((30,34,54),(66,49,50)); d=ImageDraw.Draw(im)
    room_base(im,(65,62,75),(43,34,39),690); d=ImageDraw.Draw(im)
    # Rain-streaked window and distant skyline.
    rr(d,(40,105,342,450),4,(18,25,41),(28,24,31),12)
    city_skyline(d,430,False,seed=21)
    d.line((190,110,190,450),fill=(140,129,124),width=7)
    d.line((45,290,340,290),fill=(140,129,124),width=6)
    d.rectangle((0,0,W,110),fill=(23,25,40))
    # Nightstand, glowing phone and bed.
    rr(d,(392,535,535,733),8,(74,49,42),(25,24,29),5)
    d.rectangle((408,733,423,840),fill=(35,29,32)); d.rectangle((505,733,520,840),fill=(35,29,32))
    rr(d,(421,553,502,587),8,(15,24,37),(112,119,124),2)
    d.ellipse((454,560,468,574),fill=(255,45,43))
    d.rectangle((0,720,W,H),fill=(39,31,38))
    rr(d,(25,675,413,919),24,(49,52,72),(19,20,27),8)
    rr(d,(50,655,177,765),24,(200,190,176),(53,48,48),5)
    d.polygon([(32,760),(413,758),(480,965),(10,965)],fill=(47,53,70),outline=(17,19,29))
    actor(d,210,880,sec,"crouch",.88,"worried",backpack=False,prop_red=False)
    # Phone glow.
    glow=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    gd.ellipse((365,470,570,690),fill=(68,112,177,75))
    im=Image.alpha_composite(im.convert("RGBA"),glow.filter(ImageFilter.GaussianBlur(38))).convert("RGB")
    return im

def draw_phone(sec, local):
    im=gradient((8,10,18),(19,13,23)); d=ImageDraw.Draw(im)
    # Hands and tilted phone close-up.
    rr(d,(84,65,492,936),48,(2,4,8),(112,119,130),9)
    rr(d,(99,87,477,914),37,(28,22,34),(49,52,62),3)
    rr(d,(222,99,355,113),8,(4,5,8))
    d.text((133,145),"TUESDAY",font=font(19,False),fill=(182,186,195))
    centered(d,"6:42",205,font(68,False),(245,246,244))
    d.text((131,293),"FLOOR 14  •  BUILDING ALERT",font=font(15,True),fill=(195,199,208))
    rr(d,(119,342,456,759),20,(78,9,12),(174,45,40),3)
    d.polygon([(288,375),(251,435),(325,435)],fill=(255,57,47))
    d.rectangle((284,394,292,418),fill=(255,255,255))
    d.ellipse((284,423,292,431),fill=(255,255,255))
    centered(d,"EMERGENCY ALERT",459,font(25,True),(248,244,240))
    centered(d,"BUILDING 14",500,font(18,True),(255,111,95))
    d.line((149,534,425,534),fill=(139,48,46),width=2)
    centered(d,"REMAIN INSIDE.",557,font(25,True),(255,255,255))
    centered(d,"DO NOT USE THE",595,font(23,True),(255,213,205))
    centered(d,"ELEVATORS.",631,font(26,True),(255,72,65))
    centered(d,"Further instructions will follow.",701,font(13,False),(221,180,176))
    rr(d,(217,786,361,830),20,(135,37,38),(206,83,75),2)
    centered(d,"OK",794,font(16,True),WHITE)
    # Thumb silhouette.
    d.ellipse((451,806,586,1025),fill=(33,29,34),outline=(91,77,72),width=5)
    d.ellipse((2,827,119,1045),fill=(30,26,31),outline=(80,68,66),width=5)
    return im

def draw_city(sec, local):
    im=gradient((112,64,60),(39,34,51)); d=ImageDraw.Draw(im)
    city_skyline(d,790,False,seed=33)
    # Featured apartment block: fourteen floors and a single pulsing window.
    rr(d,(176,180,397,806),3,(76,75,87),(18,21,32),4)
    for row in range(14):
        y=208+row*41
        for col in range(4):
            x=193+col*48
            lit=(row==10 and col==2 and math.sin(sec*5)>-.15) or ((row+col*2)%5==0)
            d.rectangle((x,y,x+27,y+24),fill=(237,174,94) if lit else (27,37,53))
    d.rectangle((272,750,303,806),fill=(21,25,38))
    # Label the single occupied apartment.
    pul=.5+.5*math.sin(sec*4)
    d.ellipse((280-8*pul,612-8*pul,310+8*pul,642+8*pul),outline=(255,216,113),width=3)
    d.line((295,644,295,686),fill=(255,216,113),width=2)
    rr(d,(198,120,379,163),18,(11,17,29),(229,169,84),2)
    centered(d,"YOU  •  FLOOR 14",130,font(17,True),(246,224,189))
    d.rectangle((0,814,W,1024),fill=(19,22,33))
    for x in range(20,600,78):
        d.line((x,882,x+25,882),fill=(134,132,138),width=4)
    for x,c in ((107,(231,90,56)),(422,(67,119,158))):
        rr(d,(x,914,x+48,934),5,c,(15,16,22),2)
    return im

def draw_aerial(sec, local):
    im=gradient((25,29,40),(44,39,48)); d=ImageDraw.Draw(im)
    # Overhead city street, sidewalks, parked cars and scattered people.
    d.rectangle((0,150,W,870),fill=(28,31,39))
    d.rectangle((0,150,W,226),fill=(83,80,78))
    d.rectangle((0,796,W,870),fill=(83,80,78))
    for y in (238,770):
        d.line((0,y,W,y),fill=(178,172,154),width=3)
    d.line((0,510,W,510),fill=(218,181,70),width=4)
    d.line((0,522,W,522),fill=(218,181,70),width=3)
    for x in range(25,W,103):
        d.line((x,269,x+40,269),fill=(170,173,175),width=3)
        d.line((x+42,735,x+82,735),fill=(170,173,175),width=3)
    # Buildings around the road.
    for x in (0,80,420,500):
        rr(d,(x,0,x+72,148),4,(57,54,62),(21,21,28),3)
        for wx in range(x+10,x+65,17):
            for wy in range(19,139,25):
                d.rectangle((wx,wy,wx+8,wy+9),fill=(202,151,91))
    # Vehicles glide through the overhead frame.
    offset=(sec*36)%850
    for x,y,c in ((int(offset)-80,345,(140,31,31)),(int((offset+300)%850)-120,642,(194,197,196)),(int((offset+570)%850)-100,435,(54,70,104))):
        rr(d,(x,y,x+110,y+42),7,c,(9,12,17),3)
        d.rectangle((x+28,y+7,x+79,y+34),fill=(35,45,57))
        for wx in (x+18,x+91):
            d.ellipse((wx,y+32,wx+17,y+50),fill=(8,10,14))
    # Small figures, with a few frozen mid-crossing.
    for i,(x,y) in enumerate(((82,310),(195,395),(318,300),(443,610),(132,700),(360,715),(270,585))):
        sway=math.sin(sec*3+i)*3
        line(d,[(x,y),(x+sway,y+14),(x-4,y+29)],(189,207,170),3)
        line(d,[(x+sway,y+7),(x-8,y+17)],(189,207,170),2)
        line(d,[(x+sway,y+7),(x+9,y+17)],(189,207,170),2)
        d.ellipse((x-3,y-5,x+4,y+2),fill=(200,210,183))
    return im

def draw_bathroom(sec, local):
    im=gradient((66,77,88),(35,43,54)); d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,745),fill=(111,120,126))
    for y in range(28,740,52):
        d.line((0,y,W,y),fill=(168,174,175),width=2)
    for x in range(0,W,72):
        d.line((x,0,x,745),fill=(168,174,175),width=2)
    d.rectangle((0,745,W,H),fill=(46,47,56))
    # Frosted window and shower curtain.
    rr(d,(360,88,526,434),3,(55,92,114),(214,217,208),7)
    for x in range(375,526,24):
        d.line((x,95,x,425),fill=(114,150,164),width=2)
    d.rectangle((422,52,548,490),fill=(90,111,118))
    # Deep bathtub, running faucet and rippling water.
    rr(d,(53,574,488,835),34,(222,220,205),(45,49,54),8)
    d.rectangle((74,641,468,823),fill=(186,206,208))
    water_y=750-int(25*smooth(local/6))
    d.rectangle((80,water_y,462,820),fill=(82,150,171))
    for i in range(5):
        yy=water_y+20+i*12
        d.arc((100+i*18,yy-8,456-i*10,yy+10),0,180,fill=(177,220,224),width=2)
    d.line((147,507,147,588),fill=(178,189,191),width=13)
    d.arc((136,490,218,574),180,285,fill=(177,190,193),width=12)
    d.line((194,551,194,590),fill=(180,193,196),width=8)
    d.line((194,590,194,water_y-2),fill=(105,203,222),width=4)
    # Bottles in blurred foreground.
    for x,c in ((24,(114,159,183)),(455,(118,165,178)),(512,(130,171,185))):
        rr(d,(x,863,x+27,970),7,c,(45,54,62),2)
        d.rectangle((x+7,849,x+20,864),fill=(193,199,190))
    actor(d,275,824,sec,"cover",.82,"worried",backpack=False,prop_red=False)
    return im

def draw_living(sec, local):
    im=gradient((81,71,65),(41,34,33)); d=ImageDraw.Draw(im)
    room_base(im,(119,106,94),(58,45,39),710); d=ImageDraw.Draw(im)
    # Door and frame.
    rr(d,(25,245,185,715),3,(85,48,35),(224,211,189),10)
    rr(d,(42,264,169,694),2,(105,58,39),(48,30,26),4)
    d.ellipse((145,475,159,489),fill=(222,181,95))
    # Bookcase, books, plant and sofa.
    rr(d,(210,295,328,687),4,(53,40,34),(23,23,25),7)
    for y in (333,424,516,608):
        d.rectangle((219,y,320,y+7),fill=(138,98,64))
        x=223
        for j in range(5):
            bw=12+(j%3)*3
            d.rectangle((x,y-42,x+bw,y),fill=((151+j*12)%220, (58+j*18)%190, (55+j*17)%180))
            x+=bw+4
    rr(d,(350,535,559,741),18,(54,69,75),(27,31,34),6)
    rr(d,(365,490,541,600),22,(67,87,92),(28,33,37),6)
    # Lamp and wall art.
    d.rectangle((437,205,448,490),fill=(32,31,34))
    d.polygon([(402,211),(486,211),(469,158),(420,158)],fill=(209,190,159))
    rr(d,(365,85,520,182),3,(37,47,54),(30,27,28),5)
    d.ellipse((400,111,443,154),fill=(174,108,70))
    # Actor shoves bookcase against the door.
    actor(d,438,890,sec,"push",1.05,"afraid",backpack=True,prop_red=True)
    return im

def draw_blackout(sec, local):
    im=gradient((5,7,15),(5,6,12)); d=ImageDraw.Draw(im)
    # Only silhouettes remain in the same apartment layout.
    d.rectangle((0,0,W,705),fill=(7,8,16))
    d.rectangle((0,705,W,H),fill=(10,9,14))
    d.polygon([(220,730),(530,730),(576,1024),(0,1024)],fill=(15,13,20))
    d.rectangle((0,680,W,695),fill=(32,29,35))
    # Bookcase silhouette and blocked door.
    rr(d,(34,360,175,704),3,(12,14,20),(35,39,45),5)
    for y in (420,500,580,660):
        d.line((48,y,160,y),fill=(39,40,47),width=5)
    # A small red emergency LED pulses.
    pulse=.5+.5*math.sin(sec*7)
    d.ellipse((468,302,482,316),fill=(int(120+120*pulse),18,17))
    actor(d,190,890,sec,"flashlight",1.0,"afraid",backpack=True)
    # Narrow flashlight cone follows the raised hand.
    tip=(257+int(math.sin(local*1.8)*35),410)
    beam=Image.new("RGBA",(W,H),(0,0,0,0)); bd=ImageDraw.Draw(beam)
    bd.polygon([(250,858),tip,(430,900)],fill=(255,225,160,45))
    bd.ellipse((tip[0]-34,tip[1]-34,tip[0]+34,tip[1]+34),fill=(255,234,184,75))
    im=Image.alpha_composite(im.convert("RGBA"),beam.filter(ImageFilter.GaussianBlur(18))).convert("RGB")
    return im

def draw_hallway(sec, local):
    im=gradient((6,11,20),(21,25,34)); d=ImageDraw.Draw(im)
    # Perspective hallway with green side walls and red exit light.
    d.polygon([(0,0),(W,0),(392,590),(180,590)],fill=(27,58,59))
    d.polygon([(0,0),(180,590),(180,H),(0,H)],fill=(23,48,52))
    d.polygon([(W,0),(392,590),(392,H),(W,H)],fill=(17,40,45))
    d.polygon([(180,590),(392,590),(W,H),(0,H)],fill=(68,48,48))
    d.polygon([(0,0),(W,0),(392,590),(180,590)],outline=(110,132,123))
    # Doorways recede toward the vanishing point.
    for y,x1,x2 in ((150,25,125),(270,32,142),(392,45,160)):
        hh=180+(y//6)
        d.rectangle((x1,y,x2,y+hh),fill=(13,27,34),outline=(132,145,130),width=4)
        d.ellipse((x2-16,y+hh//2,x2-8,y+hh//2+8),fill=(203,159,89))
    d.rectangle((257,470,320,575),fill=(166,24,24))
    d.rectangle((275,490,303,553),fill=(255,68,49))
    # Carpet runner and floor seams.
    d.polygon([(226,595),(347,595),(480,H),(95,H)],fill=(100,65,62))
    for y in range(650,H,72):
        spread=105+(y-650)*.6
        d.line((W/2-spread,y,W/2+spread,y),fill=(132,85,75),width=2)
    # Actor walks into the beam; distant double is nearly lost in the dark.
    actor(d,145+int(ease_out(local/8)*70),890,sec,"walk",1.05,"afraid",backpack=True)
    actor(d,453,794,sec*.7,"idle",.56,"blank",impostor=True,backpack=False,prop_red=False)
    return im

def add_spotlight(im, cx, cy, radius, strength=220):
    overlay=Image.new("RGBA",(W,H),(0,0,0,strength))
    mask=Image.new("L",(W,H),255); md=ImageDraw.Draw(mask)
    md.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),fill=0)
    mask=mask.filter(ImageFilter.GaussianBlur(26))
    overlay.putalpha(mask.point(lambda p: int(p*strength/255)))
    return Image.alpha_composite(im.convert("RGBA"),overlay).convert("RGB")

def draw_reveal(sec, local):
    im=draw_hallway(sec,local)
    # Camera pushes closer while the flashlight circle exposes the wrong face.
    cx=288+int(math.sin(local*1.2)*5); cy=520
    im=add_spotlight(im,cx,cy,260,226)
    d=ImageDraw.Draw(im)
    actor(d,282,850,sec,"idle",1.28,"afraid",backpack=True)
    # A second matching silhouette stands beyond the open door.
    actor(d,450,780,sec,"idle",.66,"blank",impostor=True,backpack=True,prop_red=False)
    d.ellipse((cx-260,cy-260,cx+260,cy+260),outline=(181,184,171),width=2)
    return im

def draw_end(sec, local):
    im=gradient((5,5,10),(15,8,13)); d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,H),fill=(4,5,10))
    centered(d,"FLOOR 14",334,font(46,True,True),(245,241,232))
    centered(d,"THE SECOND VISITOR",402,font(27,True,True),(255,87,69))
    # red scanline / slight glitch fragments
    for i in range(10):
        y=470+i*6
        x=(int(sec*37+i*49)%W)
        d.line((x,y,min(W,x+int(12+20*math.sin(i))),y),fill=(105,28,29),width=2)
    centered(d,"DAY 2",570,font(76,True,True),(226,41,37))
    centered(d,"6:42 AM",666,font(23,True),(226,215,193))
    rr(d,(151,739,425,793),23,(12,13,19),(172,57,51),2)
    centered(d,"FOLLOW FOR DAY 2",754,font(17,True),(244,227,218))
    return im

def draw_hud(d, scene):
    day=scene.get("day","DAY 1")
    tm=scene.get("time","6:42 AM")
    d.ellipse((18,70,26,78),fill=(230,49,40))
    d.text((34,65),day,font=font(13,True,True),fill=(232,58,47))
    d.text((18,87),tm,font=font(24,False),fill=(247,244,235))
    d.text((19,119),"FLOOR 14",font=font(11,True,True),fill=(167,169,174))
    d.line((18,141,110,141),fill=(103,102,106),width=1)

def draw_rule(d, label, headline):
    if not headline:
        return
    f=font(39,True,True)
    # dark plate behind the large condensed headline
    rr(d,(16,156,560,252),3,(7,8,14,180),(28,27,31,95),1)
    tagf=font(18,True,True)
    tw=d.textbbox((0,0),label,font=tagf)[2]
    rr(d,((W-tw)//2-16,142,(W+tw)//2+16,176),2,(207,35,34))
    centered(d,label,148,tagf,WHITE)
    # Fit headline to phone screen.
    while d.textbbox((0,0),headline,font=f)[2] > W-40 and f.size>25:
        f=font(f.size-1,True,True)
    centered(d,headline,190,f,WHITE,2,(15,13,16))
    d.rectangle((32,245,W-32,250),fill=(214,49,42))

def draw_caption(d, text, accent, y=846, local=0):
    if not text:
        return
    words=text.upper().split()
    f=font(31,True,True)
    widths=[d.textbbox((0,0),w,font=f,stroke_width=2)[2] for w in words]
    while sum(widths)+14*(len(words)-1)>W-32 and f.size>22:
        f=font(f.size-1,True,True)
        widths=[d.textbbox((0,0),w,font=f,stroke_width=2)[2] for w in words]
    total=sum(widths)+14*(len(words)-1); x=(W-total)//2
    active=min(len(words)-1,max(0,int((local/.85)%max(1,len(words)))))
    for i,(word,ww) in enumerate(zip(words,widths)):
        col=LIME if (word in set((accent or "").upper().split()) or i==active) else WHITE
        d.text((x+2,y+3),word,font=f,fill=(0,0,0),stroke_width=4,stroke_fill=(0,0,0))
        d.text((x,y),word,font=f,fill=col,stroke_width=2,stroke_fill=(5,5,8))
        x+=ww+14

def add_grain(im, sec):
    arr=np.asarray(im.convert("RGB")).astype(np.int16)
    rng=np.random.default_rng(int(sec*FPS)+14)
    n=rng.normal(0,1.1,(H,W,1))
    arr=np.clip(arr+n,0,255).astype(np.uint8)
    return Image.fromarray(arr,"RGB")

def make_frame(project, sec):
    scenes=project["scenes"]
    sc=next((s for s in scenes if s["start"]<=sec<s["end"]),scenes[-1])
    local=sec-sc["start"]; span=max(.01,sc["end"]-sc["start"]); kind=sc["kind"]
    if kind=="bedroom": im=draw_bedroom(sec,local)
    elif kind=="phone": im=draw_phone(sec,local)
    elif kind=="city": im=draw_city(sec,local)
    elif kind=="aerial": im=draw_aerial(sec,local)
    elif kind=="bathroom": im=draw_bathroom(sec,local)
    elif kind=="living": im=draw_living(sec,local)
    elif kind=="blackout": im=draw_blackout(sec,local)
    elif kind=="hallway": im=draw_hallway(sec,local)
    elif kind=="reveal": im=draw_reveal(sec,local)
    elif kind=="end": im=draw_end(sec,local)
    else: im=gradient((10,12,20),(20,18,25))
    d=ImageDraw.Draw(im)
    if kind not in ("phone","end"):
        draw_hud(d,sc)
    if sc.get("rule"):
        draw_rule(d,sc["rule"],sc.get("rule_text",""))
    if kind not in ("end",):
        draw_caption(d,sc.get("caption",""),sc.get("accent",""),sc.get("caption_y",850),local)
    # Quick impact shake, scene fade and subtle flicker.
    fade=min(1.0,smooth(local/.20),smooth((span-local)/.18))
    if fade<1:
        veil=Image.new("RGB",(W,H),(0,0,0))
        im=Image.blend(veil,im,fade)
    if sc.get("flicker"):
        factor=.91+.09*math.sin(sec*21)
        im=Image.blend(Image.new("RGB",(W,H),(0,0,0)),im,factor)
    if sc.get("vignette"):
        im=add_spotlight(im,sc.get("spot_x",290),sc.get("spot_y",520),sc.get("spot_radius",240),sc.get("darkness",205))
    return add_grain(im,sec)

def add_event(data, sr, when, cue, rng):
    start=max(0,int(float(when)*sr))
    if start>=len(data): return
    typ=cue["type"]; duration=float(cue.get("duration",1.0))
    n=min(int(duration*sr),len(data)-start)
    if n<=0:return
    t=np.arange(n,dtype=np.float32)/sr
    env=np.ones(n,dtype=np.float32)
    if typ=="buzz":
        env=np.exp(-t*1.8)*(.55+.45*np.sin(2*np.pi*9*t))
        sig=np.sin(2*np.pi*(58+7*np.sin(2*np.pi*4*t))*t)+.25*np.sin(2*np.pi*116*t)
        data[start:start+n]+=.16*env*sig
    elif typ=="alert":
        sig=np.zeros(n,dtype=np.float32)
        for k in range(3):
            a=int(k*.28*sr); ln=min(int(.18*sr),n-a)
            if ln>0:
                q=np.arange(ln)/sr
                sig[a:a+ln]+=.42*np.sin(2*np.pi*(880+120*k)*q)*np.sin(np.pi*np.arange(ln)/ln)
        data[start:start+n]+=.30*sig
    elif typ=="siren":
        f=570+180*np.sin(2*np.pi*.55*t)
        phase=2*np.pi*np.cumsum(f)/sr
        data[start:start+n]+=.11*np.sin(phase)*np.exp(-t*.18)
    elif typ=="elevator":
        data[start:start+n]+=.18*(np.sin(2*np.pi*660*t)+.5*np.sin(2*np.pi*990*t))*np.exp(-t*2.8)
    elif typ=="water":
        noise=rng.normal(0,1,n).astype(np.float32)
        smooth_noise=np.convolve(noise,np.ones(70,dtype=np.float32)/70,mode="same")
        data[start:start+n]+=.13*(noise*.35+smooth_noise*4)*(.75+.25*np.sin(2*np.pi*.7*t))
    elif typ=="scrape":
        noise=rng.normal(0,1,n).astype(np.float32)
        data[start:start+n]+=.20*noise*np.exp(-t*1.1)*np.sin(np.pi*np.minimum(1,t/duration))
        data[start:start+n]+=.08*np.sin(2*np.pi*(82-40*t/max(.01,duration))*t)*np.exp(-t*1.4)
    elif typ=="thud":
        data[start:start+n]+=.42*np.sin(2*np.pi*(85-57*t/max(.01,duration))*t)*np.exp(-t*7)
    elif typ=="powerdown":
        f=100-65*np.minimum(1,t/max(.01,duration))
        data[start:start+n]+=.18*np.sin(2*np.pi*np.cumsum(f)/sr)*np.exp(-t*1.6)
        data[start:start+n]+=.04*rng.normal(0,1,n)*np.exp(-t*2)
    elif typ=="footsteps":
        for k in range(4):
            a=int(k*.34*sr); ln=min(int(.16*sr),n-a)
            if ln>0:
                q=np.arange(ln)/sr
                data[start+a:start+a+ln]+=.17*np.sin(2*np.pi*(72-24*q)*q)*np.exp(-q*21)
    elif typ=="knock":
        for k in range(3):
            a=int(k*.42*sr); ln=min(int(.24*sr),n-a)
            if ln>0:
                q=np.arange(ln)/sr
                th=np.sin(2*np.pi*(74-25*q)*q)*np.exp(-q*17)
                data[start+a:start+a+ln]+=.42*th
    elif typ=="latch":
        noise=rng.normal(0,1,n).astype(np.float32)
        data[start:start+n]+=.15*noise*np.exp(-t*22)
        data[start:start+n]+=.20*np.sin(2*np.pi*430*t)*np.exp(-t*16)
    elif typ=="impact":
        data[start:start+n]+=.24*np.sin(2*np.pi*43*t)*np.exp(-t*6)
        data[start:start+n]+=.05*rng.normal(0,1,n)*np.exp(-t*5)

def sound_design(path, duration, cues):
    sr=44100; n=int(sr*duration)
    t=np.arange(n,dtype=np.float32)/sr
    # Original low-rise suspense bed, gently pulsing under the voice.
    pulse=.58+.42*np.sin(2*np.pi*.075*t)
    data=(.035*np.sin(2*np.pi*39*t)+.021*np.sin(2*np.pi*54.5*t)+
          .008*np.sin(2*np.pi*(92+3*np.sin(2*np.pi*.09*t))*t))*pulse
    rng=np.random.default_rng(14014)
    # Very quiet room tone and airy high-frequency noise.
    noise=rng.normal(0,1,n).astype(np.float32)
    airy=np.convolve(noise,np.ones(180,dtype=np.float32)/180,mode="same")
    data+=.006*airy
    for cue in cues:
        add_event(data,sr,cue["time"],cue,rng)
    pcm=np.int16(np.clip(data,-.92,.92)*32767)
    with wave.open(str(path),"wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm.tobytes())

async def make_voice(text, voice, rate, pitch, path):
    import edge_tts
    await edge_tts.Communicate(text,voice,rate=rate,pitch=pitch).save(str(path))

def render(project_path, output_path):
    project=json.loads(Path(project_path).read_text(encoding="utf-8"))
    duration=float(project["duration_seconds"]); fps=int(project.get("fps",FPS))
    output=Path(output_path); output.parent.mkdir(parents=True,exist_ok=True)
    voice_cfg=project.get("voice",{})
    total=int(duration*fps)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td); voice=tmp/"narration.mp3"; sfx=tmp/"sound_design.wav"; mixed=tmp/"mix.m4a"
        asyncio.run(make_voice(project["narration"],voice_cfg.get("name","en-US-GuyNeural"),
                               voice_cfg.get("rate","-8%"),voice_cfg.get("pitch","-2Hz"),voice))
        sound_design(sfx,duration,project.get("sound_cues",[]))
        subprocess.run(["ffmpeg","-y","-i",str(voice),"-i",str(sfx),"-filter_complex",
          "[0:a]volume=1.0[v];[1:a]volume=0.82[s];[v][s]amix=inputs=2:duration=longest:dropout_transition=2,apad=pad_dur=1,alimiter=limit=0.94[a]",
          "-map","[a]","-t",str(duration),"-c:a","aac","-b:a","192k",str(mixed)],
          check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(fps),"-i","-",
             "-i",str(mixed),"-vf","scale=1080:1920:flags=lanczos","-c:v","libx264","-preset","veryfast",
             "-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",
             "-shortest",str(output)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            for i in range(total):
                sec=i/fps
                proc.stdin.write(make_frame(project,sec).tobytes())
                if i%300==0: print("Rendered frame {}/{}".format(i,total),flush=True)
            proc.stdin.close()
            err=proc.stderr.read().decode("utf-8",errors="replace")
            code=proc.wait()
            if code: raise RuntimeError("FFmpeg render failed: "+err[-3000:])
        except Exception:
            if proc.poll() is None: proc.kill()
            raise
    print("VIDEO_READY={} SIZE_BYTES={}".format(output,output.stat().st_size),flush=True)

def main():
    ap=argparse.ArgumentParser(description="Floor 14 illustrated stick-figure horror animation")
    ap.add_argument("--project",default="cinema_engine_v2/stories/floor-14.json")
    ap.add_argument("--output",default="dist/Floor_14_The_Second_Visitor.mp4")
    args=ap.parse_args()
    render(args.project,args.output)

if __name__=="__main__":
    main()
