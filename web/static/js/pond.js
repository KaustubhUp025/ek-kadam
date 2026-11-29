// The 3D pond (showcase tier: parent and judge pages only, never the child screen).
// Everything is built in code. The page works without it: if WebGL or this file fails,
// the still picture underneath stays and the text list remains the record of a decision.
import * as THREE from "../vendor/three.module.min.js";

const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
const color = (token) => new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue(token).trim());
const ease = (t) => 1 - Math.pow(1 - t, 3);
const MAX_RIPPLES = 8;

let paused = reduced.matches || store.get("motionPaused", false);
const ponds = [];

/* ---------- Water ---------- */
const WATER_VERTEX = `
  uniform float uTime;
  uniform vec3 uRipples[${MAX_RIPPLES}];
  varying float vHeight;
  varying float vRing;
  varying vec2 vPlace;
  varying vec3 vNormalW;
  varying vec3 vView;
  float ripple(vec2 p, out float ring) {
    float h = 0.0;
    ring = 0.0;
    for (int i = 0; i < ${MAX_RIPPLES}; i++) {
      float age = uTime - uRipples[i].z;
      if (age < 0.0 || age > 3.2) continue;
      float d = distance(p, uRipples[i].xy);
      float front = d - age * 1.5;
      float band = exp(-front * front * 9.0) * (1.0 - age / 3.2);
      h += sin(front * 9.0) * band * 0.07;
      ring += band;
    }
    return h;
  }
  float height(vec2 p, out float ring) {
    float h = sin(p.x * 1.3 + uTime * 0.7) * 0.018 + sin(p.y * 1.9 - uTime * 0.55) * 0.016
      + sin((p.x + p.y) * 3.1 + uTime * 0.9) * 0.006;
    return h + ripple(p, ring);
  }
  void main() {
    vec2 p = vec2(position.x, -position.y);
    float ring, other;
    float h = height(p, ring);
    float hx = height(p + vec2(0.06, 0.0), other);
    float hz = height(p + vec2(0.0, 0.06), other);
    vNormalW = normalize(vec3(h - hx, 0.06, h - hz));
    vHeight = h;
    vRing = ring;
    vPlace = p;
    vec4 world = modelMatrix * vec4(position.x, position.y, h, 1.0);
    vView = cameraPosition - world.xyz;
    gl_Position = projectionMatrix * viewMatrix * world;
  }`;

const WATER_FRAGMENT = `
  uniform vec3 uDeep;
  uniform vec3 uShallow;
  uniform vec3 uLight;
  uniform vec2 uReach;
  varying float vHeight;
  varying float vRing;
  varying vec2 vPlace;
  varying vec3 vNormalW;
  varying vec3 vView;
  void main() {
    vec3 n = normalize(vNormalW);
    vec3 v = normalize(vView);
    float fresnel = pow(1.0 - max(dot(n, v), 0.0), 3.0);
    vec3 sun = normalize(vec3(-0.5, 0.75, 0.35));
    float glint = pow(max(dot(reflect(-sun, n), v), 0.0), 60.0);
    vec3 water = mix(uDeep, uShallow, clamp(0.35 + vHeight * 5.0 + fresnel, 0.0, 1.0));
    water = mix(water, uLight, clamp(vRing * 0.45 + glint * 0.55, 0.0, 0.85));
    float edge = 1.0 - smoothstep(0.62, 1.0, length(vPlace / uReach));
    gl_FragColor = vec4(water, edge);
    #include <colorspace_fragment>
  }`;

/* ---------- Things on the water ---------- */
function pebble(radius, seed) {
  const geometry = new THREE.SphereGeometry(radius, 40, 24);
  const point = new THREE.Vector3();
  const positions = geometry.attributes.position;
  for (let i = 0; i < positions.count; i++) {
    point.fromBufferAttribute(positions, i);
    const lump = 1 + 0.07 * Math.sin(point.x * 4.1 + seed) * Math.cos(point.z * 3.7 + seed * 2)
      + 0.04 * Math.sin((point.x + point.z) * 7.3 + seed);
    positions.setXYZ(i, point.x * lump, point.y * 0.36 * lump, point.z * 0.82 * lump);
  }
  geometry.computeVertexNormals();
  return geometry;
}

