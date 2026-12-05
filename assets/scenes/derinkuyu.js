// Derinkuyu: corte transversal low-poly de la ciudad subterránea (historia real, tratamiento original).
// Personajes: KayKit Adventurers (CC0). Rocas/árboles: Quaternius Stylized Nature (CC0). Resto: geometría propia.
export async function build(ctx){
  const {THREE,scene,camera,B,prog,ease,clamp,label,badge,pointer,bubble,actor,model,hemi,key,rim,bloom,total}=ctx;
  const T=i=>B[i]??total;
  // ---------- ambiente: día soleado arriba, cálido y cavernoso abajo ----------
  scene.background=new THREE.Color(0xa9d8f2);scene.fog=new THREE.Fog(0xcfe6f2,60,190);
  hemi.color.set(0xfff1dc);hemi.groundColor.set(0x6b4a32);hemi.intensity=0.95;
  key.color.set(0xfff0d8);key.intensity=2.6;key.position.set(-10,22,14);rim.intensity=0.5;rim.color.set(0xffd2a0);
  bloom.strength=0.35;bloom.threshold=0.9;scene.environmentIntensity=0.35;
  key.castShadow=true;key.shadow.mapSize.set(1024,1024);const sc=key.shadow.camera;sc.left=-14;sc.right=14;sc.top=10;sc.bottom=-10;sc.near=1;sc.far=60;key.shadow.bias=-0.0008;
  key.target.position.set(-2,0,-3);scene.add(key.target);

  let seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return (seed-1)/2147483646};
  const lerp=(a,b,k)=>a+(b-a)*k, V=(x,y,z)=>new THREE.Vector3(x,y,z);

  // ---------- plano de la ciudad: huecos excavados (x0,x1,y0=suelo,y1=techo, nivel) ----------
  const ROOMS=[
    [-5.0,-2.2,-2.2,-0.4,1,'basement'],[-1.6,3.2,-2.2,-0.8,1,'tunnel'],[3.2,4.6,-5.0,-0.8,1,'stairs'],
    [-5.6,3.2,-5.0,-3.0,2,'stable'],[-6.4,-5.6,-7.8,-3.6,2,'shaftA'],
    [-6.4,-4.8,-7.8,-5.8,3,'hall3'],[-3.6,5.6,-7.8,-5.8,3,'kitchen'],[-4.8,-3.6,-21.8,-5.8,3,'well'],
    [4.4,5.2,-10.6,-7.8,3,'shaftB'],[-3.6,5.6,-10.6,-8.6,4,'wine'],
    [-3.0,3.4,-13.4,-11.4,5,'chapel'],[-0.7,1.1,-11.4,-10.7,5,'nave'],[3.4,4.4,-13.4,-10.6,5,'shaftC'],
    [-6.4,-4.8,-16.2,-11.4,5,'shaftD'],[-6.4,-1.0,-16.2,-14.2,6,'store1'],[0.6,5.6,-16.2,-14.2,6,'store2'],
    [1.6,2.6,-19.0,-16.2,6,'shaftE'],[-6.0,5.6,-19.0,-17.0,7,'rooms7'],[-6.4,-5.4,-21.8,-19.0,7,'shaftF'],
    [-6.4,6.6,-21.8,-19.8,8,'deep'],[6.6,58,-21.8,-20.4,8,'longtunnel'],
    [55,62,-21.8,-19.8,8,'city2a'],[56,61,-18.6,-16.8,8,'city2b'],[57.5,58.5,-19.8,-18.6,8,'city2c'],
  ];
  const VENT=[5.8,6.6,-19.8,0];       // pozo de ventilación hasta la superficie
  const WALL=[-2.2,-1.6,-2.2,-0.8];   // el muro que derriba el vecino en 1963
  const inR=(x,y,r)=>x>r[0]&&x<r[1]&&y>r[2]&&y<r[3];
  const isVoid=(x,y)=>ROOMS.some(r=>inR(x,y,r))||inR(x,y,VENT)||inR(x,y,WALL);

  // ---------- roca de toba volcánica en vóxeles (bordes picados a mano) ----------
  const STRATA=[0xe9c9a0,0xe2bb8e,0xd9ae80,0xe6c39a,0xcf9f73,0xdcb38a];
  function rock(x0,x1,y0,y1,c){
    const cells=[];for(let x=x0;x<x1-1e-6;x+=c)for(let y=y0;y<y1-1e-6;y+=c){if(!isVoid(x+c/2,y+c/2))cells.push([x+c/2,y+c/2])}
    const g=new THREE.BoxGeometry(c,c,0.6),m=new THREE.MeshStandardMaterial({roughness:0.95,metalness:0});
    const im=new THREE.InstancedMesh(g,m,cells.length),o=new THREE.Object3D(),col=new THREE.Color();
    cells.forEach(([x,y],i)=>{o.position.set(x,y,-0.3+rnd()*0.07);o.updateMatrix();im.setMatrixAt(i,o.matrix);
      const band=STRATA[Math.floor((-y+Math.sin(x*0.35)*0.6)/1.9+50)%STRATA.length];
      col.set(y>-0.6?0x9a6a43:band).multiplyScalar(0.9+rnd()*0.16);im.setColorAt(i,col)});
    im.receiveShadow=true;scene.add(im);return im}
  rock(-9,9,-24.5,0,0.25);rock(9,54,-24.5,0,0.5);rock(54,64,-24.5,0,0.25);
  // tapa trasera de los huecos, suelos y techos (con material por nivel para "encenderlos")
  const levelMats={};const lm=l=>levelMats[l]??=new THREE.MeshStandardMaterial({color:0x8a5636,emissive:0xff8a3a,emissiveIntensity:0.0,roughness:1});
  const floorMats={};const fm=l=>floorMats[l]??=new THREE.MeshStandardMaterial({color:0x9a6a44,emissive:0xff8a3a,emissiveIntensity:0.0,roughness:1});
  const all=[...ROOMS,[...VENT,1],[...WALL,1]];
  for(const r of all){const [x0,x1,y0,y1,l]=r,w=x1-x0,h=y1-y0,D=2.6;
    const back=new THREE.Mesh(new THREE.PlaneGeometry(w+0.02,h+0.02),lm(l));back.position.set((x0+x1)/2,(y0+y1)/2,-D);scene.add(back);
    const fl=new THREE.Mesh(new THREE.PlaneGeometry(w,D).rotateX(-Math.PI/2),fm(l));fl.position.set((x0+x1)/2,y0,-D/2);scene.add(fl);
    const ce=new THREE.Mesh(new THREE.PlaneGeometry(w,D).rotateX(Math.PI/2),lm(l));ce.position.set((x0+x1)/2,y1,-D/2);scene.add(ce);
    for(const [sx,rot] of [[x0,Math.PI/2],[x1,-Math.PI/2]]){const s=new THREE.Mesh(new THREE.PlaneGeometry(D,h).rotateY(rot),lm(l));s.position.set(sx,(y0+y1)/2,-D/2);scene.add(s)}}
  // peldaños en los pozos de escalera
  const stepM=new THREE.MeshStandardMaterial({color:0xc89a6c,roughness:1});
  for(const [x0,x1,y0,y1] of ROOMS.filter(r=>r[5].startsWith('shaft')||r[5]==='stairs')){
    const n=Math.round((y1-y0)/0.42);for(let i=0;i<n-1;i++){const s=new THREE.Mesh(new THREE.BoxGeometry(0.42,0.12,1.6),stepM);
      s.position.set(i%2?x0+0.25:x1-0.25,y0+0.3+i*0.42,-1.3);scene.add(s)}}

  // ---------- superficie: arena, rocas, árboles secos, casas de piedra ----------
  const sand=new THREE.Mesh(new THREE.BoxGeometry(160,0.3,90),new THREE.MeshStandardMaterial({color:0xdcb98a,roughness:1}));
  sand.position.set(28,-0.15,-45.0);sand.receiveShadow=true;scene.add(sand);
  const houseM=new THREE.MeshStandardMaterial({color:0xe8d2ae,roughness:0.9}),darkM=new THREE.MeshStandardMaterial({color:0x4a3324});
  function house(x,z,w,h,d){const g=new THREE.Group();
    const b=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),houseM);b.position.y=h/2;b.castShadow=b.receiveShadow=true;g.add(b);
    const roof=new THREE.Mesh(new THREE.BoxGeometry(w+0.25,0.18,d+0.25),new THREE.MeshStandardMaterial({color:0xcfb48e}));roof.position.y=h+0.09;roof.castShadow=true;g.add(roof);
    const door=new THREE.Mesh(new THREE.BoxGeometry(0.55,0.95,0.05),darkM);door.position.set(-w*0.2,0.48,d/2+0.01);g.add(door);
    const win=new THREE.Mesh(new THREE.BoxGeometry(0.45,0.4,0.05),darkM);win.position.set(w*0.22,h*0.62,d/2+0.01);g.add(win);
    g.position.set(x,0,z);scene.add(g);return g}
  house(-3.6,-1.7,3.0,2.0,2.6);house(1.5,-6,2.4,1.7,2.2);house(-7.5,-9,2.8,2.2,2.4);house(9,-12,3.2,2.0,2.6);house(16,-7,2.2,1.6,2);
  const props=[];
  const place=async(path,x,z,s,ry=0)=>{const o=await model(path,{scale:s});o.position.set(x,0,z);o.rotation.y=ry;scene.add(o);props.push(o);return o};
  await place('nature/DeadTree_1.gltf',3.8,-2.5,0.22,0.5);await place('nature/DeadTree_3.gltf',-6.6,-3.5,0.2,2);
  await place('nature/DeadTree_1.gltf',12,-5,0.24,1.2);await place('nature/DeadTree_3.gltf',24,-9,0.25,0);
  await place('nature/Rock_Medium_1.gltf',0.6,-1.2,0.3);await place('nature/Rock_Medium_2.gltf',5.2,-1.0,0.25,1);
  await place('nature/Rock_Medium_3.gltf',-6.8,-1.2,0.35,2);await place('nature/Rock_Medium_1.gltf',30,-4,0.5);
  // chimeneas de hadas (conos de toba) al fondo: el paisaje real de Capadocia
  const coneM=new THREE.MeshStandardMaterial({color:0xe3c39c,roughness:1,flatShading:true});
  for(let i=0;i<16;i++){const h=4+rnd()*7,c=new THREE.Mesh(new THREE.ConeGeometry(1.2+rnd()*1.3,h,7),coneM);
    c.position.set(-20+i*6+rnd()*3,h/2,-28-rnd()*25);c.castShadow=false;scene.add(c);
    const cap=new THREE.Mesh(new THREE.ConeGeometry(0.9,0.8,7),new THREE.MeshStandardMaterial({color:0x8a6a50,flatShading:true}));cap.position.set(c.position.x,h-0.2,c.position.z);scene.add(cap)}
  // boca del pozo de ventilación en la superficie
  const ring=new THREE.Mesh(new THREE.CylinderGeometry(0.45,0.5,0.35,10,1,true),houseM);ring.position.set(6.2,0.17,-0.4);scene.add(ring);

  // ---------- luces cálidas de antorcha bajo tierra ----------
  const flameM=new THREE.MeshBasicMaterial({color:0xffb347,toneMapped:false});
  const torch=(x,y,lit=true)=>{const g=new THREE.Group();
    const st=new THREE.Mesh(new THREE.CylinderGeometry(0.03,0.04,0.35,6),darkM);g.add(st);
    const f=new THREE.Mesh(new THREE.ConeGeometry(0.08,0.22,6),flameM);f.position.y=0.27;g.add(f);
    g.position.set(x,y,-2.5);scene.add(g);g.userData.f=f;return g};
  const torches=[[-4.6,-1.0,1],[-3,-3.8,2],[2,-3.8,2],[0,-6.6,3],[4,-9.4,4],[-2,-12.2,5],[2.6,-12.2,5],[-4,-15,6],[3,-15,6],[-2,-17.8,7],[4,-17.8,7],[-3,-20.6,8],[3,-20.6,8]]
    .map(([x,y,l])=>({g:torch(x,y),l}));
  for(let x=10;x<54;x+=6)torches.push({g:torch(x,-21.0),l:8});
  const pl=[];for(const [x,y,l] of [[-3.6,-1.2,1],[-1,-4,2],[1.5,-6.8,3],[2,-9.6,4],[0.2,-12.3,5]]){
    const p=new THREE.PointLight(0xffa860,0,9,1.6);p.position.set(x,y,-0.8);scene.add(p);pl.push({p,l})}

  // ---------- muro que se rompe ----------
  const chunks=[];const cg=new THREE.BoxGeometry(0.25,0.25,0.5),cm=new THREE.MeshStandardMaterial({color:0xd8b48a,roughness:1});
  for(let x=WALL[0];x<WALL[1]-1e-6;x+=0.25)for(let y=WALL[2];y<WALL[3]-1e-6;y+=0.25){const m=new THREE.Mesh(cg,cm);
    m.position.set(x+0.125,y+0.125,-0.3);m.castShadow=true;scene.add(m);
    chunks.push({m,p0:m.position.clone(),v:V(1.2+rnd()*2.4,1.2+rnd()*2.0,(rnd()-0.5)*2.2),r:V(rnd()*9,rnd()*9,rnd()*9)})}
  const hitT=T(0)+2.36; // "wall"
  const dust=new THREE.Points(new THREE.BufferGeometry(),new THREE.PointsMaterial({color:0xf3dcbc,size:0.09,transparent:true,depthWrite:false}));
  const DN=160,dp=new Float32Array(DN*3),dv=[];for(let i=0;i<DN;i++)dv.push([rnd()*1.8+0.2,(rnd()-0.3)*1.4,(rnd()-0.5)*1.6]);
  dust.geometry.setAttribute('position',new THREE.BufferAttribute(dp,3));scene.add(dust);

  // ---------- personajes (KayKit, CC0) ----------
  const S=0.5;
  const mk=async(file,x,y,ry=0,opt={})=>{const a=await actor('kaykit/'+file,{scale:S,...opt});a.root.position.set(x,y,-1.2);a.root.rotation.y=ry;
    a.root.traverse(m=>{if(m.isMesh)m.receiveShadow=false});scene.add(a.root);return a};
  const man=await mk('Rogue.glb',-3.0,-2.2,Math.PI/2);
  const tg=new THREE.Group();const ts=new THREE.Mesh(new THREE.CylinderGeometry(0.05,0.06,0.7,6),darkM);tg.add(ts);
  const tf=new THREE.Mesh(new THREE.ConeGeometry(0.14,0.4,6),flameM);tf.position.y=0.5;tg.add(tf);tg.visible=false;
  man.root.getObjectByName('handslotr').add(tg);tg.rotation.x=-0.3;
  const manLight=new THREE.PointLight(0xffa050,0,6,1.5);scene.add(manLight);
  const villagers=[
    await mk('Rogue_Hooded.glb',-3.8,-5.0,0.4),await mk('Mage.glb',2.6,-7.8,-0.6),await mk('Rogue_Hooded.glb',-4.2,-10.6,0.3),
    await mk('Barbarian.glb',3.4,-10.6,-0.4),await mk('Mage.glb',-1.2,-13.4,0),await mk('Rogue.glb',1.0,-13.4,0)];
  const vPose=[['Interact'],['Use_Item'],['PickUp'],['Interact'],['Sit_Floor_Idle'],['Sit_Floor_Idle']];
  const crowdSpots=[[-2,-5,0.2],[0.5,-5,-0.3],[-1.5,-7.8,0.5],[4.5,-7.8,-0.4],[1,-10.6,0],[-4.5,-16.2,0.6],[-2.5,-16.2,-0.2],[2,-16.2,0.3],[4.3,-16.2,-0.5],
    [-4,-19,0.2],[-1,-19,-0.4],[3.5,-19,0.3],[-3,-21.8,0.4],[0,-21.8,-0.2],[3,-21.8,0.1]];
  const files=['Rogue_Hooded.glb','Barbarian.glb','Mage.glb','Rogue.glb'],crowdClips=['Idle','Sit_Floor_Idle','Cheer','Unarmed_Idle','Interact'];
  const crowd=[];for(let i=0;i<crowdSpots.length;i++){const [x,y,r]=crowdSpots[i];const a=await mk(files[i%4],x,y,r);a.clip=crowdClips[i%5];a.off=rnd()*3;crowd.push(a)}
  const city2=[];for(const [x,y,f] of [[56.2,-21.8,0],[58.0,-21.8,2],[60.2,-21.8,1],[57.2,-18.6,3],[59.6,-18.6,0]]){const a=await mk(files[f],x,y,(x-58)*0.2);a.clip=crowdClips[f];city2.push(a)}
  for(const [x,y] of [[55.6,-20.8],[61.4,-20.8],[58.5,-17.6]])torches.push({g:torch(x,y),l:8});
  // guardianes de la puerta y el invasor
  const guard1=await mk('Rogue_Hooded.glb',1.3,-5.0,Math.PI/2),guard2=await mk('Barbarian.glb',0.6,-5.0,Math.PI/2);
  const invader=await mk('Barbarian.glb',4.3,-5.0,-Math.PI/2,{keep:['1H_Axe','Barbarian_Round_Shield']});
  invader.root.traverse(m=>{if(m.isMesh&&m.material&&!m.userData.c){m.material=m.material.clone();m.material.color.multiplyScalar(0.7);m.userData.c=1}});

  // ---------- ovejas low-poly (hechas a mano) ----------
  const wool=new THREE.MeshStandardMaterial({color:0xf4efe6,roughness:1,flatShading:true}),blk=new THREE.MeshStandardMaterial({color:0x2b2522});
  const sheep=(x,y,ry)=>{const g=new THREE.Group();const b=new THREE.Mesh(new THREE.IcosahedronGeometry(0.32,0),wool);b.scale.set(1.3,0.95,0.9);b.position.y=0.42;g.add(b);
    const h=new THREE.Mesh(new THREE.BoxGeometry(0.2,0.22,0.2),blk);h.position.set(0.42,0.55,0);g.add(h);
    for(const [lx,lz] of [[0.2,0.13],[0.2,-0.13],[-0.2,0.13],[-0.2,-0.13]]){const l=new THREE.Mesh(new THREE.BoxGeometry(0.07,0.26,0.07),blk);l.position.set(lx,0.13,lz);g.add(l)}
    g.position.set(x,y,-1.4);g.rotation.y=ry;scene.add(g);return g};
  const flock=[sheep(-1.6,-5,0.3),sheep(-0.6,-5,2.8),sheep(-2.6,-5,-0.2),sheep(-4.6,-21.8,0.5),sheep(4.8,-19,2.5)];
  // muebles: horno, tinajas, lagar, altar
  const ovenM=new THREE.MeshStandardMaterial({color:0x8d5a3a,emissive:0xff5a1a,emissiveIntensity:0});
  const oven=new THREE.Mesh(new THREE.SphereGeometry(0.55,8,6,0,Math.PI*2,0,Math.PI/2),ovenM);oven.position.set(4.3,-7.8,-1.6);scene.add(oven);
  const jarM=new THREE.MeshStandardMaterial({color:0xa0603c,roughness:0.8});
  for(const [x,y] of [[1.2,-10.6],[1.7,-10.6],[2.2,-10.6],[-0.8,-16.2],[5,-16.2],[5.3,-14.2+-2]]){const j=new THREE.Mesh(new THREE.CylinderGeometry(0.17,0.12,0.5,8),jarM);j.position.set(x,y+0.25,-1.9);scene.add(j)}
  const press=new THREE.Mesh(new THREE.BoxGeometry(1.4,0.35,1.2),new THREE.MeshStandardMaterial({color:0x7a3b4a}));press.position.set(4.6,-10.4,-1.4);scene.add(press);
  const cross=new THREE.Group();const cmat=new THREE.MeshBasicMaterial({color:0x9b2d2d});
  const c1=new THREE.Mesh(new THREE.BoxGeometry(0.12,0.7,0.02),cmat),c2=new THREE.Mesh(new THREE.BoxGeometry(0.45,0.12,0.02),cmat);c2.position.y=0.12;cross.add(c1,c2);cross.position.set(0.2,-11.6,-2.58);scene.add(cross);
  const water=new THREE.Mesh(new THREE.PlaneGeometry(1.2,2.6).rotateX(-Math.PI/2),new THREE.MeshStandardMaterial({color:0x2f7fa3,emissive:0x0b3a55,roughness:0.2,metalness:0.1}));
  water.position.set(-4.2,-21.3,-1.3);scene.add(water);
  const bucket=new THREE.Mesh(new THREE.CylinderGeometry(0.13,0.1,0.22,8),darkM);scene.add(bucket);
  const rope=new THREE.Mesh(new THREE.CylinderGeometry(0.012,0.012,1,4),new THREE.MeshBasicMaterial({color:0x6b5137}));scene.add(rope);

  // ---------- puerta de piedra rodante ----------
  const doorM=new THREE.MeshStandardMaterial({color:0xc9a57c,roughness:1,flatShading:true});
  const door=new THREE.Mesh(new THREE.CylinderGeometry(1.05,1.05,0.4,14).rotateX(Math.PI/2),doorM);
  const hole=new THREE.Mesh(new THREE.CylinderGeometry(0.18,0.18,0.42,8).rotateX(Math.PI/2),darkM);door.add(hole);
  door.castShadow=true;scene.add(door);const DOORZ=-0.55;

  // ---------- aire bajando por el pozo de ventilación ----------
  const AN=90,ap=new Float32Array(AN*3),aseed=[];for(let i=0;i<AN;i++)aseed.push([rnd(),rnd(),rnd()]);
  const air=new THREE.Points(new THREE.BufferGeometry(),new THREE.PointsMaterial({color:0xbfeeff,size:0.26,transparent:true,depthWrite:false,toneMapped:false}));
  air.geometry.setAttribute('position',new THREE.BufferAttribute(ap,3));scene.add(air);

  // ---------- rótulos dentro de la escena ----------
  const tag=(o,x,y,z=0.4,s=1)=>{o.position.set(x,y,z);o.scale.multiplyScalar(s);o.userData.s0=o.scale.clone();o.visible=false;scene.add(o);return o};
  const pop=(o,k)=>{o.visible=k>0.01;const e=k<1?1+Math.sin(k*Math.PI)*0.25:1;o.scale.copy(o.userData.s0).multiplyScalar(Math.min(1,k*1.4)*e)};
  const L={
    stable:tag(badge('STABLES'),-1.4,-3.35,0.5,0.9),kitchen:tag(badge('KITCHEN'),1.0,-6.15,0.5,0.9),well:tag(badge('WELL'),-4.2,-8.0,0.5,0.9),
    wine:tag(badge('WINE PRESS'),2.6,-8.95,0.5,0.9),chapel:tag(badge('CHAPEL'),0.2,-10.3,0.5,0.9),
    depth:tag(badge('≈ 85 m DEEP'),0.3,-8.5,0.8,3.4),stories:tag(label('18 STORIES',{size:64,weight:900,bg:'rgba(0,0,0,.6)'}),0.3,-11.2,0.8,3.0),
    vent:tag(badge('55+ m'),4.0,-7,0.8,2.0),inside:tag(label('ONLY FROM INSIDE',{size:64,weight:900,bg:'rgba(0,0,0,.6)'}),3.0,-2.25,0.9,1.0),
    age:tag(badge('2,000+ YEARS'),0,2.4,0.6,3.2),city2:tag(badge('ANOTHER CITY'),58.3,-13.9,0.8,2.2),
    levels:[1,2,3,4,5,6,7,8].map(l=>tag(label('LEVEL '+l,{size:56,weight:800,bg:'rgba(0,0,0,.5)'}),-8.3,[-1.3,-4,-6.8,-9.6,-12.4,-15.2,-18,-20.8][l-1],0.5,1.1))};
  const ruler=new THREE.Mesh(new THREE.BoxGeometry(0.12,1,0.05),new THREE.MeshBasicMaterial({color:0xffd23f,toneMapped:false}));scene.add(ruler);
  const tickM=new THREE.MeshBasicMaterial({color:0xffd23f,toneMapped:false});const ticks=[0,-21.8].map(y=>{const t=new THREE.Mesh(new THREE.BoxGeometry(0.7,0.12,0.05),tickM);t.position.set(7.6,y,0.4);scene.add(t);return t});
  const ptr1=pointer(0xffd23f,1.6);scene.add(ptr1);const ptr2=pointer(0xffd23f,1.3);scene.add(ptr2);const ptr3=pointer(0xffd23f,0.42);scene.add(ptr3);
  const bub=bubble('!!');bub.scale.set(0.9,0.9,1);scene.add(bub);

  // ---------- cámara: planos clave (t, posición, objetivo); cortes secos = misma t repetida ----------
  const K=[
    [0,V(-1.5,3.2,14),V(-3,-0.6,0)],[1.7,V(-3.3,-0.9,5.6),V(-3.0,-1.4,0)],[T(1)-0.01,V(-2.6,-1.0,5.0),V(-2.4,-1.45,0)],
    [T(1),V(-1.0,-0.9,5.4),V(-0.6,-1.5,0)],[T(1)+2.0,V(2.2,-1.1,5.2),V(2.4,-1.6,0)],[T(2)-0.01,V(3.6,-2.6,6.6),V(3.9,-3.6,0)],
    [T(2),V(3.6,-2.6,6.6),V(3.9,-3.6,0)],[T(2)+2.6,V(0.3,-11,38),V(0.3,-11,0)],[T(3)-0.01,V(0.3,-11.2,38),V(0.3,-11.2,0)],
    [T(3),V(-1.2,-3.6,8.5),V(-1.2,-4.2,0)],[T(3)+0.62,V(-1.2,-3.6,8.5),V(-1.2,-4.2,0)],
    [T(3)+0.84,V(1.4,-6.4,8.5),V(1.4,-7.0,0)],[T(3)+1.38,V(1.4,-6.4,8.5),V(1.4,-7.0,0)],
    [T(3)+1.6,V(-3.4,-8.6,8.5),V(-3.6,-9.4,0)],[T(3)+2.18,V(-3.4,-8.6,8.5),V(-3.6,-9.4,0)],
    [T(3)+2.4,V(2.8,-9.2,8.5),V(2.8,-9.8,0)],[T(3)+2.85,V(2.8,-9.2,8.5),V(2.8,-9.8,0)],
    [T(3)+3.1,V(0.3,-11.7,8),V(0.3,-12.2,0)],[T(4)-0.01,V(0.3,-11.9,7.4),V(0.3,-12.3,0)],
    [T(4),V(1.2,-10.5,46),V(1.2,-10.6,0)],[T(5)-0.01,V(1.2,-10.8,43),V(1.2,-10.9,0)],
    [T(5),V(4.2,-3.0,19),V(5.4,-5.0,0)],[T(6)-0.01,V(4.6,-8.5,22),V(5.6,-10.5,0)],
    [T(6),V(3.4,-3.4,12.5),V(3.0,-3.9,0)],[T(6)+3.0,V(3.0,-3.6,11),V(3.0,-4.0,0)],[T(7)-0.01,V(2.9,-3.6,11.2),V(2.9,-4.0,0)],
    [T(7),V(0.3,-8.5,40),V(0.3,-9.5,0)],[T(7)+2.0,V(0.3,-9,38),V(0.3,-10,0)],[T(7)+2.6,V(7,-20.2,8),V(10,-21,0)],[T(7)+4.0,V(53,-18.6,20),V(58.3,-19,0)],[T(8)-0.01,V(54,-18.4,21),V(58.3,-18.8,0)],
    [T(8),V(-0.8,-1.0,6.2),V(-2.0,-1.4,0)],[total,V(-1.5,-1.2,4.6),V(-2.0,-1.5,0)],
  ];
  const tgt=V(0,0,0);
  function cam(t){let i=0;while(i<K.length-2&&t>=K[i+1][0])i++;const [t0,p0,q0]=K[i],[t1,p1,q1]=K[i+1];
    const k=t1-t0<0.02?1:ease(clamp((t-t0)/(t1-t0)));camera.position.lerpVectors(p0,p1,k);tgt.lerpVectors(q0,q1,k);camera.lookAt(tgt)}

  return t=>{
    cam(t);
    // --- niveles que se encienden de arriba abajo (beat 2) ---
    for(let l=1;l<=8;l++){const on=l===1?clamp((t-0.2)/0.6):clamp((t-(T(2)+0.15+(l-2)*0.33))/0.4);
      levelMats[l]&&(levelMats[l].emissiveIntensity=0.02+0.16*on);floorMats[l]&&(floorMats[l].emissiveIntensity=0.02+0.14*on);
      pop(L.levels[l-1],t>T(2)&&t<T(3)?clamp((t-(T(2)+0.15+(l-1)*0.3))/0.35):0)}
    for(const {g,l} of torches){const on=l===1||t>T(2)+0.15+(l-2)*0.33;g.visible=on;g.userData.f.scale.setScalar(on?0.9+0.2*Math.sin(t*23+l*3):0)}
    for(const {p,l} of pl)p.intensity=(l===1||t>T(2)+0.15+(l-2)*0.33)?6+Math.sin(t*17+l)*0.6:0;
    // --- beat 0: el vecino golpea el muro; beat 1: entra en el túnel con una antorcha ---
    if(t<T(1)){man.root.position.set(-2.75,-2.2,-1.1);man.root.rotation.y=Math.PI/2;
      man.pose(t<hitT+0.25?[['Unarmed_Melee_Attack_Punch_A',(t%0.75)*1.3]]:[['Unarmed_Idle',t]]);tg.visible=false}
    else if(t<T(8)){const k=clamp((t-T(1))/(T(2)-T(1)-0.2));man.root.position.set(lerp(-2.6,3.6,k),-2.2,-1.1);man.root.rotation.y=Math.PI/2;
      man.pose(k<1?[['Walking_A',t*1.1]]:[['Idle',t]]);tg.visible=true}
    else{man.root.position.set(-2.9,-2.2,-1.0);man.root.rotation.y=Math.PI/2+0.25;man.pose([['Idle',t]]);tg.visible=true}
    const hp=new THREE.Vector3();tf.getWorldPosition(hp);manLight.position.copy(hp);manLight.intensity=tg.visible?5:0;
    for(const c of chunks){const d=t-hitT;if(d<0){c.m.position.copy(c.p0);c.m.rotation.set(0,0,0);c.m.visible=true;continue}
      const dd=Math.min(d,0.9);c.m.position.set(c.p0.x+c.v.x*dd,Math.max(-2.08,c.p0.y+c.v.y*dd-4.9*dd*dd),c.p0.z+c.v.z*dd*0.5);
      c.m.rotation.set(c.r.x*dd,c.r.y*dd,c.r.z*dd)}
    {const d=t-hitT;for(let i=0;i<DN;i++){const [vx,vy,vz]=dv[i],k=d>0?1-Math.exp(-d*2.2):0;
      dp[i*3]=-1.9+vx*k*1.6;dp[i*3+1]=-1.5+vy*k+(i%7)*0.03;dp[i*3+2]=-0.6+vz*k}
      dust.geometry.attributes.position.needsUpdate=true;dust.material.opacity=d>0?Math.max(0,0.85*(1-d/3.5)):0;dust.visible=d>0}
    // --- habitantes ---
    villagers.forEach((v,i)=>v.pose([[vPose[i][0],t+i*0.7]]));
    const crowdK=clamp((t-T(4))/0.5);
    crowd.forEach((a,i)=>{const k=clamp((t-T(4)-i*0.08)/0.35),show=t>=T(4)-0.01;a.root.visible=show&&k>0;
      a.root.scale.setScalar(S*Math.min(1,k*1.2));a.pose([[a.clip,t+a.off]])});
    city2.forEach((a,i)=>a.pose([[a.clip,t+i]]));
    flock.forEach((s,i)=>{s.position.y+=0;s.rotation.z=Math.sin(t*3+i)*0.04;s.visible=i<3||crowdK>0});
    ovenM.emissiveIntensity=t>T(2)+0.8?0.6+0.2*Math.sin(t*9):0;
    {const k=(Math.sin(t*1.3)+1)/2,by=lerp(-20.9,-6.4,k);bucket.position.set(-4.2,by,-1.3);rope.scale.y=Math.max(0.01,-5.9-by);rope.position.set(-4.2,(by-5.9)/2+0.1,-1.3)}
    // --- puerta rodante (beat 6) ---
    {const k=ease(clamp((t-(T(6)+1.5))/1.2)),x=lerp(1.95,3.05,k);door.position.set(x,-5.0+1.05,DOORZ);door.rotation.z=-(x-1.95)/1.05;
      const g1=t>T(6)+1.4&&t<T(6)+2.9;guard1.root.position.set(lerp(1.1,1.75,k),-5,-1.1);guard1.pose([[g1?'Interact':'Idle',t]]);
      guard2.root.position.set(lerp(0.4,1.05,k),-5,-1.1);guard2.pose([[g1?'Interact':'Unarmed_Idle',t+0.4]]);
      const run=clamp((t-T(6))/2.6),ix=lerp(5.4,4.35,run);invader.root.position.set(ix,-5,-1.1);invader.root.visible=t>=T(6)-0.01&&t<T(7);
      const hitAt=T(6)+2.7;invader.pose(t<hitAt?[['Running_A',t]]:t<hitAt+0.9?[['Hit_A',t-hitAt]]:[['1H_Melee_Attack_Chop',(t-hitAt-0.9)%1.1]]);
      bub.visible=t>hitAt&&t<T(7);bub.position.set(4.45,-3.25+0.06*Math.sin(t*8),0.2);pop(L.inside,t>T(6)+3.35&&t<T(7)?clamp((t-(T(6)+3.35))/0.3):0)}
    // --- rótulos del recorrido (beat 3) ---
    const at=(o,a,b)=>pop(o,t>a&&t<b?clamp((t-a)/0.3):0);
    at(L.stable,T(3)+0.05,T(3)+0.84);at(L.kitchen,T(3)+0.85,T(3)+1.6);at(L.well,T(3)+1.62,T(3)+2.4);at(L.wine,T(3)+2.42,T(3)+3.1);at(L.chapel,T(3)+3.1,T(4));
    // --- profundidad y gente (beat 4) ---
    {const k=ease(clamp((t-T(4)-0.2)/0.9)),on=t>T(4)&&t<T(5);ruler.visible=on;ticks.forEach(x=>x.visible=on);
      ruler.scale.y=Math.max(0.01,21.8*k);ruler.position.set(7.6,-21.8*k/2,0.4);ticks[1].position.y=-21.8*k;
      at(L.depth,T(4)+0.3,T(5));at(L.stories,T(4)+0.32,T(5))}
    // --- aire (beat 5) ---
    {const on=t>T(5)-0.3&&t<T(6);air.visible=on;for(let i=0;i<AN;i++){const [a,b,c]=aseed[i],y=0.6-((t*(5+4*b)+a*24)%21);
      ap[i*3]=6.2+(c-0.5)*0.55;ap[i*3+1]=y;ap[i*3+2]=0.15-c*0.5}air.geometry.attributes.position.needsUpdate=true;
      at(L.vent,T(5)+1.3,T(6));ptr1.position.set(6.2,1.0,0.6);ptr1.userData.at(t,t>T(5)&&t<T(6)?clamp((t-T(5)-0.1)/0.3):0)}
    // --- antigüedad y ciudad hermana (beat 7) ---
    at(L.age,T(7)+0.4,T(7)+2.2);at(L.city2,T(7)+4.2,T(8));
    ptr2.position.set(58.3,-16.6,0.8);ptr2.userData.at(t,t>T(7)+4.2&&t<T(8)?clamp((t-T(7)-4.2)/0.3):0);
    // --- final: flecha hacia el hueco del muro ---
    ptr3.position.set(-1.9,-0.72,0.3);ptr3.userData.at(t,t>T(8)+0.3?clamp((t-T(8)-0.3)/0.3):0);
  };
}
