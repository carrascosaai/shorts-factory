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
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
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
const hemi=new THREE.HemisphereLight(0x8fd8ff,0x0a1830,0.9);scene.add(hemi);
const key=new THREE.DirectionalLight(0xffffff,2.2);key.position.set(6,10,8);scene.add(key);
const rim=new THREE.DirectionalLight(0x38c8ff,2.5);rim.position.set(-8,4,-10);scene.add(rim);
const composer=new EffectComposer(renderer);
composer.addPass(new RenderPass(scene,camera));
const bloom=new UnrealBloomPass(new THREE.Vector2(W,H),0.55,0.4,0.82);composer.addPass(bloom);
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
// ---------- modelos 3D (glTF, CC0) y personajes animados ----------
const loader=new GLTFLoader(),cache={};
const loadGLTF=path=>cache[path]??=new Promise((ok,ko)=>loader.load('__MODELS__/'+path,ok,undefined,ko));
const model=async(path,{scale=1,shadows=true}={})=>{ // copia de un modelo estático
  const g=await loadGLTF(path),o=g.scene.clone(true);o.scale.setScalar(scale);
  o.traverse(m=>{if(m.isMesh){m.castShadow=shadows;m.receiveShadow=shadows}});return o};
// personaje con esqueleto: pose([[clip,tiempo,peso],...]) fija la animación exacta de ese fotograma
// (determinista: el mismo t siempre da la misma postura, imprescindible al renderizar por fotogramas)
const WEAPONS=/Knife|Crossbow|Throwable|Axe|Shield|Mug|Spellbook|Wand|Staff|Sword|Dagger/;
const actor=async(path,{scale=1,keep=[]}={})=>{ // keep: nombres de armas/objetos a dejar visibles
  const g=await loadGLTF(path),root=SkeletonUtils.clone(g.scene);root.scale.setScalar(scale);
  root.traverse(m=>{if(m.isMesh){m.castShadow=true;m.receiveShadow=true;m.frustumCulled=false;
    if(WEAPONS.test(m.name)&&!keep.includes(m.name))m.visible=false}});
  const mixer=new THREE.AnimationMixer(root),clips={};for(const c of g.animations)clips[c.name]=c;
  const pose=(list)=>{mixer.stopAllAction();
    for(const [name,time,w=1] of list){const c=clips[name];if(!c)throw new Error('clip '+name);
      const a=mixer.clipAction(c);a.play();a.setEffectiveWeight(w);a.time=c.duration?time%c.duration:0;
      if(!name.match(/Loop|Idle|ing|Running|Walking/))a.time=Math.min(time,c.duration-1e-3)}
    mixer.update(0)};
  return {root,clips,pose,names:Object.keys(clips)}};
// flecha amarilla de "mira aquí" (apunta hacia abajo; rebota sola con pointer.userData.at(t))
const pointer=(color=0xffd23f,size=1)=>{const g=new THREE.Group(),m=new THREE.MeshBasicMaterial({color,toneMapped:false,depthTest:false,transparent:true});
  const sh=new THREE.Shape();sh.moveTo(0,0);sh.lineTo(-0.5,0.55);sh.lineTo(-0.2,0.55);sh.lineTo(-0.2,1.2);sh.lineTo(0.2,1.2);sh.lineTo(0.2,0.55);sh.lineTo(0.5,0.55);sh.closePath();
  const mesh=new THREE.Mesh(new THREE.ExtrudeGeometry(sh,{depth:0.12,bevelEnabled:false}),m);mesh.renderOrder=20;
  const ol=new THREE.Mesh(mesh.geometry,new THREE.MeshBasicMaterial({color:0x111111,side:THREE.BackSide,depthTest:false}));ol.scale.setScalar(1.08);ol.renderOrder=19;
  g.add(ol,mesh);g.scale.setScalar(size);g.userData.at=(t,k=1)=>{mesh.position.y=ol.position.y=0.15*Math.abs(Math.sin(t*6));g.visible=k>0.01;
    g.scale.setScalar(size*Math.min(1,k*1.15));g.quaternion.copy(camera.quaternion)};return g};
