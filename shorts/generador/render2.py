import json, sys, subprocess, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SP=os.path.dirname(os.path.abspath(__file__))
PICKS=json.load(open(SP+"/picks.json"))
G={g["id"]:g for g in json.load(open("/home/user/Transfers-Joga/shorts/guiones.json"))}
W,H,FPS=1080,1920,30
FB="/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FBL="/usr/share/fonts/opentype/inter/Inter-Black.otf"
if not os.path.exists(FBL): FBL=FB
def hx(c): c=c.lstrip("#"); return tuple(int(c[i:i+2],16) for i in (0,2,4))
def mix(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def dark(c,f): return tuple(int(v*f) for v in c)

def words_from(al):
    ch,st,en=al["characters"],al["character_start_times_seconds"],al["character_end_times_seconds"]
    out=[];cur="";s=None;e=None
    for c,a,b in zip(ch,st,en):
        if c.isspace():
            if cur: out.append([cur,s,e]); cur=""
            continue
        if not cur: s=a
        cur+=c; e=b
    if cur: out.append([cur,s,e])
    return out

def chunks(ws):
    res=[];cur=[]
    for w in ws:
        cur.append(w)
        if len(cur)>=3 or w[0][-1] in ".,?!:;" or len(" ".join(x[0] for x in cur))>16:
            res.append(cur);cur=[]
    if cur: res.append(cur)
    return res

def fit_font(path,text,maxw,size):
    while size>40:
        f=ImageFont.truetype(path,size)
        if f.getlength(text)<=maxw: return f
        size-=4
    return ImageFont.truetype(path,size)

def render(vid):
    g=G[vid]; c1,c2=hx(g["color"][0]),hx(g["color"][1])
    al=json.load(open(f"{SP}/audio/{vid}.json")); ws=words_from(al); ch=chunks(ws)
    dur=ws[-1][2]+0.9; N=int(dur*FPS)
    # background (taller for scrolling stripes)
    BH=H+240
    bg=Image.new("RGB",(W,BH))
    d=ImageDraw.Draw(bg)
    a,b=dark(c1,0.55),dark(c2,0.45)
    for y in range(BH): d.line([(0,y),(W,y)],fill=mix(a,b,y/BH))
    ov=Image.new("RGBA",(W,BH),(0,0,0,0)); od=ImageDraw.Draw(ov)
    for x in range(-BH,W+BH,120): od.polygon([(x,0),(x+60,0),(x+60+BH,BH),(x+BH,BH)],fill=(255,255,255,14))
    bg=Image.alpha_composite(bg.convert("RGBA"),ov)
    # vignette
    vg=Image.new("L",(W,BH),0); vd=ImageDraw.Draw(vg)
    vd.ellipse([-300,-200,W+300,BH+200],fill=255); vg=vg.filter(ImageFilter.GaussianBlur(220))
    black=Image.new("RGBA",(W,BH),(0,0,0,255)); bg=Image.composite(bg,black,vg)
    # watermark
    wm=g["tema"].upper(); wf=fit_font(FBL,wm,W-60,420)
    wl=Image.new("RGBA",(W,BH),(0,0,0,0)); wd=ImageDraw.Draw(wl)
    tw=wf.getlength(wm); wd.text(((W-tw)/2,BH/2-260),wm,font=wf,fill=(255,255,255,22))
    bg=Image.alpha_composite(bg,wl)
    # header (static) layers
    hdr=Image.new("RGBA",(W,H),(0,0,0,0)); hd=ImageDraw.Draw(hdr)
    pf=ImageFont.truetype(FB,44); pt="¿SABÍAS QUE...?"; pw=pf.getlength(pt)
    px=(W-pw)/2; hd.rounded_rectangle([px-34,230,px+pw+34,310],radius=40,fill=(255,230,0,255))
    hd.text((px,243),pt,font=pf,fill=(15,15,15))
    tf=fit_font(FBL,g["titulo"],W-120,88); ttw=tf.getlength(g["titulo"])
    hd.text(((W-ttw)/2,345),g["titulo"],font=tf,fill=(255,255,255),stroke_width=7,stroke_fill=(0,0,0))
    ff=ImageFont.truetype(FB,40); ft="SÍGUEME PARA MÁS DATOS"; fw=ff.getlength(ft)
    hd.text(((W-fw)/2,1500 if PICKS.get(vid) else 1560),ft,font=ff,fill=(255,255,255,230),stroke_width=4,stroke_fill=(0,0,0))
    cache={}
    from PIL import ImageOps
    photos=[]
    CW,CH,CX,CY=960,700,60,470
    for nm in PICKS.get(vid,[]):
        im=Image.open(f"{SP}/img/{vid}/{nm}.jpg").convert("RGB")
        big=ImageOps.fit(im,(int(CW*1.15),int(CH*1.15)),Image.LANCZOS,centering=(0.5,0.3))
        bl=ImageOps.fit(im,(W,H),Image.BILINEAR).filter(ImageFilter.GaussianBlur(40))
        bl=Image.blend(bl,Image.new("RGB",(W,H),dark(c1,0.4)),0.55).convert("RGBA")
        photos.append((big,bl))
    mask=Image.new("L",(CW,CH),0); ImageDraw.Draw(mask).rounded_rectangle([0,0,CW-1,CH-1],radius=40,fill=255)
    def photo_at(i,t,seg):
        big,bl=photos[i]; z=1.0+0.13*min(1,(t-i*seg)/seg)
        w2,h2=int(CW*z),int(CH*z); cx=(big.width-w2)//2; cy=(big.height-h2)//2
        card=big.crop((cx,cy,cx+w2,cy+h2)).resize((CW,CH),Image.BILINEAR)
        return card,bl
    cf=ImageFont.truetype(FBL,112)
    def cap(ci,wi):
        k=(ci,wi)
        if k in cache: return cache[k]
        words=[w[0].upper() for w in ch[ci]]
        # wrap into lines max width
        lines=[];cur=[]
        for i,w in enumerate(words):
            t=" ".join(x for _,x in cur+[(i,w)])
            if cur and cf.getlength(t)>W-140: lines.append(cur);cur=[]
            cur.append((i,w))
        if cur: lines.append(cur)
        lh=135; img=Image.new("RGBA",(W,lh*len(lines)+40),(0,0,0,0)); dd=ImageDraw.Draw(img)
        for li,ln in enumerate(lines):
            t=" ".join(w for _,w in ln); x=(W-cf.getlength(t))/2; y=10+li*lh
            for i,w in ln:
                col=(255,230,0) if i==wi else (255,255,255)
                dd.text((x,y),w,font=cf,fill=col,stroke_width=10,stroke_fill=(0,0,0))
                x+=cf.getlength(w+" ")
        cache[k]=img; return img
    out=f"/home/user/Transfers-Joga/shorts/videos_fotos/short_{vid}_{g['tema'].replace(' ','_')}.mp4"
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-i",f"{SP}/audio/{vid}.mp3","-c:v","libx264","-preset","medium","-crf","20","-pix_fmt","yuv420p",
        "-c:a","aac","-b:a","192k","-af","apad","-shortest","-movflags","+faststart",out],stdin=subprocess.PIPE)
    for f in range(N):
        t=f/FPS
        off=int((t*40)%120)
        fr=bg.crop((0,off,W,off+H)).copy()
        if photos:
            seg=dur/len(photos); i=min(int(t/seg),len(photos)-1)
            card,bl=photo_at(i,t,seg)
            fr=Image.alpha_composite(fr,bl.copy()) if True else fr
            # crossfade from previous
            ft=t-i*seg
            if i>0 and ft<0.3:
                pc,pb=photo_at(i-1,t,seg); a=ft/0.3
                card=Image.blend(pc,card,a); fr=Image.blend(Image.alpha_composite(bg.crop((0,off,W,off+H)),pb),fr,a)
            sh=Image.new("RGBA",(CW+60,CH+60),(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle([30,30,CW+30,CH+30],radius=40,fill=(0,0,0,160))
            fr.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)),(CX-30,CY-10))
            fr.paste(card,(CX,CY),mask)
        # header slide-in
        k=min(1,t/0.35); e=1-(1-k)**3
        if e<1:
            h2=hdr.copy(); h2.putalpha(h2.getchannel("A").point(lambda v:int(v*e)))
            fr.alpha_composite(h2,(0,int(-60*(1-e))))
        else: fr.alpha_composite(hdr)
        # caption
        ci=None
        for i,c in enumerate(ch):
            if c[0][1]-0.05<=t: ci=i
        if ci is not None:
            wi=0
            for j,w in enumerate(ch[ci]):
                if w[1]-0.03<=t: wi=j
            img=cap(ci,wi); age=t-ch[ci][0][1]
            s=1.0+0.18*max(0,1-age/0.15) if age<0.15 else 1.0
            if s!=1.0: img=img.resize((int(img.width*s),int(img.height*s)),Image.BILINEAR)
            fr.alpha_composite(img,(int((W-img.width)/2),int((1300 if photos else 980)-img.height/2)))
        # progress bar
        dd=ImageDraw.Draw(fr); dd.rectangle([0,0,int(W*t/dur),12],fill=(255,230,0,255))
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close(); p.wait(); print("done",out,round(dur,1))
for v in sys.argv[1:]: render(v)
