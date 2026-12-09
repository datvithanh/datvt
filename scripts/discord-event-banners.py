#!/usr/bin/env python3
# Discord event cover banners (Dat, Dec 9). One template: printed-ink background, the event's glyph in marigold,
# the name in Archivo 800 caps in bone, a label in IBM Plex Mono Medium caps in marigold, all centred.
# Usage (from the repo root): python3 scripts/discord-event-banners.py [out_dir]
# Needs: pip install numpy scipy pillow cairosvg. Output is deterministic.
# Events, labels and glyphs are in scripts/discord-event-banners/events.json; edit that and re-run.
# Saved as JPEG (quality 92) to keep the repo light; Discord accepts JPEG covers.
# Size: 1760 x 704 (2.5:1, Discord's uncropped event-cover ratio, at 2x its 880 x 352 display).
# Glyph SVGs are shared with the hero generator (scripts/hero-glyph-field/glyphs).
import io,json,os,sys,numpy as np,cairosvg
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter
ROOT=os.path.dirname(os.path.abspath(__file__)); REPO=os.path.dirname(ROOT)
OUT=sys.argv[1] if len(sys.argv)>1 else os.path.join(REPO,'docs','brand','discord-event-banners')
EVENTS=json.load(open(os.path.join(ROOT,'discord-event-banners','events.json')))
GLYPHS=os.path.join(ROOT,'hero-glyph-field','glyphs'); FONTS=os.path.join(REPO,'public','brand','fonts')
W,H=1760,704
INK=(14,14,12); BONE=(242,236,220); MARIGOLD=(217,143,43)
TITLE_PX,TITLE_MIN,TITLE_MAX_W,TITLE_TRACK=152,96,1280,-0.015   # Archivo 800; shrinks to fit TITLE_MAX_W
LABEL_PX,LABEL_TRACK=30,0.24                                     # Plex Mono Medium, letter-spaced
GLYPH_PX,GAP,LABEL_GAP=120,32,52      # gaps: glyph to title cap height, title baseline to label cap height

def texture(seed=5):
    """Printed-ink solid: uneven density, faint paper fibre, fine grain, a few small lighter flecks."""
    r=np.random.default_rng(seed)
    def fbm(scales,amps):
        o=np.zeros((H,W),np.float32)
        for s,a in zip(scales,amps):
            n=gaussian_filter(r.standard_normal((H,W)).astype(np.float32),s,mode='wrap'); o+=a*n/(n.std()+1e-6)
        return o
    mott=fbm([130,50,16],[1,.6,.35])
    fib=gaussian_filter(r.standard_normal((H,W)).astype(np.float32),(0.6,3.5)); fib/=fib.std()
    g=r.standard_normal((H,W)).astype(np.float32)
    sp=gaussian_filter((gaussian_filter(r.random((H,W)).astype(np.float32),0.7)>0.5435).astype(np.float32),0.5)
    c=np.array(INK,np.float32)[None,None,:]+(mott+0.55*fib+0.9*g+16*sp)[...,None]*np.array([1.0,.97,.9])
    c[...,0]+=.6*mott; c[...,2]-=.4*mott
    return Image.fromarray(np.clip(c,0,255).round().astype(np.uint8)).convert('RGBA')

def glyph(name):
    f=[x for x in os.listdir(GLYPHS) if x.startswith(f'CC_glyph-{name}_')][0]
    a=Image.open(io.BytesIO(cairosvg.svg2png(url=os.path.join(GLYPHS,f),output_width=GLYPH_PX,output_height=GLYPH_PX))).split()[3]
    im=Image.new('RGBA',a.size,MARIGOLD+(0,)); im.putalpha(a); return im

def font_archivo(px):
    f=ImageFont.truetype(os.path.join(FONTS,'archivo-variable.ttf'),px)
    try: f.set_variation_by_axes([800]+[100]*(len(f.get_variation_axes())-1))
    except Exception: f.set_variation_by_axes([800])
    return f

def spaced(text,font,track):
    """Glyph advances plus tracking (em fraction); returns positions and total width."""
    xs=[];x=0;em=font.size
    for i,ch in enumerate(text):
        xs.append(x); x+=font.getlength(ch)+(track*em if i<len(text)-1 else 0)
    # kerning-free per-character layout; tracking is the visible spacing
    return xs,x

def draw_line(img,text,font,track,cy,fill):
    d=ImageDraw.Draw(img); xs,w=spaced(text,font,track); x0=(W-w)/2
    for ch,x in zip(text,xs): d.text((x0+x,cy),ch,font=font,fill=fill,anchor='ls')

def banner(ev):
    im=texture()
    name=ev['name'].upper(); label=ev['label'].upper()
    px=TITLE_PX
    while px>TITLE_MIN and spaced(name,font_archivo(px),TITLE_TRACK)[1]>TITLE_MAX_W: px-=2
    ft=font_archivo(px); fl=ImageFont.truetype(os.path.join(FONTS,'plex-mono-medium.ttf'),LABEL_PX)
    cap=ft.getbbox('H',anchor='ls'); cap_h=-cap[1]; lab_h=-fl.getbbox('H',anchor='ls')[1]
    total=GLYPH_PX+GAP+cap_h+LABEL_GAP+lab_h; top=(H-total)/2
    g=glyph(ev['glyph']); im.alpha_composite(g,(int(round((W-GLYPH_PX)/2)),int(round(top))))
    draw_line(im,name,ft,TITLE_TRACK,top+GLYPH_PX+GAP+cap_h,BONE)
    draw_line(im,label,fl,LABEL_TRACK,top+GLYPH_PX+GAP+cap_h+LABEL_GAP+lab_h,MARIGOLD)
    return im.convert('RGB')

os.makedirs(OUT,exist_ok=True)
texture().convert('RGB').save(os.path.join(OUT,'CC_event_00_blank_1760x704.jpg'),quality=92)
for i,ev in enumerate(EVENTS,1):
    p=os.path.join(OUT,f"CC_event_{i:02d}_{ev['slug']}_1760x704.jpg"); banner(ev).save(p,quality=92); print(p)
