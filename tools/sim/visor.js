// Estado del visor: pide simulaciones al servidor, controla la linea de tiempo y la camara.
'use strict';

const $ = id => document.getElementById(id);
const ESTADOS = ['quieto', 'andar', 'correr', 'esprintar', 'apuntar', 'strafe_90', 'strafe_-90', 'strafe_180', 'salto', 'giro', 'ciclo', 'manual',
  'brusco_0a5', 'paso_ang_45', 'dip_v_0.15s', 'aim_toggle_corriendo', 'aire_falso_0.1s', 'apice_sube_flicker', 'cruce_180',
  'arr_walk', 'arr_run', 'arr_sprint', 'arr_run_180', 'arr_walk_90', 'par_walk', 'par_run', 'par_run_atras', 'rev_run_90', 'salto_mobile'];
const PREDET = { quieto: [0, 0, 0], andar: [1.5, 0, 0], correr: [4, 0, 0], esprintar: [7, 0, 0], apuntar: [0, 1, 0], 'strafe_90': [1.5, 1, 90],
  'strafe_-90': [1.5, 1, -90], 'strafe_180': [1.5, 1, 180], salto: [0, 0, 0], giro: [0, 0, 0], ciclo: [0, 0, 0], manual: [1.5, 0, 0] };
const params = new URLSearchParams(location.search);

const dib = crearDibujante($('lienzo'));
let sim = null, piel = null, malla = null, cuadro = 0, andando = !params.has('t'), ultimo = 0, pedido = 0;
const tocados = new Set();
const cam = { guinada: 0.5, picado: 0.12, distancia: 4.3, manos: false };

async function bajar(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(await r.text());
  const b = await r.arrayBuffer(), n = new DataView(b).getUint32(0, true);
  return { cab: JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), f: new Float32Array(b, 4 + n) };
}

async function cargarMalla() {
  const { cab, f } = await bajar('/malla');
  if (!cab.nv) return;
  let o = 0;
  const toma = n => f.subarray(o, o += n);
  malla = { nv: cab.nv, nt: cab.nt, v: toma(cab.nv * 3), w: toma(cab.nv * 8), p: toma(cab.nv * 8), tri: toma(cab.nt * 3), color: toma(cab.nt * 3) };
  piel = crearPiel(malla);
}

async function simular() {
  const id = ++pedido;
  const q = new URLSearchParams({ estado: $('estado').value, arma: $('armapref').value });
  for (const k of tocados) q.set(k, k === 'apuntar' ? ($(k).checked ? 1 : 0) : $(k).value);
  $('aviso').textContent = 'simulando...';
  try {
    const { cab, f } = await bajar('/sim?' + q);
    if (id !== pedido) return;
    cab.datos = f; cab.ancho = f.length / cab.n;
    sim = cab;
    cuadro = Math.min(params.has('t') ? Number(params.get('t')) * cab.hz : 0, cab.n - 1);
    $('linea').max = cab.n - 1;
    $('aviso').textContent = '';
    tablaMedidas();
  } catch (e) {
    $('aviso').textContent = 'error: ' + e.message;
  }
}

function tablaMedidas() {
  $('medidas').innerHTML = Object.entries(sim.medidas).map(([k, m]) =>
    `<tr class="${m.pasa ? 'bien' : 'mal'}"><td>${k}</td><td>${m.valor === null ? (m.nota || '-') : m.valor.toFixed(2)}</td><td>&le; ${m.umbral}</td><td>${m.pasa ? 'PASA' : 'FALLA'}</td></tr>`).join('');
}

function trozo(i) {
  const base = i * sim.ancho, j = sim.juntas * 3;
  let o = base;
  const toma = n => sim.datos.subarray(o, o += n);
  return { J: toma(j), Jd: toma(j), piel: toma(sim.paleta * 12), arma: toma(12), cabeza: toma(3) };
}

const junta = (J, i, k) => [J[i * 3] * k, J[i * 3 + 1] * k, J[i * 3 + 2] * k];

function objetivo(J, k) {
  if (!cam.manos) return [0, 0.92, 0];
  const p = sim.indice_manos.map(i => junta(J, i, k));
  return [0, 1, 2].map(e => (Math.max(...p.map(x => x[e])) + Math.min(...p.map(x => x[e]))) / 2);
}

function figura(J, k) {
  const sal = [];
  sim.segmentos.forEach(([a, b, r], s) => capsula(sal, junta(J, a, k), junta(J, b, k), r * k, sim.colores[s]));
  return sal;
}