function stone(radius, seed, tint) {
  const mesh = new THREE.Mesh(pebble(radius, seed),
    new THREE.MeshStandardMaterial({ color: tint, roughness: 0.82 }));
  mesh.rotation.y = seed;
  return mesh;
}

function lilyPad(radius, turn) {
  const pad = new THREE.Mesh(new THREE.CircleGeometry(radius, 36, 0.28, Math.PI * 2 - 0.56),
    new THREE.MeshStandardMaterial({ color: color("--leaf-500"), roughness: 0.7, side: THREE.DoubleSide }));
  pad.rotation.set(-Math.PI / 2, 0, turn);
  return pad;
}

function lotus() {
  const flower = new THREE.Group();
  const petal = new THREE.SphereGeometry(1, 16, 12);
  const rings = [[8, 0.24, 0.35, "--lotus-500"], [6, 0.17, 0.85, "--lotus-100"]];
  for (const [count, length, lift, token] of rings) {
    const material = new THREE.MeshStandardMaterial({ color: color(token), roughness: 0.55 });
    for (let i = 0; i < count; i++) {
      const holder = new THREE.Group();
      holder.rotation.y = (i / count) * Math.PI * 2 + lift;
      const mesh = new THREE.Mesh(petal, material);
      mesh.scale.set(length * 0.42, length * 0.14, length);
      mesh.rotation.x = -lift;
      mesh.position.set(0, Math.sin(lift) * length * 0.7, Math.cos(lift) * length * 0.7);
      holder.add(mesh);
      flower.add(holder);
    }
  }
  const heart = new THREE.Mesh(new THREE.SphereGeometry(0.07, 16, 12),
    new THREE.MeshStandardMaterial({ color: color("--marigold-500"), roughness: 0.5 }));
  heart.position.y = 0.09;
  flower.add(heart);
  return flower;
}

// The light that walks the stones: the child's one step.
function lantern() {
  const group = new THREE.Group();
  const glow = new THREE.Mesh(new THREE.SphereGeometry(0.19, 32, 24), new THREE.MeshStandardMaterial({
    color: color("--marigold-500"), emissive: color("--marigold-500"), emissiveIntensity: 0.75, roughness: 0.35 }));
  const light = new THREE.PointLight(color("--marigold-500"), 3.5, 3.5, 1.6);
  light.position.y = 0.25;
  group.add(glow, light);
  return group;
}