// etiqueta amarilla con cifra ("400 KM") y bocadillo ("!!")
const badge=(text,o={})=>label(text,{color:'#111111',bg:'#ffd23f',weight:900,...o});
const bubble=(text='!!')=>{const c=document.createElement('canvas'),g=c.getContext('2d');c.width=c.height=256;
  g.fillStyle='#fff';g.strokeStyle='#222';g.lineWidth=8;g.beginPath();g.ellipse(128,110,104,84,0,0,6.283);g.moveTo(100,185);g.lineTo(90,245);g.lineTo(150,188);g.fill();g.stroke();
  g.fillStyle='#e53935';g.font='900 110px Montserrat';g.textAlign='center';g.textBaseline='middle';g.fillText(text,128,114);
  const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;
  const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:tex,transparent:true,depthTest:false,fog:false}));sp.renderOrder=21;sp.scale.set(1,1,1);return sp};
// contador dorado que sube (estilo "194.193"): sp.userData.at(k) con k 0..1 = progreso del conteo
const counter=(value,{label:sub='',prefix='',suffix='',sep=',',decimals=0}={})=>{const c=document.createElement('canvas'),g=c.getContext('2d');c.width=1024;c.height=360;
  const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;
  const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:tex,transparent:true,depthTest:false,fog:false}));sp.renderOrder=22;sp.scale.set(2.8,0.98,1);
  const fmt=v=>{const [i,d]=v.toFixed(decimals).split('.');return prefix+i.replace(/\B(?=(\d{3})+(?!\d))/g,sep)+(d?'.'+d:'')+suffix};
  const draw=v=>{g.clearRect(0,0,1024,360);g.fillStyle='rgba(15,15,18,0.82)';g.beginPath();g.roundRect(40,20,944,320,40);g.fill();
    g.strokeStyle='#b8860b';g.lineWidth=6;g.stroke();g.textAlign='center';g.textBaseline='middle';g.font='900 190px Montserrat';
    const gr=g.createLinearGradient(0,60,0,250);gr.addColorStop(0,'#fff3b0');gr.addColorStop(0.5,'#ffd23f');gr.addColorStop(1,'#c8901a');
    g.lineWidth=14;g.strokeStyle='#2a1a00';g.strokeText(fmt(v),512,sub?150:180);g.fillStyle=gr;g.fillText(fmt(v),512,sub?150:180);
    if(sub){g.font='800 54px Montserrat';g.fillStyle='#ffffff';g.fillText(sub,512,290)}tex.needsUpdate=true};
  let last=null;sp.userData.at=(k)=>{k=clamp(k,0,1);const v=value*(1-Math.pow(1-k,3));const key=v.toFixed(decimals);
    sp.visible=k>0;if(key!==last){draw(v);last=key}};return sp};
// sello rojo que cae de golpe ("¿REAL?"): sp.userData.at(k) con k 0..1 desde que aparece
const stamp=(text,{color='#e53935',rot=-0.18}={})=>{const c=document.createElement('canvas'),g=c.getContext('2d');g.font='900 120px Montserrat';
  const w=Math.ceil(g.measureText(text).width)+120;c.width=w;c.height=220;g.font='900 120px Montserrat';
  g.strokeStyle=color;g.lineWidth=14;g.beginPath();g.roundRect(14,14,w-28,192,22);g.stroke();g.fillStyle=color;g.textAlign='center';g.textBaseline='middle';g.fillText(text,w/2,116);
  g.globalCompositeOperation='destination-out';for(let i=0;i<260;i++){g.globalAlpha=Math.random()*0.6;g.fillRect(Math.random()*w,Math.random()*220,3+Math.random()*6,2+Math.random()*4)}
  const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;
  const mat=new THREE.SpriteMaterial({map:tex,transparent:true,depthTest:false,fog:false,rotation:rot});const sp=new THREE.Sprite(mat);sp.renderOrder=23;
  const base=[w/220*0.8,0.8];sp.userData.at=(k)=>{sp.visible=k>0;const e=k<0.25?2.2-1.2*ease(k/0.25):1;sp.scale.set(base[0]*e,base[1]*e,1);mat.opacity=Math.min(1,k*6)};return sp};
