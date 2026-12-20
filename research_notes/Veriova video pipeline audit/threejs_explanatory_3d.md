# Three.js Explanatory 3D for a Deterministic, Seek-Driven Documentary Renderer

Scope: which Three.js 3D techniques genuinely *explain* something in a documentary/explainer, and which of those survive a pipeline where every shot is an HTML page (Three.js r182 + GSAP 3) rendered frame-by-frame by headless Chrome on Windows (ANGLE/D3D11), driven by seeking a single paused GSAP timeline. Target 1920x1080 and 1080x1920 at 25 fps.

**Verification key used throughout:** `[VERIFIED]` = confirmed against a primary source cited inline. `[INFERENCE]` = my engineering judgement built on cited facts, not itself sourced. `[UNVERIFIED]` = commonly believed but I could not confirm it in this session.

---

## Q1. Which 3D techniques genuinely aid explanation, and when is each the wrong choice?

### Takeaway

Explanatory 3D earns its place when the *third dimension carries information* — occlusion, interior structure, relative scale, or a real spatial relationship that a 2D chart would have to annotate away. Of the thirteen techniques in the brief, all but one are compatible with a seek-driven deterministic renderer; the exceptions are physics simulation and any particle system that accumulates state. I found no quantitative study ranking explanatory effectiveness of 3D techniques for video, so the "what it explains well / when it's wrong" judgements below are `[INFERENCE]` grounded in the technical capabilities I did verify.

### Cited Findings