/* ---------- One pond on one canvas ---------- */
function createPond(host, { eye, target, span, reach }) {
  const canvas = document.createElement("canvas");
  canvas.setAttribute("aria-hidden", "true");
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  host.prepend(canvas);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 100);
  scene.add(new THREE.HemisphereLight(color("--on-water"), color("--water-950"), 1.5));
  const sun = new THREE.DirectionalLight(color("--marigold-100"), 2.1);
  sun.position.set(-4, 6, 3);
  scene.add(sun);

  const uniforms = {
    uTime: { value: 0 },
    uRipples: { value: Array.from({ length: MAX_RIPPLES }, () => new THREE.Vector3(0, 0, -100)) },
    uDeep: { value: color("--water-800") },
    uShallow: { value: color("--water-500") },
    uLight: { value: color("--water-100") },
    uReach: { value: new THREE.Vector2(...reach) },
  };
  const water = new THREE.Mesh(new THREE.PlaneGeometry(reach[0] * 2, reach[1] * 2, 180, 130),
    new THREE.ShaderMaterial({ uniforms, vertexShader: WATER_VERTEX, fragmentShader: WATER_FRAGMENT,
      transparent: true, depthWrite: false }));
  water.rotation.x = -Math.PI / 2;
  water.renderOrder = -1;
  scene.add(water);

  let time = 0;
  let last = 0;
  let frame = 0;
  let visible = true;
  let nextRipple = 0;
  const pointer = new THREE.Vector2();
  const eased = new THREE.Vector2();
  const updates = [];
  const aim = new THREE.Vector3(...target);

  const ripple = (x, z) => {
    if (paused) return;
    uniforms.uRipples.value[nextRipple].set(x, z, time);
    nextRipple = (nextRipple + 1) % MAX_RIPPLES;
  };

  const place = () => {
    // Step back on narrow canvases so the whole width of stones stays in view.
    const fit = Math.max(1, span / camera.aspect);
    camera.position.set(eye[0] + eased.x * 0.7, eye[1] - eased.y * 0.35, eye[2]).sub(aim).multiplyScalar(fit).add(aim);
    camera.lookAt(aim);
    camera.updateMatrixWorld();
  };

  const draw = (step) => {
    time += step;
    uniforms.uTime.value = time;
    eased.lerp(paused ? pointer.set(0, 0) : pointer, 0.05);
    place();
    for (const update of updates) update(time, step);
    renderer.render(scene, camera);
  };

  const running = () => !paused && visible && !document.hidden;
  const loop = (now) => {
    frame = 0;
    if (!running()) return;
    draw(Math.min((now - last) / 1000, 0.05));
    last = now;
    frame = requestAnimationFrame(loop);
  };
  const wake = () => {
    if (running()) {
      if (frame) return;
      last = performance.now();
      frame = requestAnimationFrame(loop);
    } else draw(0);
  };

  const resize = () => {
    const { clientWidth: width, clientHeight: height } = host;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    draw(0);
  };

  const ray = new THREE.Raycaster();
  const surface = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  canvas.addEventListener("pointermove", (event) => {
    const box = canvas.getBoundingClientRect();
    pointer.set(((event.clientX - box.left) / box.width) * 2 - 1, ((event.clientY - box.top) / box.height) * 2 - 1);
  });
  canvas.addEventListener("pointerleave", () => pointer.set(0, 0));
  canvas.addEventListener("pointerdown", () => {
    const hit = new THREE.Vector3();
    ray.setFromCamera(new THREE.Vector2(pointer.x, -pointer.y), camera);
    if (ray.ray.intersectPlane(surface, hit)) ripple(hit.x, hit.z);
  });
  canvas.addEventListener("webglcontextlost", () => host.classList.remove("ready"));

  new ResizeObserver(resize).observe(host);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; wake(); }).observe(host);
  document.addEventListener("visibilitychange", wake);

  const pond = { host, scene, camera, ripple, wake, updates, draw };
  ponds.push(pond);
  return pond;
}

// A gentle arc from one stone to the next. No bounce.
function hopper(pond, light, rest) {
  let route = [];
  let from = new THREE.Vector3();
  let progress = 1;
  const landing = (point) => { light.position.copy(point); pond.ripple(point.x, point.z); };
  pond.updates.push((time, step) => {
    if (progress >= 1 && route.length) { from = light.position.clone(); progress = 0; }
    if (progress < 1) {
      progress = Math.min(1, progress + step / rest);
      const to = route[0];
      light.position.lerpVectors(from, to, ease(progress));
      light.position.y += Math.sin(progress * Math.PI) * 0.75;
      if (progress >= 1) { route.shift(); landing(to); }
    }
  });
  return {
    go(points) { route = points.map((p) => p.clone()); progress = 1; },
    jump(point) { route = []; progress = 1; light.position.copy(point); },
    get busy() { return progress < 1 || route.length > 0; },
  };
}

