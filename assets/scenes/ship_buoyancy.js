// Escena: por qué flota un barco de acero (principio de Arquímedes).
// Beats: 0 barco · 1 bloque se hunde · 2 densidad · 3 bloque→casco · 4 agua desplazada empuja
//        5 empuje = peso del agua desplazada · 6 equilibrio · 7 carga, se hunde más · 8 línea de carga
export async function build(c) {
  const {THREE, scene, camera, prog, ease, clamp, label, arrow, edges} = c;
  const lerp = (a, b, x) => a + (b - a) * x;
  const fade = (obj, a) => { obj.traverse(o => { if (o.material) { o.material.transparent = true;
    o.material.opacity = a * (o.userData.baseOp ?? 1); } }); obj.visible = a > 0.01; };
  const keepOp = (obj) => obj.traverse(o => { if (o.material) o.userData.baseOp = o.material.opacity ?? 1; });

  // ---------- agua, fondo, plancton ----------
  const water = new THREE.Mesh(new THREE.PlaneGeometry(80, 80),
    new THREE.MeshBasicMaterial({color: 0x0b5a78, transparent: true, opacity: 0.45,
      side: THREE.DoubleSide, depthWrite: false}));
  water.rotation.x = -Math.PI / 2; scene.add(water);
  const grid = new THREE.GridHelper(80, 160, 0x4fd8ff, 0x4fd8ff);
  grid.material.transparent = true; grid.material.opacity = 0.16; grid.position.y = 0.005; scene.add(grid);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80),
    new THREE.MeshStandardMaterial({color: 0x0a1726, roughness: 1}));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -7; scene.add(floor);
  const fgrid = new THREE.GridHelper(80, 80, 0x2aa8d8, 0x2aa8d8);
  fgrid.material.transparent = true; fgrid.material.opacity = 0.10; fgrid.position.y = -6.99; scene.add(fgrid);
  const NP = 500, pp = new Float32Array(NP * 3), seed = [];
  for (let i = 0; i < NP; i++) { seed.push([Math.random() * 30 - 15, Math.random() * 7 - 7, Math.random() * 30 - 15, Math.random()]); }
  const plank = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(pp, 3)),
    new THREE.PointsMaterial({color: 0x7fe6ff, size: 0.05, transparent: true, opacity: 0.55, toneMapped: false}));
  scene.add(plank);

  // ---------- casco (placas de acero) ----------
  const L = 3.6, Wd = 1.6, Hh = 1.1, th = 0.07;
  const steel = new THREE.MeshStandardMaterial({color: 0xc3ccd8, metalness: 0.75, roughness: 0.28});
  const hull = new THREE.Group(), plates = new THREE.Group(); hull.add(plates);
  const plate = (w, h, d, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), steel.clone());
    m.position.set(x, y, z); edges(m, 0x6fe3ff, 0.85); plates.add(m); return m; };
  plate(L, th, Wd, 0, -Hh / 2, 0);
  plate(L, Hh, th, 0, 0, Wd / 2); plate(L, Hh, th, 0, 0, -Wd / 2);
  plate(th, Hh, Wd, L / 2, 0, 0); plate(th, Hh, Wd, -L / 2, 0, 0);
  // línea de carga (pintada en el costado)
  const lineH = 0.95 - Hh / 2;
  const loadLine = new THREE.Group(), llMat = new THREE.MeshBasicMaterial({color: 0xffd23f, toneMapped: false, transparent: true});
  for (const z of [Wd / 2 + 0.045, -Wd / 2 - 0.045]) { const m = new THREE.Mesh(new THREE.BoxGeometry(L * 0.9, 0.07, 0.02), llMat);
    m.position.z = z; loadLine.add(m); }
  loadLine.position.y = -Hh / 2 + 0.95; hull.add(loadLine);
  keepOp(hull); scene.add(hull);

  // ---------- bloque macizo ----------
  const block = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.7, 0.8), steel.clone());
  edges(block, 0xff9a6a, 0.9); keepOp(block); scene.add(block);
  const NB = 90, bp = new Float32Array(NB * 3);
  const bubbles = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(bp, 3)),
    new THREE.PointsMaterial({color: 0xcff6ff, size: 0.09, transparent: true, opacity: 0.8, toneMapped: false}));
  scene.add(bubbles);
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.0, 64),
    new THREE.MeshBasicMaterial({color: 0x9ff0ff, transparent: true, side: THREE.DoubleSide, toneMapped: false}));
  ring.rotation.x = -Math.PI / 2; ring.position.y = 0.02; scene.add(ring);

  // ---------- agua desplazada ----------
  const dispMat = new THREE.MeshBasicMaterial({color: 0x29d3ff, transparent: true, opacity: 0.35, toneMapped: false, depthWrite: false});
  const disp = new THREE.Mesh(new THREE.BoxGeometry(L - 0.1, 1, Wd - 0.1), dispMat);
  edges(disp, 0x9ff3ff, 1); keepOp(disp); scene.add(disp);
  const ghost = disp.clone(); ghost.material = dispMat.clone(); keepOp(ghost); scene.add(ghost);

  // ---------- flechas y carga ----------
  const ups = []; for (let i = 0; i < 5; i++) { const a = arrow(0x3dff8f, 1); a.position.set(-1.4 + i * 0.7, 0, 0); scene.add(a); ups.push(a); }
  const wArrow = arrow(0xff4d4d, 1.8); wArrow.rotation.z = Math.PI; scene.add(wArrow);
  const bArrow = arrow(0x3dff8f, 1.8); scene.add(bArrow);
  const boxes = []; for (let i = 0; i < 4; i++) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.45, 0.9), new THREE.MeshStandardMaterial({color: 0xd9822b, metalness: 0.3, roughness: 0.6}));
    edges(m, 0xffc27a, 1); keepOp(m); hull.add(m); boxes.push(m); }

  // ---------- etiquetas ----------
  const lSteel = label('STEEL  7.85 g/cm³', {color: '#ffb48a', size: 60, bg: 'rgba(5,15,30,.75)'});
  const lWater = label('WATER  1.00 g/cm³', {color: '#7fe6ff', size: 60, bg: 'rgba(5,15,30,.75)'});
  const lDisp = label('DISPLACED WATER', {color: '#9ff3ff', size: 58, bg: 'rgba(5,15,30,.75)'});
  const lW = label('WEIGHT', {color: '#ff6b6b', size: 62}), lBu = label('BUOYANCY', {color: '#5dff9f', size: 62});
  const lLine = label('LOAD LINE', {color: '#ffd23f', size: 60, bg: 'rgba(5,15,30,.75)'});
  const lArch = label('PUSH = WEIGHT OF WATER', {color: '#ffffff', size: 46, bg: 'rgba(5,15,30,.8)'});
  [lSteel, lWater, lDisp, lW, lBu, lLine, lArch].forEach(s => scene.add(s));
  const show = (s, a) => { s.material.opacity = clamp(a); s.visible = a > 0.01; };

  return (t) => {
    const p = i => prog(i), bob = Math.sin(t * 1.6) * 0.04;
    // plancton
    for (let i = 0; i < NP; i++) { const s = seed[i];
      pp[i * 3] = s[0] + Math.sin(t * 0.2 + s[3] * 6) * 0.4; pp[i * 3 + 1] = s[1] + Math.sin(t * 0.3 + s[3] * 9) * 0.2;
      pp[i * 3 + 2] = s[2]; }
    plank.geometry.attributes.position.needsUpdate = true;
    water.material.opacity = 0.42 + Math.sin(t * 0.8) * 0.03;

    // ---- casco: visible en beat 0, se va en 1, vuelve formándose en 3 ----
    let hullA = 1, hullScale = 1, draft = -0.45;               // draft = altura del fondo del casco
    if (t >= c.B[1] && t < c.B[3]) hullA = 1 - ease(p(1) / 0.2);
    if (t >= c.B[3]) { const k = ease((p(3) - 0.45) / 0.55); hullA = k; hullScale = lerp(0.35, 1, k); }
    if (t >= c.B[7]) draft = lerp(-0.45, -0.95, ease(p(7) / 0.85));
    let sinkTilt = 0;
    if (t >= c.B[8]) { const k = ease((p(8) - 0.45) / 0.55); draft = lerp(-0.95, -3.2, k); sinkTilt = 0.25 * k; }
    hull.position.set(0, draft + Hh / 2 + (t < c.B[7] ? bob : bob * 0.5), 0);
    hull.rotation.set(0, 0, sinkTilt); hull.scale.setScalar(hullScale); fade(plates, hullA);
    fade(loadLine, t >= c.B[8] ? ease(p(8) / 0.25) : 0);

    // ---- bloque: cae (1), reposa (2), sube y se transforma (3) ----
    let by = 4, blockA = 0, blockS = 1;
    if (t >= c.B[1] && t < c.B[3]) { blockA = 1; const k = p(1);
      by = k < 0.28 ? lerp(4, 0.35, (k / 0.28) ** 2) : lerp(0.35, -6.65, ease((k - 0.28) / 0.72)); }
    if (t >= c.B[2] && t < c.B[3]) by = -6.65;
    if (t >= c.B[3]) { const k = p(3); by = lerp(-6.65, draft + 0.35, ease(k / 0.45));
      blockA = 1 - ease((k - 0.45) / 0.3); blockS = lerp(1, 0.6, ease((k - 0.45) / 0.3)); }
    block.position.set(0, by, 0); block.rotation.y = t * 0.3; block.scale.setScalar(blockS); fade(block, blockA);
    // burbujas mientras el bloque está bajo el agua
    const under = blockA > 0.05 && by < 0;
    for (let i = 0; i < NB; i++) { const ph = (t * 1.1 + i * 0.137) % 2.6;
      bp[i * 3] = Math.sin(i * 12.9) * 0.5; bp[i * 3 + 1] = Math.min(by + ph * 2.4, -0.05); bp[i * 3 + 2] = Math.cos(i * 7.3) * 0.4; }
    bubbles.geometry.attributes.position.needsUpdate = true; bubbles.visible = under;
    // onda al entrar en el agua
    const tImp = c.B[1] + 0.28 * (c.beatEnd(1) - c.B[1]), dr = t - tImp;
    ring.visible = dr > 0 && dr < 1.6; if (ring.visible) { ring.scale.setScalar(0.6 + dr * 2.2); ring.material.opacity = 1 - dr / 1.6; }

    // ---- etiquetas de densidad (2) ----
    const dA = t >= c.B[2] && t < c.B[3] ? ease(p(2) / 0.2) * (1 - ease((p(2) - 0.9) / 0.1)) : 0;
    lSteel.position.set(0, -5.6, 0); show(lSteel, dA);
    lWater.position.set(0, -2.6, 0.5); show(lWater, dA);

    // ---- agua desplazada (4-6) y copia que se aparta (5) ----
    const sub = Math.max(-draft, 0.01);                         // parte sumergida del casco
    disp.scale.set(1, sub, 1); disp.position.set(0, -sub / 2, 0);
    const dispA = t >= c.B[4] ? ease(p(4) / 0.3) * (t >= c.B[7] ? 1 - ease(p(7) / 0.3) : 1) : 0;
    fade(disp, dispA);
    const gk = t >= c.B[5] && t < c.B[7] ? ease(p(5) / 0.5) : 0;
    ghost.scale.set(1, 0.45, 1); ghost.position.set(0, lerp(-0.22, 2.3, gk), 0);
    fade(ghost, gk * (t >= c.B[6] ? 1 - ease(p(6) / 0.4) : 1));
    lDisp.position.set(0, 3.15, 0); show(lDisp, gk * (t >= c.B[6] ? 1 - ease(p(6) / 0.4) : 1));
    lArch.position.set(0, -2.6, 0); show(lArch, t >= c.B[5] && t < c.B[6] ? ease((p(5) - 0.4) / 0.2) : 0);
    // flechas pequeñas de empuje bajo el casco (4-5)
    const upA = t >= c.B[4] && t < c.B[6] ? ease((p(4) - 0.25) / 0.4) : 0;
    ups.forEach((a, i) => { a.position.y = draft - 1.3 - Math.sin(t * 3 + i) * 0.05; a.userData.set(upA * 1.1);
      a.userData.mat.opacity = upA; });

    // ---- equilibrio de fuerzas (6-8) ----
    const fA = t >= c.B[6] ? ease(p(6) / 0.3) : 0;
    const extra = t >= c.B[7] ? ease(p(7)) : 0, crash = t >= c.B[8] ? ease((p(8) - 0.4) / 0.4) : 0;
    const wl = fA * (1.8 + 0.9 * extra + 0.4 * crash), bl = fA * (1.8 + 0.6 * extra - 1.2 * crash);
    // peso: desde el centro del casco hacia abajo (lado derecho); empuje: desde abajo hacia el casco (izquierdo)
    const hc = draft + Hh / 2;
    wArrow.position.set(1.1, hc, Wd / 2 + 0.25); wArrow.userData.set(wl); wArrow.userData.mat.opacity = fA;
    bArrow.position.set(-1.1, draft - bl - 0.62, Wd / 2 + 0.25); bArrow.userData.set(bl); bArrow.userData.mat.opacity = fA;
    lW.position.set(1.1, hc - wl - 0.75, Wd / 2 + 0.3); show(lW, fA);
    lBu.position.set(-1.1, draft - bl - 0.95, Wd / 2 + 0.3); show(lBu, fA * (1 - crash));

    // ---- carga (7) ----
    boxes.forEach((b, i) => { const k = t >= c.B[7] ? ease((p(7) - i * 0.18) / 0.2) : 0;
      b.position.set(-1.25 + i * 0.83, lerp(4, -Hh / 2 + 0.27, k), 0); fade(b, k); });

    // ---- línea de carga (8) ----
    lLine.position.set(0, draft + Hh + 0.55, 0); show(lLine, t >= c.B[8] ? ease(p(8) / 0.25) * (1 - crash) : 0);

    // ---- cámara: órbita lenta que sigue la acción ----
    let fy = -0.6;
    if (t >= c.B[1] && t < c.B[3]) fy = lerp(-0.6, Math.max(by, -5.2), ease(p(1) / 0.6));
    if (t >= c.B[2] && t < c.B[3]) fy = -5.0;
    if (t >= c.B[3] && t < c.B[4]) fy = lerp(-5.0, -0.6, ease(p(3) / 0.5));
    if (t >= c.B[8]) fy = lerp(-0.6, -1.8, crash);
    const ang = 0.5 + t * 0.008, r = (t < c.B[1] ? lerp(13.5, 12, ease(p(0))) : 12.5) - (t >= c.B[6] ? 1.2 * ease(p(6)) : 0);
    camera.position.set(Math.sin(ang) * r, fy + 4.4, Math.cos(ang) * r);
    camera.lookAt(0, fy - 0.2, 0);
  };
}