- Three.js r182 is a real, shipped release with published release notes, so the target version is valid — [three.js releases](https://github.com/mrdoob/three.js/releases/tag/r182); [releases index](https://github.com/mrdoob/three.js/releases)
- Three.js ships a first-party screen-space thick-line system (`LineSegmentsGeometry` extending `InstancedBufferGeometry`, plus `LineMaterial`) specifically because GPU line width is unusable; it renders "lines in screen-space", `lineWidth` "is specified in *pixels*", and deliberately has **no perspective size attenuation** — [three.js PR #11349](https://github.com/mrdoob/three.js/issues/11349)
- The three.js maintainers' recommended fix for thick lines is the fat-lines example, which "renders lines based on triangles (so called Ribbons or MeshLines)" — [three.js issue #14627](https://github.com/mrdoob/three.js/issues/14627)
- NASA publishes global imagery expressly cleared for "computer graphical simulations", including "media files used in the rendition of 3-dimensional models, such as texture maps and polygon data in any format" — [NASA Images and Media Usage Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/)

### The catalogue

For each: **(a)** what it explains, **(b)** r182 build, **(c)** determinism, **(d)** pitfalls. All (a) and the "wrong choice" calls are `[INFERENCE]`; (b)/(c)/(d) cite where verified.

**1. Exploded diagrams**
- (a) Explains *assembly* and *part-to-whole*: how many pieces, which touches which, in what order it comes apart. Strongest for hardware, devices, engines, buildings. **Wrong choice** when parts have no meaningful adjacency (an "exploded" org chart is decoration) or when there are more than roughly 8–10 pieces, where the viewer loses track.
- (b) Load a GLB with `GLTFLoader`; each part is already its own `Object3D` in the hierarchy. Precompute a per-part explode direction once at load (normalise `part.position` minus assembly centroid, or use a hand-authored axis), store it on `part.userData.explodeDir`, then tween a single scalar `state.explode` from 0→1 and in the redraw set `part.position.copy(part.restPos).addScaledVector(part.userData.explodeDir, state.explode * distance)`. Leader lines from part to label: `TubeGeometry` or `Line2`/`LineMaterial`, never `LineBasicMaterial` (see Q4).
- (c) **Naturally deterministic.** Pure function of one scalar. Ideal for this pipeline.
- (d) Capture `restPos` *before* the first tween runs, or a seek backwards compounds the offset. Do not tween `position` directly with GSAP relative values (`"+=2"`), which are resolved at tween-creation time against whatever the value then was.

**2. Cutaway / section views**
- (a) Explains *interior structure* — what is inside a reactor, a cell, a hard drive, a mountain. The single most "documentary" 3D move, because the camera does something a camera physically cannot. **Wrong choice** when the interior is homogeneous (cutting a solid block reveals nothing), or when the object is already open.
- (b) `THREE.Plane` clipping. Set `renderer.localClippingEnabled = true` (or `clippingPlanes` on the renderer for global planes), then `material.clippingPlanes = [plane]`. Animate `plane.constant` from the GSAP timeline. For a solid-looking cut face rather than a hollow shell, the standard approach is the stencil-buffer cap: render backfaces into the stencil buffer and draw a cap quad — three.js ships this as the `webgl_clipping_stencil` example. Simpler alternative: `material.side = THREE.DoubleSide` so the interior wall is shaded, which reads acceptably at documentary scale.
- (c) **Naturally deterministic.** `plane.constant` is a scalar.
- (d) Clipping planes are in **world space** by default; `material.clipIntersection` and `clipShadows` change semantics. Clipped materials recompile shaders when the *number* of planes changes — keep the array length constant and move the plane instead, or the first frame after a seek can stall on shader compile. `[INFERENCE]`

**3. Camera fly-throughs along a path**
- (a) Explains *spatial continuity and journey* — the route of a pipeline, the layout of a facility, the approach to a landmark. **Wrong choice** for abstract data (flying through a bar chart explains nothing), and for anything where the viewer needs a stable reference frame to read labels.
- (b) `CatmullRomCurve3` over hand-placed control points. In the redraw: `curve.getPointAt(u, camera.position)` and `camera.lookAt(curve.getPointAt(min(u + lookAhead, 1)))` or a separate target curve. Use `getPointAt` (arc-length parameterised), **not** `getPoint` — `getPoint` is parameterised by the control-point index and gives uneven speed between unevenly spaced points. Visualise the path during authoring with `TubeGeometry(curve, ...)`.
- (c) **Naturally deterministic** *provided* you never use `OrbitControls`, `damping`, or any inertia. Controls integrate per-frame deltas and will desynchronise on seek.
- (d) r182 note: `Curves: Invalidate cached lengths when copying or deserializing. #35118` — arc-length caches are a known correctness surface, so if you clone a curve, re-verify `getPointAt` ([r182 release notes](https://github.com/mrdoob/three.js/releases)). Camera roll is not defined by `lookAt` alone; for a barrel-roll or banked turn set `camera.up` explicitly from the curve's Frenet frame (`curve.computeFrenetFrames`).

**4. Data-driven 3D charts (bars, surfaces)**
- (a) Explains *two-independent-variable* data: a surface over (x, y), or a grid of categories × time. **Wrong choice** in almost every other case — a 3D bar chart of one series is strictly worse than a 2D one because perspective makes bars incomparable and occlusion hides the back row. Use it only when the surface's *shape* is the point (a terrain of cost vs two parameters, a yield curve over time).
- (b) `InstancedMesh` with one `BoxGeometry` for bars: `mesh.setMatrixAt(i, matrix)` then `mesh.instanceMatrix.needsUpdate = true`; colour via `setColorAt` + `instanceColor.needsUpdate`. Surfaces: `PlaneGeometry` with a segment count matching your grid, then write `geometry.attributes.position.array[i*3+2] = z` and set `needsUpdate = true`, followed by `computeVertexNormals()`. Axis rules and gridlines: `Line2`/`LineMaterial`.
- (c) **Naturally deterministic.** Data is vendored JSON; the only animated quantity is a reveal scalar.
- (d) `computeVertexNormals()` on every frame of a 200×200 surface is expensive on the CPU; prefer computing the normal analytically in a vertex shader, or accept flat shading. `InstancedMesh` needs `frustumCulled = false` or a manually set `boundingSphere` if instances move far from the origin, otherwise it vanishes.

**5. Scale comparisons**
- (a) Explains *magnitude* better than any number. Putting a human, a bus, and a blue whale in one frame is the canonical explainer move. **Wrong choice** when the ratio exceeds roughly 1000:1 in a single shot — at that point the small object is sub-pixel and you need a logarithmic or nested-reveal treatment instead.
- (b) Trivially geometric. The hard part is numerical: at extreme ratios, 32-bit float depth precision collapses and you get z-fighting. Mitigations: `renderer = new WebGLRenderer({ logarithmicDepthBuffer: true })`, or render in passes with different `camera.near`/`far` and composite. r182 also carries `Core: Fix reversed depth function mapping. #35264`, so reversed-depth behaviour changed in this release ([r182 release notes](https://github.com/mrdoob/three.js/releases)).
- (c) **Naturally deterministic.**
- (d) `logarithmicDepthBuffer` is known to interact badly with some custom shaders and with `ShadowMaterial` (r150 had to add log-depth support to `ShadowMaterial` specifically — [r150 release notes](https://github.com/mrdoob/three.js/releases/tag/r150)). Test it per-shot, not globally.

**6. Orbital mechanics and satellite ground tracks**
- (a) Explains *why* a satellite sees what it sees: revisit time, swath, inclination, the sinusoid a ground track draws on a flat map. One of the few cases where 3D is strictly necessary — the ground track's shape is incomprehensible without the globe.
- (b) Orbit path: sample a Keplerian ellipse into a `CatmullRomCurve3` or directly into a `BufferGeometry`, draw with `Line2`. Ground track: project each orbital position onto the sphere and accumulate into a `LineGeometry`, then animate reveal via `LineMaterial`'s dash parameters (`dashed = true`, animate `dashOffset`) or by rebuilding the geometry's draw range (`geometry.setDrawRange(0, n)`).
- (c) **Deterministic only if you precompute the whole track at load and reveal it**, rather than appending a point per frame. Appending is accumulated state and will produce a wrong-length track on any backwards seek. This is the single most common determinism bug in this category. `[INFERENCE]`
- (d) `setDrawRange` on an indexed geometry counts indices, not vertices. For a smooth sub-segment reveal, dashes are cleaner than draw range.

**7. Particle fields and point clouds**
- (a) Explains *distribution and density* — where galaxies are, where people are, where a dataset's mass sits. Also good for abstract "flow" shots (air over a wing, money through a system). **Wrong choice** when individual identity matters; a point cloud cannot be labelled.
- (b) `Points` + `BufferGeometry` + a custom `ShaderMaterial` (or `PointsMaterial` for simple cases). For hundreds of thousands of points, put the motion entirely in the vertex shader as a *closed-form function of a uniform time* — `uniform float uT;` and `position + flow(position, uT)` — so any `uT` is directly computable. r182 note: `Line, Points: Copy morph targets in copy(). #35147`.
- (c) **Conditionally deterministic, and this is the key constraint.** A particle system that integrates velocity per frame (`p += v * dt`) is *not* seekable and must be rejected outright. A particle system whose position is a pure function `f(seed, index, t)` is perfectly seekable. Rewrite, don't retrofit.
- (d) Randomness must be seeded. `Math.random()` is banned by the pipeline; use a small deterministic PRNG (mulberry32 / xorshift32) seeded per shot, generated **once at load**, baked into a `BufferAttribute`. Never call the PRNG inside the redraw, or the sequence advances with frame count and the output depends on how many frames were drawn before. `PointsMaterial.size` is in world units with attenuation on and pixels with it off — on a 1080x1920 vertical render this changes apparent size, so set `sizeAttenuation` deliberately per aspect.

**8. Volumetric / god-ray light**
- (a) Explains almost nothing on its own — it is atmosphere. Legitimate explanatory use: showing *direction and reach* of a light or beam (a lighthouse's range, a sensor's cone, sunlight angle at solstice). **Wrong choice** whenever it is there "because it looks cinematic"; it costs frame time and compresses contrast.
- (b) Cheap and deterministic: a cone or cylinder mesh with an additive, depth-write-off, `ShaderMaterial` whose alpha falls off with view angle and distance. Expensive: `EffectComposer` with a radial-blur/`UnrealBloomPass`-style pass, or a screen-space god-ray pass driven from the light's projected screen position.
- (c) **Deterministic** as long as every pass is a pure function of uniforms. `EffectComposer` passes that feed the previous frame back in (temporal AA, motion blur, feedback trails) are **not** seekable and must be excluded.
- (d) The screen-space light position must be recomputed after any camera change in the *same* redraw, not from a cached value.

**9. Photoreal Earth (Blue Marble / Black Marble / clouds)**
- (a) Explains *global pattern* — where the lights are at night (development, population), where the green is (biomes), where the clouds band (circulation). The night-lights globe is one of the most information-dense single images available for free.
- (b) `SphereGeometry(r, 128, 64)` with `MeshStandardMaterial` using `map` = Blue Marble, `emissiveMap` = Black Marble with `emissive = 0xffffff`, and optionally a separate slightly larger sphere for clouds with a transparent material. Blend day→night by animating `emissiveIntensity` or by a custom shader mixing on `dot(normal, lightDir)`. A fifth sphere with a backface-rendered additive rim gives the atmosphere.
- (c) **Naturally deterministic** once textures are vendored.
- (d) **Texture loading is asynchronous and will silently produce a black first frame.** The renderer must not capture frame 0 until every `TextureLoader` promise and `LoadingManager.onLoad` has resolved. Also: colour space. Colour textures must be `texture.colorSpace = THREE.SRGBColorSpace`; data textures (height, roughness, masks) must be left as `NoColorSpace`/linear. Getting this wrong is the most common cause of a washed-out or over-dark globe. r182 specifically shipped `ColorManagement: Fix order of color space conversion matrix. #34952`, so colour output changed in this very release ([r182 release notes](https://github.com/mrdoob/three.js/releases)).

**10. Room and desk scenes**
- (a) Explains *context and human scale* — "this happened at a desk", "this is the size of the control room". Also a staging device for props that then get picked up and explained. **Wrong choice** as a substitute for the actual content; a beautifully modelled desk that holds no information is pure cost.
- (b) GLB via `GLTFLoader` + `DRACOLoader`/`KTX2Loader` for compression. Lighting: an HDRI environment map through `RGBELoader` + `PMREMGenerator` (`scene.environment = pmrem.fromEquirectangular(hdr).texture`). r182 reworked PMREM substantially: `PMREMGenerator: Replace the CubeUV atlas with cube render targets. #34585` and `PMREM: Restore minimal roughness, improve roughness ramp. #34645` — so reflections and roughness response differ from earlier releases ([r182 release notes](https://github.com/mrdoob/three.js/releases)).
- (c) **Naturally deterministic.**
- (d) PMREM generation is a one-off GPU cost but must complete before frame 0. Shadow maps: see Q4 — `PCFSoftShadowMap` is gone in r182.

**11. Network / graph layouts in 3D**
- (a) Explains *connectivity and clustering* — who talks to whom, which nodes are hubs. 3D helps only when the graph is genuinely non-planar and 2D produces hairball crossings. **Wrong choice** for most graphs under ~50 nodes, where a clean 2D layout is more readable, and for any graph the viewer must trace edge-by-edge (3D occlusion defeats tracing).
- (b) Nodes: one `InstancedMesh` of spheres. Edges: `LineSegments2`/`LineSegmentsGeometry` with `LineMaterial`, or `TubeGeometry` per edge if you need per-edge thickness variation. Labels: `CSS2DRenderer`/`CSS3DRenderer` overlaid, or `Sprite` with a canvas texture.
- (c) **Must be reworked.** Force-directed layout (d3-force, ngraph) is iterative accumulated state and is *not* seekable. The fix: **run the layout once at load to convergence, freeze the coordinates, and animate only the reveal and the camera.** This is the correct pattern — the layout is a load-time computation, not a render-time one. `[INFERENCE]`
- (d) `CSS2DRenderer` labels live in the DOM, not the WebGL canvas. If the HyperFrames renderer captures only the canvas, DOM labels will be missing from the MP4. Confirm the capture path before relying on them; a `Sprite`-with-canvas-texture label is the safe choice. `[INFERENCE]`

**12. Cross-sections of terrain**
- (a) Explains *subsurface* — geology strata, ice thickness, a valley's profile, a tunnel's depth. Combines well with a scale bar and a vertical-exaggeration callout.
- (b) Build the surface from a `PlaneGeometry` displaced by a vendored heightmap (read pixels once at load into a `Float32Array`, displace on the CPU so you can also query heights). Extrude the side walls as a separate `BufferGeometry` with banded vertex colours for strata. Reveal the cut with a `Plane` clipping plane (as in technique 2) swept across.
- (c) **Naturally deterministic.**
- (d) Vertical exaggeration must be stated on screen or the shot is misleading. Reading a heightmap requires drawing it to a 2D canvas and calling `getImageData` — that is synchronous but needs the image decoded first, so it belongs in the load phase.

**13. Morphing between two states**
- (a) Explains *transformation and equivalence* — a map projection unrolling, a protein folding, a chart becoming a globe, "before → after". Very high explanatory value per second of screen time because the viewer sees the correspondence directly.
- (b) Two routes. (i) `morphTargets`: supply `geometry.morphAttributes.position = [targetArray]` and animate `mesh.morphTargetInfluences[0]` from 0→1. Requires identical vertex counts and matching index order. (ii) Custom shader: supply both positions as attributes (`aPosA`, `aPosB`) and `mix()` them on a uniform — more flexible, no vertex-count ceiling on authoring, and lets you stagger per-vertex for a "wave" morph.
- (c) **Naturally deterministic.** A single influence scalar.
- (d) r182 touched morph plumbing (`Line, Points: Copy morph targets in copy(). #35147`), so verify morph behaviour after any clone. Morph targets and `BatchedMesh` have geometry-compatibility constraints that r182 clarified (`BatchedMesh: Clarify geometry compatibility requirements. #34675`).

### Others explainer channels actually use (same format, condensed)

- **Timeline-on-a-rail / "walk the years"** — camera dollies along a `CatmillRomCurve3` past date-stamped 3D markers. Deterministic, cheap, and strong for history. `[INFERENCE]`
- **Isometric city / infrastructure build-up** — orthographic camera (`OrthographicCamera`) plus staged `InstancedMesh` reveals. The orthographic projection removes perspective distortion so quantities stay comparable — a real explanatory advantage over a perspective camera.
- **Layer-stack separation ("pancake" diagram)** — a special case of exploded view along one axis; explains OSI-style stacks, atmospheric layers, soil horizons. Deterministic.
- **Beam / ray tracing of a signal path** — animated `TubeGeometry` with dash offset, or a `Line2` with `dashOffset` tweened. Explains propagation and latency.
- **Transparent-shell overlay ("x-ray")** — a duplicate mesh with `transparent`, low `opacity`, `depthWrite = false`, rendered after the solid interior. Explains containment without a cut. Needs manual `renderOrder` since transparency sorting is per-object.
- **Globe-to-flat-map unroll** — the highest-value morph in documentary work; explains projection distortion (why Greenland looks wrong) in about four seconds.

### Must be flagged as incompatible with this pipeline

- **Any rigid-body or soft-body physics** (cannon-es, rapier, ammo.js). Physics engines integrate fixed timesteps and are accumulated state. Seeking to t=12.0s does not reproduce the state that playing forward to 12.0s would. `[INFERENCE]` The only safe use is to **bake** the simulation to a keyframe table at authoring time and play the table back by lookup.
- **Temporal post-processing** — TAA, motion blur from previous-frame buffers, trail/feedback effects. Same reason.
- **`OrbitControls` with `enableDamping`**, `MapControls`, any inertial camera.
- **Anything reading `performance.now()`, `Date.now()`, or `clock.getDelta()`.** `THREE.Clock` is wall-clock based and must not appear anywhere in a shot.

### Inferences

- The strongest explanatory techniques (cutaway, exploded, scale, morph) are precisely the ones that reduce to **one animated scalar**, which is also exactly what a seeked timeline drives best. The pipeline's hardest constraint and the best explanatory practice point the same way.
- The techniques that need rework (particles, graph layout, ground tracks) all share one failure mode: they were written as *simulations* rather than as *functions of time*. The uniform fix is to move the iteration to load time and leave only a pure lookup or closed-form evaluation at render time.

### Gaps

- I found **no empirical research** comparing comprehension outcomes for 3D vs 2D explanatory graphics in video. The "what it explains well / when it's wrong" column is reasoned design judgement, not evidence. A report writer should not present it as measured.
- I did not verify whether the HyperFrames renderer captures DOM overlays alongside the WebGL canvas, which determines whether `CSS2DRenderer` labels are usable. This needs a direct test in the pipeline, not research.

---

## Q2. How is each technique built in Three.js r182 — actual classes and approaches?

### Takeaway

The class inventory is stable across r150→r182, but r182 itself changed four things that matter to this pipeline: `PCFSoftShadowMap` was removed, PMREM was re-implemented, the colour-space conversion matrix order was fixed, and reversed-depth mapping was fixed. Anyone porting shots written against an earlier release should re-check shadows, reflections and colour.

### Cited Findings

- `LineSegmentsGeometry` "extends `InstancedBufferGeometry`"; "Regardless of the complexity of the line, only 6 faces are pushed to the GPU"; `LineMaterial` "extends ShaderMaterial" and renders in screen space with `lineWidth` in pixels; it requires the resolution to be supplied — `line.material.resolution.set( window.innerWidth, window.innerHeight )` — because "the line width is in pixels" — [three.js PR #11349](https://github.com/mrdoob/three.js/issues/11349)
- `LineGeometry` and `LineMaterial` "are part of the examples not of the core" and must be imported from the examples/addons path, not from `three` — [three.js issue #14627](https://github.com/mrdoob/three.js/issues/14627)
- r182 changes with direct bearing on 3D explainers, from the official release notes: `PMREMGenerator: Replace the CubeUV atlas with cube render targets. #34585`; `PMREM: Restore minimal roughness, improve roughness ramp. #34645`; `ColorManagement: Fix order of color space conversion matrix. #34952`; `Core: Fix reversed depth function mapping. #35264`; `Curves: Invalidate cached lengths when copying or deserializing. #35118`; `Line, Points: Copy morph targets in copy(). #35147`; `BatchedMesh: Clarify geometry compatibility requirements. #34675`; `Global: Remove code deprecated in r177. #34517` — [three.js releases](https://github.com/mrdoob/three.js/releases)
- r182 renamed a renderer method: `getColorBufferType()` is "@deprecated since r182. Use `.getOutputBufferType()` instead" — [three.js Renderer.js source](https://github.com/mrdoob/three.js/blob/2d050a4b7cf571930733946f3febfb4bfc202f73/src/renderers/common/Renderer.js)
- `PCFSoftShadowMap` was removed/deprecated in r182 via three.js PR #32303; downstream projects were advised to "fallback to type pcf with a warning", and as of that report three.js "will already print a warning if we use pcfsoft and will fallback to pcf" — [A-Frame issue #5767](https://github.com/aframevr/aframe/issues/5767)
- Three.js internally resets GPU line width to 1 in `WebGLState.reset()` (`gl.lineWidth( 1 )`), confirming the core does not attempt thick GPU lines — [WebGLState.js](https://github.com/mrdoob/three.js/blob/2d050a4b7cf571930733946f3febfb4bfc202f73/src/renderers/webgl/WebGLState.js)

### Class quick-reference by technique

| Technique | Core classes | Addon classes (examples/jsm) |
|---|---|---|
| Exploded | `GLTFLoader`→`Object3D` tree, `Vector3` | `DRACOLoader`, `KTX2Loader` |
| Cutaway | `Plane`, `Material.clippingPlanes`, `renderer.localClippingEnabled` | stencil-cap pattern from `webgl_clipping_stencil` |
| Fly-through | `CatmullRomCurve3.getPointAt`, `computeFrenetFrames`, `PerspectiveCamera` | — |
| 3D charts | `InstancedMesh` (`setMatrixAt`/`setColorAt`), `PlaneGeometry`, `BufferAttribute` | `Line2`, `LineGeometry`, `LineMaterial` |
| Scale | `logarithmicDepthBuffer`, multi-pass cameras | — |
| Orbits | `CatmullRomCurve3`, `BufferGeometry.setDrawRange` | `Line2` with `dashed`/`dashOffset` |
| Particles | `Points`, `BufferGeometry`, `ShaderMaterial`, `InstancedBufferAttribute` | — |
| God rays | `ShaderMaterial` (additive, `depthWrite:false`) | `EffectComposer`, `RenderPass`, `UnrealBloomPass`, `ShaderPass` |
| Earth | `SphereGeometry`, `MeshStandardMaterial` (`map`/`emissiveMap`), `TextureLoader`, `LoadingManager` | `RGBELoader` + `PMREMGenerator` |
| Rooms | `GLTFLoader`, `PMREMGenerator`, `scene.environment` | `RGBELoader` |
| Graphs | `InstancedMesh`, `Sprite`, `CanvasTexture` | `LineSegments2`, `LineSegmentsGeometry`, `CSS2DRenderer` |
| Terrain section | `PlaneGeometry`, `BufferAttribute`, `Plane` | — |
| Morph | `geometry.morphAttributes`, `mesh.morphTargetInfluences` | — |

### Inferences

- Because `Line2`/`LineMaterial` take width **in pixels** and need `material.resolution` set explicitly, every shot must set resolution from the *render* size (1920×1080 or 1080×1920), not from `window.innerWidth`. In a headless renderer the window and the render target may differ, and the canonical example code uses `window.innerWidth` — copying it verbatim is a latent bug that makes lines the wrong thickness in the MP4.
- Since `Global: Remove code deprecated in r177` landed in r182, any shot authored against r176 or earlier that used a then-deprecated API will throw rather than warn. A pre-flight console-error check on every shot page is worth building.

### Gaps

- The three.js documentation site restructured during 2025 and the old `docs/api/en/...` HTML paths now 404 on both threejs.org and the GitHub `dev` branch, so I could not fetch the canonical r182 API pages directly. Class names and semantics above are corroborated from source files, release notes and PRs rather than from the rendered docs. A writer should link to the release notes and source, not to guessed doc URLs.
- I did not confirm what, exactly, replaces `PCFSoftShadowMap` in r182 beyond the reported fallback to `PCFShadowMap`, nor whether `VSMShadowMap` is now the recommended soft option.

---

## Q3. Determinism — how should a Three.js scene be driven from a seeked GSAP timeline?

### Takeaway

GSAP documents a *supported* mechanism for exactly this: unhook GSAP's own `requestAnimationFrame` ticker and drive the root timeline to an explicit time with `gsap.updateRoot(t)`. Combined with a strict "timeline mutates plain state, one redraw renders it" architecture, this gives a fully seekable scene. Child-tween `onUpdate` callbacks are documented to be unreliable at time 0 and to fire more than once per seek, so they are the wrong place for a redraw.

### Cited Findings

- GSAP officially supports manual time control: "Normally GSAP handles all of its timing internally using a `requestAnimationFrame` loop ... but some game developers requested a way to manually update the root (global) timeline which is exactly what `gsap.updateRoot()` permits." The documented procedure is `gsap.ticker.remove(gsap.updateRoot)` to unhook the ticker, then `gsap.updateRoot(20)` to set the root time — [gsap.updateRoot()](https://gsap.com/docs/v3/GSAP/gsap.updateRoot())
- GSAP's rendering model is parent-drives-children: "When a timeline renders at a particular time, it loops through its children and says 'okay, you should render as if your playhead is at ____' and if that child is a Timeline with children, it does the same to its children, right on down the line." — [gsap.timeline()](https://gsap.com/docs/v3/GSAP/gsap.timeline()); [Timeline](https://gsap.com/docs/v3/GSAP/Timeline)
- On a seek, **the parent timeline's `onUpdate` fires once while a child timeline's fires multiple times**: a reported case states "setting specific time on main timeline would call child timeline onUpdate multiple times ... the parent will be called onUpdate only once" — [greensock/gsap issue #232](https://github.com/greensock/gsap/issues/232)
- Child callbacks can fire *before* `onStart` and at time zero: "some of the calls with time zero happen even before onStart is called", which GreenSock confirmed is expected for `fromTo` tweens because "a `fromTo()` tween ... applies its starting values immediately by default (you can alter that with `immediateRender:false`), and then it also must do that again when the tween actually starts" — [greensock/gsap issue #232](https://github.com/greensock/gsap/issues/232)
- `onStart` semantics make time-0 callbacks unreliable: "onStart will ONLY fire when the playhead moves PAST 0. If a tween is rendered with the playhead at exactly 0 (which can happen), the onStart won't fire (and that's very intentional)"; "the only time the onUpdate fires before the onStart is when the playhead is at exactly 0" — [greensock/gsap issue #259](https://github.com/greensock/gsap/issues/259)
- `eventCallback()` can set or replace a callback after construction, takes `null` to delete, and allows only one callback per event type: "Animation instances can only have one callback associated with each event type (one onComplete, one onUpdate, one onStart, etc.). So setting a new value will overwrite the old one." — [Timeline.eventCallback()](https://gsap.com/docs/v3/GSAP/Timeline/eventCallback())
- Seeking rewrites child start times rather than the root playhead: "when it's at 2-seconds, you do `tween.seek(5)`. The playhead of the root isn't affected ... in order to make that tween jump to 5 seconds and play appropriately, the tween's `startTime` gets changed to -3." — [gsap.timeline()](https://gsap.com/docs/v3/GSAP/gsap.timeline())
- `smoothChildTiming` controls whether children are repositioned when timing changes; it defaults to `false` for ordinary timelines and `true` for the global timeline — [gsap.timeline()](https://gsap.com/docs/v3/GSAP/gsap.timeline())

### The correct pattern

The architecture that follows from the above is a strict three-layer separation. `[INFERENCE]`, built on the cited GSAP mechanics.

```js
// ---- Layer 1: plain state. No Three.js objects, no accumulation. ----
const state = { explode: 0, camU: 0, cut: 1.2, reveal: 0, morph: 0 };

// ---- Layer 2: the timeline mutates ONLY state. Never touches the scene. ----
const tl = gsap.timeline({ paused: true });
tl.to(state, { explode: 1, duration: 2, ease: 'power2.inOut' }, 0)
  .to(state, { camU: 1, duration: 6, ease: 'none' }, 0)
  .to(state, { cut: -1.2, duration: 3 }, 2);

// ---- Layer 3: ONE pure redraw. state -> scene -> render. ----
function redraw() {
  parts.forEach((p, i) =>
    p.position.copy(restPos[i]).addScaledVector(dirs[i], state.explode * 2.5));
  curve.getPointAt(state.camU, camera.position);
  curve.getPointAt(Math.min(state.camU + 0.02, 1), lookTmp);
  camera.lookAt(lookTmp);
  clipPlane.constant = state.cut;
  renderer.render(scene, camera);
}

// ---- The seek entry point the renderer calls. ----
window.seekTo = (seconds) => { tl.time(seconds, false); redraw(); };
```

Three points about this, each tied to a cited fact:

1. **The redraw is called by the harness after the seek, not by a GSAP callback.** This sidesteps the ordering question entirely. Because `tl.time()` returns only after the timeline has looped through and rendered its children ([gsap.timeline()](https://gsap.com/docs/v3/GSAP/gsap.timeline())), `state` is fully up to date on the next statement. This is the most robust form and I recommend it over any callback.

2. **If you must use a callback, use the parent timeline's, via `eventCallback`.** `tl.eventCallback("onUpdate", redraw)` fires once per seek on the parent ([issue #232](https://github.com/greensock/gsap/issues/232)), whereas a redraw attached to a child tween at position 0 will fire multiple times, can fire before `onStart`, and can fire at time 0 with stale values ([issue #232](https://github.com/greensock/gsap/issues/232); [issue #259](https://github.com/greensock/gsap/issues/259)). Note the documented one-callback-per-type limit — `eventCallback("onUpdate", ...)` silently replaces any `onUpdate` passed to `gsap.timeline({...})` ([eventCallback](https://gsap.com/docs/v3/GSAP/Timeline/eventCallback())).

3. **Prefer `tl.time(t, false)` to `tl.seek(t)` / `tl.progress(p)`.** The second argument suppresses callbacks, which is what you want when the harness drives the redraw itself; it also avoids `onComplete`/`onStart` firing spuriously as the renderer jumps around. `[INFERENCE]`

### Additional determinism rules that follow

- **Never use relative tween values** (`x: "+=2"`). GSAP resolves them against the value present when the tween *initialises*, which under arbitrary seeking is not a fixed quantity. Always tween to absolute values. `[INFERENCE]`
- **Be explicit about `immediateRender`.** `fromTo` applies its "from" values at creation ([issue #232](https://github.com/greensock/gsap/issues/232)); for a shot that will be seeked before it is ever played forward, set `immediateRender: false` where you do not want that, and verify frame 0 visually.
- **Consider `gsap.ticker.remove(gsap.updateRoot)`** so GSAP's rAF loop cannot advance the root behind the renderer's back ([gsap.updateRoot()](https://gsap.com/docs/v3/GSAP/gsap.updateRoot())). With a `paused: true` timeline this is belt-and-braces, but it eliminates a whole class of "the shot drifted" bugs, including ones caused by `gsap.delayedCall` or stray global tweens.
- **No `requestAnimationFrame` render loop at all.** The page should render *only* when `seekTo` is called. A leftover rAF loop both wastes frame time and can race the capture.
- **Seed all randomness once at load.** Generate into typed arrays before frame 0; never call the PRNG inside `redraw`.
- **Guard against ease-induced overshoot.** `back`, `elastic` and custom eases return values outside [0,1]; if a scalar drives an array index or a `getPointAt` parameter, clamp it, since `getPointAt(1.04)` is not defined behaviour. `[INFERENCE]`

### Inferences

- The brief's claim that the correct hook is `timeline.eventCallback("onUpdate", ...)` "which runs after children render" is **directionally right but stated too strongly**. What is documented is that a parent renders its children when it renders, and what is reported is that the parent's `onUpdate` fires exactly once per seek while children's fire several times. I did **not** find an explicit statement in GSAP's documentation that the parent's `onUpdate` is dispatched *after* its children have rendered. Treat "parent `onUpdate` fires once; child `onUpdate` at time 0 is unreliable" as the verified part, and the strict after-ordering as plausible but unconfirmed.
- The safest architecture does not depend on resolving that ambiguity at all: call `redraw()` on the line after `tl.time(t)`.

### Gaps

- **Unconfirmed:** the exact dispatch order of a parent timeline's `onUpdate` relative to its children's rendering, in GSAP 3. Verifying it needs an empirical test (seek a timeline whose child tween writes a value and whose parent `onUpdate` reads it, and log both) rather than more searching. This is cheap to test in the pipeline and worth doing before relying on the callback form.
- I found no GSAP documentation specifically addressing frame-accurate offline rendering, so the recommended pattern is assembled from the documented primitives rather than taken from an official guide.

---

## Q4. Verifying the stated pitfalls, and others that bite in headless rendering

### Takeaway

Pitfall (a) is **confirmed verbatim** from three.js's own documentation. Pitfall (c) is **confirmed but mis-dated** — UMD builds were deprecated at r150 and actually *removed* at r161, so builds r150–r160 still shipped them. Pitfall (b) is **partly confirmed**: the parent-fires-once / child-unreliable-at-zero half is well evidenced; the strict after-children ordering is not documented. Several further pitfalls matter at least as much, and one is new in r182.

### Cited Findings

**(a) `LineBasicMaterial.linewidth` on Windows/ANGLE — CONFIRMED**

- The three.js documentation states: "Due to limitations in the ANGLE layer, with the WebGL renderer on Windows platforms linewidth will always be 1 regardless of the set value." — quoted from the three.js docs in [Stack Overflow 38333977](https://stackoverflow.com/questions/38333977/detecting-support-for-webgl-thick-lines-in-browser) and independently in [HoloJS issue #31](https://github.com/Microsoft/HoloJS/issues/31)
- The cause is the D3D translation layer: "under windows, WebGL calls are translated into DirectX calls using 'Angle' ... there is no lineWidth option in DirectX9" — [three.js issue #3505](https://github.com/mrdoob/three.js/issues/3505), where the three.js team then committed "Docs: Added message regarding linewidth not working on Windows platfo…"
- "Wide lines also don't work in some browsers that don't use ANGLE, such as IE11" — i.e. it is not purely an ANGLE issue — [Stack Overflow 38333977](https://stackoverflow.com/questions/38333977/detecting-support-for-webgl-thick-lines-in-browser)
- It is **detectable at runtime**: `gl.getParameter(gl.ALIASED_LINE_WIDTH_RANGE)` "returns a range on possible values for a line width" and reportedly `[1, 1]` on affected machines — [Stack Overflow 38333977](https://stackoverflow.com/questions/38333977/detecting-support-for-webgl-thick-lines-in-browser)
- The sanctioned workarounds are triangle-based: the maintainers point to the fat-lines example which "renders lines based on triangles (so called Ribbons or MeshLines)" — [three.js issue #14627](https://github.com/mrdoob/three.js/issues/14627) — implemented as `LineSegmentsGeometry` + `LineMaterial`, instanced, screen-space, width in pixels — [PR #11349](https://github.com/mrdoob/three.js/issues/11349)
- TensorBoard hit and documented the same wall, citing this three.js issue: "WebGL enabled line charts have been using a thinner line thickness by default, due to a limitation in WebGL. A common workaround is to render line thickness manually, turning each line segment into a rectangle composed of 2 triangles" — and noted the cost: "line segments used to be representable by 2 vertices are now represented with 6 vertices (2 triangles), so performance is expected to degrade" — [TensorBoard #4590, quoted in three.js issue #14627](https://github.com/mrdoob/three.js/issues/14627)

**(b) GSAP `onUpdate` ordering — PARTLY CONFIRMED**

See Q3 for the full evidence. Verified: parent `onUpdate` fires once per seek while a child timeline's fires multiple times ([issue #232](https://github.com/greensock/gsap/issues/232)); child `onUpdate` can fire before `onStart` and at time 0 ([issue #259](https://github.com/greensock/gsap/issues/259)); `eventCallback` is the documented way to attach it and permits only one per type ([eventCallback](https://gsap.com/docs/v3/GSAP/Timeline/eventCallback())). **Not verified:** that the parent's `onUpdate` is dispatched *after* children render.

**(c) Three.js UMD builds — CONFIRMED, BUT THE DATE IN THE BRIEF IS WRONG**

- Official migration guide, 149 → 150: "The build files `build/three.js` and `build/three.min.js` are deprecated with r150+, and **will be removed with r160**." — [three.js Migration Guide](https://github.com/mrdoob/three.js/wiki/Migration-Guide)
- r150 added the warning, it did not remove the files: "Add deprecation warning to `build/three.js` and `build/three.min.js`. #25465" — [r150 release notes](https://github.com/mrdoob/three.js/releases/tag/r150)
- The actual removal landed one release later than announced, at **r161**: "From r161, the build files build/three.js and build/three.min.js have been removed. We have to use ES Modules or alternatives." — [three.js issue #27763](https://github.com/mrdoob/three.js/issues/27763); corroborated by "Many demos on the internet are no more working since r161" — [three.js issue #29004](https://github.com/mrdoob/three.js/issues/29004)
- The browser warning text was: "Scripts 'build/three.js' and 'build/three.min.js' are deprecated with r150+, and will be removed with r160." — [three.js forum](https://discourse.threejs.org/t/build-three-js-depreciation/53915)
- The import-map pattern is the sanctioned no-build-tool route, and works without a package manager: "You can still use the 'esm' (module) builds, even without a package manager or build tools. You'll just have to configure importMaps" — with the canonical shape being `<script type="importmap">{"imports":{"three":".../build/three.module.js","three/addons/":".../examples/jsm/"}}</script>` followed by `<script type="module">import * as THREE from "three";</script>` — [three.js forum](https://discourse.threejs.org/t/build-three-js-depreciation/53915)
- The maintainers explicitly declined to recommend the global-shim workaround: "I'm not sure we want to recommend the `window.THREE = THREE;` pattern since it is somewhat a hack. Ideally, users decide for an ESM workflow or a build tool." — [three.js PR #25465](https://github.com/mrdoob/three.js/issues/25465)
- A self-built UMD bundle remains possible: "You can configure a minified UMD build by yourself if you need one." — [three.js issue #27763](https://github.com/mrdoob/three.js/issues/27763)

**Other pitfalls that bite in headless frame-by-frame rendering**

- **`PCFSoftShadowMap` is gone in r182.** three.js PR #32303, shipped in r182, removed it; downstream code must "fallback to type pcf with a warning", and three.js itself "will already print a warning if we use pcfsoft and will fallback to pcf" — [A-Frame issue #5767](https://github.com/aframevr/aframe/issues/5767). Any shot page carrying `renderer.shadowMap.type = THREE.PCFSoftShadowMap` will change appearance on upgrade to r182.
- **Colour management changed in r182 itself:** `ColorManagement: Fix order of color space conversion matrix. #34952` — [r182 release notes](https://github.com/mrdoob/three.js/releases). Colour output is therefore not byte-identical to earlier releases; any reference stills must be re-baked.
- **Colour management was re-based at r150**, which renamed `ColorManagement.legacyMode = false` to `ColorManagement.enabled = true` and added Display P3 transforms — [r150 release notes](https://github.com/mrdoob/three.js/releases/tag/r150). Shots copied from pre-r150 tutorials will have wrong gamma.
- **Lighting units changed at r150**: `WebGLRenderer.physicallyCorrectLights = true` became `useLegacyLights = false` — [r150 release notes](https://github.com/mrdoob/three.js/releases/tag/r150). Copied lighting setups from older examples will be wrongly exposed.
- **Reversed depth mapping was fixed in r182** (`Core: Fix reversed depth function mapping. #35264`) and `depthBuffer.setReversed( false )` appears in the renderer's state reset — [r182 release notes](https://github.com/mrdoob/three.js/releases); [WebGLState.js](https://github.com/mrdoob/three.js/blob/2d050a4b7cf571930733946f3febfb4bfc202f73/src/renderers/webgl/WebGLState.js). Relevant to any scale-comparison shot fighting z-precision.
- **Post-processing pass order is a real, documented footgun:** r150 shipped "Fix order of FXAA pass. #25542" in its own examples — [r150 release notes](https://github.com/mrdoob/three.js/releases/tag/r150). If three.js's own examples get composer ordering wrong, a hand-built chain certainly can.
- **`Line2`/`LineMaterial` require an explicit resolution** or widths are wrong — [PR #11349](https://github.com/mrdoob/three.js/issues/11349). In a headless renderer the canonical `window.innerWidth` is the wrong source.

### Inferences — the remaining headless-render hazards the brief asked about

These follow from the pipeline's shape and from the cited facts; I did not find primary sources confirming each one for headless Chrome specifically, so they are flagged.

- **Asynchronous texture loading vs frame 0.** `TextureLoader` is async. If frame 0 is captured before decode completes, the first frames show untextured geometry. The fix is a `LoadingManager` whose `onLoad` resolves a promise, plus an explicit "ready" flag the renderer polls (e.g. `window.__ready = true`) before capturing. Add `renderer.compile(scene, camera)` and one throwaway `render()` to force shader compilation before the first captured frame, otherwise the first frame can also differ from the rest. `[INFERENCE]`
- **`preserveDrawingBuffer`.** If the harness captures by `canvas.toDataURL()` / `toBlob()` rather than by CDP screenshot, the WebGL buffer must be preserved or the capture is blank, because the buffer is cleared after compositing. If the harness screenshots the *page* via Chrome DevTools Protocol, it is not needed and costs performance. **Determine which the renderer does before setting it.** `[INFERENCE]` — I did not verify HyperFrames' capture mechanism.
- **Device pixel ratio.** `renderer.setPixelRatio(window.devicePixelRatio)` is standard web advice and is wrong here: it makes output size depend on the headless viewport's DPR. Set `renderer.setSize(1920, 1080, false)` and `setPixelRatio(1)` explicitly, and size the canvas in CSS to match, so the framebuffer is exactly the output resolution. `[INFERENCE]`
- **Antialiasing.** `{ antialias: true }` gives MSAA on the default framebuffer, but MSAA does **not** apply to render targets used by `EffectComposer`, so a shot gains aliasing the moment post-processing is added. Options: render at 2× and downsample (deterministic, expensive), or use an `SMAAPass`/`FXAAPass` (deterministic, softer). Avoid TAA — it is temporal and unseekable. Note three.js itself switched its manual to "Use antialiasing. #25408" at r150 — [r150 release notes](https://github.com/mrdoob/three.js/releases/tag/r150). `[INFERENCE]`
- **Shadow map determinism.** Shadow maps are recomputed from scene state each frame and are deterministic *given identical scene state*; they do not accumulate. However `shadow.autoUpdate`/`needsUpdate` optimisations that skip recomputation introduce frame-order dependence and must be left alone. With `PCFSoftShadowMap` removed in r182 ([A-Frame #5767](https://github.com/aframevr/aframe/issues/5767)), soft shadows need a different approach, and `shadow.bias`/`normalBias` will need re-tuning. `[INFERENCE]`
- **ANGLE/D3D11 shader-compile divergence.** Because Windows Chrome translates GLSL through ANGLE to HLSL, a custom shader that compiles on a developer's Mac may fail or behave differently on the render box. Validate every custom `ShaderMaterial` on the actual Windows renderer, and check the browser console for compile warnings on every shot. `[INFERENCE]`
- **Headless GPU availability.** Older `--headless` Chrome fell back to SwiftShader (software) for WebGL, which is dramatically slower and can differ in output. If the renderer uses modern headless with real GPU access, this is moot; if not, it is the single biggest performance variable. Verify by logging `gl.getParameter(gl.UNMASKED_RENDERER_WEBGL)` from each shot page. `[INFERENCE]` — this is worth an explicit check, not an assumption.

### Gaps

- I did not find primary documentation on headless Chrome's `preserveDrawingBuffer` requirements, DPR handling, or GPU-vs-SwiftShader selection for the specific version in this pipeline. All four should be settled by instrumenting one test shot rather than by further research.
- I could not confirm the brief's "no UMD build since r150" in the form stated; the accurate statement is **deprecated at r150, removed at r161**. A writer should use the corrected dates.

---

## Q5. Free, legally usable assets — NASA imagery and CC0 3D models

### Takeaway

NASA's usage guidelines explicitly cover texture maps and polygon data for 3D rendering, which is unusually clean for this use case, but NASA imagery is **not** CC0 and carries conditions: no implied endorsement, attribution expected, and the NASA insignia and logotype are *not* public domain. Blue Marble Next Generation gives 500 m/pixel monthly global colour; Black Marble 2016 gives night lights up to 86400×43200. Smithsonian Open Access is the strongest genuinely-CC0 source for documentary-grade 3D objects.

### Cited Findings

**NASA terms — the operative text**

- "NASA content — images, audio, video, and media files **used in the rendition of 3-dimensional models, such as texture maps and polygon data in any format** — generally are not subject to copyright in the United States. You may use this material for educational or informational purposes, including photo collections, textbooks, public exhibits, **computer graphical simulations** and Internet Web pages." — [NASA Images and Media Usage Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/)
- "**The NASA Insignia, Logotype, identifiers, and imagery are not in the public domain.** The use of the Insignia, Logotype and NASA identifiers is protected by law" — [same](https://www.nasa.gov/nasa-brand-center/images-and-media/)
- "NASA should be acknowledged as the source of the material." — [same](https://www.nasa.gov/nasa-brand-center/images-and-media/)
- Commercial use: "NASA imagery can be generally used editorially within published works that are not promotional in nature. If the NASA material is to be used for commercial purposes, including advertisements, it must not explicitly or implicitly convey NASA's endorsement of commercial goods or services." — [same](https://www.nasa.gov/nasa-brand-center/images-and-media/)
- Third-party content caveat: "NASA occasionally uses copyright-protected material of third parties with permission on its website. Those images will be marked identified as copyright protected with the name of the copyright holder. NASA's use does not convey any rights to others to use the same material." — [same](https://www.nasa.gov/nasa-brand-center/images-and-media/)
- Identifiable persons: using media with an identifiable person "for commercial purposes may infringe that person's right of privacy or publicity, and permission should be obtained from the person." — [same](https://www.nasa.gov/nasa-brand-center/images-and-media/)

**Blue Marble**

- Blue Marble (2002): "True-color global imagery at 1km resolution" — [NASA Earth Observatory](https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/)
- Blue Marble: Next Generation is "a series of images that show the color of the Earth's surface for each month of 2004 at very high resolution (**500 meters/pixel**) at a global scale" — [Blue Marble: Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/)
- Four downloadable map sets are offered: **Base Map**, **Base Map + Topography**, **Base Map + Topography + Bathymetry**, and **Topography and Bathymetry Maps** — [same](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/)
- File naming reveals the tiling: `world.200401.3x5400x2700.jpg` (base, January) and `world.topo.bathy.200408.3x5400x2700.jpg` (topo+bathy, August) — i.e. served as tiles of 5400×2700 — [same](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/)
- **Required credit:** "Anyone using or republishing Blue Marble: Next Generation please credit 'NASA Earth Observatory.'" — [same](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/)
- Known data limitations to disclose if the shot makes a claim: "shallow coastal water and deep ocean appear unnatural" and "the data do not completely distinguish between snow and cloud cover in areas with short-term snow cover (less than three or four months)" — [same](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/)
- Higher-resolution global imagery is also offered pre-tiled: "Some of our higher resolution global imagery are provided as individual tiles to facilitate easier downloading and manipulation." — [Global Image Grid](https://science.nasa.gov/earth/earth-observatory/global-image-grid/)

**Black Marble (night lights)**

- Flat maps of 2016 night lights "are available as JPEG and GeoTIFF, in three different resolutions: **0.1 degrees (3600x1800), 3km (13500x6750), and 500m (86400x43200)**", with the 500 m version supplied as a tile grid (A1…D2) — [Earth at Night / Black Marble: Flat Maps](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/)
- Native sensor scale: "Each pixel shows roughly 0.46 miles (**742 meters**) across", from Suomi NPP VIIRS — [NASA SVS Black Marble 2016](https://science.nasa.gov/svs/black-marble-2016/); [SVS 30876](https://svs.gsfc.nasa.gov/30876/)
- A pre-rendered rotating-globe version exists if a 3D build is not wanted — [Black Marble 2016 (Rotating Globe)](https://svs.gsfc.nasa.gov/30878/)
- The Black Marble product line is documented at [NASA Earthdata](https://www.earthdata.nasa.gov/data/projects/black-marble); the event-based night-lights dataset is 500 m spatial resolution — [VEDA data catalog](https://www.earthdata.nasa.gov/dashboard/data-catalog/nighttime-lights-SE)
- Related SVS products for comparison shots: "Black Marble 2012 vs. 2016", "A Changing Earth at Night", "Earth at Night 2012" — [SVS 30876](https://svs.gsfc.nasa.gov/30876/)

**CC0 / public-domain 3D models suitable for documentary**

- **Smithsonian Open Access** is the strongest source: "View, interact, and download Smithsonian 3D content" at [3d.si.edu](https://3d.si.edu/) / [3d.si.edu/cc0](https://3d.si.edu/cc0), part of [Smithsonian Open Access](https://www.si.edu/openaccess). Holdings include genuinely documentary subjects — Apollo 11 crew hatch, *Triceratops horridus*, the George Washington statue, Chinese ritual bronzes — [3d.si.edu/explore](https://3d.si.edu/explore)
- Licence is explicitly CC0: Smithsonian released "2.8 Million Images + Data into the Public Domain Using CC0" in February 2020 and worked with Sketchfab "to make all of the Smithsonian's 3D scans and models available for download and reuse", coinciding with Sketchfab adding "formal support for CC0 so that any cultural institutions can now easily dedicate their 3D scans and models to the public domain" — [Creative Commons](https://creativecommons.org/2020/02/27/smithsonian-releases-2-8-million-images-data-into-the-public-domain-using-cc0/)
- Smithsonian's Sketchfab presence states: "Now you can download, remix, reuse and share our CC0 content, for free, for any purpose!" — [sketchfab.com/Smithsonian](https://sketchfab.com/Smithsonian)
- Scale and formats: roughly 1,700–2,000 cultural-heritage models were released "in OBJ and glTF format under a CC0 licence" — [CG Channel](https://www.cgchannel.com/2020/03/get-2000-free-3d-models-from-the-smithsonian-collection/); the curated collection is at [sketchfab.com/nebulousflynn/collections/cc0](https://sketchfab.com/nebulousflynn/collections/cc0) — [Smithsonian Magazine](https://www.smithsonianmag.com/smart-news/you-can-now-download-1700-free-3-d-models-cultural-heritage-artifacts-180974308/)
- **NASA 3D Resources** at `science.nasa.gov/3d-resources` hosts spacecraft models, 3D-printable STL and planet textures (e.g. Perseverance rover STL, ISS GLB), each with a credit line — per the catalogued provider description for [science.nasa.gov](https://science.nasa.gov/3d-resources) (`science-nasa-gov/models-3d`)
- **NIH 3D** (`3d.nih.gov`) holds biomedical models — organs, molecules, pathogens, devices — organised into collections (Heart Library, Human Reference Atlas, 3D Pollen Library, COVID-19 Response) with licence and polygon-count metadata, which is the right source for any medical or molecular explainer — per the catalogued provider description for [3d.nih.gov](https://3d.nih.gov) (`threed-nih-gov/models-3d`)
- **Sketchfab** more broadly can be filtered by licence; `list_filters` exposes "valid license and categories values ... or what a licence requires", so CC0-only or CC-BY-only queries are possible — [sketchfab.com](https://sketchfab.com)
- **ambientCG** (`ambientcg.com`) provides PBR material/texture sets organised into themed collections for scene dressing — per the catalogued provider description for [ambientcg.com](https://ambientcg.com) (`ambientcg-com/pbr-assets`)

### Inferences

- NASA imagery is best described in a licence register as **"public domain in the US, with attribution expected and endorsement restrictions"**, not as CC0. For a monetised documentary channel the two live constraints are: do not use the NASA insignia or logotype as a graphic element, and do not place NASA footage adjacent to anything that reads as a product endorsement.
- For a globe shot, the practical texture set is: BMNG base (or base+topo+bathy) as `map`, Black Marble 2016 as `emissiveMap`, BMNG topography as a normal/bump source. At 1920×1080, a 5400×2700 tile is already more than the sphere needs; downsample to 4096×2048 per hemisphere or 8192×4096 equirectangular to stay inside 8 GB VRAM.
- Smithsonian CC0 + NASA 3D Resources + NIH 3D cover most documentary subject matter (artefacts, spacecraft, anatomy) without touching game-asset marketplaces, which is what the brief asked for.

### Gaps

- **I could not verify a specific NASA cloud-cover texture** (resolution, URL, terms). The BMNG download page lists base, topography and bathymetry maps but **no cloud layer**. A widely-circulated `cloud_combined_2048.jpg` is attributed to NASA Visible Earth in many tutorials, but I did not confirm it against a NASA page in this session and will not assert a resolution or licence for it. This needs one direct check of NASA Visible Earth before use.
- I did not verify ambientCG's licence terms from its own site. It is widely documented as CC0, but that is `[UNVERIFIED]` here — confirm before shipping.
- I did not check whether the specific BMNG and Black Marble image records carry any third-party copyright marking, which NASA's guidelines warn can happen. Check each image record page, not just the collection page.
- No source found for whether Blue Marble/Black Marble assets are redistributable *bundled inside* a product (as opposed to used in a video). For vendoring into a repo that is published, read the guidelines again with that question in mind.

---

## Q6. Performance at 1920×1080 frame-by-frame on an RTX 5050 laptop with 8 GB VRAM

### Takeaway

I found **no primary benchmark data** for three.js on an RTX 5050 or for headless-Chrome offline rendering throughput, so everything in this section is reasoned from the architecture and from the one hard performance fact I did verify (triangle-based thick lines cost 3× the vertices of GPU lines). Treat the numbers as planning estimates to be replaced by a measured baseline, not as findings.

### Cited Findings

- Thick lines cost real throughput: converting GPU lines to triangles means "line segments used to be representable by 2 vertices are now represented with 6 vertices (2 triangles), so performance is expected to degrade" — [TensorBoard #4590, quoted in three.js issue #14627](https://github.com/mrdoob/three.js/issues/14627)
- `LineSegmentsGeometry` mitigates this by instancing: "Regardless of the complexity of the line, only 6 faces are pushed to the GPU. The additional data pushed to the GPU is an array of start-end xyz-pairs" — [PR #11349](https://github.com/mrdoob/three.js/issues/11349)
- r182 made several allocation and caching improvements relevant to per-frame cost: `Bindings: Avoid cache key allocations in _update(). #35120`; `BufferGeometry: Finalize tangents once per vertex. #34624`; `EdgesGeometry: Use a Map for edge lookups. #34805`; `(Interleaved)BufferAttribute: Optimize normalized data access. #34992`; `Math: Improve tree-shaking of unused classes. #34619`; plus a fixed memory leak, `BatchedMesh: Fix memory leak of previous matrix data. #35272` — [r182 release notes](https://github.com/mrdoob/three.js/releases)
- Bundle size for reference, from r182-era PR reports: full ESM WebGL build is 356.88 kB raw / 86.59 kB gzipped; tree-shaken minimal WebGL build 488.61 / 121.38 — [three.js PR #32329](https://github.com/mrdoob/three.js/issues/32329)

### Inferences — what is realistic

All `[INFERENCE]`.

The governing insight is that **offline rendering is not real-time rendering**. The renderer seeks, draws, and captures; there is no 40 ms budget per frame. A 20 ms frame and a 200 ms frame both finish; the difference is wall-clock render time for the shot. At 25 fps, a 10-second shot is 250 frames, so:

- 20 ms/frame → 5 s of rendering per shot (plus capture and encode overhead)
- 100 ms/frame → 25 s
- 500 ms/frame → ~2 minutes
- 2 s/frame → ~8 minutes

So the right question is not "will it hit 25 fps" but "what is the per-frame cost, and is the total acceptable". In practice the **capture and PNG/encode path usually dominates**, not the WebGL draw, for anything but the heaviest scenes. Measure the pipeline with an empty scene first to establish the floor.

**Comfortable at 1920×1080** (likely well under 50 ms/frame on this class of GPU):
- Exploded diagrams, cutaways, morphs, scale comparisons, fly-throughs, 3D bar charts, terrain sections, layer stacks — these are low-poly, few-draw-call scenes.
- `InstancedMesh` up to roughly 100k instances in one draw call.
- `Points` up to a few million with a simple vertex shader.
- A photoreal Earth with 8192×4096 textures — the cost is memory and load time, not per-frame draw.

**Needs care:**
- `Line2`/`LineMaterial` at high segment counts. Instancing keeps the geometry upload small ([PR #11349](https://github.com/mrdoob/three.js/issues/11349)) but fragment cost scales with on-screen line *area*; thousands of thick lines covering the frame is a fill-rate problem. For a dense network graph, prefer thin instanced lines plus a handful of thick highlighted edges.
- `EffectComposer` chains. Each full-screen pass is another 1920×1080 of fragment work plus a render target (about 8 MB at RGBA8, more at half-float). Four or five passes is fine; fifteen is not.
- Supersampling for antialiasing. Rendering at 3840×2160 and downsampling is 4× the fragment cost — often still acceptable offline, and usually the best-looking deterministic AA.
- `computeVertexNormals()` per frame on a large surface — a CPU cost that will dominate before the GPU does.

**Likely too expensive / should be restructured:**
- Real-time path tracing or heavy GI. Deterministic only if sample counts are fixed and the sampler is seeded — and if it is progressive across frames it is accumulated state and unseekable anyway.
- Very large volumetric raymarching at full resolution. Render volumetrics at half or quarter resolution into a render target and upsample.
- Multiple 4096² shadow-map cascades on a scene that only needs one light.

**VRAM budget on 8 GB.** Textures dominate. An 8192×4096 RGBA8 texture is ~134 MB, and ~179 MB with mipmaps. A photoreal Earth with day, night, clouds, normal and specular at that size is roughly 0.9 GB — fine. The same five maps at 16384×8192 is ~3.6 GB, which on an 8 GB card shared with render targets, the composer chain and Chrome's own allocations is asking for trouble. Practical rules: cap colour textures at 8192×4096, use `KTX2Loader` with Basis compression where quality allows, dispose textures between shots, and prefer one shared equirectangular map over per-hemisphere tiles.

**Load-time cost is the hidden one.** PMREM generation from an HDRI, Draco decode, heightmap `getImageData`, graph layout convergence and PRNG population all happen once per shot — but "once per shot" across 200 shots is real time, and it all sits before frame 0. Budget it separately, and cache aggressively (e.g. pre-bake the PMREM to a file rather than generating it on every shot page).

### Gaps

- **No benchmark data found** for three.js throughput on RTX 5050, nor for headless-Chrome WebGL capture rates. The estimates above are architectural reasoning and must be replaced by a measured baseline from the actual pipeline: render one empty-scene shot and one representative heavy shot, and record per-frame wall time.
- I could not determine whether the headless Chrome in this pipeline uses the discrete GPU or falls back to software rasterisation, which would change every number above by an order of magnitude. This is the **highest-value single measurement** to take, via `gl.getParameter(gl.UNMASKED_RENDERER_WEBGL)` logged from a shot page.
- No source found quantifying the capture/encode overhead per frame in HyperFrames specifically, which may well be the dominant term.
