// t73: „Nowa podróż” na wierzchu (ekran główny, pasek w Planie/Pakowaniu) i zmiana planu (zmien.js): przeniesienie dnia, zamiana,
// „ten dzień i następne”, odpięcie do Pomysłów, usunięcie z biletem, Cofnij, pytanie po zmianie dat podróży, angielski
const { chromium, devices } = require('playwright');
const SP = process.argv[2];
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ ...devices['Pixel 7'], locale: 'pl-PL', serviceWorkers: 'block' });
  await ctx.route(/^https:/, r => r.abort());
  const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  const fails = [], ok = (c, w) => { console.log((c ? 'OK  ' : 'FAIL') + ' ' + w); if (!c) fails.push(w); };
  const B = 'http://localhost:8765/podroznik/', W = ms => p.waitForTimeout(ms);
  await p.goto(B + '#/podroze'); await W(500);
  const id = await p.evaluate(async () => {
    const a = n => App.addDays(App.todayStr(), n);
    const t = await DB.put('trips', { name: 'Testowa', destination: '', start: a(10), end: a(13) });
    const it = (n, title, time, order) => DB.put('planItems', { tripId: t.id, date: n == null ? '' : a(n), title, time: time || '', order: order || 0, cat: 'inne', place: '' });
    await it(10, 'A1', '09:00', 0); const a2 = await it(10, 'A2', '', 1); await it(11, 'B1', '10:00'); await it(12, 'C1', '12:00'); await it(13, 'D1');
    await DB.put('segments', { tripId: t.id, type: 'lot', from: 'X', to: 'Y', depart: a(10) + 'T06:00', arrive: a(10) + 'T08:00' });
    await DB.put('files', { tripId: t.id, segmentId: 'p:' + a2.id, kind: 'image', name: 'b.png', mime: 'image/png', blob: new Blob(['x']) });
    return t.id;
  });
  const state = () => p.evaluate(async id => {
    const T = App.todayStr(), t = await DB.get('trips', id);
    const o = (await DB.byIndex('planItems', 'tripId', id)).sort((x, y) => x.order - y.order), m = {};
    for (const i of o) { const k = i.date ? App.dayDiff(T, i.date) : 'p'; m[k] = (m[k] || []).concat(i.title); }
    const s = (await DB.byIndex('segments', 'tripId', id))[0];
    return JSON.stringify({ m, t: [App.dayDiff(T, t.start), App.dayDiff(T, t.end)], s: App.dayDiff(T, s.depart.slice(0, 10)) + s.depart.slice(10), f: (await DB.byIndex('files', 'tripId', id)).length });
  }, id);
  const day = n => p.evaluate(n => App.addDays(App.todayStr(), n), n);
  const S0 = await state();
  const undo = async w => { await p.click('[data-zm-undo]'); await W(500); const s = await state(); ok(s === S0, 'Cofnij: ' + w + (s === S0 ? '' : ' ' + s)); };

  await p.goto(B + '#/x'); await p.goto(B + '#/podroze'); await W(600);
  const r = await p.$eval('.hm-new', e => { const q = e.getBoundingClientRect(); return q.top >= 0 && q.bottom <= innerHeight; });
  ok(r, 'ekran główny: „Nowa podróż” widoczna bez przewijania');
  await p.click('.hm-new'); await W(400); ok(p.url().endsWith('#/podroze/nowa'), 'prowadzi do formularza');
  await p.goto(B + '#/pakowanie/' + id); await W(500); ok(await p.isVisible('.pl-tnew'), 'Pakowanie: „Nowa” w pasku, także przy jednej podróży');
  await p.goto(B + '#/plan/' + id); await W(700); ok(await p.isVisible('.pl-tnew'), 'Plan: „Nowa” w pasku');

  await p.click(`[data-chg="${await day(10)}"]`); await W(300);
  ok(await p.isVisible('#zm-swap-l'), 'dzień zajęty → propozycja zamiany');
  if (SP) await p.screenshot({ path: SP + '/t73-arkusz.png' });
  await p.click('[data-act=move]'); await W(600);
  let s = JSON.parse(await state()); ok(s.m[10].join() === 'B1' && s.m[11].join() === 'A1,A2' && s.s === '10T06:00', 'zamiana dni, lot zostaje ' + JSON.stringify(s.m));
  if (SP) await p.screenshot({ path: SP + '/t73-pasek.png' });
  await undo('zamiana');
  await p.click(`[data-chg="${await day(10)}"]`); await p.uncheck('#zm-swap'); await p.click('[data-act=move]'); await W(600);
  s = JSON.parse(await state()); ok(s.m[11].join() === 'A1,B1,A2' || s.m[11].join() === 'A1,A2,B1' || s.m[11].join() === 'B1,A1,A2' ? s.m[11].indexOf('A1') < s.m[11].indexOf('B1') : false, 'dołączenie do dnia, godziny po kolei ' + s.m[11]);
  await undo('dołączenie');
  await p.click('#pl-change'); await p.selectOption('#zm-day', await day(11)); await p.click('[data-act=move]'); await W(600);
  s = JSON.parse(await state()); ok(s.m[12].join() === 'B1' && s.m[13].join() === 'C1' && s.m[14].join() === 'D1' && s.m[10].join() === 'A1,A2' && s.t[1] === 14, '„ten dzień i następne” o dzień, podróż dłuższa ' + JSON.stringify(s));
  await undo('następne');
  await p.click('#pl-change'); await p.selectOption('#zm-day', await day(12)); await p.click('[data-act=ideas]'); await W(600);
  s = JSON.parse(await state()); ok(s.m.p.join() === 'C1,D1' && !s.m[12], 'odpięcie do Pomysłów ' + JSON.stringify(s.m));
  await undo('Pomysły');
  await p.click(`[data-chg="${await day(10)}"]`); await p.click('[data-act=del]'); await W(600);
  s = JSON.parse(await state()); ok(!s.m[10] && s.f === 0 && s.m[11], 'usunięcie dnia razem z biletem punktu');
  await undo('usunięcie (z biletem)');
  await p.click('#pl-change'); await p.fill('#zm-to', await day(900)); await p.click('[data-act=move]'); await W(200);
  ok(await p.isVisible('#zm-err') && await state() === S0, 'data za daleko – błąd, bez zmian'); await p.click('[data-close]');

  // zmienione później nie jest nadpisywane przez Cofnij
  const dates = async (x, y) => { await p.goto(B + `#/podroze/${id}/edytuj`); await W(500); await p.fill('[name=start]', await day(x)); await p.fill('[name=end]', await day(y)); await p.click('#trip-form [type=submit]'); await W(500); };
  await dates(15, 17);
  ok(await p.isVisible('[data-act=shift]'), 'zmiana dat → pytanie o plan');
  if (SP) await p.screenshot({ path: SP + '/t73-daty.png' });
  await p.click('[data-act=shift]'); await W(700);
  s = JSON.parse(await state()); ok(s.m[15].join() === 'A1,A2' && s.m[17].join() === 'C1' && s.m.p.join() === 'D1' && s.s === '10T06:00', 'plan przesunięty, nadmiar w Pomysłach, lot bez zmian ' + JSON.stringify(s));
  ok(!(await p.$('.tp-sheet')) && await p.isVisible('[data-zm-undo]'), 'arkusz zamknięty, „Cofnij” w szczegółach podróży');
  await p.evaluate(async id => { const i = (await DB.byIndex('planItems', 'tripId', id)).find(x => x.title === 'C1'); await DB.put('planItems', { ...i, title: 'C1x' }); }, id);
  await p.click('[data-zm-undo]'); await W(500);
  s = JSON.parse(await state()); ok(s.m[10].join() === 'A1,A2' && s.m[17].join() === 'C1x', 'Cofnij nie nadpisuje późniejszych zmian');
  await dates(20, 23); await p.check('#zm-segs'); await p.click('[data-act=shift]'); await W(700);
  s = JSON.parse(await state()); ok(s.s === '15T06:00', 'z zaznaczeniem przesuwa też lot ' + s.s);
  await dates(20, 21); await p.click('[data-act=out]'); await W(600);
  s = JSON.parse(await state()); ok(Object.keys(s.m).every(k => k === 'p' || (+k >= 20 && +k <= 21)), 'krótsza podróż: punkty spoza dat w Pomysłach ' + JSON.stringify(s.m));
  await dates(20, 21); ok(!(await p.$('.tp-sheet')), 'bez zmiany dat – bez pytania');

  for (const l of ['en', 'de', 'es', 'it', 'pt', 'zh']) {
    await p.evaluate(l => localStorage.setItem('podroznik-lang', l), l);
    await p.goto(B + '#/plan/' + id); await p.reload(); await W(700);
    await p.evaluate(id => App.Replan.open(id, null, 'rest'), id); await W(300);
    const t = await p.innerText('.zm-sheet');
    ok(!/Zmień|Przenieś|Odepnij|Usuń|dzień|punkt(y|ów)?\b|Ten /.test(t), l + ': arkusz przetłumaczony' + (/Zmień|Przenieś|Odepnij|Usuń|dzień|punkt(y|ów)?\b|Ten /.test(t) ? ' ' + t : ''));
  }
  console.log('errors:', JSON.stringify(errs), 'fails:', fails.length); await b.close(); process.exit(errs.length || fails.length ? 1 : 0);
})();
