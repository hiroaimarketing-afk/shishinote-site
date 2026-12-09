import * as THREE from 'three';

/**
 * Procedural kraft-paper texture + crisp KŌRO TOKYO typographic imprint
 */
function createKraftBagTextures() {
  const w = 1024;
  const h = 1400;

  // Front texture
  const frontCanvas = document.createElement('canvas');
  frontCanvas.width = w;
  frontCanvas.height = h;
  const ctx = frontCanvas.getContext('2d');

  // Warm kraft paper base gradient
  const grad = ctx.createLinearGradient(0, 0, w, h);
  grad.addColorStop(0, '#cfaa7f');
  grad.addColorStop(0.5, '#c79f74');
  grad.addColorStop(1, '#bb9268');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  // Fine organic kraft paper fibers
  for (let i = 0; i < 6500; i++) {
    const x = Math.random() * w;
    const y = Math.random() * h;
    const len = 4 + Math.random() * 14;
    const alpha = 0.03 + Math.random() * 0.06;
    ctx.strokeStyle = i % 2 === 0 ? `rgba(85, 58, 32, ${alpha})` : `rgba(255, 240, 220, ${alpha})`;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + (Math.random() - 0.5) * len, y + (Math.random() - 0.5) * len);
    ctx.stroke();
  }

  // Top folded flap seam shadow
  const seamY = 235;
  const seamGrad = ctx.createLinearGradient(0, seamY - 12, 0, seamY + 26);
  seamGrad.addColorStop(0, 'rgba(65, 42, 20, 0)');
  seamGrad.addColorStop(0.45, 'rgba(65, 42, 20, 0.22)');
  seamGrad.addColorStop(1, 'rgba(65, 42, 20, 0)');
  ctx.fillStyle = seamGrad;
  ctx.fillRect(0, seamY - 12, w, 38);

  // Minimalist roast manifesto imprint (inspired by Stereoscope Coffee bag)
  ctx.fillStyle = '#1b1917';
  ctx.font = '500 21px "JetBrains Mono", monospace';
  ctx.textAlign = 'left';
  ctx.fillText('WE ARE A ROASTERY THAT BELIEVES COFFEE', 124, 152);
  ctx.fillText('IS NOT A ROUTINE BUT A QUIET ARCHITECTURE.', 124, 184);

  ctx.font = '400 20px "JetBrains Mono", monospace';
  const lines = [
    'ROASTED DAILY IN KIYOSUMI-SHIRAKAWA, TOKYO.',
    'CRAFTED IN SMALL BATCHES ON A PROBAT UG-15',
    'TO HONOR CLARITY, FLORAL AROMA, AND PLACE.',
    'SINGLE ORIGIN · WASHED · 250G WHOLE BEAN',
  ];
  lines.forEach((line, i) => {
    ctx.fillText(line, 124, 345 + i * 36);
  });

  // Crisp subtle spec rule
  ctx.fillStyle = 'rgba(27, 25, 23, 0.35)';
  ctx.fillRect(124, 515, w - 248, 2);

  // Giant KŌRO TOKYO stacked display wordmark
  ctx.fillStyle = '#191715';
  ctx.textAlign = 'center';
  ctx.font = '500 228px "Space Grotesk", sans-serif';
  ctx.fillText('KŌRO', w / 2, 920);
  ctx.font = '400 182px "Space Grotesk", sans-serif';
  ctx.fillText('TOKYO', w / 2, 1110);

  // Bottom micro-spec
  ctx.font = '500 20px "JetBrains Mono", monospace';
  ctx.fillStyle = 'rgba(27, 25, 23, 0.72)';
  ctx.fillText('LOT № 042 · ETHIOPIA YIRGACHEFFE · 250G', w / 2, 1275);

  const frontTex = new THREE.CanvasTexture(frontCanvas);
  frontTex.colorSpace = THREE.SRGBColorSpace;
  frontTex.anisotropy = 8;

  // Back texture (spec sheet & brew guide)
  const backCanvas = document.createElement('canvas');
  backCanvas.width = w;
  backCanvas.height = h;
  const bCtx = backCanvas.getContext('2d');
  bCtx.fillStyle = grad;
  bCtx.fillRect(0, 0, w, h);

  for (let i = 0; i < 4000; i++) {
    const x = Math.random() * w;
    const y = Math.random() * h;
    bCtx.fillStyle = 'rgba(85, 58, 32, 0.05)';
    bCtx.fillRect(x, y, 2, 4);
  }

  // Degassing valve circle
  bCtx.strokeStyle = 'rgba(30, 26, 22, 0.45)';
  bCtx.lineWidth = 4;
  bCtx.beginPath();
  bCtx.arc(w / 2, 310, 32, 0, Math.PI * 2);
  bCtx.stroke();

  bCtx.strokeStyle = '#1b1917';
  bCtx.lineWidth = 2;
  bCtx.strokeRect(110, 460, w - 220, 620);

  bCtx.fillStyle = '#1b1917';
  bCtx.font = '500 24px "JetBrains Mono", monospace';
  bCtx.fillText('BREWING SPECIFICATION', 150, 520);
  bCtx.font = '400 22px "JetBrains Mono", monospace';
  const specs = [
    'ORIGIN       Yirgacheffe, Gedeb',
    'ALTITUDE     2,050m — 2,200m',
    'PROCESS      Washed · Raised Beds',
    'NOTES        White Peach / Jasmine / Bergamot',
    'DOSE         15g Medium-Fine',
    'WATER        240ml at 92°C',
    'TOTAL TIME   02:35',
  ];
  specs.forEach((s, i) => bCtx.fillText(s, 150, 595 + i * 62));

  bCtx.font = '500 20px "JetBrains Mono", monospace';
  bCtx.textAlign = 'center';
  bCtx.fillText('KŌRO COFFEE ROASTERS · TOKYO, JAPAN', w / 2, 1250);

  const backTex = new THREE.CanvasTexture(backCanvas);
  backTex.colorSpace = THREE.SRGBColorSpace;
  backTex.anisotropy = 8;

  // Plain kraft paper side texture
  const sideCanvas = document.createElement('canvas');
  sideCanvas.width = 256;
  sideCanvas.height = 512;
  const sCtx = sideCanvas.getContext('2d');
  sCtx.fillStyle = '#bd956b';
  sCtx.fillRect(0, 0, 256, 512);
  // Gusset vertical crease line
  sCtx.fillStyle = 'rgba(60, 38, 18, 0.24)';
  sCtx.fillRect(126, 0, 4, 512);
  const sideTex = new THREE.CanvasTexture(sideCanvas);
  sideTex.colorSpace = THREE.SRGBColorSpace;

  return { frontTex, backTex, sideTex };
}

