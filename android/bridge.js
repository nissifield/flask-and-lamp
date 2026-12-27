// Only packaged code runs here. The native side holds the phone and session credentials.
'use strict';
const outstanding = new Map();
let serial = 0;
window.lampReply = (id, code, text) => {
  const callback = outstanding.get(id);
  outstanding.delete(id);
  if (callback) callback(new Response(text, {status: code}));
};
window.fetch = (path, options) => new Promise((resolve, reject) => {
  if (options?.method !== 'POST' || typeof path !== 'string' || path[0] !== '/') {
    reject(Error('Only planner requests are available.'));
    return;
  }
  const id = ++serial;
  outstanding.set(id, resolve);
  LampNative.send(id, path, options.body);
});
