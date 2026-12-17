"""Shared report composition. Coordinates are in points from the top edge."""
from pathlib import Path
import math
import re
import reportlab
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

W,H=A4
L,R=44,W-44
B=R-L
INK='#122e40'
TEAL='#006959'
RED='#a83e18'
SOFT='#edf5f2'
RULE='#c9d7da'
DIM='#425d6b'
PAPER='#ffffff'
PALE='#f1f5f6'
CORAL='#fbe9dd'
fonts=Path(reportlab.__file__).parent/'fonts'
pdfmetrics.registerFont(TTFont('VS',str(fonts/'Vera.ttf')))
pdfmetrics.registerFont(TTFont('VB',str(fonts/'VeraBd.ttf')))


def clean(s):
    return re.sub(r'\s+',' ',s.replace('**','').replace(chr(96),'')).strip()


def width(t,size,font):
    return pdfmetrics.stringWidth(t,font,size)


def lines(s,maxw,size,font):
    parts=[]
    for w in clean(s).split(' '):
        if parts and width(parts[-1]+' '+w,size,font)<=maxw:
            parts[-1]+=' '+w
        else:
            parts.append(w)
    return parts


class Page:
    def __init__(self,path,title,n):
        self.c=Canvas(str(path),pagesize=A4,pageCompression=1,invariant=1)
        self.c.setTitle(title)
        self.c.setAuthor('RepliScope')
        self.n=n
        self.i=0
        self.foot=''
        self.c.setLineJoin(1)

    def txt(self,x,t,s,size=10,font='VS',color=INK,align='left',limit=None):
        s=str(s)
        a=width(s,size,font)
        if limit and a>limit:
            size*=limit/a
            if size<6.2: raise ValueError('Layout too tight: '+s)
            a=width(s,size,font)
        xx=x-({'left':0,'right':a,'center':a/2}[align])
        if xx<0 or xx+a>W+.01 or t>H-10 or t<5:
            raise ValueError('Outside page: '+s)
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font,size)
        self.c.drawString(xx,H-t,s)

    def block(self,x,t,text,w,bottom,size=10,leading=15,font='VS',color=INK):
        for _ in range(20):
            ss=lines(text,w,size,font)
            if (t+(len(ss)-1)*leading<=bottom and max(width(z,size,font) for z in ss)<=w+.1):
                break
            size-=.2
            leading-=.26
            if size<7: raise ValueError("Overflow: "+text)
        for z in ss:
            self.txt(x,t,z,size,font,color)
            t+=leading
        return t

    def line(self,x,y,x1,y1,color=RULE,size=.65):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(size)
        self.c.line(x,H-y,x1,H-y1)

    def rect(self,x,t,w,h,color):
        self.c.setFillColor(HexColor(color))
        self.c.rect(x,H-t-h,w,h,fill=1,stroke=0)

    def dot(self,x,t,color,r=2,hollow=False):
        self.c.setStrokeColor(HexColor(color))
        self.c.setFillColor(HexColor(PAPER if hollow else color))
        self.c.setLineWidth(.95)
        self.c.circle(x,H-t,r,stroke=1,fill=1)

    def link(self,x,t,s,url,w):
        self.txt(x,t,s,8.6,'VB',TEAL,limit=w)
        self.c.linkURL(url,(x,H-t-3,x+w,H-t+10),relative=0,thickness=0)

    def begin(self,tag,title,sub,slug='REPRODUCTION   /   FIG. 2a'):
        if self.i: self.c.showPage()
        self.i+=1
        for j,hh in enumerate([8,13,19]):
            self.rect(L+j*4.6,46-hh,2.8,hh,TEAL)
        self.txt(L+20,45,'RepliScope',13,'VB')
        self.txt(R,44,slug,8,'VB',DIM,'right')
        self.line(L,59,R,59,INK,1)
        self.txt(L,87,tag.upper(),8.4,'VB',TEAL)
        self.txt(L,121,title,26,'Times-Bold',INK,limit=B)
        self.block(L,145,sub,B,179,10.3,14.5,'VS',DIM)
        self.line(L,793,R,793)
        self.txt(L,811,self.foot,7.5,'VS',DIM,limit=440)
        self.txt(R,811,f"{self.i:02d}    /    {self.n:02d}",8.5,'VB',INK,'right')

    def head(self,x,t,s):
        self.txt(x,t,s,13.5,'VB')

    def done(self):
        if self.i!=self.n: raise ValueError('Wrong page count')
        self.c.save()


def bounds(seq):
    lo,hi=min(seq),max(seq)
    span=hi-lo or 1
    unit=10**math.floor(math.log10(span/4))
    step=min((1,2,2.5,4,5,10),key=lambda n:abs(n*unit-span/4))*unit
    a=math.floor((lo-span*.03)/step)
    b=math.ceil((hi+span*.03)/step)
    return [j*step for j in range(a,b+1)]


def panel(p,x,t,w,h,title,points,color,alternate=None,band=True):
    p.txt(x,t,title,10,'VB',INK,limit=w)
    x0=x+27
    x1=x+w-10
    y0=t+22
    y1=t+h-30
    vals=[v for q in points for v in [q["estimate"],q["source"],q['low'],q['high']] if v is not None]
    if alternate:vals.extend(q["estimate"] for q in alternate)
    ticks=bounds(vals)
    X=lambda i:x0+i*(x1-x0)/(len(points)-1)
    Y=lambda y:y1-(y-ticks[0])/(ticks[-1]-ticks[0])*(y1-y0)
    for y in ticks:
        p.line(x0-3,Y(y),x1+3,Y(y))
        p.txt(x0-6,Y(y)+2.8,f"{y:g}",7.6,'VS',DIM,'right')
    if band and all(q['low'] is not None for q in points):
        path=p.c.beginPath()
        path.moveTo(X(0),H-Y(points[0]["low"]))
        for i,q in enumerate(points):path.lineTo(X(i),H-Y(q['low']))
        for i,q in reversed(list(enumerate(points))):path.lineTo(X(i),H-Y(q['high']))
        path.close()
        p.c.setFillColor(HexColor('#bee3d8' if color==TEAL else '#f3cdb6'))
        p.c.drawPath(path,stroke=0,fill=1)
    for i,q in enumerate(points):
        p.txt(X(i),y1+12,q["team"],7.4,"VS",DIM,"center")
        if i:
            p.line(X(i-1),Y(points[i-1]['estimate']),X(i),Y(q['estimate']),color,1.75)
        if alternate:
            if i:p.line(X(i-1),Y(alternate[i-1]['estimate']),X(i),Y(alternate[i]['estimate']),DIM,1.2)
            p.rect(X(i)-1.95,Y(alternate[i]['estimate'])-1.95,3.9,3.9,DIM)
    for i,q in enumerate(points):
        p.dot(X(i),Y(q['source']),INK,3.2,True)
        p.dot(X(i),Y(q['estimate']),color,1.45)
    p.txt((x0+x1)/2,y1+27,'Authors per article',8,'VS',DIM,'center')

