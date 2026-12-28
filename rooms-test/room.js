'use strict';
// Throwaway test. Uses only its own storage names ("rooms-test") and never opens any other app's data.
const KEY = 'rooms-test', room = document.body.dataset.room;
const open = () => new Promise((ok, no) => { const r = indexedDB.open(KEY, 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
async function idb(value) { const d = await open(); return new Promise((ok, no) => { const s = d.transaction('kv', value === undefined ? 'readonly' : 'readwrite').objectStore('kv'), r = value === undefined ? s.get('answer') : s.put(value, 'answer'); r.onsuccess = () => { ok(r.result); d.close(); }; r.onerror = () => no(r.error); }); }
const line = (label, text, good) => { const d = document.createElement('div'), a = document.createElement('span'), b = document.createElement('b'); a.textContent = label; b.textContent = text; if (good !== null) b.className = good ? 'yes' : 'no'; d.append(a, b); return d; };
const icon = navigator.standalone === true || matchMedia('(display-mode: standalone)').matches;
async function show() {
  const out = document.getElementById('out'), rows = [line('Opened from the icon', icon ? 'Yes' : 'No, this is Safari', icon)];
  let a = null, b = null; try { a = JSON.parse(localStorage.getItem(KEY)); } catch (e) { /* none */ } try { b = await idb(); } catch (e) { /* none */ }
  if (room === 'training') {
    rows.push(line('Readiness from Wellness', a ? a.word + ', ' + a.time : 'Nothing found', !!a), line('Same, from the big storage', b ? b.word + ', ' + b.time : 'Nothing found', !!b));
    let names = null; try { names = (await indexedDB.databases()).map(x => x.name); } catch (e) { /* not supported */ }
    rows.push(line('Kept apart from your real Headache Log', names === null ? 'Can’t tell' : names.includes('headache-log') ? 'No, it can see it' : 'Yes', names === null ? null : !names.includes('headache-log')));
  } else document.querySelectorAll('[data-word]').forEach(x => x.setAttribute('aria-pressed', String(!!a && a.word === x.dataset.word)));
  rows.push(line('Internet right now', navigator.onLine ? 'On' : 'Off', null)); out.replaceChildren(...rows);
}
document.querySelectorAll('[data-word]').forEach(x => x.addEventListener('click', async () => {
  const v = { word: x.dataset.word, time: new Date().toLocaleTimeString('en-CA', { hour: 'numeric', minute: '2-digit', second: '2-digit' }) };
  try { localStorage.setItem(KEY, JSON.stringify(v)); await idb(v); } catch (e) { alert('Not saved: ' + e.message); } show();
}));
addEventListener('pageshow', show); addEventListener('online', show); addEventListener('offline', show);
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
