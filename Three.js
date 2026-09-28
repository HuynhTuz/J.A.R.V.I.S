// 1. Create a Floating Holographic Diagnostic Window
const winGeo = new THREE.PlaneGeometry(60, 40);
const winMat = new THREE.MeshBasicMaterial({
  color: 0x00f0ff,
  wireframe: true,
  transparent: true,
  opacity: 0.6
});
const holoWindow = new THREE.Mesh(winGeo, winMat);
holoWindow.position.set(-70, 20, 50);
scene.add(holoWindow);

// 2. Interaction State Tracking
let isGrabbing = false;
let grabTarget = null;
let previousPinchDist = null;