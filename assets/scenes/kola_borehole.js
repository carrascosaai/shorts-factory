// Kola Superdeep Borehole: Arctic surface, a 9-inch hole, cross-section of the crust with a drill
// going 12,262 m down, comparison with Everest (upside down) and the ocean trench, heat, and the
// crust scale (only ~1/3). Original treatment. Characters: KayKit (CC0) as anonymous silhouettes.
// Deep scale: 1 unit = 100 m. Surface props are drawn at human scale near the origin.
export async function build(ctx){
  const {THREE,scene,camera,B,ease,clamp,label,badge,pointer,actor,silhouette,counter,stamp,hemi,key,rim,bloom,total}=ctx;
  const T=i=>B[i]??total;
  const lerp=(a,b,k)=>a+(b-a)*k, V=(x,y,z)=>new THREE.Vector3(x,y,z);
  let seed=5;const rnd=()=>{seed=(seed*16807)%2147483647;return (seed-1)/2147483646};
  const DEPTH=122.62, OCEAN=109.35, EVEREST=88.49, CRUST=350;

  // ---------- ambiente: Ártico gris azulado ----------
  scene.background=new THREE.Color(0x5f7892);camera.far=3000;camera.updateProjectionMatrix();scene.fog=new THREE.Fog(0xb7c7d6,400,1400);
  hemi.color.set(0xe8f2ff);hemi.groundColor.set(0x3a3a44);hemi.intensity=0.75;
  key.color.set(0xfff4e6);key.intensity=1.6;key.position.set(-8,14,12);rim.intensity=0.6;rim.color.set(0x9fd8ff);
  bloom.strength=0.25;bloom.threshold=0.97;scene.environmentIntensity=0.4;
  scene.add(camera);

  // ---------- corte de la corteza: capas de roca (cara frontal en z=0) ----------
  const layers=[[0,-12,0xb9b2a8],[-12,-45,0x8f8a86],[-45,-80,0x9c7f78],[-80,-110,0x7a6f6c],[-110,-170,0x6b5f62],[-170,-260,0x5d5560],[-260,-CRUST,0x4e4a58]];
  const rockMats=[];
  for(const [y0,y1,c] of layers){const m=new THREE.MeshStandardMaterial({color:c,roughness:1,emissive:0xff3a00,emissiveIntensity:0});rockMats.push({m,y0,y1});
    const b=new THREE.Mesh(new THREE.BoxGeometry(900,y0-y1,40),m);b.position.set(0,(y0+y1)/2,-20);scene.add(b)}
  const mantle=new THREE.Mesh(new THREE.BoxGeometry(900,300,40),new THREE.MeshStandardMaterial({color:0xd8551e,emissive:0xff5a10,emissiveIntensity:0.6,roughness:1}));
  mantle.position.set(0,-CRUST-150,-20);scene.add(mantle);
  // vetas finas para dar textura al corte
  for(let i=0;i<120;i++){const y=-rnd()*CRUST,w=4+rnd()*30;const s=new THREE.Mesh(new THREE.PlaneGeometry(w,0.25+rnd()*0.6),new THREE.MeshBasicMaterial({color:0x000000,transparent:true,opacity:0.12}));
    s.position.set(-200+rnd()*400,y,0.02);s.rotation.z=(rnd()-0.5)*0.2;scene.add(s)}
  // superficie nevada
  const snow=new THREE.Mesh(new THREE.BoxGeometry(900,0.6,400),new THREE.MeshStandardMaterial({color:0xc9d3dc,roughness:0.9}));snow.position.set(0,-0.3,-200);scene.add(snow);
  const snowTop=new THREE.Mesh(new THREE.BoxGeometry(900,0.6,40),new THREE.MeshStandardMaterial({color:0xc9d3dc,roughness:0.9}));snowTop.position.set(0,-0.3,-20);scene.add(snowTop);

  // ---------- el agujero (línea brillante) y la broca ----------
  const holeM=new THREE.MeshBasicMaterial({color:0xffd23f,toneMapped:false});
  const hole=new THREE.Mesh(new THREE.BoxGeometry(1,1,0.1),holeM);scene.add(hole);
  const bit=new THREE.Group();const bitM=new THREE.MeshStandardMaterial({color:0xdfe6ee,metalness:0.9,roughness:0.25,emissive:0xff8a20,emissiveIntensity:0.3});
  const cone=new THREE.Mesh(new THREE.ConeGeometry(0.45,1.2,8).rotateX(Math.PI),bitM);bit.add(cone);
  const glow=new THREE.PointLight(0xffa040,6,10,1.5);glow.position.y=-0.4;bit.add(glow);scene.add(bit);
  const sparks=new THREE.Points(new THREE.BufferGeometry(),new THREE.PointsMaterial({color:0xffc060,size:0.18,transparent:true,toneMapped:false}));
  const SN=60,sp=new Float32Array(SN*3),ss=[];for(let i=0;i<SN;i++)ss.push([rnd(),rnd(),rnd()]);sparks.geometry.setAttribute('position',new THREE.BufferAttribute(sp,3));scene.add(sparks);
  const drillDepth=t=>t<T(2)?0.3:t<T(3)?lerp(0.3,22,ease(clamp((t-T(2))/(T(3)-T(2))))):Math.min(DEPTH,lerp(22,DEPTH,clamp((t-T(3)-0.3)/(T(4)-T(3)-0.6))));

  // ---------- comparación: Everest al revés y la fosa oceánica ----------
  const everest=new THREE.Mesh(new THREE.ConeGeometry(13,EVEREST,7,1).rotateX(Math.PI),new THREE.MeshStandardMaterial({color:0xe9eef4,roughness:0.8,flatShading:true,transparent:true}));
  everest.position.set(-24,-EVEREST/2,1);scene.add(everest);
  const ocean=new THREE.Mesh(new THREE.BoxGeometry(16,OCEAN,2),new THREE.MeshStandardMaterial({color:0x1f6fb0,roughness:0.3,transparent:true,opacity:0.85}));
  ocean.position.set(24,-OCEAN/2,1);scene.add(ocean);
  const lvl=(y,c)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(80,0.4,0.2),new THREE.MeshBasicMaterial({color:c,toneMapped:false,transparent:true,opacity:0.9}));m.position.set(0,y,1.6);scene.add(m);return m};
  const lines=[lvl(-EVEREST,0xffffff),lvl(-OCEAN,0x7fd0ff),lvl(-DEPTH,0xffd23f)];

  // ---------- superficie: torre de perforación, edificio, personas (siluetas) ----------
  const steel=new THREE.MeshStandardMaterial({color:0x8a5a3a,metalness:0.4,roughness:0.6});
  const rig=new THREE.Group();
  for(const [x,z] of [[-1,-1],[1,-1],[-1,1],[1,1]]){const leg=new THREE.Mesh(new THREE.CylinderGeometry(0.06,0.09,9,6),steel);leg.position.set(x*0.55,4.5,z*0.55-1.5);leg.rotation.z=-x*0.06;leg.rotation.x=z*0.06;rig.add(leg)}
  for(let i=1;i<9;i++){const r=new THREE.Mesh(new THREE.BoxGeometry(1.3-i*0.05,0.06,0.06),steel);r.position.set(0,i,-0.95);rig.add(r);const r2=r.clone();r2.position.z=-2.05;rig.add(r2)}
  const hall=new THREE.Mesh(new THREE.BoxGeometry(7,3,4),new THREE.MeshStandardMaterial({color:0x7d8a92,roughness:0.8}));hall.position.set(-5.5,1.5,-3.5);rig.add(hall);
  const roofS=new THREE.Mesh(new THREE.BoxGeometry(7.2,0.25,4.2),new THREE.MeshStandardMaterial({color:0xf2f6fa}));roofS.position.set(-5.5,3.1,-3.5);rig.add(roofS);
  scene.add(rig);
  // tapa oxidada soldada (final)
  const rust=new THREE.MeshStandardMaterial({color:0x8b4a24,metalness:0.6,roughness:0.75});
  const cap=new THREE.Group();const plate=new THREE.Mesh(new THREE.CylinderGeometry(0.42,0.42,0.08,24),rust);plate.position.y=0.04;cap.add(plate);
  for(let i=0;i<8;i++){const b=new THREE.Mesh(new THREE.SphereGeometry(0.035,6,4),rust);const a=i/8*Math.PI*2;b.position.set(Math.cos(a)*0.34,0.09,Math.sin(a)*0.34);cap.add(b)}
  const weld=new THREE.Mesh(new THREE.TorusGeometry(0.43,0.03,6,32).rotateX(Math.PI/2),new THREE.MeshStandardMaterial({color:0x5a3a22,roughness:1}));weld.position.y=0.03;cap.add(weld);
  cap.position.set(0,0,0.6);scene.add(cap);
  const holeTop=new THREE.Mesh(new THREE.CircleGeometry(0.115,20).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:0x050505}));holeTop.position.set(0,0.005,0.6);scene.add(holeTop);
  const S=0.5;
  const people=[];for(const [x,z,r,f] of [[-1.5,-0.3,0.6,'Rogue_Hooded.glb'],[1.5,-0.2,-0.7,'Barbarian.glb'],[-2.4,-1.6,0.5,'Mage.glb']]){
    const a=await actor('kaykit/'+f,{scale:S});a.root.position.set(x,0,z);a.root.rotation.y=r;silhouette(a.root,'#ffd23f');scene.add(a.root);people.push(a)}
  // nieve que cae
  const FN=500,fp=new Float32Array(FN*3),fs=[];for(let i=0;i<FN;i++)fs.push([rnd()*30-15,rnd()*14,rnd()*16-6,rnd()]);
  const flakes=new THREE.Points(new THREE.BufferGeometry(),new THREE.PointsMaterial({color:0xffffff,size:0.05,transparent:true,opacity:0.9}));
  flakes.geometry.setAttribute('position',new THREE.BufferAttribute(fp,3));scene.add(flakes);

  // ---------- HUD pegado a la cámara (tamaño constante) ----------
  const HUDZ=-5;const hud=(o,x,y,s=1)=>{o.position.set(x,y,HUDZ);o.scale.multiplyScalar(s);o.userData.s0=o.scale.clone();o.visible=false;camera.add(o);return o};
  const pop=(o,k)=>{o.visible=k>0.01;const e=k<1?1+Math.sin(k*Math.PI)*0.25:1;o.scale.copy(o.userData.s0).multiplyScalar(Math.min(1,k*1.4)*e)};
  const dark={size:64,weight:900,bg:'rgba(0,0,0,.65)'};
  const H={
    nine:hud(badge('9 INCHES WIDE'),0,1.15,0.55),
    goal:hud(label('AS DEEP AS POSSIBLE',dark),0,1.2,0.42),
    hot:hud(label('EXPECTED: 100 °C',{...dark,color:'#9fd8ff'}),0,0.72,0.42),
    third:hud(badge('ONLY ~1/3 OF THE CRUST'),0,1.2,0.3),
    welded:hud(badge('WELDED SHUT'),0,1.2,0.5)};
  const depthC=counter(12262,{label:'METERS DOWN',suffix:' m'});depthC.position.set(0,1.18,HUDZ);depthC.scale.multiplyScalar(0.62);camera.add(depthC);
  const tempC=counter(180,{label:'DEGREES CELSIUS',suffix:' °C'});tempC.position.set(0,1.18,HUDZ);tempC.scale.multiplyScalar(0.62);camera.add(tempC);
  const stop=stamp('STOPPED');stop.position.set(0,0.95,HUDZ);camera.add(stop);{const f=stop.userData.at;stop.userData.at=k=>{f(k);stop.scale.multiplyScalar(0.55)}}
  // rótulos en el mundo (vistas amplias)
  const tag=(o,x,y,s)=>{o.position.set(x,y,3);o.scale.multiplyScalar(s);o.userData.s0=o.scale.clone();o.visible=false;scene.add(o);return o};
  const W={ev:tag(badge('EVEREST 8,849 m'),-22,-EVEREST-7,8),oc:tag(label('OCEAN 10,935 m',{...dark,color:'#9fe0ff'}),22,-OCEAN-7,8),
    ko:tag(badge('KOLA 12,262 m'),0,-DEPTH-9,10),crust:tag(label('CRUST ≈ 35 km',dark),0,-CRUST+40,30),mant:tag(label('MANTLE',{...dark,color:'#ffcf9a'}),0,-CRUST-45,30)};
  const ptr=pointer(0xffd23f,0.35);scene.add(ptr);

  // ---------- cámara ----------
  const K=[
    [0,V(0,1.3,2.6),V(0,0.2,0.3)],[T(1)-0.01,V(0,1.9,4.2),V(0,0.4,0)],
    [T(1),V(3,3,12),V(-1,3.5,-1)],[T(2)-0.01,V(2,4,16),V(-1,3,-1)],
    [T(2),V(0,-2,22),V(0,-6,0)],
    [T(3),V(0,-20,26),V(0,-22,0)],[T(4)-0.01,V(0,-DEPTH+3,26),V(0,-DEPTH,0)],
    [T(4),V(0,-60,230),V(0,-62,0)],[T(5)-0.01,V(0,-62,215),V(0,-64,0)],
    [T(5),V(0,-DEPTH+2,16),V(0,-DEPTH,0)],[T(6)-0.01,V(0,-DEPTH+1,12),V(0,-DEPTH,0)],
    [T(6),V(0,-DEPTH+1,12),V(0,-DEPTH,0)],[T(7)-0.01,V(0,-DEPTH+1,10),V(0,-DEPTH,0)],
    [T(7),V(0,-120,300),V(0,-130,0)],[T(8)-0.01,V(0,-200,560),V(0,-215,0)],
    [T(8),V(0,2.2,4.8),V(0,0.4,0)],[total,V(0,1.2,2.4),V(0,0.1,0.4)],
  ];
  const tgt=V(0,0,0);
  function cam(t){let i=0;while(i<K.length-2&&t>=K[i+1][0])i++;const [t0,p0,q0]=K[i],[t1,p1,q1]=K[i+1];
    const k=t1-t0<0.02?1:ease(clamp((t-t0)/(t1-t0)));camera.position.lerpVectors(p0,p1,k);tgt.lerpVectors(q0,q1,k);camera.lookAt(tgt)}
  const at=(o,t,a,b)=>pop(o,t>a&&t<b?clamp((t-a)/0.3):0);
  const wide=t=>t>=T(4)&&t<T(5)||t>=T(7)&&t<T(8);

  return t=>{
    cam(t);
    const d=drillDepth(t),dist=camera.position.distanceTo(tgt);
    // grosor de la línea según el zoom (siempre visible)
    const w=Math.max(0.12,dist*0.006);hole.scale.set(w,d,1);hole.position.set(0,-d/2,0.06);hole.visible=t>=T(2)&&t<T(8);
    bit.position.set(0,-d,0.4);bit.visible=t>=T(2)&&t<T(7);bit.scale.setScalar(Math.max(1,dist*0.02));cone.rotation.y=t*12;
    {const on=bit.visible&&t<T(6);sparks.visible=on;for(let i=0;i<SN;i++){const [a,b,c]=ss[i],k=(t*2+a)%1;
      sp[i*3]=(b-0.5)*2.4*k*bit.scale.x;sp[i*3+1]=-d+0.2+k*1.2*bit.scale.x-k*k*1.5*bit.scale.x;sp[i*3+2]=0.6+c*0.3}sparks.geometry.attributes.position.needsUpdate=true}
    // calor (beat 5): la roca del fondo enrojece
    const heat=clamp((t-T(5)-0.3)/1.5)*(t<T(7)?1:0);for(const {m,y0} of rockMats)m.emissiveIntensity=y0<=-80?heat*(y0<=-110?0.55:0.25):0;
    bitM.emissiveIntensity=0.3+heat*1.2;
    // comparación (beat 4)
    const cmp=t>=T(4)&&t<T(5);everest.visible=ocean.visible=cmp;lines.forEach(l=>l.visible=cmp);
    at(W.ev,t,T(4)+0.6,T(5));at(W.oc,t,T(4)+0.3,T(5));at(W.ko,t,T(4)+0.1,T(5));
    at(W.crust,t,T(7)+0.8,T(8));at(W.mant,t,T(7)+1.2,T(8));mantle.material.emissiveIntensity=0.6;
    // superficie
    rig.visible=t>=T(1)&&t<T(2)+1.5;cap.visible=t<T(1)-0.0||t>=T(8);holeTop.visible=!cap.visible;
    people.forEach((a,i)=>{a.root.visible=t<T(1)||t>=T(8);a.pose([[i===1?'Interact':'Idle',t+i]]);a.root.userData.glow(0.6+0.4*Math.sin(t*3+i))});
    {const on=t<T(2)+1||t>=T(8);flakes.visible=on;for(let i=0;i<FN;i++){const [x,y,z,s]=fs[i];fp[i*3]=x+Math.sin(t+i)*0.3;fp[i*3+1]=((y-t*(0.8+s))%14+14)%14-0.5;fp[i*3+2]=z}
      flakes.geometry.attributes.position.needsUpdate=true}
    // HUD
    at(H.nine,t,0.3,T(1));at(H.goal,t,T(2)+0.3,T(3));at(H.welded,t,T(8)+0.5,total+1);at(H.third,t,T(7)+1.8,T(8));
    at(H.hot,t,T(5)+2.0,T(6));
    depthC.userData.at(t>=T(3)&&t<T(4)?clamp((t-T(3)-0.3)/(T(4)-T(3)-0.6)):0);
    tempC.userData.at(t>=T(5)&&t<T(6)?clamp((t-T(5)-0.3)/1.5):0);
    stop.userData.at(t>=T(6)+0.2&&t<T(7)?clamp((t-T(6)-0.2)/0.9):0);
    ptr.position.set(0,0.42,0.6);ptr.userData.at(t,t>0.3&&t<T(1)?clamp((t-0.3)/0.3):0);
  };
}