export function initHeroKraftBag(canvas) {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 30);
  camera.position.set(0, 0.05, 6.4);

  // Studio gallery lighting
  scene.add(new THREE.HemisphereLight('#ffffff', '#b8b2a8', 1.0));

  const keyLight = new THREE.DirectionalLight('#fffbf5', 1.3);
  keyLight.position.set(3.5, 4.5, 5.2);
  keyLight.castShadow = true;
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight('#f0f4ff', 0.55);
  rimLight.position.set(-4.2, 1.5, 3.0);
  scene.add(rimLight);

  // Build tapered kraft-paper coffee bag geometry
  const bagGroup = new THREE.Group();
  const { frontTex, backTex, sideTex } = createKraftBagTextures();

  // Slightly tapered standing pouch (wider at bottom, slightly narrower at top)
  const geo = new THREE.BoxGeometry(1.62, 2.26, 0.44, 12, 16, 4);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    const ny = (y + 1.13) / 2.26; // 0 at bottom, 1 at top
    // Taper depth toward the top seal
    const depthScale = 1.0 - ny * 0.58;
    const widthScale = 1.0 - ny * 0.05;
    // Gentle organic pillow bulge in center
    const bulge = Math.sin(ny * Math.PI) * Math.cos((x / 0.81) * (Math.PI * 0.45)) * 0.055;
    pos.setX(i, x * widthScale);
    pos.setZ(i, z * depthScale + (z >= 0 ? bulge : -bulge));
  }
  geo.computeVertexNormals();

  const sideMat = new THREE.MeshStandardMaterial({
    map: sideTex,
    roughness: 0.88,
    metalness: 0.0,
  });
  const frontMat = new THREE.MeshStandardMaterial({
    map: frontTex,
    roughness: 0.84,
    metalness: 0.0,
  });
  const backMat = new THREE.MeshStandardMaterial({
    map: backTex,
    roughness: 0.85,
    metalness: 0.0,
  });

  const bagMesh = new THREE.Mesh(geo, [sideMat, sideMat, sideMat, sideMat, frontMat, backMat]);
  bagMesh.castShadow = true;
  bagGroup.add(bagMesh);

  // Soft floor contact shadow below floating bag
  const shadowCanvas = document.createElement('canvas');
  shadowCanvas.width = 256;
  shadowCanvas.height = 256;
  const sCtx = shadowCanvas.getContext('2d');
  const sGrad = sCtx.createRadialGradient(128, 128, 12, 128, 128, 118);
  sGrad.addColorStop(0, 'rgba(0, 0, 0, 0.22)');
  sGrad.addColorStop(1, 'rgba(0, 0, 0, 0)');
  sCtx.fillStyle = sGrad;
  sCtx.fillRect(0, 0, 256, 256);

  const shadowMat = new THREE.MeshBasicMaterial({
    map: new THREE.CanvasTexture(shadowCanvas),
    transparent: true,
    depthWrite: false,
  });
  const shadowPlane = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 1.1), shadowMat);
  shadowPlane.rotation.x = -Math.PI / 2;
  shadowPlane.position.set(0, -1.48, 0);
  scene.add(shadowPlane);

  bagGroup.position.set(0, 0.06, 0);
  bagGroup.rotation.set(0.03, -0.18, 0.015);
  scene.add(bagGroup);

  function resize() {
    const rect = canvas.parentElement.getBoundingClientRect();
    camera.aspect = rect.width / rect.height;
    camera.position.z = rect.width < 768 ? 7.6 : 6.2;
    camera.updateProjectionMatrix();
    renderer.setSize(rect.width, rect.height, false);
  }
  resize();
  window.addEventListener('resize', resize);

  // Pointer parallax & drag-to-spin 360°
  const pointer = { x: 0, y: 0 };
  let isDragging = false;
  let lastX = 0;
  let lastY = 0;
  let spinY = -0.18;
  let spinX = 0.03;
  let curY = spinY;
  let curX = spinX;

  canvas.addEventListener('pointerdown', (e) => {
    isDragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    canvas.classList.add('is-dragging');
  });

  window.addEventListener('pointermove', (e) => {
    pointer.x = (e.clientX / window.innerWidth) * 2 - 1;
    pointer.y = -(e.clientY / window.innerHeight) * 2 + 1;
    if (isDragging) {
      const dx = e.clientX - lastX;
      const dy = e.clientY - lastY;
      lastX = e.clientX;
      lastY = e.clientY;
      spinY += dx * 0.0085;
      spinX = THREE.MathUtils.clamp(spinX + dy * 0.005, -0.45, 0.45);
    }
  });

  window.addEventListener('pointerup', () => {
    isDragging = false;
    canvas.classList.remove('is-dragging');
  });

  // Pause rendering when hero is scrolled out of view or tab is hidden (Subframe guidance)
  let isVisible = true;
  const io = new IntersectionObserver(
    (entries) => {
      isVisible = entries[0].isIntersecting;
    },
    { threshold: 0.02 }
  );
  io.observe(canvas);

  const clock = new THREE.Clock();
  function animate() {
    requestAnimationFrame(animate);
    if (!isVisible || document.hidden) return;

    const dt = Math.min(clock.getDelta(), 0.05);
    const t = clock.elapsedTime;
    const scrollRatio = Math.min(1, window.scrollY / window.innerHeight);

    const targetY = spinY + (isDragging ? 0 : pointer.x * 0.22 + scrollRatio * 0.9);
    const targetX = spinX + (isDragging ? 0 : -pointer.y * 0.1);

    curY = THREE.MathUtils.lerp(curY, targetY, 1 - Math.exp(-7 * dt));
    curX = THREE.MathUtils.lerp(curX, targetX, 1 - Math.exp(-7 * dt));

    bagGroup.rotation.y = curY;
    bagGroup.rotation.x = curX;
    bagGroup.position.y = 0.06 + (reducedMotion ? 0 : Math.sin(t * 1.4) * 0.055);
    shadowPlane.scale.setScalar(1 - (reducedMotion ? 0 : Math.sin(t * 1.4) * 0.04));

    renderer.render(scene, camera);
  }
  animate();
}
