// En vivo: F6-F9 dejan de existir para el mod (la base instalada ya leyo sus teclas al arrancar).
'use strict';
Interceptor.attach(Process.getModuleByName('user32.dll').getExportByName('GetAsyncKeyState'), {
  onEnter(a) { const vk = a[0].toInt32(); if (vk >= 0x75 && vk <= 0x78) a[0] = ptr(0); },
});
send('sin teclas');
