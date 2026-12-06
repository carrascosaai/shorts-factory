// Raising of Chicago (1856-1860s): low-poly street block, mud, buried sewers, street raised,
// buildings lifted on jackscrews. Original treatment. Characters: KayKit Adventurers (CC0).
// Beats: 0 hook (block rises) · 1 mud · 2 cholera · 3 sewers on top + buried · 4 street rises, hole
//        5 lift the block (320 ft, 4-5 stories) · 6 600 men / 6000 jacks · 7 shops open + hotel · 8 old city below
export async function build(ctx){
  const {THREE,scene,camera,B,ease,clamp,label,badge,pointer,bubble,actor,hemi,key,rim,bloom,total}=ctx;
  const T=i=>B[i]??total;
  const lerp=(a,b,k)=>a+(b-a)*k, V=(x,y,z)=>new THREE.Vector3(x,y,z);
  let seed=11;const rnd=()=>{seed=(seed*16807)%2147483647;return (seed-1)/2147483646};

  // ---------- ambiente: tarde nublada de 1860 ----------
  scene.background=new THREE.Color(0xb9cfe0);scene.fog=new THREE.Fog(0xc8d6e2,45,140);
  hemi.color.set(0xf3ead8);hemi.groundColor.set(0x5a4632);hemi.intensity=1.0;
  key.color.set(0xfff0dc);key.intensity=2.4;key.position.set(-12,24,18);rim.intensity=0.4;rim.color.set(0xffd9b0);
  bloom.strength=0.25;bloom.threshold=0.92;scene.environmentIntensity=0.35;
  key.castShadow=true;key.shadow.mapSize.set(1024,1024);const sc=key.shadow.camera;sc.left=-20;sc.right=20;sc.top=20;sc.bottom=-8;sc.near=1;sc.far=80;key.shadow.bias=-0.0008;
  key.target.position.set(0,0,0);scene.add(key.target);

  const H=2.0, TR=2.2;   // TR: zanja junto a las fachadas (se ve el hueco y los gatos)            // la calle sube hasta H (≈ 10 ft)
  const ZS0=0.6,ZS1=7.0;  // la calle va de z=ZS0 (fachadas) a ZS1 (corte frontal)
  // nivel de calle y de edificios en cada instante
  const streetY=t=>H*ease(clamp((t-(T(4)+0.2))/2.2));
  const lift=t=>{ // edificios: amago en el gancho, luego suben de verdad en beats 5-7
    const hook=1.5*Math.sin(Math.PI*clamp((t-0.5)/(T(1)-0.6)))*(t<T(1)?1:0);
    const real=H*clamp((t-(T(5)+0.6))/(T(8)-T(5)-0.9));
    return Math.max(hook,real)};

  // ---------- suelo y corte transversal de la tierra ----------
  const earthM=new THREE.MeshStandardMaterial({color:0x7a5a3c,roughness:1});
  const earthDark=new THREE.MeshStandardMaterial({color:0x5e4129,roughness:1});
  const ground=new THREE.Mesh(new THREE.BoxGeometry(200,6,200),earthM);ground.position.set(0,-3,-60);ground.receiveShadow=true;scene.add(ground);
  // la calle vieja: barro marrón brillante
  const mudM=new THREE.MeshStandardMaterial({color:0x5b3f26,roughness:0.35,metalness:0.05});
  const oldStreet=new THREE.Mesh(new THREE.BoxGeometry(60,0.1,ZS1-ZS0),mudM);oldStreet.position.set(0,0.0,(ZS0+ZS1)/2);oldStreet.receiveShadow=true;scene.add(oldStreet);
  // charcos verdes de aguas fecales (beat 2)
  const puddleM=new THREE.MeshStandardMaterial({color:0x6f8a2e,roughness:0.15,emissive:0x2c3a0a,emissiveIntensity:0.4,transparent:true});
  const puddles=[];for(let i=0;i<9;i++){const p=new THREE.Mesh(new THREE.CircleGeometry(0.5+rnd()*0.8,14).rotateX(-Math.PI/2),puddleM);
    p.position.set(-12+i*3+rnd(),0.06,1.6+rnd()*4.4);p.scale.set(1.4,1,0.8);scene.add(p);puddles.push(p)}
  // tuberías del alcantarillado (beat 3), en el centro de la calle, a lo largo de x
  const pipeM=new THREE.MeshStandardMaterial({color:0xb4553a,roughness:0.7});
  const pipe=new THREE.Mesh(new THREE.CylinderGeometry(0.45,0.45,60,20,1,true).rotateZ(Math.PI/2),pipeM);pipe.position.set(0,0.5,4.4);pipe.castShadow=true;scene.add(pipe);
  const pipeHole=new THREE.Mesh(new THREE.CircleGeometry(0.36,20),new THREE.MeshBasicMaterial({color:0x1a120b}));
  // relleno de tierra nueva que sube la calle
  const fillM=new THREE.MeshStandardMaterial({color:0x9a7650,roughness:1});
  const fill=new THREE.Mesh(new THREE.BoxGeometry(60,1,ZS1-ZS0-TR),fillM);fill.receiveShadow=true;scene.add(fill);
  const fillFront=new THREE.Mesh(new THREE.PlaneGeometry(60,1),new THREE.MeshStandardMaterial({color:0x8b6845,roughness:1}));scene.add(fillFront);
  const newStreetM=new THREE.MeshStandardMaterial({color:0x8d8d86,roughness:0.9});
  const newStreet=new THREE.Mesh(new THREE.BoxGeometry(60,0.08,ZS1-ZS0-TR),newStreetM);newStreet.receiveShadow=true;scene.add(newStreet);
  const walk=new THREE.Mesh(new THREE.BoxGeometry(60,H,TR),fillM);walk.position.set(0,H/2,ZS0+TR/2);scene.add(walk);
  const walkTop=new THREE.Mesh(new THREE.BoxGeometry(60,0.1,TR),new THREE.MeshStandardMaterial({color:0x8a6a48,roughness:1}));walkTop.position.set(0,H+0.05,ZS0+TR/2);scene.add(walkTop);
  // sección del tubo en el corte frontal (se ve dentro del relleno)
  const pipeCut=new THREE.Mesh(new THREE.RingGeometry(0.36,0.45,20),pipeM);pipeCut.position.set(0,0.5,ZS1+0.03);scene.add(pipeCut);
  pipeHole.position.set(0,0.5,ZS1+0.025);scene.add(pipeHole);

  // ---------- la manzana: 5 edificios de ladrillo + hotel ----------
  const block=new THREE.Group();scene.add(block);
  const glassM=new THREE.MeshStandardMaterial({color:0x2a3446,roughness:0.2,metalness:0.3,emissive:0xffc070,emissiveIntensity:0});
  const trimM=new THREE.MeshStandardMaterial({color:0xe9dcc4,roughness:0.8});
  const doorM=new THREE.MeshStandardMaterial({color:0x3b2616,roughness:0.9});
  const awnM=[0x2f6b4f,0x8a2f2f,0x2f4f8a,0x9a6a1f,0x5a2f6b].map(c=>new THREE.MeshStandardMaterial({color:c,roughness:0.8}));
  const BUILD=[ // x, ancho, pisos, color
    [-10.5,4.2,4,0xa0503a],[-6.2,4.0,5,0xb7764f],[-2.0,4.2,4,0x8e4a35],[2.2,4.0,5,0xa86a48],[6.4,4.2,4,0x9a5640]];
  const STORY=2.1,DEPTH=5;
  const windowsByFloor=[];
  function building(x,w,n,col,hotel=false){const g=new THREE.Group();const h=n*STORY;
    const m=new THREE.MeshStandardMaterial({color:col,roughness:0.85});
    const body=new THREE.Mesh(new THREE.BoxGeometry(w,h,DEPTH),m);body.position.set(0,h/2,-DEPTH/2);body.castShadow=body.receiveShadow=true;g.add(body);
    const cornice=new THREE.Mesh(new THREE.BoxGeometry(w+0.3,0.3,0.5),trimM);cornice.position.set(0,h+0.05,0.05);g.add(cornice);
    for(let f=0;f<n;f++)for(let k=0;k<(w>5?4:3);k++){const nw=w>5?4:3;const wx=-w/2+w*(k+0.5)/nw;
      if(f===0){ // planta baja: escaparate + puerta
        if(k===1){const d=new THREE.Mesh(new THREE.BoxGeometry(0.8,1.5,0.06),doorM);d.position.set(wx,0.75,0.03);g.add(d)}
        else{const s=new THREE.Mesh(new THREE.BoxGeometry(w/nw*0.7,1.2,0.06),glassM);s.position.set(wx,0.95,0.03);g.add(s)}
        continue}
      const win=new THREE.Mesh(new THREE.BoxGeometry(0.6,1.0,0.06),glassM);win.position.set(wx,f*STORY+1.05,0.03);g.add(win);
      const sill=new THREE.Mesh(new THREE.BoxGeometry(0.8,0.1,0.14),trimM);sill.position.set(wx,f*STORY+0.5,0.06);g.add(sill)}
    const aw=new THREE.Mesh(new THREE.BoxGeometry(w*0.9,0.12,0.9),awnM[Math.abs(Math.round(x))%5]);aw.position.set(0,1.85,0.45);aw.rotation.x=0.25;g.add(aw);
    if(hotel){const sign=label('HOTEL',{size:80,weight:900,color:'#f5e6c8',bg:'rgba(40,20,10,.9)'});sign.position.set(0,h-0.9,0.4);sign.scale.multiplyScalar(2.0);g.add(sign)}
    g.position.set(x,0,ZS0-0.05);block.add(g);return g}
  BUILD.forEach(([x,w,n,c])=>building(x,w,n,c));
  // hotel: aparte, a la derecha, más alto (se levanta en el beat 7)
  const hotelG=new THREE.Group();scene.add(hotelG);
  const hotel=building(13.6,6.4,6,0xc9a27a,true);block.remove(hotel);hotelG.add(hotel);
  // cimientos de piedra bajo cada edificio (suben con ellos)
  const stoneM=new THREE.MeshStandardMaterial({color:0x9b958a,roughness:1});
  const blockFound=new THREE.Mesh(new THREE.BoxGeometry(21.2,0.35,DEPTH),stoneM);blockFound.position.set(-2.05,-0.17,ZS0-DEPTH/2-0.05);block.add(blockFound);
  const hotelFound=new THREE.Mesh(new THREE.BoxGeometry(6.6,0.35,DEPTH),stoneM);hotelFound.position.set(13.6,-0.17,ZS0-DEPTH/2-0.05);hotelG.add(hotelFound);

  // ---------- gatos (jackscrews): filas bajo la manzana y el hotel ----------
  const jackM=new THREE.MeshStandardMaterial({color:0x3a3f45,metalness:0.7,roughness:0.35});
  const jackBaseM=new THREE.MeshStandardMaterial({color:0x6b4a2a,roughness:1});
  const jacks=[];
  for(let x=-12.3;x<=19;x+=0.9){if(x>8.5&&x<10.6)continue;for(const z of [ZS0-0.5,ZS0-2.5,ZS0-4.5]){
    const g=new THREE.Group();const base=new THREE.Mesh(new THREE.BoxGeometry(0.45,0.18,0.45),jackBaseM);base.position.y=0.09;g.add(base);
    const screw=new THREE.Mesh(new THREE.CylinderGeometry(0.07,0.07,1,8),jackM);g.add(screw);
    const cap=new THREE.Mesh(new THREE.CylinderGeometry(0.17,0.12,0.12,8),jackM);g.add(cap);
    g.position.set(x,0,z);g.userData={screw,cap,hotel:x>10};scene.add(g);jacks.push(g)}}

  // ---------- personajes (KayKit, CC0) ----------
  const S=0.5;
  const mk=async(file,x,y,z,ry=0)=>{const a=await actor('kaykit/'+file,{scale:S});a.root.position.set(x,y,z);a.root.rotation.y=ry;scene.add(a.root);return a};
  const files=['Rogue.glb','Barbarian.glb','Mage.glb','Rogue_Hooded.glb'];
  // caminante que se atasca en el barro (beat 1)
  const walker=await mk('Rogue.glb',-4,0,3.4,Math.PI/2);
  const walker2=await mk('Mage.glb',3,0,5.2,-Math.PI/2);
  // gente enferma (beat 2): sentados/tumbados
  const sick=[await mk('Rogue_Hooded.glb',-7.5,0,2.2,0.3),await mk('Barbarian.glb',0.5,0,2.0,-0.4),await mk('Mage.glb',5.2,0,2.4,0.2)];
  // obreros bajo los edificios girando gatos (beat 6)
  const workers=[];for(let i=0;i<12;i++){const x=-11.5+i*1.95;const a=await mk(files[i%4],x+0.45,0,ZS0+0.55,Math.PI*0.15*(i%2?1:-1));a.off=rnd()*2;workers.push(a)}
  // clientes entrando y saliendo de las tiendas (beat 7), a nivel de la nueva calle
  const shoppers=[];for(let i=0;i<6;i++){const a=await mk(files[(i+1)%4],-11+i*3.6,0,1.8+(i%2)*1.6,i%2?-Math.PI/2:Math.PI/2);a.off=rnd()*3;shoppers.push(a)}
  // paseantes del final, sobre la calle nueva
  const strollers=[await mk('Rogue.glb',-1.5,H,3.0,Math.PI/2),await mk('Mage.glb',2.5,H,4.6,-Math.PI/2)];

  // ---------- rótulos ----------
  const tag=(o,x,y,z=0.4,s=1)=>{o.position.set(x,y,z);o.scale.multiplyScalar(s);o.userData.s0=o.scale.clone();o.visible=false;scene.add(o);return o};
  const pop=(o,k)=>{o.visible=k>0.01;const e=k<1?1+Math.sin(k*Math.PI)*0.25:1;o.scale.copy(o.userData.s0).multiplyScalar(Math.min(1,k*1.4)*e)};
  const dark={size:64,weight:900,bg:'rgba(0,0,0,.65)'};
  const L={
    mud:tag(badge('MUD'),-4.6,1.9,3.4,0.9),
    cholera:tag(label('CHOLERA',{...dark,color:'#b8ff6a'}),0,4.2,4,1.3),
    deaths:tag(badge('1,400+ DEAD · 1854'),0,3.2,4,0.95),
    sewer:tag(badge('SEWER PIPE'),-2,1.6,4.4,0.9),
    tenft:tag(badge('UP TO 10 FT'),1.6,1.3,7.3,1.1),
    hole:tag(label('STUCK IN A HOLE',{...dark}),2,5.4,3,1.15),
    ft320:tag(badge('320 FT'),1,13.4,1.5,3.2),
    stories:tag(label('4–5 STORIES',dark),1,11.4,1.5,2.6),
    men:tag(badge('600 MEN'),-6,2.35,1.6,0.6),
    jk:tag(badge('6,000 JACKSCREWS'),-6,1.95,1.6,0.32),
    open:tag(label('SHOPS STAYED OPEN',{...dark,color:'#ffe08a'}),7,13,3,1.9),
    guests:tag(badge('GUESTS INSIDE'),11.0,13.4,1.5,1.8),
    old:tag(label('OLD STREET LEVEL',{...dark,color:'#ffd9a0'}),0,-0.22,7.6,0.42),
    newst:tag(badge('STREET TODAY'),0,H+0.45,7.2,0.42)};
  // regla vertical amarilla para "10 ft"
  const rulerM=new THREE.MeshBasicMaterial({color:0xffd23f,toneMapped:false});
  const ruler=new THREE.Mesh(new THREE.BoxGeometry(0.14,1,0.05),rulerM);scene.add(ruler);
  const tick0=new THREE.Mesh(new THREE.BoxGeometry(0.7,0.12,0.05),rulerM),tick1=tick0.clone();scene.add(tick0,tick1);
  const ptrHole=pointer(0xffd23f,1.1);scene.add(ptrHole);const ptrOld=pointer(0xffd23f,0.8);scene.add(ptrOld);
  const bub=bubble('?');bub.scale.set(1.6,1.6,1);scene.add(bub);
  const flies=new THREE.Points(new THREE.BufferGeometry(),new THREE.PointsMaterial({color:0x1b1b10,size:0.08}));
  const FN=120,fp=new Float32Array(FN*3),fs=[];for(let i=0;i<FN;i++)fs.push([rnd(),rnd(),rnd()]);
  flies.geometry.setAttribute('position',new THREE.BufferAttribute(fp,3));scene.add(flies);

  // ---------- cámara: (t, posición, objetivo) ----------
  const K=[
    [0,V(2,6,40),V(1,5,0)],[T(1)-0.01,V(-2,3.5,24),V(-2,2.6,0)],
    [T(1),V(-4.6,2.2,12),V(-4.6,0.9,3.4)],[T(2)-0.01,V(-4.2,2.0,10.5),V(-4.2,0.8,3.4)],
    [T(2),V(0,6,17),V(0,1.6,3)],[T(3)-0.01,V(0,5.4,15),V(0,1.6,3)],
    [T(3),V(-2,5.5,13),V(-2,0.3,4)],[T(4)-0.01,V(-1,5,14),V(-1,0.8,4)],
    [T(4),V(2,7,19),V(1.5,2.2,2)],[T(5)-0.01,V(1.5,7.4,21),V(1.2,2.8,1)],
    [T(5),V(1,8,36),V(1,6.5,0)],[T(6)-0.01,V(1,7.5,33),V(1,6,0)],
    [T(6),V(-15.5,1.5,2.5),V(-6,0.9,0.4)],[T(7)-0.01,V(-13.6,1.6,2.5),V(-4,1.0,0.4)],
    [T(7),V(4,7,30),V(6,6.5,0)],[T(8)-0.01,V(9,8.5,32),V(10,7.5,0)],
    [T(8),V(0,4.5,18),V(0,1.5,5)],[T(8)+1.4,V(0,1.4,13.5),V(0,1.0,7)],[total,V(0,1.3,13),V(0,1.0,7)],
  ];
  const tgt=V(0,0,0);
  function cam(t){let i=0;while(i<K.length-2&&t>=K[i+1][0])i++;const [t0,p0,q0]=K[i],[t1,p1,q1]=K[i+1];
    const k=t1-t0<0.02?1:ease(clamp((t-t0)/(t1-t0)));camera.position.lerpVectors(p0,p1,k);tgt.lerpVectors(q0,q1,k);camera.lookAt(tgt)}
  const at=(o,t,a,b)=>pop(o,t>a&&t<b?clamp((t-a)/0.3):0);

  return t=>{
    cam(t);
    const sy=streetY(t),ly=lift(t),hy=t>T(7)?H*ease(clamp((t-T(7)-0.4)/(T(8)-T(7)-0.6))):(t<T(1)?ly:0);
    block.position.y=ly;hotelG.position.y=hy;
    // tubería: aparece en beat 3, luego enterrada por el relleno
    const pk=ease(clamp((t-(T(3)+0.4))/0.8));pipe.visible=pk>0.01;pipe.scale.set(pk,1,1);pipeCut.visible=pipeHole.visible=pk>0.5;
    const fh=Math.max(0.001,t<T(4)?(t>T(3)+3.0?Math.min(1.0,(t-T(3)-3.0)*0.7):0.001):Math.max(1.0,sy));
    fill.scale.y=fh;fill.position.set(0,fh/2,(ZS0+TR+ZS1)/2);fill.visible=fh>0.01;
    fillFront.scale.y=fh;fillFront.position.set(0,fh/2,ZS1+0.02);fillFront.visible=fh>0.01;
    newStreet.visible=t>T(4);newStreet.position.set(0,fh+0.04,(ZS0+TR+ZS1)/2);walk.visible=walkTop.visible=t>=T(8);
    // barro y charcos
    mudM.color.setHex(0x5b3f26);puddleM.opacity=t>T(2)-0.2&&t<T(3)+1?clamp((t-T(2)+0.2)/0.5):0;puddles.forEach(p=>p.visible=puddleM.opacity>0.01);
    // moscas sobre los charcos (beat 2)
    {const on=t>T(2)&&t<T(3);flies.visible=on;for(let i=0;i<FN;i++){const [a,b,c]=fs[i];const p=puddles[i%9].position;
      fp[i*3]=p.x+Math.sin(t*(3+a*4)+i)*0.6;fp[i*3+1]=0.4+b*0.8+Math.sin(t*7+i)*0.1;fp[i*3+2]=p.z+Math.cos(t*(2+c*3)+i)*0.5}
      flies.geometry.attributes.position.needsUpdate=true}
    // gatos: la rosca ocupa el hueco entre suelo y edificio
    for(const j of jacks){const top=j.userData.hotel?hy:ly;const vis=top>0.25&&(t<T(1)?!j.userData.hotel:true);j.visible=vis;
      if(!vis)continue;j.userData.screw.scale.y=Math.max(0.01,top-0.2);j.userData.screw.position.y=0.18+(top-0.2)/2;
      j.userData.cap.position.y=top-0.06;j.userData.screw.rotation.y=t*3}
    // caminante en el barro (beat 1): avanza despacio y se hunde
    {const on=t>=T(1)-0.01&&t<T(3);walker.root.visible=walker2.root.visible=on;const k=clamp((t-T(1))/(T(2)-T(1)));
      walker.root.position.set(lerp(-5.6,-4.0,k),-0.25*k,3.4);walker.pose([['Walking_B',t*0.6]]);
      walker2.root.position.set(lerp(-3.2,-4.4,k),-0.2*k,5.2);walker2.pose(k>0.7?[['Hit_B',(k-0.7)*3]]:[['Walking_C',t*0.6]])}
    sick.forEach((a,i)=>{a.root.visible=t>=T(2)-0.01&&t<T(3);a.pose([[i===1?'Lie_Idle':'Sit_Floor_Idle',t+i]])});
    // obreros bajo la manzana (beat 6)
    workers.forEach((a,i)=>{const on=t>=T(5)&&t<T(8)&&ly>0.35;a.root.visible=on;a.pose([['Interact',(t+a.off)%1.2]])});
    // clientes en beat 7 (a nivel de calle nueva, entran por las puertas elevadas)
    shoppers.forEach((a,i)=>{const on=t>=T(7)-0.01&&t<T(8);a.root.visible=on;const dir=i%2?-1:1;
      a.root.position.set(-11+i*3.6+dir*((t-T(7))*0.8),fh+0.04,3.8+(i%2)*1.6);a.pose([['Walking_A',t*1.1+a.off]])});
    strollers.forEach((a,i)=>{const on=t>=T(8);a.root.visible=on;a.root.position.set((i?1.2:-1.4)+(i?-1:1)*(t-T(8))*0.5,i?fh+0.04:H+0.1,i?4.6:1.8);a.pose([['Walking_A',t+i]])});
    // luces de las ventanas encendidas mientras se levanta (beat 7: siguen abiertos)
    glassM.emissiveIntensity=t>T(7)?0.5:0.05;
    // rótulos
    at(L.mud,t,T(1)+0.4,T(2));at(L.cholera,t,T(2)+0.9,T(3));at(L.deaths,t,T(2)+1.2,T(3));
    at(L.sewer,t,T(3)+0.9,T(3)+2.4);
    {const on=t>T(4)+0.2&&t<T(5);ruler.visible=tick0.visible=tick1.visible=on;const r=Math.max(0.01,sy);
      ruler.scale.y=r;ruler.position.set(3.4,r/2,7.15);tick0.position.set(3.4,0,7.15);tick1.position.set(3.4,r,7.15);
      at(L.tenft,t,T(4)+0.8,T(5));L.tenft.position.y=sy+0.7;at(L.hole,t,T(4)+1.8,T(5));
      ptrHole.position.set(0.2,H+1.0,1.6);ptrHole.userData.at(t,t>T(4)+1.8&&t<T(5)?clamp((t-T(4)-1.8)/0.3):0)}
    at(L.ft320,t,T(5)+1.2,T(6));at(L.stories,t,T(5)+1.8,T(6));L.ft320.position.y=13.6+ly;L.stories.position.y=11.6+ly;
    at(L.men,t,T(6)+0.2,T(7));at(L.jk,t,T(6)+1.0,T(7));L.men.position.x=L.jk.position.x=camera.position.x+5.5;
    at(L.open,t,T(7)+0.2,T(7)+1.8);at(L.guests,t,T(7)+1.8,T(8));L.guests.position.y=13.4+hy;
    bub.visible=t>T(7)+2.2&&t<T(8);bub.position.set(15.4,10.6+hy+0.1*Math.sin(t*6),1.2);
    at(L.old,t,T(8)+1.4,total+1);at(L.newst,t,T(8)+0.4,total+1);
    ptrOld.position.set(0,1.05,7.4);ptrOld.userData.at(t,t>T(8)+1.6?clamp((t-T(8)-1.6)/0.3):0);
  };
}
