/* Oko का वह console जिस पर Petrov ने पढ़ा — सिर्फ़ इसी फ़िल्म के लिए.
 * script की पहली लाइन: "The screen said: missile launch."
 * इसकी कोई footage दुनिया में नहीं है. इसलिए यह बनाया गया है.  */

export function mount(THREE, { font = null } = {}) {
  const group = new THREE.Group();
  const M = (c, o = {}) => new THREE.MeshLambertMaterial({ color: c, ...o });

  // ---- console की देह: झुका हुआ पटल और नीचे का खाना ----
  const desk = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.72, 1.05), M(0x2b2a26));
  desk.position.y = -0.36;
  const panel = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.28, 0.16), M(0x343128));
  panel.position.set(0, 0.52, -0.36);
  panel.rotation.x = -0.20;
  group.add(desk, panel);

  // ---- गोल scope: वही जिस पर बिंदु उभरे ----
  const glass = new THREE.Mesh(new THREE.CircleGeometry(0.46, 64),
                               new THREE.MeshBasicMaterial({ color: 0x07140d }));
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.46, 0.50, 64), M(0x8d8778));
  const scope = new THREE.Group();
  scope.add(glass, ring);
  scope.position.set(-0.62, 0.60, -0.22);
  scope.rotation.x = -0.20;
  group.add(scope);

  // जालीदार घेरे — phosphor हरा
  const gm = new THREE.LineBasicMaterial({ color: 0x2f6b43, transparent: true,
                                           opacity: 0.55 });
  for (const r of [0.15, 0.29, 0.43]) {
    const pts = [];
    for (let i = 0; i <= 72; i++) {
      const a = i / 72 * Math.PI * 2;
      pts.push(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, 0.002));
    }
    scope.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), gm));
  }

  // ---- पाँच बिंदु. पहला अकेला, फिर चार और. ----
  const WHERE = [[-0.10, 0.20], [0.14, 0.05], [-0.22, -0.06], [0.05, -0.23], [0.26, 0.24]];
  const blips = WHERE.map(([x, y]) => {
    const b = new THREE.Mesh(new THREE.CircleGeometry(0.030, 20),
      new THREE.MeshBasicMaterial({ color: 0xff4a2e, transparent: true, opacity: 0 }));
    b.position.set(x, y, 0.004);
    const halo = new THREE.Mesh(new THREE.RingGeometry(0.038, 0.052, 28),
      new THREE.MeshBasicMaterial({ color: 0xff4a2e, transparent: true, opacity: 0 }));
    halo.position.copy(b.position);
    scope.add(b, halo);
    return { b, halo };
  });

  // ---- लाल पट्टी: ПУСК ----
  const word = new THREE.Mesh(new THREE.PlaneGeometry(1.08, 0.26),
    new THREE.MeshBasicMaterial({ color: 0x3a0f0a }));
  word.position.set(0.62, 0.74, -0.21);
  word.rotation.x = -0.20;
  group.add(word);
  // शब्द canvas पर लिखा जाता है — किसी font फ़ाइल पर निर्भर नहीं, और
  // render हर बार एक जैसा निकलता है.
  const wc = document.createElement("canvas");
  wc.width = 1024; wc.height = 200;
  const wx = wc.getContext("2d");
  wx.fillStyle = "#ff2d18"; wx.fillRect(0, 0, 1024, 200);
  wx.fillStyle = "#1a0603";
  wx.textAlign = "center"; wx.textBaseline = "middle";
  wx.font = "700 108px Georgia, serif";
  wx.letterSpacing = "18px";
  wx.fillText("ПУСК", 512, 86);
  wx.font = "500 40px Georgia, serif";
  wx.letterSpacing = "10px";
  wx.fillText("LAUNCH", 512, 158);
  const wordTex = new THREE.CanvasTexture(wc);
  wordTex.colorSpace = THREE.SRGBColorSpace;
  const wordLit = new THREE.Mesh(new THREE.PlaneGeometry(1.02, 0.20),
    new THREE.MeshBasicMaterial({ map: wordTex, transparent: true, opacity: 0 }));
  wordLit.position.set(0.62, 0.74, -0.198);
  wordLit.rotation.x = -0.20;
  group.add(wordLit);

  // ---- क़तारों में छोटी बत्तियाँ, जो कुछ नहीं कहतीं ----
  for (let i = 0; i < 18; i++) {
    const d = new THREE.Mesh(new THREE.CircleGeometry(0.018, 10),
      new THREE.MeshBasicMaterial({ color: i % 5 === 0 ? 0xc8a54e : 0x4a4539 }));
    d.position.set(0.18 + (i % 9) * 0.105, 0.34 - Math.floor(i / 9) * 0.10, -0.205);
    d.rotation.x = -0.20;
    group.add(d);
  }

  const key = new THREE.DirectionalLight(0xbcd2e8, 0.50);
  key.position.set(-1.4, 2.0, 2.2);
  const glow = new THREE.PointLight(0xff5a3a, 0.0, 4);   // पट्टी जलने पर कमरा लाल
  glow.position.set(0.62, 0.74, 0.5);
  group.add(key, glow, new THREE.AmbientLight(0x30404f, 0.42));

  /* t 0→1
       0.00–0.22  पहला बिंदु अकेला
       0.22–0.38  ПУСК जलती है
       0.38–0.88  बाक़ी चार, एक-एक कर  */
  function set(t) {
    const k = Math.min(1, Math.max(0, t));
    const on = (a, b) => Math.min(1, Math.max(0, (k - a) / (b - a)));
    const first = on(0.00, 0.22);
    blips[0].b.material.opacity = first;
    blips[0].halo.material.opacity = first * 0.55 * (1 - 0.5 * on(0.38, 0.9));
    blips[0].halo.scale.setScalar(1 + first * 0.5);
    for (let i = 1; i < 5; i++) {
      const s = 0.38 + (i - 1) * 0.125, v = on(s, s + 0.10);
      blips[i].b.material.opacity = v;
      blips[i].halo.material.opacity = v * 0.5;
      blips[i].halo.scale.setScalar(1 + v * 0.5);
    }
    const lit = on(0.22, 0.38);
    wordLit.material.opacity = lit;
    glow.intensity = lit * 1.5;
  }

  function place(cam, s = {}) {
    const { dist = 4.3, side = -0.30, high = 1.15 } = s;
    cam.position.set(side * dist, high, dist);
    cam.lookAt(0, 0.35, 0);
  }

  return { group, set, place, blips };
}
