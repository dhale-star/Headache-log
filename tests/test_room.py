"""The icon shared with the training tracker. Usage: python tests/test_room.py <folder holding training-tracker (and groceries)> [screenshot folder]
Invented data only. Needs playwright and Chrome or Chromium."""
import functools, http.server, json, pathlib, shutil, sys, tempfile, threading, datetime as dt
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent.parent; NB = pathlib.Path(sys.argv[1]); SHOTS = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
SITE = pathlib.Path(tempfile.mkdtemp()); shutil.copytree(HERE, SITE / 'Headache-log', ignore=shutil.ignore_patterns('tests', '.git'))
for n in ('training-tracker', 'groceries'):
    if (NB / n).exists(): shutil.copytree(NB / n, SITE / n, ignore=shutil.ignore_patterns('.git'))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
B = 'http://127.0.0.1:%d/' % srv.server_port; HL, TR = B + 'Headache-log/', B + 'training-tracker/'; ICON = HL + '?one=1'; n_ok = 0
MEDS = json.dumps({"products": [{"pid": "plain", "name": "Plain A", "ing": {"acetaminophen": 500}}]})
DAY = [['mon', 'Mon', 'Upper', [['Barbell bench press', 2, '6-10', '1-2']]], ['tue', 'Tue', 'Lower', [['Leg curl', 2, '10-15', '1']]], ['wed', 'Wed', 'Rest day (readiness only)', []], ['thu', 'Thu', 'Upper B', [['Row', 2, '8-12', '1']]], ['fri', 'Fri', 'Lower B', [['Squat', 2, '6-10', '1']]]]
PLAN = json.dumps(dict(trkplan=1, week=4, start='2027-01-04', note='x', D=DAY, prev={}))
def ok(c, what):
    global n_ok
    if not c: raise AssertionError(what)
    n_ok += 1
