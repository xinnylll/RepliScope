"""Regenerate the self-contained figure. No external styles, fonts, or scripts."""
from pathlib import Path
from html import escape
import sys

PAPER="#ffffff"
INK="#122e40"
DIM="#425d6b"
TEAL="#006959"
RULE="#c9d7da"
ACCESS="#006959"
TINT="#edf5f2"
stages=[
    ("Select sources",("Research question","and source catalog"),("Choose documents","to inspect"),("Remove notebook","outputs and profile W"),"job.json"),
    ("Audit the method",("Caption, source code","and record profile"),("Compare rules and","review discrepancies"),("Trace dependencies","of plotted variables"),"assessment.json"),
    ("Lock and run",("Expressions written","by the model"),("Revise invalid code","before locking"),("Seal the plan and","compute every series"),"estimates.json"),
    ("Compare results",("Sealed estimates and","published points"),("Choose a diagnostic","and draft findings"),("Join by team size and","check numerical claims"),"point_errors.csv"),
]


def figure():
    svg=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" role="img" aria-labelledby="workflow-title workflow-desc">
    <title id="workflow-title">RepliScope from primary evidence to pointwise checks</title>
    <desc id="workflow-desc">A model selects and audits sources, writes a program, and a numerical executor seals its estimates before opening publisher values for comparison.</desc>
    <defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto-start-reverse"><path fill="#425d6b" d="M0,1 L7,4 L0,7 Z"/></marker></defs>
    <style>text{font-family:Arial,sans-serif}.head{font-family:Georgia,"Times New Roman",serif}.data{font-family:Consolas,"Courier New",monospace}.tag{letter-spacing:1.45px}</style>''']
    def t(x,y,txt,size=18,color=INK,w=400,anchor='start',css=''):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{w}" text-anchor="{anchor}" class="{css}">{escape(txt)}</text>')
    def rect(x,y,w,h,fill,stroke='none',r=0):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" />')
    def line(x,y,u,v,color=RULE,weight=1,extra=""):
        svg.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{color}" stroke-width="{weight}" {extra}/>')
    rect(0,0,1280,720,PAPER)
    for i in range(3):rect(52+i*8,48-i*6,5,10+i*6,TEAL)
    t(88,58,"RepliScope",22,INK,700)
    t(1228,56,"SYSTEM DESIGN    /    PROJECT 2",14,DIM,700,'end','tag')
    line(52,76,1228,76,INK,1.5)
    t(52,132,"From primary evidence to pointwise checks",42,INK,700,css='head')
    t(52,169,"The agent chooses how to reproduce the curves. The executor records its estimates before the comparison table opens.",19,DIM)
    for i in range(3):
        x=312+i*264
        line(x+116,238,x+148,238,DIM,1.8,'marker-end="url(#arrow)"')
    rect(728,276,224,272,TINT)
    for y in [276,348,420,492,548]:line(52,y,1228,y)
    for y,s in [(317,"Input"),(389,"Model"),(461,"Program"),(527,"Evidence")]:
        t(52,y,s,18,DIM,700)
    for i,(name,inp,agent,tool,artifact) in enumerate(stages):
        x=312+264*i
        focus=i==2
        bg=TEAL if focus else PAPER
        rect(x-112,208,224,60,bg,TEAL if focus else DIM,6)
        t(x,245,f"0{i+1}   "+name,19,PAPER if focus else INK,700,'middle')
        for j,content in enumerate([inp,agent,tool]):
            for a,s in enumerate(content):t(x,307+72*j+23*a,s,18,INK,400,'middle')
        t(x,527,artifact,16.5,TEAL if focus else DIM,700 if focus else 400,'middle','data')
    line(200,580,972,580,DIM,2)
    line(200,572,200,588,DIM,2)
    line(978,580,1216,580,ACCESS,2)
    line(1216,572,1216,588,ACCESS,2)
    rect(972,570,6,20,ACCESS)
    t(588,609,"PUBLISHER VALUES WITHHELD",14,DIM,700,'middle','tag')
    t(1100,609,"VALUES RELEASED",14,ACCESS,700,'middle','tag')
    line(52,640,1228,640)
    t(52,677,"Version control",17,INK,700)
    t(204,677,"Any change after locking needs a new run, a reason and the prior record hash. The previous result stays available.",17,DIM)
    svg.append("</svg>")
    return "\n".join(svg)


if __name__=="__main__":
    html='''<!doctype html><html lang="en"><meta charset="utf-8"><title>RepliScope | System design</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>*{box-sizing:border-box}body,html{margin:0;background:#fff}body{max-width:1600px;margin:auto}svg{display:block;width:100%;height:auto}@page{size:1280px 720px;margin:0}@media print{body{margin:0;max-width:none}svg{width:1280px;height:720px}}</style><body>'''+figure()+"</body></html>"
    dest=Path(sys.argv[1] if len(sys.argv)>1 else "deliverables/workflow.html")
    dest.write_text(html,encoding="utf8")