// silueta negra con borde brillante (personas anónimas, nunca caras): silhouette(actor.root,'#ffd23f')
// devuelve el root; root.userData.glow(k) ajusta la intensidad del borde (0 = silueta pura)
const silhouette=(root,glow='#ffd23f')=>{const u={gc:{value:new THREE.Color(glow)},gk:{value:1}};
  const mat=new THREE.MeshLambertMaterial({color:0x000000});
  mat.onBeforeCompile=sh=>{Object.assign(sh.uniforms,u);
    sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vN;varying vec3 vV;')
      .replace('#include <project_vertex>','#include <project_vertex>\nvN=normalize(normalMatrix*objectNormal);vV=-mvPosition.xyz;');
    sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nuniform vec3 gc;uniform float gk;varying vec3 vN;varying vec3 vV;')
      .replace('#include <dithering_fragment>','#include <dithering_fragment>\nfloat fr=pow(1.0-abs(dot(normalize(vN),normalize(vV))),5.0);gl_FragColor.rgb+=gc*fr*1.1*gk;')};
  root.traverse(o=>{if(o.isMesh||o.isSkinnedMesh)o.material=mat});root.userData.glow=k=>{u.gk.value=k};return root};
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
const ctx={THREE,scene,camera,renderer,B,beatEnd,prog,ease,clamp,label,arrow,edges,total:DATA.total,
  hemi,key,rim,bloom,loadGLTF,model,actor,pointer,badge,bubble,counter,stamp,silhouette};
const update=await build(ctx);
window.renderAt=t=>{window.__t=t;update(t);composer.render()};
window.__ready=true;
</script></body></html>"""


ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        "--allow-file-access-from-files", "--no-sandbox"]


class _Server:
    """Servidor HTTP local y temporal sobre la raíz del proyecto (los modelos glTF se cargan con fetch)."""

    def __enter__(self):
        import functools, http.server, threading
        h = functools.partial(_QuietHandler, directory=str(ROOT.resolve()))
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        return self

    def __exit__(self, *a):
        self.httpd.shutdown()


import http.server as _hs


class _QuietHandler(_hs.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def page_html(base: str, scene: str, beat_starts: list[float], total: float, W: int, H: int) -> str:
    return (HTML.replace("__JS__", f"{base}/assets/js").replace("__MODELS__", f"{base}/assets/models")
            .replace("__SCENE__", f"{base}/assets/scenes/{scene}.js")
            .replace("__W__", str(W)).replace("__H__", str(H))
            .replace("__DATA__", json.dumps({"beats": beat_starts, "total": total})))


def open_page(p, base: str, scene: str, beat_starts, total, W, H):
    """Abre la escena en Chromium y espera a que esté lista; devuelve (browser, page, errores)."""
    try:
        b = p.chromium.launch(args=ARGS)
    except Exception:
        import glob
        exe = sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))[-1]
        b = p.chromium.launch(executable_path=exe, args=ARGS)
    html = page_html(base, scene, beat_starts, total, W, H)
    pg = b.new_page(viewport={"width": W, "height": H})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    url = base + "/__scene__.html"  # misma procedencia que los modelos y el JS
    pg.route(url, lambda r: r.fulfill(body=html, content_type="text/html; charset=utf-8"))
    pg.goto(url)
    try:
        pg.wait_for_function("window.__ready === true", timeout=120000)
    except Exception:
        b.close()
        raise RuntimeError(f"La escena 3D no cargó: {errors[:5]}")
    return b, pg, errors


def render_scene(scene: str, beat_starts: list[float], total: float, out: Path,
                 W: int = 1080, H: int = 1920, fps: int = 30) -> Path:
    from playwright.sync_api import sync_playwright

    n = int(total * fps) + 1
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps),
         "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
         "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    with _Server() as srv, sync_playwright() as p:
        b, pg, errors = open_page(p, srv.base, scene, beat_starts, total, W, H)
        canvas = pg.locator("canvas")
        for i in range(n):
            pg.evaluate(f"renderAt({i / fps})")
            enc.stdin.write(canvas.screenshot(type="jpeg", quality=93))
        b.close()
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("ffmpeg falló al codificar la escena 3D")
    return out
