// Dibujo WebGL sin dependencias: triangulos con luz difusa y lineas; geometria de capsulas, malla con piel, arma y suelo.
'use strict';

function crearDibujante(lienzo) {
  const gl = lienzo.getContext('webgl', { antialias: true, preserveDrawingBuffer: true });
  const vs = 'attribute vec3 p, n, c; uniform mat4 m; varying vec3 col;' +
    'void main() { float l = length(n) > 0.0 ? 0.35 + 0.65 * abs(dot(normalize(n), normalize(vec3(0.35, 0.7, 0.6)))) : 1.0;' +
    ' col = c * l; gl_Position = m * vec4(p, 1.0); }';
  const fs = 'precision mediump float; varying vec3 col; void main() { gl_FragColor = vec4(col, 1.0); }';
  const prog = gl.createProgram();
  for (const [tipo, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(tipo); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(prog, s);
  }
  gl.linkProgram(prog); gl.useProgram(prog); gl.enable(gl.DEPTH_TEST);
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  ['p', 'n', 'c'].forEach((a, i) => {
    const loc = gl.getAttribLocation(prog, a); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 3, gl.FLOAT, false, 36, i * 12);
  });
  const uM = gl.getUniformLocation(prog, 'm');
  return {
    gl,
    preparar(x, y, w, h, matriz) {
      gl.viewport(x, y, w, h); gl.scissor(x, y, w, h); gl.enable(gl.SCISSOR_TEST);
      gl.clearColor(0.93, 0.93, 0.91, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.uniformMatrix4fv(uM, false, matriz);
    },
    pintar(datos, lineas) {
      gl.bufferData(gl.ARRAY_BUFFER, datos instanceof Float32Array ? datos : new Float32Array(datos), gl.STREAM_DRAW);
      gl.drawArrays(lineas ? gl.LINES : gl.TRIANGLES, 0, datos.length / 9);
    },
  };
}

// ---- vectores y camara
const resta = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cruz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unidad = a => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const punto = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

function matrizCamara(guinada, picado, distancia, objetivo, aspecto) {
  const cp = Math.cos(picado), z = [Math.sin(guinada) * cp, Math.sin(picado), Math.cos(guinada) * cp];
  const x = unidad(cruz([0, 1, 0], z)), y = cruz(z, x);
  const ojo = [0, 1, 2].map(i => objetivo[i] + z[i] * distancia);
  const f = 1 / Math.tan(0.25), cerca = 0.02, lejos = 60, a = (lejos + cerca) / (cerca - lejos), b = 2 * lejos * cerca / (cerca - lejos);
  const v = [[x[0], x[1], x[2], -punto(x, ojo)], [y[0], y[1], y[2], -punto(y, ojo)], [z[0], z[1], z[2], -punto(z, ojo)], [0, 0, 0, 1]];
  const p = [[f / aspecto, 0, 0, 0], [0, f, 0, 0], [0, 0, a, b], [0, 0, -1, 0]];
  const m = new Float32Array(16);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) m[j * 4 + i] += p[i][k] * v[k][j];
  return m;
}

// ---- geometria (cada vertice: posicion, normal, color)
const LADOS = 10;