/* ---------- The welcome scene ---------- */
function welcome(host) {
  const pond = createPond(host, { eye: [0, 4.4, 7], target: [0, 0, 0.1], span: 1.4, reach: [17, 13] });
  const spots = [[-3.1, 1.3], [-1.6, 0.25], [0.05, 0.75], [1.55, -0.25], [3.05, -1.05]];
  const tint = color("--stone-400");
  const stones = spots.map(([x, z], i) => {
    const mesh = stone(0.68 - i * 0.025, i * 1.7 + 0.4, tint);
    mesh.position.set(x, 0.07, z);
    pond.scene.add(mesh);
    return mesh;
  });

  const pads = [[-3.3, -1.1, 0.62], [-2.5, -1.7, 0.4], [2.7, 1.25, 0.66], [3.6, 0.75, 0.38], [-0.2, -1.9, 0.5], [0.9, 2.1, 0.34]]
    .map(([x, z, r], i) => {
      const pad = lilyPad(r, i * 1.9);
      pad.position.set(x, 0.07, z);
      pond.scene.add(pad);
      return pad;
    });
  for (const [x, z, size] of [[-3.25, -1.1, 1.25], [2.75, 1.25, 1.1], [-0.2, -1.9, 0.8]]) {
    const flower = lotus();
    flower.position.set(x, 0.09, z);
    flower.scale.setScalar(size);
    pond.scene.add(flower);
  }

  const light = lantern();
  pond.scene.add(light);
  const at = (i) => new THREE.Vector3(spots[i][0], 0.52, spots[i][1]);
  const walk = hopper(pond, light, 0.9);
  walk.jump(at(0));

  let step = 0;
  let wait = 0;
  pond.updates.push((time, delta) => {
    pads.forEach((pad, i) => { pad.position.y = 0.07 + Math.sin(time * 0.8 + i) * 0.012; });
    stones.forEach((mesh, i) => { mesh.position.y = 0.07 + (i === step ? 0.05 : 0); });
    if (walk.busy) return;
    wait += delta;
    if (wait < 2.2) return;
    wait = 0;
    step = (step + 1) % spots.length;
    if (step === 0) walk.jump(at(0));
    else walk.go([at(step)]);
  });
  return pond;
}

/* ---------- The decision path: one stone per engine rule ---------- */
const RULES = ["Words", "Asking?", "Known phrase", "Echo?", "Own idea", "AI label", "Drift?", "Otherwise"];

