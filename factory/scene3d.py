"""Escenas 3D programadas (three.js) renderizadas fotograma a fotograma con Chromium.

Es la técnica de los vídeos "explicativos" de calidad: el vídeo no es una imagen IA con zoom,
es una escena 3D de verdad (objetos, flechas, partículas, etiquetas dentro de la escena, cámara
en movimiento, brillo/bloom). Cada escena es un módulo JS en assets/scenes/<nombre>.js que exporta
build(ctx) y devuelve update(t). Claude escribe escenas nuevas cuando un guion lo necesita.

Gratis e ilimitado: solo usa la CPU.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .common import ROOT

HTML = r"""<!doctype html><html><head><meta charset="utf-8">
<style>html,body{margin:0;background:#050b16;overflow:hidden}</style>
<script type="importmap">{"imports":{"three":"__JS__/three.module.js","three/addons/":"__JS__/addons/"}}</script>
</head><body><script type="module">
import * as THREE from 'three';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {build} from '__SCENE__';

const W=__W__,H=__H__,DATA=__DATA__;
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setSize(W,H);renderer.setPixelRatio(1);
renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;
document.body.appendChild(renderer.domElement);
const scene=new THREE.Scene();
scene.background=new THREE.Color(0x050b16);scene.fog=new THREE.FogExp2(0x050b16,0.035);
const camera=new THREE.PerspectiveCamera(38,W/H,0.1,400);
const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromScene(new RoomEnvironment(),0.04).texture;scene.environmentIntensity=0.55;
scene.add(new THREE.HemisphereLight(0x8fd8ff,0x0a1830,0.9));
const key=new THREE.DirectionalLight(0xffffff,2.2);key.position.set(6,10,8);scene.add(key);
const rim=new THREE.DirectionalLight(0x38c8ff,2.5);rim.position.set(-8,4,-10);scene.add(rim);
const composer=new EffectComposer(renderer);
composer.addPass(new RenderPass(scene,camera));
composer.addPass(new UnrealBloomPass(new THREE.Vector2(W,H),0.55,0.4,0.82));
composer.addPass(new OutputPass());

// ---------- utilidades para las escenas ----------
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const ease=x=>{x=clamp(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2};
const B=DATA.beats; // inicio de cada beat (s)
const beatEnd=i=>i+1<B.length?B[i+1]:DATA.total;
const prog=(i,d)=>clamp((window.__t-B[i])/(d??(beatEnd(i)-B[i])));   // 0..1 dentro del beat i
const label=(text,{color='#ffffff',size=64,weight=700,bg=null}={})=>{
  const c=document.createElement('canvas'),g=c.getContext('2d');
  g.font=`${weight} ${size}px Montserrat`;const w=Math.ceil(g.measureText(text).width)+40,h=size+36;
  c.width=w;c.height=h;g.font=`${weight} ${size}px Montserrat`;
  if(bg){g.fillStyle=bg;g.beginPath();g.roundRect(0,0,w,h,18);g.fill()}
  g.fillStyle=color;g.textBaseline='middle';g.fillText(text,20,h/2+2);
  const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;
  const s=new THREE.Sprite(new THREE.SpriteMaterial({map:tex,transparent:true,depthTest:false,fog:false}));
  s.scale.set(w/h*0.55,0.55,1);s.renderOrder=10;return s};
const arrow=(color,len=2)=>{ // flecha brillante (cuerpo + punta) que apunta a +Y
  const grp=new THREE.Group(),m=new THREE.MeshBasicMaterial({color,toneMapped:false,transparent:true});
  const body=new THREE.Mesh(new THREE.CylinderGeometry(0.06,0.06,1,16),m);
  const head=new THREE.Mesh(new THREE.ConeGeometry(0.18,0.42,24),m);
  grp.add(body,head);grp.userData.set=(L)=>{L=Math.max(L,0.001);body.scale.y=L;body.position.y=L/2;
    head.position.y=L+0.2;grp.visible=L>0.02};grp.userData.mat=m;grp.userData.set(len);return grp};
const edges=(mesh,color=0x6fe3ff,op=0.9)=>{const l=new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry,30),
  new THREE.LineBasicMaterial({color,transparent:true,opacity:op,toneMapped:false}));mesh.add(l);return l};
const ctx={THREE,scene,camera,renderer,B,beatEnd,prog,ease,clamp,label,arrow,edges,total:DATA.total};
const update=await build(ctx);
window.renderAt=t=>{window.__t=t;update(t);composer.render()};
window.__ready=true;
</script></body></html>"""


def render_scene(scene: str, beat_starts: list[float], total: float, out: Path,
                 W: int = 1080, H: int = 1920, fps: int = 30) -> Path:
    from playwright.sync_api import sync_playwright

    js = (ROOT / "assets" / "js").resolve().as_uri()
    mod = (ROOT / "assets" / "scenes" / f"{scene}.js").resolve().as_uri()
    page = out.with_suffix(".html")
    page.write_text(HTML.replace("__JS__", js).replace("__SCENE__", mod)
                    .replace("__W__", str(W)).replace("__H__", str(H))
                    .replace("__DATA__", json.dumps({"beats": beat_starts, "total": total})),
                    encoding="utf-8")
    n = int(total * fps) + 1
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps),
         "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
         "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    with sync_playwright() as p:
        args = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                "--allow-file-access-from-files", "--no-sandbox"]
        try:
            b = p.chromium.launch(args=args)
        except Exception:
            import glob
            exe = sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))[-1]
            b = p.chromium.launch(executable_path=exe, args=args)
        pg = b.new_page(viewport={"width": W, "height": H})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.goto(page.resolve().as_uri())
        try:
            pg.wait_for_function("window.__ready === true", timeout=60000)
        except Exception:
            raise RuntimeError(f"La escena 3D no cargó: {errors[:5]}")
        canvas = pg.locator("canvas")
        for i in range(n):
            pg.evaluate(f"renderAt({i / fps})")
            enc.stdin.write(canvas.screenshot(type="jpeg", quality=93))
        b.close()
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("ffmpeg falló al codificar la escena 3D")
    return out
