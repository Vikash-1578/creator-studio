/* नक़्शे का texture — d3 से एक offscreen canvas पर, बिना किसी network call के.
 * equirectangular इसलिए कि यही एक रूप है जो गेंद पर भी ठीक बैठता है और चपटा
 * होने पर भी सही नक़्शा रहता है. globe.js का खुलना इसी पर टिका है.  */
export function paintMap(THREE, d3, w, h, draw) {
  const cv = document.createElement("canvas");
  cv.width = w; cv.height = h;
  const ctx = cv.getContext("2d");
  const pr = d3.geoEquirectangular().fitSize([w, h], { type: "Sphere" });
  draw(ctx, d3.geoPath(pr, ctx), pr);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

/* Veriova की "खुली फ़ाइल" रंगत में ज़मीन, समुद्र और सरहदें. */
export function earth(THREE, d3, topojson, TOPO, w = 2048, h = 1024) {
  const land = topojson.feature(TOPO, TOPO.objects.land);
  const countries = topojson.feature(TOPO, TOPO.objects.countries);
  return paintMap(THREE, d3, w, h, (ctx, path) => {
    ctx.fillStyle = "#0d0c0a"; ctx.fillRect(0, 0, w, h);
    ctx.beginPath(); path(d3.geoGraticule10());
    ctx.strokeStyle = "rgba(243,238,226,.07)"; ctx.lineWidth = 1; ctx.stroke();
    ctx.beginPath(); path(land);
    ctx.fillStyle = "#33302a"; ctx.fill();
    ctx.strokeStyle = "#4a4539"; ctx.lineWidth = 1.2; ctx.stroke();
    ctx.beginPath(); path(countries);
    ctx.strokeStyle = "rgba(243,238,226,.10)"; ctx.lineWidth = 0.8; ctx.stroke();
  });
}
