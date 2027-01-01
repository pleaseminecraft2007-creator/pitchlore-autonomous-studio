import { Engine } from './engine.js';
window.init = async (ep, W, H) => { await Promise.all([document.fonts.load('40px Anton'), document.fonts.load('40px "Archivo Black"')]); window.E = new Engine(ep, W, H); document.body.appendChild(window.E.out); };
window.grab = async (t, q = .95) => { window.E.frame(t); const b = await new Promise(r => window.E.out.toBlob(r, 'image/jpeg', q)); const u = new Uint8Array(await b.arrayBuffer()); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return btoa(s); };
window.probe = ts => ts.map(t => ({ t, ...window.E.probe(t) }));
