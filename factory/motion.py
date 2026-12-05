"""Capa de animación hecha con código (HTML5 canvas renderizado fotograma a fotograma con Chromium).

Se pinta ENCIMA de las imágenes IA y da al vídeo vida propia:
  - partículas según el ambiente del vídeo (lluvia, chispas, polvo, burbujas, nieve, brasas);
  - destellos de luz en los golpes (rayos, explosiones, revelaciones);
  - rótulos de capítulo animados ("STRIKE 1 · 1942");
  - números que cuentan hasta su valor ("1 in 15,000");
  - barra de progreso fina arriba (sensación de avance → más retención).

Cada beat del guion puede llevar "overlay": {"type": "chapter", "text": "...", "sub": "..."} o
{"type": "counter", "value": 15000, "prefix": "1 in ", "suffix": "", "label": "..."}.
El guion entero puede llevar "mood": rain | sparks | dust | bubbles | snow | embers | none.
Todo es gratis y sin límites: no usa ninguna API.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

HTML = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:transparent;overflow:hidden}
canvas{display:block}
</style></head><body><canvas id="c"></canvas><script>
const W=__W__,H=__H__,D=__DATA__;
const c=document.getElementById('c');c.width=W;c.height=H;const g=c.getContext('2d');
// generador pseudoaleatorio con semilla: mismo vídeo = mismas partículas
function rng(s){return function(){s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);
 t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const R=rng(12345),N={rain:260,sparks:70,dust:90,bubbles:60,snow:140,embers:80,none:0}[D.mood||'none']||0;
const P=[];for(let i=0;i<N;i++)P.push({x:R()*W,y:R()*H,s:R(),p:R()*6.28});
const ease=t=>t<0?0:t>1?1:1-Math.pow(1-t,3), easeIO=t=>t<0?0:t>1?1:(t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2);
function particles(t){
 const m=D.mood;
 for(const q of P){
  let x,y,a;
  if(m==='rain'){y=(q.y+t*(1400+900*q.s))%(H+200)-100;x=(q.x+t*120)%W;
   g.strokeStyle=`rgba(200,220,255,${.10+.22*q.s})`;g.lineWidth=1+1.5*q.s;
   g.beginPath();g.moveTo(x,y);g.lineTo(x-6-6*q.s,y-40-40*q.s);g.stroke();continue}
  if(m==='bubbles'){y=H-((H-q.y+t*(60+120*q.s))%(H+60));x=q.x+Math.sin(t*1.5+q.p)*18;
   g.strokeStyle=`rgba(200,240,255,${.25+.3*q.s})`;g.lineWidth=2;g.beginPath();
   g.arc(x,y,3+9*q.s,0,6.28);g.stroke();continue}
  if(m==='snow'){y=(q.y+t*(50+90*q.s))%H;x=(q.x+Math.sin(t+q.p)*30)%W;a=.35+.5*q.s;
   g.fillStyle=`rgba(255,255,255,${a})`;g.beginPath();g.arc(x,y,1.5+3*q.s,0,6.28);g.fill();continue}
  if(m==='embers'||m==='sparks'){const sp=m==='sparks'?260:90;
   y=H-((H-q.y+t*(sp*(.5+q.s)))%(H+40));x=q.x+Math.sin(t*2+q.p)*25;
   a=(.4+.6*Math.abs(Math.sin(t*3+q.p)))*(.4+.6*q.s);
   const r=1.5+3.5*q.s;const gr=g.createRadialGradient(x,y,0,x,y,r*4);
   gr.addColorStop(0,`rgba(255,200,120,${a})`);gr.addColorStop(1,'rgba(255,120,40,0)');
   g.fillStyle=gr;g.beginPath();g.arc(x,y,r*4,0,6.28);g.fill();continue}
  // dust (motas flotando en la luz)
  x=(q.x+t*(8+20*q.s)+Math.sin(t*.7+q.p)*20)%W;y=(q.y+Math.cos(t*.5+q.p)*25+t*6)%H;
  a=.15+.35*Math.abs(Math.sin(t*.8+q.p));g.fillStyle=`rgba(255,245,225,${a})`;
  g.beginPath();g.arc(x,y,1+2.5*q.s,0,6.28);g.fill();
 }
}
function flashes(t){ // destello doble y rápido, como un rayo de verdad
 for(const f of D.flashes){const d=t-f;if(d<-0.01||d>0.7)continue;
  let a=0;if(d<0.06)a=.85;else if(d<0.12)a=.15;else if(d<0.18)a=.6;else a=.6*Math.exp(-(d-.18)*7);
  g.fillStyle=`rgba(225,235,255,${a})`;g.fillRect(0,0,W,H)}
}
function fmt(n){return Math.round(n).toLocaleString('en-US')}
function card(t,o){
 const d=t-o.start,dur=o.end-o.start;if(d<0||d>dur)return;
 const inn=ease(d/0.35),out=1-ease((d-(dur-0.3))/0.3),k=Math.min(inn,out);if(k<=0)return;
 g.save();g.globalAlpha=k;const y=H*0.70+(1-inn)*40;g.textAlign='center';
 g.shadowColor='rgba(0,0,0,.7)';g.shadowBlur=24;
 if(o.type==='chapter'){
  g.font='800 104px Montserrat';g.fillStyle='#fff';
  const tx=o.text.toUpperCase(),tw=g.measureText(tx).width;
  g.fillText(tx,W/2,y);
  g.shadowBlur=0;g.fillStyle='#ffd23f';const lw=tw*easeIO((d-.1)/.5);g.fillRect(W/2-lw/2,y+26,lw,7);
  if(o.sub){g.shadowBlur=18;g.font='600 54px Montserrat';g.fillStyle='rgba(255,255,255,.88)';
   g.fillText(o.sub,W/2,y+100)}
 }else if(o.type==='counter'){
  const v=o.value*easeIO(d/Math.min(1.2,dur*.6));
  g.font='900 150px Montserrat';g.fillStyle='#ffd23f';
  g.fillText((o.prefix||'')+fmt(v)+(o.suffix||''),W/2,y);
  if(o.label){g.font='600 52px Montserrat';g.fillStyle='#fff';g.fillText(o.label,W/2,y+90)}
 }
 g.restore();
}
window.renderAt=function(t){
 g.clearRect(0,0,W,H);particles(t);flashes(t);for(const o of D.overlays)card(t,o);
 // barra de progreso
 g.fillStyle='rgba(255,255,255,.18)';g.fillRect(0,0,W,8);
 g.fillStyle='#ffd23f';g.fillRect(0,0,W*Math.min(t/D.total,1),8);
};
</script></body></html>"""


