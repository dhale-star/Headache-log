"""Full app in a headless browser. Usage: python tests/test_app.py [screenshot folder]
Uses invented products and entries only. Needs playwright and Chrome or Chromium."""
import functools, http.server, json, os, pathlib, re, shutil, sys, tempfile, threading, datetime as dt
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent.parent
SHOTS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
SITE = pathlib.Path(tempfile.mkdtemp())
APP = SITE / 'Headache-log'; shutil.copytree(HERE, APP, ignore=shutil.ignore_patterns('tests', '.git'))
for n in ('training-tracker', 'groceries'):               # optional copies of the neighbours on the same address
    p = os.environ.get('NEIGHBOURS'); q = pathlib.Path(p) / n if p else None
    if q and q.exists(): shutil.copytree(q, SITE / n, ignore=shutil.ignore_patterns('.git'))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(SITE)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
B = 'http://127.0.0.1:%d/' % srv.server_port; U = B + 'Headache-log/'
MEDS = json.dumps({"products": [{"pid": "plain", "name": "Plain A", "ing": {"acetaminophen": 500}}, {"pid": "combo", "name": "Relaxer B", "ing": {"methocarbamol": 400, "acetaminophen": 500}},
    {"pid": "cod", "name": "Codeine C", "ing": {"acetaminophen": 300, "codeine": 8, "caffeine": 15}, "confirmed": False}]})
VER = re.search(r"VERSION = '([\d.]+)'", (HERE / 'sw.js').read_text()).group(1); n_ok = 0; SLOW = ('It went away Didn’t become a headache again', 'Something’s starting', 'Already bad', 'Woke up with it', 'It’s over', 'It went away Never became a headache')
def ok(c, what):
    global n_ok
    if not c: raise AssertionError(what)
    n_ok += 1
EV = "()=>Store.events"; D = "()=>{const d=HLModel.derive(Store.events);return {eps:d.episodes.map(e=>({id:e.id,max:e.max,stage:e.stage,open:e.open,prec:e.precision,end:e.end,start:e.start,needs:e.needsForm,want:e.want,woke:e.woke,side:e.side,n:e.segments.length,doses:e.doses.length})),checks:d.checks,doses:d.doses,relief:d.relief}}"

