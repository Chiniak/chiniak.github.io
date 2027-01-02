/* Tripwillow – zmiana planu w trakcie planowania albo podróży (zgłoszone 2.01: „po zmianie trasy aplikacja dalej pokazuje stary plan”).
   open(tripId, day, scope)  arkusz „Zmień plan”: jeden dzień albo ten dzień i następne → inny termin, Pomysły, usunięcie
   afterDates(old, rec)      pytanie po zmianie dat podróży: przesunąć plan, odpiąć punkty spoza nowych dat, czy zostawić
   bar(tripId) / bindBar     pasek „Cofnij” nad planem – dopóki aplikacja jest otwarta
   Loty, przejazdy i noclegi mają daty z rezerwacji – przesuwane są tylko po zaznaczeniu przy zmianie dat podróży. */
(function () {
  const { esc, plural } = App;
  const MAX_OUT = 60; // ile dni poza podróż można przenieść plan (literówka w roku nie tworzy tysięcy dni)
  const byOrder = (a, b) => App.Plan.byOrder(a, b);
  const pts = n => `${n} ${plural(n, "punkt", "punkty", "punktów")}`;
  const daysTxt = n => `${n} ${plural(n, "dzień", "dni", "dni")}`;
  let last = null; // ostatnia zmiana: { tripId, text, recs: [{ store, old, mark }], trip: { start, end, newStart, newEnd } }

  /* zapis zmian: to = Map(id punktu → nowa data, "" = pomysł). Zwraca listę do cofnięcia. */
  async function moveItems(tripId, to) {
    const items = await DB.byIndex("planItems", "tripId", tripId), recs = [];
    const next = new Map();
    for (const date of new Set(to.values())) {
      const list = items.filter(i => (i.date || "") === date && !to.has(i.id)).sort(byOrder);
      const come = items.filter(i => to.get(i.id) === date).sort((a, b) => (a.date || "").localeCompare(b.date || "") || byOrder(a, b));
      if (!list.length || !date) list.push(...come);
      else for (const it of come) { // punkt z godziną – chronologicznie między punkty z godziną
        const i = it.time ? list.findIndex(x => x.time && x.time > it.time) : -1;
        if (i >= 0) list.splice(i, 0, it); else list.push(it);
      }
      list.forEach((it, n) => next.set(it.id, { ...it, order: n, ...(to.has(it.id) ? { date, time: date ? it.time : "" } : {}) }));
    }
    for (const it of items) {
      const n = next.get(it.id);
      if (!n || (n.date === it.date && n.time === it.time && n.order === it.order)) continue;
      recs.push({ store: "planItems", old: it, mark: (await DB.put("planItems", n)).updated });
    }
    return recs;
  }
  async function removeItems(tripId, list) {
    const ids = new Set(list.map(i => `p:${i.id}`)), recs = [];
    for (const f of await DB.byIndex("files", "tripId", tripId)) if (ids.has(f.segmentId)) { recs.push({ store: "files", old: f, mark: null }); await DB.del("files", f.id); }
    for (const it of list) { recs.push({ store: "planItems", old: it, mark: null }); await DB.del("planItems", it.id); }
    return recs;
  }
  // dni spoza podróży → podróż się wydłuża
  async function extend(tripId, dates) {
    const t = await DB.get("trips", tripId), all = dates.filter(Boolean).sort();
    if (!t || !all.length) return null;
    const start = all[0] < t.start ? all[0] : t.start, end = all[all.length - 1] > t.end ? all[all.length - 1] : t.end;
    if (start === t.start && end === t.end) return null;
    await DB.put("trips", { ...t, start, end });
    return { start: t.start, end: t.end, newStart: start, newEnd: end };
  }
  async function undo() {
    const u = last; last = null;
    if (!u) return;
    for (const r of u.recs) {
      const cur = await DB.get(r.store, r.old.id);
      if (r.mark ? cur && cur.updated === r.mark : !cur) await DB.put(r.store, r.old); // zmienione później zostaje
    }
    if (u.trip) {
      const t = await DB.get("trips", u.tripId);
      if (t && t.start === u.trip.newStart && t.end === u.trip.newEnd) await DB.put("trips", { ...t, start: u.trip.start, end: u.trip.end });
    }
    App.toast("Cofnięto zmianę planu");
  }
  const bar = tripId => last && last.tripId === tripId ? `
    <div class="pl-route is-done zm-bar" role="status"><span class="pl-route-t">${App.icon("check", "sm")}<span>${esc(last.text)}</span></span>
      <button type="button" class="btn small" data-zm-undo>Cofnij</button>
      <button type="button" class="icon-btn pl-route-x" data-zm-x aria-label="Zamknij">${App.icon("close")}</button></div>` : "";
  function bindBar(view) {
    const u = view.querySelector("[data-zm-undo]"), x = view.querySelector("[data-zm-x]");
    if (u) u.onclick = async () => { u.disabled = true; await undo(); App.render(); };
    if (u && last.fresh) { last.fresh = false; u.closest(".zm-bar").scrollIntoView({ block: "center" }); }
    if (x) x.onclick = () => { last = null; x.closest(".zm-bar").remove(); };
  }

  function sheet(label, body) {
    const old = document.querySelector(".tp-sheet"); if (old) old.remove();
    const dlg = document.createElement("dialog");
    dlg.className = "tp-sheet zm-sheet";
    dlg.setAttribute("aria-label", label);
    dlg.innerHTML = `<div class="tp-in"><div class="tp-top"><h2>${label}</h2><button type="button" class="icon-btn" data-close aria-label="Zamknij">${App.icon("close")}</button></div><div class="zm-body">${body}</div></div>`;
    document.body.appendChild(dlg);
    return dlg;
  }
  const act = (id, icon, title, sub, cls = "") => `<button type="button" class="li tm-act ${cls}" data-act="${id}"><span class="li-ico">${App.icon(icon, "sm")}</span>
      <span class="li-main"><b>${title}</b><small>${sub}</small></span></button>`;

  /* ================= ARKUSZ „ZMIEŃ PLAN” ================= */
  async function open(tripId, day, scope = "one") {
    const trip = await DB.get("trips", tripId);
    if (!trip) return;
    const items = await DB.byIndex("planItems", "tripId", tripId);
    const days = new Set(items.map(i => i.date).filter(Boolean));
    for (let d = trip.start; d <= trip.end; d = App.addDays(d, 1)) days.add(d);
    const list = [...days].sort();
    if (!list.includes(day)) day = list[0];
    const dlg = sheet("Zmień plan", `
      <label class="field"><span>Dzień</span><select id="zm-day">${list.map(d => `<option value="${d}"${d === day ? " selected" : ""}>${App.fmtDay(d)}</option>`).join("")}</select></label>
      <div class="type-chips zm-scope" role="radiogroup" aria-label="Zakres">
        <label class="type-chip"><input type="radio" name="zm-scope" value="one"${scope === "one" ? " checked" : ""}><span>Tylko ten dzień</span></label>
        <label class="type-chip"><input type="radio" name="zm-scope" value="rest"${scope === "rest" ? " checked" : ""}><span>Ten dzień i następne</span></label>
      </div>
      <p class="f-hint" id="zm-n" aria-live="polite"></p>
      <div class="zm-move"><label class="field"><span>Przenieś na</span><input type="date" id="zm-to"></label><button type="button" class="btn primary" data-act="move">Przenieś</button></div>
      <label class="zm-check" id="zm-swap-l" hidden><input type="checkbox" id="zm-swap" checked> <span>Zamień dni miejscami (tamten dzień też ma plan)</span></label>
      <p class="error" id="zm-err" hidden></p>
      <div class="list tm-list">
        ${act("ideas", "sparkle", "Odepnij od dni", "punkty trafią do Pomysłów – zaplanujesz je od nowa")}
        ${act("del", "trash", "Usuń punkty", "loty, przejazdy i noclegi zostają", "danger")}
      </div>
      <h3 class="tp-h">Coś innego</h3>
      <div class="list tm-list">
        ${act("dates", "plan", "Zmień daty podróży", "początek, koniec, cel")}
        ${act("segs", "trips", "Zmień loty, przejazdy i noclegi", "dotknij pozycji na osi czasu, żeby ją poprawić")}
      </div>`);
    const $ = s => dlg.querySelector(s);
    const close = () => { dlg.close(); dlg.remove(); };
    const mode = () => $("[name=zm-scope]:checked").value;
    const chosen = () => items.filter(i => i.date && (mode() === "one" ? i.date === $("#zm-day").value : i.date >= $("#zm-day").value));
    const sync = reset => {
      const n = chosen().length, from = $("#zm-day").value, to = $("#zm-to");
      if (reset) to.value = App.addDays(from, 1);
      $("#zm-n").textContent = n ? `Do zmiany: ${pts(n)}` : "Tu nie ma punktów planu.";
      dlg.querySelectorAll("[data-act=move],[data-act=ideas],[data-act=del]").forEach(b => { b.disabled = !n; });
      $("#zm-swap-l").hidden = !(n && mode() === "one" && to.value !== from && items.some(i => i.date === to.value));
      $("#zm-err").hidden = true;
    };
    $("#zm-day").onchange = () => sync(true);
    $("#zm-to").oninput = () => sync();
    dlg.querySelectorAll("[name=zm-scope]").forEach(r => { r.onchange = () => sync(); });
    sync(true);
    dlg.addEventListener("cancel", e => { e.preventDefault(); close(); });
    const done = (text, recs, tr) => { last = { tripId, text, recs, trip: tr || null, fresh: true }; close(); App.render(); };
    dlg.addEventListener("click", async e => {
      if (e.target === dlg || e.target.closest("[data-close]")) return close();
      const b = e.target.closest("[data-act]");
      if (!b || b.disabled) return;
      const a = b.dataset.act, mine = chosen(), from = $("#zm-day").value;
      if (a === "dates") { close(); location.hash = `#/podroze/${tripId}/edytuj`; return; }
      if (a === "segs") { close(); location.hash = `#/podroze/${tripId}`; return; }
      if (a === "move") {
        const to = $("#zm-to").value, err = m => { $("#zm-err").textContent = m; $("#zm-err").hidden = false; };
        if (!to) return err("Wybierz dzień, na który przenieść plan.");
        if (to === from) return err("To ten sam dzień – wybierz inny.");
        if (App.dayDiff(to, trip.start) > MAX_OUT || App.dayDiff(trip.end, to) > MAX_OUT) return err("Ten dzień jest za daleko od dat podróży.");
        const by = App.dayDiff(from, to), map = new Map(mine.map(i => [i.id, App.addDays(i.date, by)]));
        const swap = !$("#zm-swap-l").hidden && $("#zm-swap").checked;
        if (swap) items.filter(i => i.date === to).forEach(i => map.set(i.id, from));
        dlg.querySelectorAll("button").forEach(x => { x.disabled = true; });
        const recs = await moveItems(tripId, map), tr = await extend(tripId, [...map.values()]);
        return done((swap ? `Zamieniono dni: ${App.fmtDay(from)} i ${App.fmtDay(to)}` : `Przeniesiono ${pts(mine.length)}`) + (tr ? " · daty podróży poszerzone" : ""), recs, tr);
      }
      if (a === "ideas") {
        dlg.querySelectorAll("button").forEach(x => { x.disabled = true; });
        return done(`Odpięto od dni: ${pts(mine.length)}`, await moveItems(tripId, new Map(mine.map(i => [i.id, ""]))));
      }
      if (a === "del" && confirm(`Usunąć z planu ${pts(mine.length)}?`)) done(`Usunięto ${pts(mine.length)}`, await removeItems(tripId, mine));
    });
    dlg.showModal();
  }

  /* ================= PO ZMIANIE DAT PODRÓŻY ================= */
  const shiftAt = (at, n) => at ? App.addDays(at.slice(0, 10), n) + at.slice(10) : at;
  async function afterDates(old, rec) {
    if (old.start === rec.start && old.end === rec.end) return;
    const by = App.dayDiff(old.start, rec.start);
    const items = (await DB.byIndex("planItems", "tripId", rec.id)).filter(i => i.date);
    const segs = (await DB.byIndex("segments", "tripId", rec.id)).filter(s => s.depart);
    const isOut = d => d < rec.start || d > rec.end;
    const out = items.filter(i => isOut(i.date));
    const canShift = by !== 0 && (items.length || segs.length);
    if (!canShift && !out.length) return;
    const n = Math.abs(by), dir = by > 0 ? "później" : "wcześniej";
    const dlg = sheet("Daty zmienione – co z planem?", `
      ${canShift && items.length && segs.length ? `<label class="zm-check"><input type="checkbox" id="zm-segs"> <span>Przesuń też loty, przejazdy i noclegi (${segs.length}) – tylko jeśli zmieniły się rezerwacje</span></label>` : ""}
      <div class="list tm-list">
        ${canShift ? act("shift", "plan", items.length ? `Przesuń plan o ${daysTxt(n)} ${dir}` : `Przesuń loty, przejazdy i noclegi o ${daysTxt(n)} ${dir}`, items.length ? "ten sam układ dni; co się nie zmieści, trafi do Pomysłów" : "jeśli zmieniły się rezerwacje") : ""}
        ${out.length ? act("out", "sparkle", "Odepnij punkty spoza nowych dat", `do Pomysłów: ${pts(out.length)}`) : ""}
        ${act("keep", "check", "Zostaw plan bez zmian", "wszystko zostaje w swoich dniach")}
      </div>`);
    await new Promise(ok => {
      let busy = false;
      const end = () => { dlg.close(); dlg.remove(); removeEventListener("hashchange", end); ok(); };
      addEventListener("hashchange", end, { once: true });
      dlg.addEventListener("cancel", e => { e.preventDefault(); if (!busy) end(); });
      dlg.addEventListener("click", async e => {
        if (busy) return;
        if (e.target.closest("[data-close]")) return end();
        const b = e.target.closest("[data-act]");
        if (!b) return;
        busy = true;
        if (b.dataset.act === "out") last = { tripId: rec.id, text: `Odpięto od dni: ${pts(out.length)}`, recs: await moveItems(rec.id, new Map(out.map(i => [i.id, ""]))) };
        if (b.dataset.act === "shift") {
          const map = new Map(items.map(i => { const d = App.addDays(i.date, by); return [i.id, isOut(d) ? "" : d]; }));
          const free = [...map.values()].filter(d => !d).length;
          const recs = await moveItems(rec.id, map);
          const box = dlg.querySelector("#zm-segs");
          if (!items.length || (box && box.checked)) for (const s of segs)
            recs.push({ store: "segments", old: s, mark: (await DB.put("segments", { ...s, depart: shiftAt(s.depart, by), arrive: shiftAt(s.arrive, by) })).updated });
          last = { tripId: rec.id, text: `Plan przesunięty o ${daysTxt(n)} ${dir}${free ? ` · do Pomysłów: ${pts(free)}` : ""}`, recs };
        }
        end();
      });
      dlg.showModal();
    });
  }

  App.Replan = { open, afterDates, bar, bindBar };
})();