def build_plan(beats: list[dict], times: list[tuple[float, float]], words: list[dict],
               mood: str, total: float) -> dict:
    overlays, flashes = [], []
    for b, (s, e) in zip(beats, times):
        if b.get("sfx") in ("thunder", "impact"):
            flashes.append(round(s, 3))
        o = b.get("overlay")
        if o and o.get("type") in ("chapter", "counter"):
            overlays.append({**o, "start": s + 0.05, "end": min(e, s + 2.6)})
    return {"mood": mood or "none", "flashes": flashes, "overlays": overlays, "total": total}


def render_overlay(plan: dict, out: Path, W: int, H: int, fps: int) -> Path:
    """Renderiza la capa animada con transparencia (ProRes 4444 con canal alfa)."""
    from playwright.sync_api import sync_playwright

    html = out.with_suffix(".html")
    html.write_text(HTML.replace("__W__", str(W)).replace("__H__", str(H))
                    .replace("__DATA__", json.dumps(plan)), encoding="utf-8")
    n = int(plan["total"] * fps) + 1
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps),
         "-c:v", "png", "-i", "-", "-c:v", "prores_ks", "-profile:v", "4444",
         "-pix_fmt", "yuva444p10le", str(out)], stdin=subprocess.PIPE)
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:  # navegador preinstalado (contenedor de Claude Code)
            import glob
            exe = sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))[-1]
            b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.goto(html.resolve().as_uri())
        pg.evaluate("document.fonts.ready")
        for i in range(n):
            pg.evaluate(f"renderAt({i / fps})")
            enc.stdin.write(pg.locator("canvas").screenshot(omit_background=True, type="png"))
        b.close()
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("ffmpeg falló al codificar la capa animada")
    return out