function capsula(sal, a, b, r, col) {
  let eje = resta(b, a); const largo = Math.hypot(...eje);
  eje = largo > 1e-6 ? unidad(eje) : [0, 1, 0];
  const u = unidad(cruz(eje, Math.abs(eje[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0])), v = cruz(eje, u);
  const anillos = [];
  for (const [centro, signo, angulos] of [[a, -1, [90, 45, 0]], [b, 1, [0, 45, 90]]]) {
    for (const g of angulos) {
      const s = Math.sin(g * Math.PI / 180) * signo, c = Math.cos(g * Math.PI / 180), anillo = [];
      for (let k = 0; k <= LADOS; k++) {
        const t = 2 * Math.PI * k / LADOS;
        const n = [0, 1, 2].map(i => (u[i] * Math.cos(t) + v[i] * Math.sin(t)) * c + eje[i] * s);
        anillo.push([[0, 1, 2].map(i => centro[i] + n[i] * r), n]);
      }
      anillos.push(anillo);
    }
  }
  for (let j = 0; j + 1 < anillos.length; j++) {
    for (let k = 0; k < LADOS; k++) {
      for (const [x, y] of [[j, k], [j + 1, k], [j + 1, k + 1], [j, k], [j + 1, k + 1], [j, k + 1]]) sal.push(...anillos[x][y][0], ...anillos[x][y][1], ...col);
    }
  }
}

function crearPiel(m) {
  const pos = new Float32Array(m.nv * 3), sal = new Float32Array(m.nt * 27);
  return function (matrices) {
    for (let i = 0; i < m.nv; i++) {
      const x = m.v[i * 3], y = m.v[i * 3 + 1], z = m.v[i * 3 + 2];
      let px = 0, py = 0, pz = 0;
      for (let k = 0; k < 8; k++) {
        const w = m.w[i * 8 + k]; if (w === 0) continue;
        const o = m.p[i * 8 + k] * 12;
        px += w * (matrices[o] * x + matrices[o + 1] * y + matrices[o + 2] * z + matrices[o + 3]);
        py += w * (matrices[o + 4] * x + matrices[o + 5] * y + matrices[o + 6] * z + matrices[o + 7]);
        pz += w * (matrices[o + 8] * x + matrices[o + 9] * y + matrices[o + 10] * z + matrices[o + 11]);
      }
      pos[i * 3] = px; pos[i * 3 + 1] = py; pos[i * 3 + 2] = pz;
    }
    for (let t = 0; t < m.nt; t++) {
      const a = m.tri[t * 3] * 3, b = m.tri[t * 3 + 1] * 3, c = m.tri[t * 3 + 2] * 3;
      const ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2];
      const vx = pos[c] - pos[a], vy = pos[c + 1] - pos[a + 1], vz = pos[c + 2] - pos[a + 2];
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      [a, b, c].forEach((o, k) => {
        const d = t * 27 + k * 9;
        sal[d] = pos[o]; sal[d + 1] = pos[o + 1]; sal[d + 2] = pos[o + 2];
        sal[d + 3] = nx; sal[d + 4] = ny; sal[d + 5] = nz;
        sal[d + 6] = m.color[t * 3]; sal[d + 7] = m.color[t * 3 + 1]; sal[d + 8] = m.color[t * 3 + 2];
      });
    }
    return sal;
  };
}

function cajaArma(sal, M) {
  const v = [];
  for (const x of [-0.025, 0.025]) for (const y of [-0.05, 0.05]) for (const z of [-0.22, 0.55]) {
    v.push([0, 1, 2].map(i => M[i * 4] * x + M[i * 4 + 1] * y + M[i * 4 + 2] * z + M[i * 4 + 3]));
  }
  for (const c of [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]) {
    const n = cruz(resta(v[c[1]], v[c[0]]), resta(v[c[2]], v[c[0]]));
    for (const i of [0, 1, 2, 0, 2, 3]) sal.push(...v[c[i]], ...n, 0.22, 0.22, 0.25);
  }
}

function rejilla(dx, dz) {
  const sal = [], paso = 0.5, ox = ((dx % paso) + paso) % paso, oz = ((dz % paso) + paso) % paso;
  const linea = (a, b, col) => sal.push(...a, 0, 0, 0, ...col, ...b, 0, 0, 0, ...col);
  for (let i = -8; i <= 8; i++) {
    const x = i * paso + ox, z = i * paso + oz;
    linea([x, 0, -4], [x, 0, 4], [0.6, 0.6, 0.58]); linea([-4, 0, z], [4, 0, z], [0.6, 0.6, 0.58]);
  }
  return sal;
}