function dibujar() {
  const c = $('lienzo'), w = c.clientWidth, h = c.clientHeight;
  if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  if (!sim) return;
  const i = Math.floor(cuadro), t = trozo(i), suelo = sim.suelo[i], mitad = Math.floor(w / 2);
  const escala = $('escalar').checked ? sim.escala_dunia : 1;
  [[t.J, 1, true], [t.Jd, escala, false]].forEach(([J, k, nuestro], lado) => {
    dib.preparar(lado * mitad, 0, mitad - 1, h, matrizCamara(cam.guinada, cam.picado, cam.distancia, objetivo(J, k), (mitad - 1) / h));
    dib.pintar(rejilla(suelo[0], -suelo[1]), true);
    if (nuestro && piel && sim.paleta && $('malla').checked) {
      dib.pintar(piel(t.piel));
      const cara = [];
      capsula(cara, Array.from(t.cabeza), Array.from(t.cabeza), 0.085, [0.77, 0.59, 0.49]);
      capsula(cara, junta(J, sim.cuello, 1), Array.from(t.cabeza), 0.05, [0.77, 0.59, 0.49]);
      dib.pintar(cara);
    } else dib.pintar(figura(J, k));
    if (nuestro && sim.arma && $('caja').checked) { const a = []; cajaArma(a, t.arma); dib.pintar(a); }
  });
  const [v, aire, , apuntar, pitch, angulo] = sim.entradas[i];
  $('linea').value = i;
  $('info').textContent = `t=${(i / sim.hz).toFixed(2)} s  ${sim.estados[i]}${sim.fundido[i] ? ' (transicion)' : ''}  v=${v}  fase=${sim.fase[i]}` +
    `  apuntar=${apuntar} pitch=${pitch} angulo=${angulo} aire=${aire}`;
}

function bucle(ahora) {
  const dt = Math.min((ahora - ultimo) / 1000, 0.1);
  ultimo = ahora;
  if (sim && andando) cuadro = (cuadro + dt * sim.hz * Number($('ritmo').value)) % sim.n;
  dibujar();
  requestAnimationFrame(bucle);
}

function etiquetas() {
  for (const k of ['v', 'pitch', 'angulo']) $(k + '_n').textContent = $(k).value;
}

function elegirEstado() {
  const [v, ap, ang] = PREDET[$('estado').value] || [0, 0, 0];
  $('v').value = v; $('apuntar').checked = !!ap; $('angulo').value = ang; $('pitch').value = 0;
  tocados.clear();
  for (const k of ['v', 'pitch', 'angulo', 'apuntar']) $(k).disabled = $('estado').value === 'ciclo' || !PREDET[$('estado').value];
  etiquetas();
  simular();
}

function vista(nombre) {
  cam.manos = nombre === 'manos';
  const [g, p, d] = { frente: [0, 0.05, 4.3], lado: [-Math.PI / 2, 0.05, 4.3], detras: [Math.PI, 0.1, 4.3], manos: [-0.5, 0.35, 1.2] }[nombre];
  cam.guinada = g; cam.picado = p; cam.distancia = d;
}

function pausar(valor) {
  andando = !valor;
  $('play').textContent = andando ? 'pausa' : 'play';
}

function paso(n) {
  if (!sim) return;
  pausar(true);
  cuadro = (Math.floor(cuadro) + n + sim.n) % sim.n;
}

ESTADOS.forEach(e => $('estado').add(new Option(e, e)));
$('estado').value = params.get('estado') || 'andar';
$('estado').onchange = elegirEstado;
$('armapref').onchange = simular;
for (const k of ['v', 'pitch', 'angulo', 'apuntar']) {
  $(k).oninput = etiquetas;
  $(k).onchange = () => { tocados.add(k); etiquetas(); simular(); };
}
document.querySelectorAll('[data-vista]').forEach(b => { b.onclick = () => vista(b.dataset.vista); });
$('play').onclick = () => pausar(andando);
$('atras').onclick = () => paso(-1);
$('adelante').onclick = () => paso(1);
$('linea').oninput = () => { pausar(true); cuadro = Number($('linea').value); };
$('lienzo').onpointerdown = e => $('lienzo').setPointerCapture(e.pointerId);
$('lienzo').onpointermove = e => {
  if (!e.buttons) return;
  cam.guinada -= e.movementX * 0.01;
  cam.picado = Math.max(-1.4, Math.min(1.4, cam.picado + e.movementY * 0.01));
};
$('lienzo').onwheel = e => { e.preventDefault(); cam.distancia = Math.max(0.4, Math.min(12, cam.distancia * Math.exp(e.deltaY * 0.001))); };
if (params.has('vista')) vista(params.get('vista'));
pausar(!andando);
cargarMalla().then(elegirEstado);
requestAnimationFrame(bucle);
