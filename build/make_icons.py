from PIL import Image, ImageDraw, ImageFilter
import math, sys
S=1024
def bg(size, radius=None):
    # vertical gradient deep green
    im=Image.new('RGB',(size,size))
    top=(26,110,72); bot=(9,46,29)
    d=ImageDraw.Draw(im)
    for y in range(size):
        t=y/(size-1); d.line([(0,y),(size,y)],fill=tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3)))
    # subtle yard lines
    ov=Image.new('RGBA',(size,size),(0,0,0,0)); od=ImageDraw.Draw(ov)
    for k in range(1,6):
        x=int(size*k/6); od.rectangle([x-size//200,0,x+size//200,size],fill=(255,255,255,22))
    im=Image.alpha_composite(im.convert('RGBA'),ov)
    return im
def glyph(size, scale):
    g=Image.new('RGBA',(size,size),(0,0,0,0))
    c=size/2; u=size*scale
    # sun top-right
    sx,sy,sr=c+u*0.25,c-u*0.25,u*0.11
    glow=Image.new('RGBA',(size,size),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    gd.ellipse([sx-sr*1.7,sy-sr*1.7,sx+sr*1.7,sy+sr*1.7],fill=(255,196,40,90))
    g=Image.alpha_composite(g,glow.filter(ImageFilter.GaussianBlur(size/30))); d=ImageDraw.Draw(g)
    rw=max(3,int(u*0.03))
    for i in range(8):
        a=i*math.pi/4+math.pi/8; r1,r2=sr*1.35,sr*1.75
        p1=(sx+r1*math.cos(a),sy+r1*math.sin(a)); p2=(sx+r2*math.cos(a),sy+r2*math.sin(a))
        d.line([p1,p2],fill=(255,206,51),width=rw)
        for p in (p1,p2): d.ellipse([p[0]-rw/2,p[1]-rw/2,p[0]+rw/2,p[1]+rw/2],fill=(255,206,51))
    d.ellipse([sx-sr,sy-sr,sx+sr,sy+sr],fill=(255,206,51))
    # football centred lower-left, tilted 35 deg up to the right
    bx,by=c-u*0.1,c+u*0.12; L,H=u*0.40,u*0.20; ang=math.radians(-40)
    def P(x,y):
        return (bx+x*math.cos(ang)-y*math.sin(ang), by+x*math.sin(ang)+y*math.cos(ang))
    N=120; pts=[]; R=(L*L+H*H)/(2*H); arc=lambda x: math.sqrt(max(0,R*R-x*x))-(R-H)
    for i in range(N+1):
        t=-1+2*i/N; pts.append(P(t*L, -arc(t*L)))
    for i in range(N+1):
        t=1-2*i/N; pts.append(P(t*L, arc(t*L)))
    sh=Image.new('RGBA',(size,size),(0,0,0,0)); ImageDraw.Draw(sh).polygon([(x+u*0.015,y+u*0.03) for x,y in pts],fill=(0,0,0,110))
    g=Image.alpha_composite(g,sh.filter(ImageFilter.GaussianBlur(size/70)))
    d=ImageDraw.Draw(g)
    d.polygon(pts,fill=(255,255,255))
    gr=(15,66,41); lw=max(3,int(u*0.026))
    def seg(a,b):
        d.line([P(*a),P(*b)],fill=gr,width=lw)
        for q in (a,b):
            x,y=P(*q); d.ellipse([x-lw/2,y-lw/2,x+lw/2,y+lw/2],fill=gr)
    seg((-L*0.3,0),(L*0.3,0))
    for k in (-2,-1,0,1,2): seg((k*L*0.13,-H*0.26),(k*L*0.13,H*0.26))
    for s in (-1,1):
        x=s*L*0.62; hh=arc(x)*0.78; seg((x,-hh),(x,hh))
    return g
out=sys.argv[1]
full=Image.alpha_composite(bg(S),glyph(S,0.92)).convert('RGB')
mask=Image.alpha_composite(bg(S),glyph(S,0.66)).convert('RGB')
full.save(out+'/master.png')
for n in (512,192):
    full.resize((n,n),Image.LANCZOS).save(f'{out}/icon-{n}.png')
    mask.resize((n,n),Image.LANCZOS).save(f'{out}/maskable-{n}.png')
full.resize((180,180),Image.LANCZOS).save(f'{out}/apple-touch-icon.png')
full.resize((32,32),Image.LANCZOS).save(f'{out}/favicon-32.png')
# iOS launch screens: green gradient + centered icon with rounded corners
logo=full.resize((300,300),Image.LANCZOS)
rm=Image.new('L',(300,300),0); ImageDraw.Draw(rm).rounded_rectangle([0,0,299,299],radius=68,fill=255)
for w,h in [(1320,2868),(1206,2622),(1290,2796),(1179,2556),(1284,2778),(1170,2532),(1125,2436),(1242,2688),(828,1792),(750,1334)]:
    im=Image.new('RGB',(w,h),(13,19,16))
    im.paste(logo,((w-300)//2,(h-300)//2-60),rm)
    im.save(f'{out}/launch-{w}x{h}.png')
