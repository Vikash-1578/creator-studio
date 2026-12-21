/* कटा हुआ चित्र — "यह चीज़ अंदर से ऐसी है".
 *
 * stock footage यह कभी नहीं दिखा सकती. किसी बंद चीज़ के अंदर का ढाँचा —
 * satellite की परतें, bunker की गहराई, ज़मीन के नीचे क्या है — दिखाने का
 * एक ही ईमानदार तरीक़ा है: उसे काटकर दिखाना.
 *
 * तरकीब clipping plane है: एक अदृश्य चाक़ू, जो धीरे-धीरे चीज़ के भीतर धँसता
 * है. उसकी गहराई एक अंक है — `cut` 0 से 1 — इसलिए यह seek करने वाले render
 * में भी उतना ही पक्का चलता है जितना एक सीधी tween.
 *
 * कटी हुई सतह खोखली न लगे, इसके लिए हर परत के पीछे अगली परत खड़ी है और
 * material दोनों तरफ़ से रंगा है. सबसे भीतर एक ठोस गोला है, इसलिए नज़र
 * कहीं भी खाली जगह पर नहीं गिरती.
 *
 *   const c = makeCutaway({ THREE, layers: [
 *     { r: 1.00, color: 0x4a4539 },      // बाहरी खोल
 *     { r: 0.72, color: 0x84241c },      // भीतर
 *     { r: 0.40, color: 0xcf5343, solid: true },
 *   ]});
 *   scene.add(c.group);
 *   c.set({ cut: 0 });     // बंद
 *   c.set({ cut: 1 });     // बीच तक कटा
 */

export function makeCutaway({ THREE, layers, axis = "x", segments = 64,
                              light = 1.0 }) {
  const dir = { x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }[axis] || [1, 0, 0];
  const normal = new THREE.Vector3(...dir);
  const R = Math.max(...layers.map(l => l.r));

  // एक ही चाक़ू हर परत पर. normal उल्टी दिशा में रखी है — इसलिए कटा हुआ
  // हिस्सा camera की तरफ़ से हटता है और कटी सतह दर्शक के सामने आती है.
  // सीधी normal से आधा हिस्सा पीछे से कटता है और सामने सिर्फ़ एक सेंध-सा
  // गोला दिखता है, अंदर कुछ नहीं — पहली कोशिश में यही हुआ था.
  const plane = new THREE.Plane(normal.clone().negate(), R * 1.02);

  const group = new THREE.Group();
  const made = [];
  for (const L of layers) {
    const geo = new THREE.SphereGeometry(L.r, segments, segments / 2);
    const mat = new THREE.MeshLambertMaterial({
      color: L.color,
      side: THREE.DoubleSide,     // कटी सतह पर भीतरी दीवार दिखे
      clippingPlanes: [plane],
      clipShadows: false,
    });
    const m = new THREE.Mesh(geo, mat);
    group.add(m);

    // ठोस परत खोखली न दिखे: कटी सतह पर एक चपटी तश्तरी, जो चाक़ू के साथ
    // खिसकती और सिकुड़ती है. उसका व्यास गोले और कटान की दूरी से निकलता है
    // (r² − c²), इसलिए वह हमेशा ठीक कटान के बराबर रहती है.
    let cap = null;
    if (L.solid) {
      const cg = new THREE.CircleGeometry(1, segments);
      const cm = new THREE.MeshLambertMaterial({ color: L.color,
                                                 side: THREE.DoubleSide });
      cap = new THREE.Mesh(cg, cm);
      if (axis === "x") cap.rotation.y = Math.PI / 2;
      else if (axis === "y") cap.rotation.x = Math.PI / 2;
      group.add(cap);
      made.push({ mesh: cap, mat: cm, geo: cg, L, isCap: true });
    }
    made.push({ mesh: m, mat, geo, L, cap });
  }

  // रोशनी component के अंदर ही, ताकि यह अपने आप में पूरा रहे और हर
  // composition में एक जैसा दिखे.
  const key = new THREE.DirectionalLight(0xfff4e2, 1.05 * light);
  key.position.set(2.2, 2.6, 2.4);
  const fill = new THREE.DirectionalLight(0x8fa6c4, 0.32 * light);
  fill.position.set(-2.4, -0.8, -1.6);
  group.add(key, fill, new THREE.AmbientLight(0xffffff, 0.22 * light));

  /* राज्य से दृश्य. समय का ज़िक्र नहीं. */
  function set(s = {}) {
    if (s.cut !== undefined) {
      // 0 पर चाक़ू चीज़ से बाहर, 1 पर ठीक बीच में
      const d = R * 1.02 * (1 - s.cut);
      plane.constant = d;
      for (const o of made) {
        if (!o.cap) continue;
        const rr = o.L.r * o.L.r - d * d;
        o.cap.visible = rr > 1e-5;
        if (o.cap.visible) {
          const k = Math.sqrt(rr);
          o.cap.scale.set(k, k, 1);
          o.cap.position.set(axis === "x" ? d : 0,
                             axis === "y" ? d : 0,
                             axis === "z" ? d : 0);
        }
      }
    }
    if (s.spin !== undefined) group.rotation.y = s.spin;
    if (s.tilt !== undefined) group.rotation.x = s.tilt;
    if (s.hide !== undefined) {
      // ऊपरी परतें एक-एक कर ग़ायब हों: 0 पर सब, 1 पर सिर्फ़ भीतरी
      const shells = made.filter(o => !o.isCap);
      shells.forEach((o, i) => {
        const turn = i / Math.max(1, shells.length - 1);
        const on = s.hide <= turn + 1e-6;
        o.mesh.visible = on;
        if (o.cap) o.cap.visible = on && o.cap.visible;
      });
    }
  }

  function place(cam, s = {}) {
    const { dist = R * 3.6, high = 0.42 } = s;
    cam.position.set(dist * 0.62, dist * high, dist * 0.78);
    cam.lookAt(0, 0, 0);
  }

  function dispose() { made.forEach(o => { o.geo.dispose(); o.mat.dispose(); }); }

  // renderer.localClippingEnabled = true ज़रूरी है — composition यह करे
  return { group, plane, set, place, dispose, needsLocalClipping: true };
}
