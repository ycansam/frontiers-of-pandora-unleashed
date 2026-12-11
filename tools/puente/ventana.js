// Fuerza Direct3D 9 a modo ventana. Debe cargarse antes de reanudar el proceso (spawn).
'use strict';

const seen = {};
const stats = { dispositivos: 0, reinicios: 0 };
const method = (object, index) => object.readPointer().add(index * Process.pointerSize).readPointer();

function forceWindowed(params) {
    params.add(32).writeU32(1); // Windowed
    params.add(48).writeU32(0); // FullScreen_RefreshRateInHz
}

function hookOnce(address, callbacks) {
    if (seen[address]) return;
    seen[address] = true;
    Interceptor.attach(address, callbacks);
}

function hookDevice(device) {
    hookOnce(method(device, 16), { // Reset
        onEnter(args) { forceWindowed(args[1]); stats.reinicios++; }
    });
}

function hookDirect3D(direct3d) {
    hookOnce(method(direct3d, 16), { // CreateDevice
        onEnter(args) { forceWindowed(args[5]); this.out = args[6]; },
        onLeave(ret) {
            if (ret.toInt32() !== 0) return;
            stats.dispositivos++;
            hookDevice(this.out.readPointer());
        }
    });
}

Interceptor.attach(Module.load('d3d9.dll').getExportByName('Direct3DCreate9'), {
    onLeave(ret) { if (!ret.isNull()) hookDirect3D(ret); }
});

rpc.exports = { estado() { return stats; } };
