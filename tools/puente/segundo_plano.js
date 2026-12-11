// Avatar: The Game (32 bits) sigue activo y recibe el teclado con su ventana detrás.
'use strict';

const user32 = Process.getModuleByName('user32.dll');
const fn = (name, ret, args) => new NativeFunction(user32.getExportByName(name), ret, args, 'stdcall');

const getForegroundWindow = fn('GetForegroundWindow', 'pointer', []);
const getWindowPid = fn('GetWindowThreadProcessId', 'uint', ['pointer', 'pointer']);
const getAsyncKeyState = fn('GetAsyncKeyState', 'int16', ['int']);
const mapVirtualKey = fn('MapVirtualKeyW', 'uint', ['uint', 'uint']);
const enumWindows = fn('EnumWindows', 'int', ['pointer', 'pointer']);
const isWindowVisible = fn('IsWindowVisible', 'int', ['pointer']);
const isWindowUnicode = fn('IsWindowUnicode', 'int', ['pointer']);
const getWindowLongA = fn('GetWindowLongA', 'pointer', ['pointer', 'int']);
const getWindowLongW = fn('GetWindowLongW', 'pointer', ['pointer', 'int']);
const getWindowRect = fn('GetWindowRect', 'int', ['pointer', 'pointer']);

const stats = { estado: {}, datos: {}, mensajesFoco: 0, detras: false, errores: [] };

function ownWindow() {
    let found = null;
    const pid = Memory.alloc(4);
    const callback = new NativeCallback(function (hwnd) {
        getWindowPid(hwnd, pid);
        if (pid.readU32() !== Process.id || !isWindowVisible(hwnd)) return 1;
        found = hwnd;
        return 0;
    }, 'int', ['pointer', 'pointer'], 'stdcall');
    enumWindows(callback, NULL);
    return found;
}

const gameWindow = ownWindow();

function isBehind() {
    const pid = Memory.alloc(4);
    getWindowPid(getForegroundWindow(), pid);
    stats.detras = pid.readU32() !== Process.id;
    return stats.detras;
}

// --- Foco ---------------------------------------------------------------
function fakeFocus() {
    ['GetForegroundWindow', 'GetActiveWindow', 'GetFocus'].forEach(function (name) {
        Interceptor.attach(user32.getExportByName(name), {
            onLeave(ret) { if (gameWindow !== null) ret.replace(gameWindow); }
        });
    });
    if (gameWindow === null) return;
    const getLong = isWindowUnicode(gameWindow) ? getWindowLongW : getWindowLongA;
    Interceptor.attach(getLong(gameWindow, -4), {
        onEnter(args) {
            const message = args[1].toUInt32();
            const inactive = (args[2].toUInt32() & 0xffff) === 0;
            if ((message === 0x1c || message === 0x06) && inactive) args[2] = ptr(1);
            else if (message === 0x08) args[1] = ptr(0);
            else return;
            stats.mensajesFoco++;
        }
    });
}

// --- Entrada ------------------------------------------------------------
const EXTENDED = [0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2d, 0x2e, 0x6f, 0xa3, 0xa5];
const keys = [];
for (let vk = 8; vk < 256; vk++) {
    if (vk === 0x10 || vk === 0x11 || vk === 0x12) continue;
    const scan = mapVirtualKey(vk, 0) & 0xff;
    if (scan) keys.push([vk, scan | (EXTENDED.indexOf(vk) >= 0 ? 0x80 : 0)]);
}
// Teclas virtuales: vk -> instante en que se sueltan.
const virtual = new Map();
const held = vk => (virtual.get(vk) || 0) > Date.now();
const down = vk => held(vk) || (stats.detras && (getAsyncKeyState(vk) & 0x8000) !== 0);
const anyVirtual = () => Array.from(virtual.keys()).some(held);

function writeKeyboard(buffer) {
    const state = new Uint8Array(256);
    keys.forEach(([vk, dik]) => { if (down(vk)) state[dik] = 0x80; });
    buffer.writeByteArray(state.buffer);
}

function writeMouse(buffer, size) {
    buffer.writeByteArray(new Uint8Array(size).buffer);
    [0x01, 0x02, 0x04].forEach((vk, i) => { if (down(vk)) buffer.add(12 + i).writeU8(0x80); });
}

function guid(text) {
    const h = text.replace(/-/g, '');
    const bytes = [];
    for (let i = 0; i < 32; i += 2) bytes.push(parseInt(h.substr(i, 2), 16));
    const order = [3, 2, 1, 0, 5, 4, 7, 6, 8, 9, 10, 11, 12, 13, 14, 15];
    const out = Memory.alloc(16);
    out.writeByteArray(order.map(i => bytes[i]));
    return out;
}

const method = (object, index) => object.readPointer().add(index * Process.pointerSize).readPointer();

function deviceMethods(iid) {
    const create = new NativeFunction(Module.load('dinput8.dll').getExportByName('DirectInput8Create'),
        'int', ['pointer', 'uint', 'pointer', 'pointer', 'pointer'], 'stdcall');
    const out = Memory.alloc(Process.pointerSize);
    if (create(Process.mainModule.base, 0x800, guid(iid), out, NULL) !== 0) return null;
    const input = out.readPointer();
    const createDevice = new NativeFunction(method(input, 3), 'int',
        ['pointer', 'pointer', 'pointer', 'pointer'], 'stdcall');
    const device = Memory.alloc(Process.pointerSize);
    if (createDevice(input, guid('6f1d2b61-d5a0-11cf-bfc7-444553540000'), device, NULL) !== 0) return null;
    return { state: method(device.readPointer(), 9), data: method(device.readPointer(), 10) };
}

function hookInput() {
    const hooked = {};
    ['bf798030-483a-4da2-aa99-5d64ed369700', 'bf798031-483a-4da2-aa99-5d64ed369700'].forEach(function (iid) {
        const methods = deviceMethods(iid);
        if (methods === null) { stats.errores.push('sin dispositivo ' + iid); return; }
        if (!hooked[methods.state]) {
            hooked[methods.state] = true;
            Interceptor.attach(methods.state, {
                onEnter(args) { this.size = args[1].toUInt32(); this.buffer = args[2]; },
                onLeave(ret) {
                    stats.estado[this.size] = (stats.estado[this.size] || 0) + 1;
                    if (!isBehind() && !anyVirtual()) return;
                    if (this.size === 256) writeKeyboard(this.buffer);
                    else if (this.size === 16 || this.size === 20) writeMouse(this.buffer, this.size);
                    else return;
                    ret.replace(ptr(0));
                }
            });
        }
        if (!hooked[methods.data]) {
            hooked[methods.data] = true;
            Interceptor.attach(methods.data, {
                onLeave(ret) {
                    const key = '0x' + (ret.toInt32() >>> 0).toString(16);
                    stats.datos[key] = (stats.datos[key] || 0) + 1;
                }
            });
        }
    });
}

fakeFocus();
hookInput();

rpc.exports = {
    pulsar(vk, ms) { virtual.set(vk, Date.now() + ms); },
    estado() {
        const rect = Memory.alloc(16);
        let window = null;
        if (gameWindow !== null) {
            getWindowRect(gameWindow, rect);
            window = {
                estilo: '0x' + (getWindowLongW(gameWindow, -16).toUInt32() >>> 0).toString(16),
                rect: [0, 4, 8, 12].map(o => rect.add(o).readS32())
            };
        }
        return Object.assign({ ventana: window }, stats);
    }
};