function path(host) {
  const pond = createPond(host, { eye: [0, 5.8, 4.4], target: [0, 0, 0.15], span: 1.75, reach: [7.5, 4.6] });
  const spots = [[-2.7, -0.9], [-0.9, -0.75], [0.9, -0.95], [2.7, -0.75], [2.7, 1.05], [0.9, 0.85], [-0.9, 1.05], [-2.7, 0.85]];
  const tints = {
    idle: color("--stone-400"), passed: color("--water-300"), fired: color("--marigold-500"),
    skipped: color("--stone-600"),
  };
  const stones = spots.map(([x, z], i) => {
    const mesh = stone(0.6, i * 2.3 + 0.7, tints.idle);
    mesh.position.set(x, 0.07, z);
    pond.scene.add(mesh);
    return mesh;
  });
  const labels = RULES.map((name) => {
    const label = document.createElement("span");
    label.className = "stone-label";
    label.textContent = name;
    label.setAttribute("aria-hidden", "true");
    host.append(label);
    return label;
  });
  // Small pebbles mark the order the rules are checked in.
  const dot = new THREE.SphereGeometry(0.06, 12, 8);
  const dotMaterial = new THREE.MeshStandardMaterial({ color: color("--water-200"), roughness: 0.6 });
  spots.slice(1).forEach(([x, z], i) => {
    const [px, pz] = spots[i];
    for (const t of [0.42, 0.5, 0.58]) {
      const mesh = new THREE.Mesh(dot, dotMaterial);
      mesh.position.set(px + (x - px) * t, 0.06, pz + (z - pz) * t);
      pond.scene.add(mesh);
    }
  });
  const light = lantern();
  pond.scene.add(light);
  const at = (i) => new THREE.Vector3(spots[i][0], 0.5, spots[i][1]);
  const walk = hopper(pond, light, 0.26);
  walk.jump(at(0));
  light.visible = false;

  let fired = -1;
  let reached = -1;
  let listening = 0;
  const statusOf = (i) => {
    if (fired < 0 || i > reached) return "idle";
    if (i === fired) return "fired";
    return i > fired || RULES[i] === "AI label" ? "skipped" : "passed";
  };

  pond.updates.push((time, step) => {
    if (fired >= 0 && (paused || !walk.busy)) reached = RULES.length;
    else if (fired >= 0) {
      // Stones colour as the light passes over them.
      const near = spots.findIndex(([x, z]) => Math.hypot(light.position.x - x, light.position.z - z) < 0.45);
      if (near > reached && near < fired) reached = near;
    }
    const box = host.getBoundingClientRect();
    const where = new THREE.Vector3();
    // Too short to name every stone: name only the rule that decided.
    host.classList.toggle("compact", box.height < 200);
    stones.forEach((mesh, i) => {
      const status = statusOf(i);
      mesh.material.color.lerp(tints[status], step ? 0.18 : 1);
      const height = status === "fired" ? 0.26 : status === "skipped" ? 0.02 : 0.08;
      mesh.position.y += (height - mesh.position.y) * (step ? 0.12 : 1);
      const size = status === "fired" ? 1.14 : 1;
      mesh.scale.setScalar(mesh.scale.x + (size - mesh.scale.x) * (step ? 0.12 : 1));
      // Names alternate above and below by column, so neighbours do not collide.
      const above = box.height >= 200 && (i < 4 ? i : 7 - i) % 2 === 1;
      where.set(spots[i][0], 0, spots[i][1] + (above ? -0.6 : 0.62)).project(pond.camera);
      labels[i].style.transform = `translate(-50%, ${above ? "-100%" : "0"}) translate(${(where.x + 1) / 2 * box.width}px, ${(1 - where.y) / 2 * box.height}px)`;
      labels[i].dataset.status = status;
    });
    if (fired >= 0 && !walk.busy) light.position.y = at(fired).y + 0.18;
    if (listening && time > listening) {
      listening = time + 0.9;
      pond.ripple(0, 0);
    }
  });

  window.addEventListener("ek:path", ({ detail }) => {
    fired = detail.fired;
    reached = -1;
    light.visible = fired >= 0;
    if (fired >= 0) {
      walk.jump(at(0));
      if (paused) walk.jump(at(fired));
      else walk.go(Array.from({ length: fired }, (_, i) => at(i + 1)));
      reached = fired === 0 || paused ? RULES.length : 0;
    }
    pond.wake();
    if (paused) pond.draw(0);
  });
  window.addEventListener("ek:listening", ({ detail }) => {
    listening = detail.on ? 0.001 : 0;
    pond.wake();
  });
  return pond;
}

/* ---------- Start ---------- */
function showPause() {
  for (const button of document.querySelectorAll(".pond-pause")) {
    button.hidden = false;
    button.setAttribute("aria-pressed", String(paused));
    button.textContent = paused ? "Play motion" : "Pause motion";
  }
  document.body.classList.toggle("still", paused);
}

for (const host of document.querySelectorAll("[data-pond]")) {
  try {
    (host.dataset.pond === "path" ? path : welcome)(host);
    host.classList.add("ready");
  } catch (error) {
    console.info("3D pond is not available; showing the still page.", error.message);
  }
}

if (ponds.length) {
  showPause();
  for (const button of document.querySelectorAll(".pond-pause")) {
    button.addEventListener("click", () => {
      paused = !paused;
      store.set("motionPaused", paused);
      showPause();
      for (const pond of ponds) pond.wake();
    });
  }
  // The page may have shown a decision before this scene existed.
  for (const pond of ponds) pond.wake();
}
