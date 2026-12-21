/* globe — पर एक ही शक्ल में अटका हुआ नहीं.
 *
 * पहले globe सीधे dossier template के अंदर जड़ा था: एक गेंद, एक camera, एक
 * ही panel में, हर video में वही. दर्शक को तीसरी बार में ही पता चल जाता है.
 *
 * यहाँ वही गेंद एक चीज़ और कर सकती है — **खुलकर चपटा नक़्शा बन जाना.** यही
 * वह 3D है जो माहौल नहीं, बात समझाता है: गेंद पर दूरी छोटी दिखती है, नक़्शे पर
 * असली. दोनों एक साथ दिखाने के लिए किसी cut की ज़रूरत नहीं, एक ही shot में
 * खुलकर दिखता है.
 *
 * सब कुछ एक अंक से चलता है — `flat` 0 से 1. seek करने वाले render के लिए यही
 * ज़रूरी है: कोई rAF loop नहीं, कोई जमा होता हुआ हिसाब नहीं, कोई Date.now()
 * नहीं. किसी भी पल पर सीधे पहुँचा जा सकता है.
 *
 *   import { makeGlobe } from "./globe.js";
 *   const g = makeGlobe({ THREE, texture });
 *   scene.add(g.group);
 *   g.set({ lon: 24, lat: 12, dist: 4.6, flat: 0 });   // गेंद
 *   g.set({ flat: 1 });                                 // चपटा नक़्शा
 */

/* गेंद और चपटे नक़्शे, दोनों की जगह एक ही vertex के लिए निकालकर shader में
 * मिला दी जाती है. दोनों एक ही uv से बनती हैं, इसलिए texture दोनों पर ठीक
 * बैठता है — बीच की हर हालत में भी. */
const VERT = `
attribute vec3 aSphere;
attribute vec3 aPlane;
uniform float uFlat;
varying vec2 vUv;
void main() {
  vUv = uv;
  vec3 p = mix(aSphere, aPlane, uFlat);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
}`;

const FRAG = `
uniform sampler2D uMap;
uniform float uDim;
varying vec2 vUv;
void main() {
  vec4 c = texture2D(uMap, vUv);
  gl_FragColor = vec4(c.rgb * uDim, c.a);
}`;

export function makeGlobe({ THREE, texture, radius = 1, segments = 96,
                            planeWidth = null, dim = 1 }) {
  const R = radius;
  // चपटा नक़्शा 2:1 का होता है (equirectangular), गेंद की परिधि जितना चौड़ा
  const PW = planeWidth !== null ? planeWidth : Math.PI * R * 1.1;
  const PH = PW / 2;

  const segX = segments, segY = Math.round(segments / 2);
  const geo = new THREE.BufferGeometry();
  const pos = [], sph = [], pln = [], uvs = [], idx = [];

  for (let y = 0; y <= segY; y++) {
    for (let x = 0; x <= segX; x++) {
      const u = x / segX, v = y / segY;
      // गेंद पर: u देशांतर, v अक्षांश. SphereGeometry के uv से यही मेल खाता है.
      const lon = (u - 0.5) * Math.PI * 2;
      const lat = (0.5 - v) * Math.PI;
      const cl = Math.cos(lat);
      sph.push(-R * cl * Math.cos(lon), R * Math.sin(lat), R * cl * Math.sin(lon));
      pln.push((u - 0.5) * PW, (0.5 - v) * PH, 0);
      uvs.push(u, v);
      pos.push(0, 0, 0);                 // असली जगह shader तय करता है
    }
  }
  for (let y = 0; y < segY; y++) {
    for (let x = 0; x < segX; x++) {
      const a = y * (segX + 1) + x, b = a + segX + 1;
      idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute("aSphere", new THREE.Float32BufferAttribute(sph, 3));
  geo.setAttribute("aPlane", new THREE.Float32BufferAttribute(pln, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(idx);
  // shader जगह बदलता है, इसलिए three ख़ुद सीमा नहीं नाप सकता — हाथ से देते हैं
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), Math.max(R, PW));

  const mat = new THREE.ShaderMaterial({
    vertexShader: VERT, fragmentShader: FRAG,
    uniforms: { uFlat: { value: 0 }, uMap: { value: texture },
                uDim: { value: dim } },
    side: THREE.DoubleSide,
  });

  const mesh = new THREE.Mesh(geo, mat);
  const group = new THREE.Group();
  group.add(mesh);

  /* राज्य से दृश्य — शुद्ध function. इसमें समय का कोई ज़िक्र नहीं. */
  function set(s = {}) {
    if (s.flat !== undefined) mat.uniforms.uFlat.value = s.flat;
    if (s.dim !== undefined) mat.uniforms.uDim.value = s.dim;
    if (s.spin !== undefined) group.rotation.y = s.spin;
  }

  /* camera कहाँ रखें — गेंद के लिए गोल घुमाव, चपटे के लिए सीधा सामने.
   * दोनों के बीच वही `flat` अंक काम करता है, इसलिए camera भी साथ-साथ खुलता है. */
  function place(cam, s = {}) {
    const { lon = 0, lat = 0, dist = 4, flat = 0 } = s;
    const p = (90 - lat) * Math.PI / 180, t = (lon + 180) * Math.PI / 180;
    const orb = new THREE.Vector3(
      -dist * Math.sin(p) * Math.cos(t),
       dist * Math.cos(p),
       dist * Math.sin(p) * Math.sin(t));
    const front = new THREE.Vector3(0, 0, dist * 1.08);
    cam.position.copy(orb).lerp(front, flat);
    cam.lookAt(0, 0, 0);
  }

  function dispose() { geo.dispose(); mat.dispose(); }

  return { group, mesh, set, place, dispose, PW, PH };
}