with sync_playwright() as pw:
    exe = shutil.which('google-chrome') or shutil.which('chromium')
    br = pw.chromium.launch(executable_path=exe, args=['--no-sandbox']) if exe else pw.chromium.launch()
    def new(when='2027-01-05T10:00:00', w=390, hgt=760, ctx=None, clock=True, load=True, url=U):
        c = ctx or br.new_context(viewport={'width': w, 'height': hgt}, timezone_id='America/Toronto', locale='en-CA', accept_downloads=True, has_touch=True)
        p = c.new_page(); p.errs = []
        p.on('pageerror', lambda e: p.errs.append(str(e))); p.on('console', lambda m: p.errs.append(m.text) if m.type == 'error' else None)
        if clock: p.clock.install(time=dt.datetime.fromisoformat(when).replace(tzinfo=ZoneInfo('America/Toronto')))
        p.goto(url); p.wait_for_selector('.main')
        if load: meds(p)
        return p
    def tap(p, text, exact=True): p.get_by_role('button', name=text, exact=exact).first.click(); p.wait_for_timeout(760 if text in SLOW else 40)
    def intab(p, t): p.locator('.tabs button', has_text=t).click(); p.wait_for_timeout(40)
    def meds(p):
        tap(p, 'Load my medicines'); p.get_by_label('Medicine list').fill(MEDS); tap(p, 'Add them'); p.wait_for_function('()=>HLModel.derive(Store.events).products.size===3')
    def opt(p, group, text): p.locator('.sheet .group', has=p.locator('h3', has_text=group)).last.get_by_role('button', name=text, exact=True).click(); p.wait_for_timeout(20)
    def fwd(p, h): p.clock.run_for(int(h * 3600e3)) if h < 1 else p.clock.fast_forward(int(h * 3600e3)); p.wait_for_timeout(60)
    def st(p): return p.evaluate(D)
    def shot(p, name, full=False):
        if SHOTS: SHOTS.mkdir(parents=True, exist_ok=True); p.wait_for_timeout(80); p.screenshot(path=str(SHOTS / (name + '.png')), full_page=full)
    def check(p, grade=None, tight='3', side='Both', place='Home', work='6–8', game='1–2'):
        if grade: opt(p, 'Worst headache', grade)
        opt(p, 'Worst neck', tight)
        if tight != '0': opt(p, 'Which side', side)
        opt(p, 'Where you worked', place)
        if place != 'Not working': opt(p, 'Hours sitting for work', work)
        opt(p, 'Hours sitting for gaming', game); tap(p, 'Save'); p.wait_for_timeout(60)

    # 1. The walk-through from the plan: discomfort at 10, medicine 10:15, worse at 2, over at 5.
    p = new(); shot(p, '1-home')
    tap(p, 'Something’s starting'); s = st(p)['eps'][0]; ok(s['open'] and s['stage'] == 'tight', 'starts as tightness')
    fwd(p, .25); tap(p, 'Plain A'); tap(p, '+'); ok('2' in p.locator('output').inner_text(), 'quantity'); shot(p, '2-dose'); tap(p, 'Save'); s = st(p)
    ok(s['doses'][0]['pills'] == 2 and s['doses'][0]['reason'] == 'headache' and s['eps'][0]['doses'] == 1, 'dose joins the open headache')
    ok('1,000 mg' in p.locator('.main').inner_text(), '24 h total')
    fwd(p, 3.75); tap(p, 'Severe Can’t function'); fwd(p, .01); tap(p, 'Moderate Slows me down'); s = st(p)['eps'][0]
    ok(s['max'] == 'moderate', 'a slip within two minutes does not count as severe'); shot(p, '3-episode')
    fwd(p, 3); tap(p, 'It’s over'); ok(p.locator('.sheet').count() == 1, 'follow-up opens'); shot(p, '4-followup')
    tap(p, 'Save'); ok('Pick what came with it' in p.locator('.sheet').inner_text(), 'core symptoms are required')
    opt(p, 'What came with it', 'Nausea'); opt(p, 'Feels like', 'Pulling'); opt(p, 'relief after 2 hours', 'Some')
    # Folding or closing mid-form keeps the answers
    p.set_viewport_size({'width': 951, 'height': 669}); p.wait_for_timeout(50); ok(p.get_by_role('button', name='Pulling').get_attribute('aria-pressed') == 'true', 'resize keeps answers'); shot(p, '5-followup-open')
    p.reload(); p.wait_for_selector('.main'); tap(p, 'Fill in'); ok(p.get_by_role('button', name='Pulling').get_attribute('aria-pressed') == 'true', 'draft survives a reload'); tap(p, 'Save')
    s = st(p); ok(not s['eps'][0]['needs'] and list(s['relief'].values()) == ['some'], 'follow-up saved'); p.wait_for_timeout(50); shot(p, '6-home-open'); p.set_viewport_size({'width': 390, 'height': 760})
    # 2. Within 24 h it continues the same one; "Make separate" undoes that.
    fwd(p, 2); tap(p, 'Something’s starting'); s = st(p)['eps']; ok(len(s) == 1 and s[0]['open'], 'continues within 24 h'); tap(p, 'Make separate'); s = st(p)['eps']
    ok(len(s) == 2 and not s[0]['open'] and s[1]['open'], 'made separate'); tap(p, 'It went away Never became a headache'); s = st(p)['eps'][1]; ok(not s['open'] and not s['needs'], 'a passing warning needs no form')
    # 3. Bedtime: prefilled grade, past midnight counts for the day that ended.
    fwd(p, 5.6); tap(p, 'Bedtime check About 15 seconds'); ok(p.locator('.sheet').get_by_role('button', name='Moderate', exact=True).get_attribute('aria-pressed') == 'true', 'grade is filled in'); shot(p, '7-bedtime')
    tap(p, 'Save'); ok('Pick your worst tightness' in p.locator('.sheet').inner_text(), 'missing answers are named'); check(p, tight='5', side='Right'); s = st(p)
    ok(list(s['checks']) == ['2027-01-05'], 'after midnight still belongs to Jan 5: %s' % list(s['checks'])); ok(s['checks']['2027-01-05']['late'] is False, 'not late'); ok(p.errs == [], p.errs)
    # 4. Overnight headache stays open, day-after question, unknown end.
    fwd(p, 20); tap(p, 'Something’s starting'); fwd(p, 2); tap(p, 'Bedtime check About 15 seconds'); ok('What happened?' in p.locator('.sheet').inner_text(), 'asks about the open one')
    ok('Day after the moderate' in p.locator('.sheet').inner_text(), 'asks about the day after'); opt(p, 'Day after', 'Foggy'); check(p, 'None', tight='4'); ok('First say what happened' in p.locator('.sheet').inner_text(), 'open one must be settled')
    tap(p, 'Still going'); tap(p, 'Save'); s = st(p); ok(s['eps'][-1]['open'] and s['checks']['2027-01-06']['after']['signs'] == ['foggy'], 'stays open overnight')
    fwd(p, 9); tap(p, 'Moderate Slows me down'); fwd(p, 20); ok('Is it still going?' in p.locator('.main').inner_text(), 'asks after a long silence'); tap(p, 'It ended'); shot(p, '8-ended'); tap(p, 'I’m not sure'); s = st(p)['eps'][-1]
    ok(s['prec'] == 'unknown' and s['needs'] and s['end'] - s['start'] < 12 * 36e5, 'unknown end stops at the last thing logged'); tap(p, 'Later'); tap(p, 'Skip'); ok(not st(p)['eps'][-1]['needs'], 'skipped')
    # 5. Editing, impossible times, delete and restore.
    intab(p, 'History'); shot(p, '9-history'); p.locator('.rowbtn', has=p.locator('.tag.moderate')).last.click(); p.wait_for_timeout(40); shot(p, '10-edit'); p.locator('.sheet .rowbtn', has_text='Ended').click(); p.get_by_label('Exact date and time').fill('2027-01-05T09:00'); tap(p, 'Save')
    ok(re.search('before everything|after it ended|overlaps', p.locator('.need').last.inner_text()), 'end before start refused: ' + p.locator('.need').last.inner_text()); tap(p, 'Cancel'); tap(p, 'Close')
    p.locator('.rowbtn', has_text='Plain A').first.click(); tap(p, 'Delete this dose'); ok(len(st(p)['doses']) == 0, 'deleted'); tap(p, 'Undo'); ok(len(st(p)['doses']) == 1, 'undo'); raw = p.evaluate(EV); ok(any(e['type'] == 'dose' for e in raw), 'original entry is still there')
    # 6. Overlap notice, new package versus always wrong.
    intab(p, 'Log'); tap(p, 'Codeine C'); opt(p, 'What for', 'Neck or traps'); tap(p, 'Save'); tap(p, 'Relaxer B'); opt(p, 'What for', 'Other'); tap(p, 'Save'); t = p.locator('.main').inner_text(); ok('Acetaminophen was in more than one dose' in t and 'Check with a pharmacist' in t and '800 mg' in t, 'overlap notice'); shot(p, '11-overlap', True)
    intab(p, 'Settings'); shot(p, '12-settings', True); p.locator('.btn', has_text='Codeine C').click(); p.get_by_label('Acetaminophen mg per pill').fill('500'); tap(p, 'Save'); ok('Pick what changed' in p.locator('.need').last.inner_text(), 'must say what changed'); tap(p, 'It was always this Past doses are corrected'); tap(p, 'Save'); intab(p, 'Log'); ok('1,000 mg' in p.locator('.main').inner_text(), 'past dose corrected')
    fwd(p, .01); intab(p, 'Settings'); p.locator('.btn', has_text='Codeine C').click(); p.get_by_label('Acetaminophen mg per pill').fill('100'); tap(p, 'I bought something new Past doses stay as they were'); tap(p, 'Save'); intab(p, 'Log'); ok('1,000 mg' in p.locator('.main').inner_text(), 'past dose kept')
    # 7. Export, damage, restore on a new phone, conflict, erase.
    intab(p, 'Settings'); tap(p, 'Export')
    with p.expect_download() as dl: tap(p, 'Download instead')
    f = SITE / 'x.txt'; dl.value.save_as(f); body = f.read_text(); ok(re.match(r'Headache Log \d{4}-\d\d-\d\d \d{6}\.txt$', dl.value.suggested_filename), dl.value.suggested_filename); ok(body.endswith('END\n'), 'export is whole'); tap(p, 'Done')
    if SHOTS: shutil.copy(f, SHOTS / 'sample-export.txt')
    q = new('2027-01-09T09:00:00', load=False); intab(q, 'Settings'); before = p.evaluate(D)
    for bad, why in ((body[:len(body) // 2], 'cut short'), (body.replace('"moderate"', '"severe"', 1), 'damaged'), ('hello', 'isn’t a Headache Log')):
        g = SITE / 'bad.txt'; g.write_text(bad); tap(q, 'Restore from an export'); q.get_by_label('Export file').set_input_files(str(g)); q.wait_for_timeout(120); ok(why in q.locator('.sheet').inner_text(), why); tap(q, 'Cancel')
    tap(q, 'Restore from an export'); q.get_by_label('Export file').set_input_files(str(f)); q.wait_for_timeout(150); q.get_by_role('button', name=re.compile('Restore \\d+')).click(); q.wait_for_timeout(150)
    ok(q.evaluate(D) == before, 'new phone reads the same'); ok(q.evaluate('()=>Store.logId') == p.evaluate('()=>Store.logId'), 'same log id'); q.reload(); q.wait_for_selector('.main'); ok(q.evaluate(D) == before, 'and still does after reopening')
    old = q.evaluate('()=>Store.logId'); intab(q, 'Settings'); tap(q, 'Erase everything'); q.locator('.sheet .btn.warn').click(); q.wait_for_timeout(50); ok(q.evaluate(EV), 'needs the word'); q.get_by_label('Type ERASE').fill('erase'); q.locator('.sheet .btn.warn').click(); q.wait_for_timeout(120); ok({e['type'] for e in q.evaluate(EV)} == {'product'} and q.evaluate('()=>Store.logId') != old, 'erased, medicines kept, new log id'); ok(q.errs == [], q.errs)
    # 8. A failed save is loud, and is kept until it works.
    r = new('2027-02-01T10:00:00'); r.evaluate("()=>{window._t=IDBDatabase.prototype.transaction;IDBDatabase.prototype.transaction=function(s,m){if(m==='readwrite')throw new DOMException('full','QuotaExceededError');return window._t.apply(this,arguments)}}")
    tap(r, 'Something’s starting'); r.wait_for_timeout(80); t = r.locator('body').inner_text(); ok('isn’t saved' in t and 'Started 10' in t, 'failure is shown'); shot(r, '13-not-saved'); r.evaluate('()=>{IDBDatabase.prototype.transaction=window._t}'); tap(r, 'Try again'); r.wait_for_timeout(80); ok(r.locator('.banner').count() == 0, 'recovers'); r.reload(); r.wait_for_selector('.main'); ok(st(r)['eps'][0]['open'], 'and it was stored')
    # 9. Clock put back, daylight saving night, late check, past headache.
    r.clock.set_system_time(dt.datetime.fromisoformat('2027-02-01T08:00:00-05:00')); tap(r, 'Severe Can’t function'); e = st(r)['eps'][0]; ok(e['stage'] == 'severe' and e['n'] == 2, 'a clock set back loses nothing: %s' % e); tap(r, 'Mild Can function normally'); fwd(r, 2); tap(r, 'Moderate Slows me down'); ok(st(r)['eps'][0]['n'] >= 3, 'later changes are still added'); tap(r, 'It’s over'); ok(not st(r)['eps'][0]['open'], 'and it can end')
    z = new('2027-03-14T01:30:00'); tap(z, 'Something’s starting'); fwd(z, 1); tap(z, 'Mild Can function normally'); s = z.evaluate(EV); ok(s[-1]['at'].endswith('-04:00') and s[-2]['at'].endswith('-05:00'), 'offsets across the clock change')
    v = new('2027-04-01T10:00:00'); tap(v, 'Plain A'); opt(v, 'What for', 'Headache'); tap(v, 'Save'); fwd(v, 23); t = v.locator('.main').inner_text(); ok('Fill in last night’s check' in t and 'Best done' not in t, 'morning offers last night only'); tap(v, 'Fill in last night’s check Saved as late'); check(v, 'Mild', tight='0', place='Not working'); s = st(v)['checks']; ok(s['2027-04-01']['late'] and s['2027-04-01']['work'] is None and s['2027-04-01']['side'] is None, 'late check')
    intab(v, 'History'); tap(v, 'Add a past headache'); v.get_by_label('Exact date and time').first.fill('2027-03-20T08:00'); v.get_by_label('Exact date and time').last.fill('2027-03-20T15:00'); tap(v, 'Add'); ok(st(v)['eps'][0]['max'] == 'mild' and st(v)['eps'][0]['prec'] == 'estimate', 'past headache'); tap(v, 'Later'); ok(v.errs == [], v.errs)
    # 10. Layout: nothing wider than the screen at any size, big enough buttons.
    for w, hg in ((320, 568), (377, 678), (382, 640), (390, 844), (466, 678), (669, 951), (951, 669)):
        p.set_viewport_size({'width': w, 'height': hg})
        for tab in ('Log', 'History', 'Settings'):
            intab(p, tab); ok(p.evaluate('()=>document.documentElement.scrollWidth<=innerWidth'), 'too wide at %d %s' % (w, tab)); small = p.evaluate("()=>[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&b.getBoundingClientRect().height<43.5).map(b=>b.textContent)"); ok(not small, 'small buttons at %d: %s' % (w, small))
    # 12. Found by the independent review: each of these failed before it was fixed.
    y = new('2027-05-03T10:00:00')                                            # C1: cancelling an edit changes nothing
    tap(y, 'Already bad'); fwd(y, 1); tap(y, 'It’s over'); tap(y, 'Later'); fwd(y, 35); tap(y, 'Bedtime check About 15 seconds'); opt(y, 'Day after', 'Foggy'); check(y, 'None'); raw = y.evaluate('()=>JSON.stringify(Store.events)')
    tap(y, 'Change it'); opt(y, 'Day after', 'Drained'); tap(y, 'Cancel'); ok(y.evaluate('()=>JSON.stringify(Store.events)') == raw, 'cancelled edit leaves entries alone'); tap(y, 'Change it'); ok(y.get_by_role('button', name='Drained').get_attribute('aria-pressed') == 'false', 'and no hidden draft'); tap(y, 'Cancel')
    y = new('2027-05-03T09:00:00'); y.evaluate("()=>Store.erase(Store.events.filter(e=>e.type==='product'))"); y.wait_for_timeout(80); intab(y, 'Settings'); tap(y, 'Restore from an export'); y.get_by_label('Export file').set_input_files(str(f)); y.wait_for_timeout(150); ok('different log' not in y.locator('.sheet').inner_text(), 'no mixing warning'); y.get_by_role('button', name=re.compile('Restore \\d+')).click(); y.wait_for_timeout(150)
    ok(y.evaluate('()=>Store.logId') == p.evaluate('()=>Store.logId') and y.evaluate(EV) == p.evaluate("()=>Store.events.slice().sort((a,b)=>a.ms-b.ms)"), 'C2: medicines first, then restore: same log')
    y = new('2027-05-03T10:00:00'); y.evaluate("()=>{window._t=IDBDatabase.prototype.transaction;IDBDatabase.prototype.transaction=function(s,m){if(m==='readwrite')throw new DOMException('full','QuotaExceededError');return window._t.apply(this,arguments)}}"); tap(y, 'Plain A'); opt(y, 'What for', 'Other'); tap(y, 'Save'); y.wait_for_timeout(60)
    ok(y.locator('.sheet').count() == 0 and len(st(y)['doses']) == 1, 'M1: a failed save closes the form'); y.evaluate('()=>{IDBDatabase.prototype.transaction=window._t}'); tap(y, 'Try again'); y.wait_for_timeout(60); y.reload(); y.wait_for_selector('.main'); ok(len(st(y)['doses']) == 1, 'one dose')
    for lab in ('Already bad', 'Woke up with it', 'Something’s starting'):          # M2: double tap
        y = new('2027-05-03T10:00:00'); b = y.get_by_role('button', name=lab, exact=True).bounding_box(); X, Y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2; y.mouse.click(X, Y); y.wait_for_timeout(120); y.mouse.click(X, Y); y.wait_for_timeout(120); e = st(y)['eps'][0]; ok(e['n'] == 1 and e['stage'] == {'Already bad': 'moderate', 'Woke up with it': 'mild'}.get(lab, 'tight'), 'double tap on ' + lab)
    y = new('2027-05-03T10:00:00'); tap(y, 'Something’s starting'); tap(y, 'Started earlier?'); tap(y, '1 hour ago'); tap(y, 'Save'); tap(y, 'Moderate Slows me down'); e = st(y)['eps'][0]; ok(e['n'] == 2 and e['max'] == 'moderate', 'M3: moved start keeps its own step')
    fwd(y, 1); tap(y, 'It’s over'); ok('Change time' in y.locator('.sheet').inner_text(), 'end time can be fixed from the form'); tap(y, 'Later'); s1 = st(y)['eps'][0]['end']; fwd(y, 5); tap(y, 'Woke up with it'); t = y.locator('.main').inner_text(); ok('Woke up with it, noted' in t and 'First started' in t, 'M8: waking shows on a return')
    y.locator('.card.live').get_by_role('button', name='Right', exact=True).click(); y.wait_for_timeout(50); tap(y, 'Came back earlier?'); tap(y, '2 hours ago'); tap(y, 'Save'); ok(y.locator('.sheet').count() == 0, 'M6: return time can move'); tap(y, 'Mild Can function normally') if False else None; fwd(y, 1); tap(y, 'Severe Can’t function')
    intab(y, 'History'); y.locator('.rowbtn', has=y.locator('.tag')).first.click(); y.wait_for_timeout(40); y.locator('.sheet .rowbtn', has_text='Ended').first.click(); y.get_by_label('Exact date and time').fill('2027-05-03T10:30'); tap(y, 'Save'); e = st(y)['eps'][0]; ok(e['open'], 'M4: fixing the first end leaves the open one open'); ok(y.evaluate("()=>HLModel.derive(Store.events).episodes[0].line.find(e=>e.type==='episode_end').at.slice(11,16)") == '10:30', 'first end moved')
    y.locator('.sheet .rowbtn', has_text='Came back').click(); tap(y, 'Make this a separate headache'); e = st(y)['eps']; ok(len(e) == 2 and e[1]['side'] == 'right' and e[1]['woke'] and e[1]['max'] == 'severe' and not e[0]['open'] and e[0]['side'] is None, 'M7: late split: %s' % e)
    y = new('2027-05-03T10:00:00'); tap(y, 'Already bad'); fwd(y, 20); tap(y, 'It ended'); tap(y, 'Save'); ok('Pick a time' in y.locator('.sheet').inner_text(), 'M5: no end is assumed'); tap(y, 'I’m not sure'); tap(y, 'Later'); fwd(y, 72); intab(y, 'History'); y.locator('.rowbtn', has=y.locator('.tag')).first.click(); y.locator('.sheet .rowbtn', has_text='Ended').click(); tap(y, 'Save'); e = st(y)['eps'][0]; ok(e['prec'] == 'unknown' and e['end'] == e['start'], 'unknown stays unknown')
    c9 = br.new_context(viewport={'width': 390, 'height': 760}, timezone_id='America/Toronto'); y = new('2027-05-03T10:00:00', ctx=c9); tap(y, 'Something’s starting'); y2 = c9.new_page(); y2.add_init_script("window._t=IDBDatabase.prototype.transaction;IDBDatabase.prototype.transaction=function(){throw new DOMException('lost','UnknownError')}"); y2.goto(U); y2.wait_for_timeout(300)
    ok('can’t be read' in y2.locator('.main').inner_text() and y2.locator('text=Something’s starting').count() == 0, 'M9: an unreadable log is not shown as empty'); y2.evaluate('()=>{IDBDatabase.prototype.transaction=window._t}'); y2.wait_for_timeout(3300); ok(y2.evaluate(D)['eps'][0]['open'], 'and it recovers by itself')
    y = new('2027-05-03T10:00:00'); tap(y, 'Plain A'); fwd(y, 3); y.wait_for_timeout(100); ok('1:00 pm' in y.locator('.sheet').inner_text(), 'M10: “Now” keeps moving'); opt(y, 'What for', 'Other'); tap(y, 'Save'); fwd(y, 1); tap(y, 'Already bad'); tap(y, 'Started earlier?'); y.get_by_label('Exact date and time').fill('2027-05-03T12:30'); tap(y, 'Save'); ok(st(y)['eps'][0]['doses'] == 1, 'M11: a dose joins when the start moves')
    tap(y, 'Codeine C'); tap(y, 'Save'); tap(y, 'Relaxer B'); y.get_by_label('Exact date and time').fill('2027-05-03T08:00'); tap(y, 'Save'); ok('Check with a pharmacist' in y.locator('.main').inner_text(), 'M12: a backdated dose is compared too')
    y = new('2027-05-03T10:00:00'); intab(y, 'History'); tap(y, 'Add a past headache'); y.get_by_label('Exact date and time').first.fill('2027-05-03T01:30'); y.get_by_label('Exact date and time').last.fill('2027-05-03T02:30'); tap(y, 'Add'); ok('Quick follow-up: 1:30 am' in y.locator('.sheet').inner_text(), 'M13: 1:30 am today is not called yesterday')
    opt(y, 'What came with it', 'Nausea'); tap(y, 'Save'); y.locator('.rowbtn', has=y.locator('.tag')).first.click(); tap(y, 'It isn’t over yet'); intab(y, 'Log'); tap(y, 'Moderate Slows me down'); tap(y, 'It’s over'); tap(y, 'Later'); tap(y, 'Skip'); ok(y.evaluate("()=>HLModel.derive(Store.events).episodes[0].symptoms.core") == ['nausea'], 'M14: skipping keeps earlier answers')
    y = new('2027-05-03T10:00:00'); intab(y, 'Settings'); tap(y, 'Add a product'); y.get_by_label('Name on the button').fill('Gel'); y.get_by_label('Naproxen mg per pill').fill('2,5x'); tap(y, 'Save'); ok('Check the amount' in y.locator('.need').last.inner_text(), 'unreadable amount'); y.get_by_label('Naproxen mg per pill').fill('220,5'); tap(y, 'Save'); ok('Say whether' in y.locator('.need').last.inner_text(), 'confirmation is asked'); tap(y, 'Not yet'); tap(y, 'Save'); ok([e for e in y.evaluate(EV) if e.get('name') == 'Gel'][0]['ing'] == {'naproxen': 220.5}, 'comma decimals'); ok(y.errs == [], y.errs)
    # Second pass
    y = new('2027-05-03T10:00:00'); tap(y, 'Already bad'); fwd(y, 1); tap(y, 'It’s over'); tap(y, 'Later'); tap(y, 'Skip'); fwd(y, 5); tap(y, 'Something’s starting'); tap(y, 'Plain A'); tap(y, 'Save'); intab(y, 'History'); y.locator('.rowbtn', has=y.locator('.tag')).first.click(); y.locator('.sheet .rowbtn', has_text='Came back').click(); tap(y, 'Make this a separate headache'); intab(y, 'Log'); fwd(y, 5); tap(y, 'It ended') if y.get_by_role('button', name='It ended').count() else None
    fwd(y, 14); tap(y, 'It ended'); tap(y, 'I’m not sure'); ok([e['doses'] for e in st(y)['eps']] == [0, 1], 'N1: a dose stays with the split headache')
    y = new('2027-05-03T10:00:00'); y.evaluate("()=>{window._p=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(){const r=window._p.apply(this,arguments);const s=this;(function spin(){if(window._hang)s.get('x').onsuccess=spin})();return r};window._hang=true}"); tap(y, 'Something’s starting'); [(y.clock.run_for(2000), y.wait_for_timeout(60)) for _ in range(9)]; ok('isn’t saved' in y.locator('body').inner_text(), 'N2: a stuck write is reported'); y.evaluate('()=>{window._hang=false}'); [(y.clock.run_for(2000), y.wait_for_timeout(60)) for _ in range(8)]; ok(y.locator('.banner').count() == 0, 'and it is retried by itself')
    y = new('2027-05-03T10:00:00'); tap(y, 'Plain A'); opt(y, 'What for', 'Other'); y.get_by_label('Exact date and time').fill('0206-01-05T10:00'); tap(y, 'Save'); ok('Pick a date' in y.locator('.need').last.inner_text(), 'N3: year 206 is refused'); tap(y, 'Cancel')
    tap(y, 'Already bad'); fwd(y, 1); b = y.get_by_role('button', name='It’s over').bounding_box(); X, Y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2; y.mouse.click(X, Y); y.wait_for_timeout(120); y.mouse.click(X, Y); y.wait_for_timeout(800); ok(y.locator('.sheet .opt[aria-pressed="true"]').count() == 0, 'N4: double tap answers nothing')
    opt(y, 'What came with it', 'Nausea'); tap(y, 'Save'); fwd(y, 5); tap(y, 'Something’s starting'); fwd(y, .2); tap(y, 'It went away Didn’t become a headache again'); ok(not st(y)['eps'][0]['needs'], 'N6: passing tightness asks nothing')
    a_, b_ = re.search(r"APP = '([\d.]+)'", (HERE / 'store.js').read_text()).group(1), re.search(r"VERSION = '([\d.]+)'", (HERE / 'sw.js').read_text()).group(1); ok(a_ == b_ and '## ' + a_ in (HERE / 'CHANGELOG.md').read_text(), 'versions match')
    for w, hg in ((320, 568), (377, 678), (600, 800), (626, 890), (951, 669)):
        y.set_viewport_size({'width': w, 'height': hg}); intab(y, 'Log')
        for open_ in ('Plain A', 'Bedtime check Best done around 10 pm', 'Other'):
            tap(y, open_); ok(y.evaluate("()=>{const b=document.querySelector('.sheet-body');return b.scrollWidth<=b.clientWidth&&document.documentElement.scrollWidth<=innerWidth}"), 'sheet too wide: %s at %d' % (open_, w)); y.keyboard.press('Escape'); ok(y.locator('.sheet').count() == 0, 'Escape closes')
    # 11. Offline, updates, and neighbours on the same address.
    c = br.new_context(viewport={'width': 390, 'height': 760}); a = new(ctx=c, clock=False); a.wait_for_function('()=>navigator.serviceWorker.controller'); keys = a.evaluate('async()=>caches.keys()'); ok(keys == ['headache-log-' + VER], keys)
    if (SITE / 'training-tracker').exists():
        a.evaluate("()=>{localStorage.setItem('gro.queue','[1]');localStorage.setItem('trk_v8_w3','{\"x\":1}')}"); g = c.new_page(); g.goto(B + 'groceries/'); g.wait_for_timeout(1200); ok(len(a.evaluate('async()=>caches.keys()')) == 2, 'groceries copy left alone')
        g.goto(B + 'training-tracker/'); g.wait_for_timeout(1500); gone = a.evaluate('async()=>caches.keys()'); print('after the training tracker opened:', gone); a.reload(); a.wait_for_timeout(1500); ok('headache-log-' + VER in a.evaluate('async()=>caches.keys()'), 'offline copy is put back')
        a.evaluate('async()=>{await Store.erase()}'); ok(a.evaluate("()=>[localStorage.getItem('gro.queue'),localStorage.getItem('trk_v8_w3')]") == ['[1]', '{"x":1}'], 'erasing leaves other apps alone'); ok(any(k.startswith('trk-webapp-') for k in a.evaluate('async()=>caches.keys()')), 'tracker copy left alone')
        meds(a) if a.locator('text=Set up your medicines').count() else None
    c.set_offline(True); srv.shutdown(); srv.server_close(); a.reload(); a.wait_for_selector('.main'); tap(a, 'Something’s starting'); a.reload(); a.wait_for_selector('.main'); ok(st(a)['eps'][0]['open'], 'works offline'); br.close()
print('all good,', n_ok, 'checks')