with sync_playwright() as pw:
    exe = shutil.which('google-chrome') or shutil.which('chromium'); br = pw.chromium.launch(executable_path=exe, args=['--no-sandbox']) if exe else pw.chromium.launch()
    def ctx(w=390): return br.new_context(viewport={'width': w, 'height': 760}, timezone_id='America/Toronto', locale='en-CA', accept_downloads=True, has_touch=True)
    errs = []
    def page(c, url, when='2027-01-04T10:00:00', ready=True):
        p = c.new_page(); p.on('pageerror', lambda e: errs.append(str(e))); p.clock.install(time=dt.datetime.fromisoformat(when).replace(tzinfo=ZoneInfo('America/Toronto'))); p.goto(url)
        if ready: p.wait_for_selector('.tabs, #hd'); p.wait_for_timeout(250)
        return p
    tap = lambda p, t: (p.get_by_role('button', name=t, exact=True).first.click(), p.wait_for_timeout(150))
    def shot(p, n):
        if SHOTS: SHOTS.mkdir(parents=True, exist_ok=True); p.screenshot(path=str(SHOTS / (n + '.png')))
    def fill(p, i, v): p.evaluate("([i,v])=>{const e=document.getElementById(i);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", [i, v])
    def swhere(p, part): p.wait_for_url('**' + part + '*', timeout=6000); p.wait_for_selector('.tabs, #hd'); p.wait_for_timeout(250)
    def ready(p, n=2): p.wait_for_function("async n=>(await navigator.serviceWorker.getRegistrations()).filter(r=>r.active).length>=n", arg=n); p.wait_for_timeout(300)
    def cold(c, p, when, url=ICON): p.close(); q = page(c, url, when, ready=False); q.wait_for_timeout(700); return q

    # 1. The separate icons see nothing new.
    c = ctx(); p = page(c, HL); ok(p.get_by_role('button', name='Training ›').count() == 0 and p.locator('.tabs button').count() == 3, 'separate headache icon unchanged')
    ok(p.evaluate("localStorage.length") == 0, 'and nothing is written'); p.goto(TR); p.wait_for_selector('#hd')
    ok(not p.locator('#one').is_visible() and p.evaluate("localStorage.length") == 0, 'separate training icon unchanged, nothing written'); c.close()

    # 2. A new shared icon: set up both, switch, and nothing crosses over.
    c = ctx(); p = page(c, ICON); ok(p.locator('.tabs button').count() == 4, 'four tabs in the shared icon'); ready(p)
    tap(p, 'Load my medicines'); p.get_by_label('Medicine list').fill(MEDS); tap(p, 'Add them'); tap(p, 'Something’s starting'); p.wait_for_timeout(700); shot(p, 'room-headache')
    n = p.evaluate('Store.events.length'); h0 = p.evaluate('history.length'); tap(p, 'Training ›'); swhere(p, '/training-tracker/')
    ok('Load a plan first' in p.inner_text('#app') and p.locator('#one').is_visible(), 'empty training room, with a way back'); shot(p, 'room-training-empty')
    p.set_input_files('#pf', {'name': 'p.json', 'mimeType': 'application/json', 'buffer': PLAN.encode()}); p.wait_for_timeout(500); p.click('text=Nothing to restore'); p.wait_for_timeout(200)
    for i, v in (('dMonq', '4'), ('dMonr', '4'), ('dMonx', '2'), ('mon0l0', '155'), ('mon0r0', '8'), ('mon0i0', '1')): fill(p, i, v)
    shot(p, 'room-training'); before = p.evaluate('weekText()'); p.click('#one'); swhere(p, '/Headache-log/'); ok(p.evaluate('Store.events.length') == n, 'headache entries still there')
    ok(p.evaluate('history.length') == h0, 'switching leaves no page behind to go back to'); tap(p, 'Training ›'); swhere(p, '/training-tracker/'); ok(p.evaluate('weekText()') == before, 'training entries still there, same export')
    ok('one_' not in p.evaluate('weekText()') and p.evaluate("storedWeeks().join()") == '4', 'the notes stay out of the export')

    # 3. Many switches with entries each time: every one is kept.
    for k in range(6):
        fill(p, 'mon0l1', str(100 + k)); p.click('#one'); swhere(p, '/Headache-log/'); tap(p, 'Plain A'); tap(p, 'Save'); tap(p, 'Training ›'); swhere(p, '/training-tracker/'); ok(p.evaluate("V('mon0l1')") == str(100 + k), 'set kept, round %d' % k)
    p.click('#one'); swhere(p, '/Headache-log/'); ok(p.evaluate("Store.events.filter(e=>e.type==='dose').length") == 6, 'six doses kept')
    # a dose saved and the switch tapped in the same instant
    tap(p, 'Plain A'); p.evaluate("()=>{[...document.querySelectorAll('.sheet button')].find(b=>b.textContent==='Save').click();[...document.querySelectorAll('.tabs button')].find(b=>b.textContent.startsWith('Training')).click()}")
    swhere(p, '/training-tracker/'); p.click('#one'); swhere(p, '/Headache-log/'); ok(p.evaluate("Store.events.filter(e=>e.type==='dose').length") == 7, 'a dose saved while switching is kept')

    # 4. The phone closes the app: it opens where it was used last, for two hours.
    tap(p, 'Training ›'); swhere(p, '/training-tracker/'); p = cold(c, p, '2027-01-04T10:40:00'); ok('/training-tracker/' in p.url, 'mid-session it reopens in Training: ' + p.url)
    p = cold(c, p, '2027-01-04T13:30:00'); ok('/Headache-log/' in p.url and p.locator('.tabs').is_visible(), 'later it opens on Headache: ' + p.url)
    p = cold(c, p, '2027-01-04T13:31:00'); ok('/Headache-log/' in p.url, 'headache was last: stays'); p.reload(); p.wait_for_timeout(500); ok('/Headache-log/' in p.url, 'reload stays')

    # 5. Training's offline copy is gone and there is no connection: no dead end.
    p.wait_for_selector('.tabs'); tap(p, 'Training ›'); swhere(p, '/training-tracker/'); p.evaluate("caches.delete('trk-webapp-1.1')"); c.set_offline(True)
    p = cold(c, p, '2027-01-04T13:50:00'); p.wait_for_timeout(1200); ok('/Headache-log/' in p.url and p.locator('.tabs').is_visible(), 'falls back to Headache'); tap(p, 'Training ›'); p.wait_for_timeout(200)
    ok('/Headache-log/' in p.url and 'with a connection first' in p.inner_text('body'), 'says why it does not switch'); c.set_offline(False); c.close()

    # 6. Never opened Training, then no connection at all: both work.
    c = ctx(); p = page(c, ICON); ready(p); c.set_offline(True); tap(p, 'Training ›'); swhere(p, '/training-tracker/'); ok('Load a plan first' in p.inner_text('#app'), 'Training opens offline the first time')
    p.click('#one'); swhere(p, '/Headache-log/'); ok(p.locator('.tabs button').count() == 4, 'and back, offline'); c.set_offline(False)
    # 7. Each app's offline copy survives the other's start (the older tracker deleted it).
    keys = p.evaluate('caches.keys()'); ok(any(k.startswith('headache-log-') for k in keys) and any(k.startswith('trk-webapp-') for k in keys), 'both offline copies are there: %s' % keys)
    p.evaluate("caches.open('trk-webapp-0.9')"); p.evaluate("caches.open('groceries-vX')"); c.close()
    # 8. A save that can't finish: no switch.
    c = ctx(); p = page(c, ICON); p.evaluate("Object.defineProperty(Store,'pending',{get:()=>1,configurable:true})") if p.evaluate("Object.isExtensible(Store)&&Object.getOwnPropertyDescriptor(Store,'pending').configurable") else None
    p.locator('.tabs button').last.click(); p.clock.run_for(2500); p.wait_for_timeout(300); ok('/Headache-log/' in p.url and 'Not switched' in p.inner_text('body'), 'an unsaved entry stops the switch'); c.close()
    # 8b. The headache entries can't be opened: Training still can.
    c = ctx(); c.add_init_script("if(location.pathname.includes('Headache-log'))IDBFactory.prototype.open=function(){throw new Error('broken')}"); p = page(c, ICON, ready=False); p.wait_for_timeout(300); p.clock.run_for(20000); p.wait_for_timeout(300)
    ok('can’t be read' in p.inner_text('body'), 'error card shows'); tap(p, 'Training ›'); swhere(p, '/training-tracker/'); ok('Load a plan first' in p.inner_text('#app'), 'Training reachable with a broken headache store'); c.close()
    # 8c. The phone says online, but nothing answers and there is no saved copy: stay, in both directions.
    c = ctx(); p = page(c, ICON); ready(p); p.evaluate("caches.delete('trk-webapp-1.1')"); c.set_offline(True); p.evaluate("Object.defineProperty(navigator,'onLine',{value:true})"); tap(p, 'Training ›'); p.wait_for_timeout(400)
    ok('/Headache-log/' in p.url and 'with a connection first' in p.inner_text('body'), 'dead signal, no copy: stays in Headache'); c.set_offline(False); tap(p, 'Training ›'); swhere(p, '/training-tracker/')
    p.evaluate("async()=>{for(const k of await caches.keys())if(k.startsWith('headache-log-'))await caches.delete(k)}"); c.set_offline(True); p.evaluate("Object.defineProperty(navigator,'onLine',{value:true})"); p.click('#one'); p.wait_for_timeout(400)
    ok('/training-tracker/' in p.url and 'with a connection first' in p.inner_text('#warn'), 'and stays in Training: ' + p.inner_text('#warn')); c.set_offline(False); c.close()
    # 8d. The jump at start goes nowhere: the headache app comes back by itself.
    c = ctx(); p = page(c, ICON); ready(p); p.evaluate("localStorage.setItem('one_room',JSON.stringify({room:'training',at:Date.now()}))"); p.evaluate("async()=>{const r=await navigator.serviceWorker.getRegistration('../training-tracker/');await r.unregister()}")
    c.add_init_script("navigator.serviceWorker.register=()=>Promise.reject(new Error('off'))"); c.route('**/training-tracker/', lambda r: r.fulfill(status=204)); p.close(); p = page(c, ICON, '2027-01-04T10:01:00', ready=False); p.wait_for_timeout(400); p.clock.run_for(5200)
    p.wait_for_selector('.tabs', timeout=5000); ok('/Headache-log/' in p.url and 'one=1' not in p.url, 'a jump that fails ends on Headache'); c.close()
    # 9. The page the icon is made on.
    c = ctx(); p = page(c, HL + 'one/', ready=False); p.wait_for_timeout(300); ok('Add it to your home screen' in p.inner_text('body') and p.url.endswith('/one/'), 'in the browser it only explains')
    m = json.loads((SITE / 'Headache-log/one/manifest.webmanifest').read_text()); shot(p, 'room-install'); from urllib.parse import urljoin
    ok(urljoin(HL + 'one/manifest.webmanifest', m['start_url']) == ICON and m['scope'] == '/', 'start address'); c.close()
    c = ctx(); c.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})"); p = page(c, HL + 'one/'); p.wait_for_timeout(400); ok(p.url == ICON and p.locator('.tabs button').count() == 4, 'opened from an icon it goes on to the app'); c.close()
    # 10. Small and folding screens: nothing spills out sideways.
    for w in (320, 390, 669, 951):
        c = ctx(w); p = page(c, ICON); ok(p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'headache fits %d' % w); p.locator('.tabs button').last.click(); swhere(p, '/training-tracker/')
        p.set_input_files('#pf', {'name': 'p.json', 'mimeType': 'application/json', 'buffer': PLAN.encode()}); p.wait_for_timeout(400); p.click('text=Nothing to restore'); fill(p, 'dMonq', '4'); ok(p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'training fits %d' % w)
        if w == 320: shot(p, 'room-training-320')
        c.close()
    ok(not errs, 'no script errors: %s' % errs); br.close()
print('%d checks passed' % n_ok)
