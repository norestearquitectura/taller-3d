// Adaptador: imita claude.use("desktop") sobre WebView2, para que index.html funcione igual
// dentro de Claude (artifact) y como app nativa de Windows (Taller3D.exe).
(() => {
  const wv = window.chrome?.webview;
  if (!wv) return;
  let seq = 0;
  const pend = new Map(), cbs = new Map();
  wv.addEventListener("message", e => {
    const m = e.data;
    if (m.event) { cbs.get(m.event)?.(); return; }
    const p = pend.get(m.id); if (!p) return; pend.delete(m.id);
    m.ok ? p.res(m.result) : p.rej(new Error(m.error));
  });
  const call = (method, ...args) => new Promise((res, rej) => { const id = ++seq; pend.set(id, {res, rej}); wv.postMessage({id, method, args}); });
  const b64 = u8 => { let s = ""; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); };
  const u8 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const menuCbs = items => (items || []).map((it, k) => { const key = "m" + (++seq); if (it.click) cbs.set(key, it.click); return {label: it.label || "", key, separator: it.type === "separator"}; });

  const desktop = Object.freeze({
    install: {state: async () => "installed"},
    permissions: {state: async n => n ? "granted" : {"full-access": "granted", overlay: "granted", shortcuts: "granted", "menu-bar": "granted", notifications: "granted"},
                  request: async () => ({"full-access": "granted", overlay: "granted", shortcuts: "granted", "menu-bar": "granted", notifications: "granted"}),
                  manage: async () => {}},
    window: {setOptions: async o => ({applied: "now", reloading: false, options: o}), getOptions: async () => ({options: {}, applied: {}}),
             place: p => call("window.place", p), show: () => call("window.show"), hide: () => call("window.hide")},
    app: {dock: {setIcon: url => call("app.setIcon", url).then(() => ({written: true})), setBadge: async () => false}},
    fs: {
      readFile: (p, enc) => call("fs.readFile", p, enc || "base64").then(r => enc ? r : u8(r)),
      writeFile: (p, d, enc) => typeof d === "string" ? call("fs.writeFile", p, enc === "base64" ? d : d, enc || "utf8") : call("fs.writeFile", p, b64(d), "base64"),
      readdir: p => call("fs.readdir", p), stat: p => call("fs.stat", p), exists: p => call("fs.exists", p),
      mkdir: (p, o) => call("fs.mkdir", p), copyFile: (a, b) => call("fs.copyFile", a, b), rename: (a, b) => call("fs.rename", a, b),
    },
    shell: {openPath: p => call("shell.openPath", p), showItemInFolder: p => call("shell.showItemInFolder", p), trashItem: p => call("shell.trashItem", p)},
    os: {homedir: () => call("os.homedir"), platform: async () => "win32"},
    childProcess: {exec: (cmd, o) => call("child.exec", cmd, o?.timeout || 600000)},
    native: {pickFolder: start => call("native.pickFolder", start), dragFile: p => call("file.drag", p), dlSet: o => call("dl.set", o), onDl: fn => cbs.set("dl.click", fn), open3D: p => call("native.open3D", p), quit: () => call("app.quit")},
    tray: {set: o => call("tray.set", {tip: o.toolTip || o.title || "", icon: o.icon || "", menu: menuCbs(o.menu)}).then(() => true), remove: () => call("tray.remove")},
    globalShortcut: {register: (acc, fn) => { cbs.set("hk:" + acc, fn); return call("hotkey.register", acc); }, unregisterAll: async () => {}},
    notification: {show: o => call("notify", o.body)},
  });
  const marcar = () => document.documentElement.classList.add("native");
  document.documentElement ? marcar() : addEventListener("DOMContentLoaded", marcar);
  window.claude = Object.freeze({use: async n => n === "desktop" ? desktop : null, native: true});
  // Arrastrar la ventana desde la barra superior de la burbuja
  addEventListener("mousedown", e => { if (e.button === 0 && e.target.closest?.(".drag")) call("window.drag"); }, true);
})();
