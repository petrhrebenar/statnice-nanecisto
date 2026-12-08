// Státnice nanečisto – statická aplikace (hash routing, data v data/*.json)
const OBORY = [
  { id: "trest", nazev: "Trestní právo" },
  { id: "sprava", nazev: "Správní právo" },
  { id: "obcan", nazev: "Občanské právo" },
  { id: "obchod", nazev: "Obchodní právo" },
  { id: "ustavko", nazev: "Ústavní právo" },
];
const $ = (s) => document.querySelector(s);
const COFFEE_URL = "https://buymeacoffee.com/petrhrebenar";

// výzva na kafe: jen pro „heavy users“ – po 2 poctivě udělaných státnicích, při kliku na „Další státnice“, pak nejvýš jednou za 3 dny
function coffeeThen(next) {
  const done = +localStorage.getItem("coffee:exams") || 0;
  const last = +localStorage.getItem("coffee:last") || 0;
  if (done < 2 || Date.now() - last < 3 * 864e5) return next();
  localStorage.setItem("coffee:last", Date.now());
  $("#coffeeLink").href = COFFEE_URL;
  $("#coffeeLink").onclick = () => gc("kafe-klik", true);
  $("#coffee").addEventListener("close", next, { once: true });
  $("#coffee").showModal();
}
const app = $("#app");
let INDEX = null, timerId = null;
const cache = {};

const md = (s) => (s ? marked.parse(s) : "");
const mdInline = (s) => (s ? marked.parseInline(s) : "");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fmtDate = (d) => {
  let m;
  if ((m = d.match(/^(\d{4})-(\d{2})-(\d{2})$/))) return `${+m[3]}. ${+m[2]}. ${m[1]}`;
  if ((m = d.match(/^(\d{4})-(\d{2})-cvicna$/))) return `cvičná (${+m[2]}/${m[1]})`;
  if ((m = d.match(/^vzor-(\d+)$/))) return `Vzor č. ${m[1]}`;
  return d;
};
const oborName = (id) => OBORY.find((o) => o.id === id)?.nazev ?? id;

async function getJSON(url) {
  if (!cache[url]) cache[url] = fetch(url).then((r) => { if (!r.ok) throw new Error(url); return r.json(); });
  return cache[url];
}
function crumb(t) { $("#crumb").textContent = t || ""; }

// ---------- časovač ----------
function stopTimer() { clearInterval(timerId); timerId = null; $("#timer").hidden = true; }
function startTimer(key, minutes, onEnd) {
  stopTimer();
  let end = +localStorage.getItem(key + ":end");
  if (!end) { end = Date.now() + minutes * 60000; localStorage.setItem(key + ":end", end); }
  const el = $("#timer"); el.hidden = false;
  const tick = () => {
    const left = Math.round((end - Date.now()) / 1000);
    const a = Math.abs(left), h = Math.floor(a / 3600), m = Math.floor((a % 3600) / 60), s = a % 60;
    el.textContent = (left < 0 ? "−" : "") + `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    el.className = left < 0 ? "over" : left < 600 ? "low" : "";
    if (left <= 0 && onEnd && !el.dataset.ended) { el.dataset.ended = "1"; onEnd(); }
  };
  delete el.dataset.ended; tick(); timerId = setInterval(tick, 1000);
}

// ---------- stránky ----------
function home() {
  stopTimer(); crumb("");
  app.innerHTML = `<h1>Státnice nanečisto</h1>
  <p class="muted">Vyberte obor.</p>
  <div class="grid">${OBORY.map((o) => {
    const n = (INDEX.terminy[o.id] || []).length;
    return `<a class="card ${n ? "" : "off"}" href="#/${o.id}"><b>${o.nazev}</b><small>${n ? n + " termínů" : "připravujeme"}</small></a>`;
  }).join("")}</div>`;
}

function obor(id) {
  stopTimer(); crumb(oborName(id));
  const terms = INDEX.terminy[id] || [];
  app.innerHTML = `<h1>${oborName(id)}</h1>
  <div class="grid">
    <a class="card" href="#" id="pickExam"><b>Zkusit státnici</b><small>celý termín, 120 minut</small></a>
    <a class="card" href="#/${id}/abcd"><b>Trénovat ABCD</b><small>náhodné otázky ze všech termínů</small></a>
  </div>`;
  $("#pickExam").onclick = (e) => {
    e.preventDefault();
    $("#termlist").innerHTML = terms.map((t) => `<li><a href="#/${id}/termin/${t.datum}">
      <b>${fmtDate(t.datum)}</b>${t.nazev ? " – " + esc(t.nazev) : ""}
      <small class="muted">${t.typ}${t.uspesnost != null ? ` · úspěšnost ${t.uspesnost} %` : ""}</small></a></li>`).join("");
    $("#termlist").onclick = () => $("#terms").close();
    $("#terms").showModal();
  };
  if (sessionStorage.getItem("pick")) { sessionStorage.removeItem("pick"); $("#pickExam").click(); }
}

// spisová značka ÚS -> přímý odkaz do NALUS (např. „Pl. ÚS 21/17“ -> sz=Pl-21-17, „I. ÚS 2617/15“ -> sz=1-2617-15)
function nalus(ref) {
  const m = ref && ref.match(/(Pl|IV|III|II|I)\.\s*ÚS\s*(\d+)\/(\d+)/);
  if (!m) return null;
  const senat = { Pl: "Pl", I: "1", II: "2", III: "3", IV: "4" }[m[1]];
  return { sz: `${m[1]}. ÚS ${m[2]}/${m[3]}`, url: `https://nalus.usoud.cz/Search/GetText.aspx?sz=${senat}-${m[2]}-${m[3]}` };
}

async function exam(id, datum) {
  const d = await getJSON(`data/${id}/${datum}.json`);
  const key = `exam:${id}:${datum}`;
  const saved = JSON.parse(localStorage.getItem(key + ":ans") || "{}");
  const done = localStorage.getItem(key + ":done") === "1";
  crumb(`${oborName(id)} · ${fmtDate(datum)}${d.nazev ? " · " + d.nazev : ""}`);

  app.innerHTML = `<h1>${esc(d.nazev || "Termín " + fmtDate(datum))}</h1>
    <p class="muted">${d.typ} · ${fmtDate(datum)} · ${d.limit_min} minut${d.uspesnost != null ? ` · úspěšnost termínu ${d.uspesnost} %` : ""}</p>
    <section class="block">${md(d.zadani)}${(() => {
      const n = id === "ustavko" && nalus(d.nazev);
      return n ? `<div class="row"><a class="btn" href="${n.url}" target="_blank" rel="noopener">Otevřít rozhodnutí ${esc(n.sz)} v NALUS</a>
        <button type="button" class="ghost" id="copysz" data-sz="${esc(n.sz)}">Zkopírovat spisovou značku</button></div>` : "";
    })()}</section>
    <form id="ex">${d.otazky.map((q) => qHTML(q, saved[q.c], done, saved[q.c + "u"])).join("")}
    <div class="row">${done
      ? `<span class="score" id="score"></span><button type="button" id="nextExam">Další státnice</button><button type="button" class="ghost" id="reset">Zkusit znovu</button>`
      : `<button>Odevzdat</button>`}</div></form>`;

  const cp = $("#copysz");
  if (cp) cp.onclick = async () => {
    try { await navigator.clipboard.writeText(cp.dataset.sz); cp.textContent = "Zkopírováno ✓"; }
    catch { cp.textContent = cp.dataset.sz; }
    setTimeout(() => (cp.textContent = "Zkopírovat spisovou značku"), 2000);
  };
  const form = $("#ex");
  form.oninput = () => {
    const a = {};
    d.otazky.forEach((q) => {
      if (q.typ === "abcd") {
        const v = form.querySelector(`input[name=q${q.c}]:checked`); if (v) a[q.c] = v.value;
        const u = form.querySelector(`input[name=u${q.c}]`); if (u) a[q.c + "u"] = u.value;
      }
      else a[q.c] = form.querySelector(`textarea[name=q${q.c}]`).value;
    });
    localStorage.setItem(key + ":ans", JSON.stringify(a));
  };
  const submit = () => { gc(`odevzdano/${id}/${datum}`, true); form.oninput(); localStorage.setItem(key + ":done", "1"); stopTimer(); exam(id, datum); scrollTo(0, 0);
    // do „poctivě udělaných“ státnic se počítá jen ta, kde je zodpovězena aspoň polovina otázek
    const a = JSON.parse(localStorage.getItem(key + ":ans") || "{}");
    const filled = d.otazky.filter((q) => q.typ === "abcd" ? a[q.c] : (a[q.c] || "").trim().length >= 30).length;
    if (filled >= d.otazky.length / 2)
      localStorage.setItem("coffee:exams", (+localStorage.getItem("coffee:exams") || 0) + 1); };
  form.onsubmit = (e) => {
    e.preventDefault();
    const b = form.querySelector("button:not([type=button])");
    if (b.dataset.sure) return submit();
    b.dataset.sure = "1"; b.textContent = "Opravdu odevzdat? Klikněte znovu";
  };

  if (done) {
    stopTimer();
    const ab = d.otazky.filter((q) => q.typ === "abcd");
    const ok = ab.filter((q) => saved[q.c] === q.spravne).length;
    if (ab.length) $("#score").textContent = `ABCD: ${ok} / ${ab.length}`;
    $("#nextExam").onclick = () => coffeeThen(() => { sessionStorage.setItem("pick", "1"); location.hash = `#/${id}`; });
    $("#reset").onclick = () => { ["ans", "done", "end"].forEach((k) => localStorage.removeItem(key + ":" + k)); exam(id, datum); scrollTo(0, 0); };
  } else {
    startTimer(key, d.limit_min, () => { alertEnd(); });
  }
}
function alertEnd() { const t = $("#timer"); t.textContent = "Čas vypršel"; }

function qHTML(q, ans, done, prov) {
  const uvod = q.uvod ? `<div class="uvod">${md(q.uvod)}</div>` : "";
  let body = "";
  if (q.typ === "abcd") {
    body = Object.entries(q.moznosti).map(([k, v]) => {
      let cls = "";
      if (done) cls = k === q.spravne ? "ok" : k === ans ? "bad" : "";
      return `<label class="opt ${cls}"><input type="radio" name="q${q.c}" value="${k}" ${ans === k ? "checked" : ""} ${done ? "disabled" : ""}>
        <span><b>${k})</b> ${mdInline(v)}</span></label>`;
    }).join("");
    if (done && !q.spravne)
      body += `<div class="mine"><div class="lbl">Pozor</div>Správná odpověď není ve vzorovém řešení uvedena.</div>`;
    if (q.ustanoveni && !done)
      body += `<input class="prov" name="u${q.c}" value="${esc(prov || "")}" placeholder="Zákonné ustanovení, o které opíráte odpověď (např. § 47 z. o. k.)">`;
    if (q.ustanoveni && done)
      body += `<div class="mine"><div class="lbl">Vaše ustanovení</div>${esc(prov || "—")}</div>`;
    if (done && q.vysvetleni) body += `<div class="solution"><div class="lbl">Vysvětlení</div>${md(q.vysvetleni)}</div>`;
  } else if (done) {
    body = `<div class="mine"><div class="lbl">Vaše odpověď</div>${esc(ans || "—")}</div>
      <div class="solution"><div class="lbl">Vzorové řešení</div>${md(q.reseni)}</div>`;
  } else {
    body = `<textarea name="q${q.c}" placeholder="Vaše odpověď…">${esc(ans || "")}</textarea>`;
  }
  return `${uvod}<section class="block q"><h3>${q.c}. ${mdInline(q.text.split("\n\n")[0])}</h3>
    ${q.text.includes("\n\n") ? md(q.text.split("\n\n").slice(1).join("\n\n")) : ""}${body}</section>`;
}

// ---------- pokrok v tréninku: localStorage + přenosový kód ----------
const qid = (q) => `${q.src.datum}.${q.c}`;
const getDone = (id) => new Set(JSON.parse(localStorage.getItem(`drill:${id}`) || "[]"));
const setDone = (id, set) => localStorage.setItem(`drill:${id}`, JSON.stringify([...set]));
function makeCode() {
  const data = {};
  OBORY.forEach((o) => { const s = getDone(o.id); if (s.size) data[o.id] = [...s]; });
  const json = JSON.stringify(data);
  return "SN1-" + btoa(String.fromCharCode(...new TextEncoder().encode(json))).replace(/=+$/, "");
}
function readCode(code) {
  const b = code.trim().replace(/^SN1-/, "");
  const data = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(b), (c) => c.charCodeAt(0))));
  let n = 0;
  for (const [o, ids] of Object.entries(data)) {
    if (!OBORY.some((x) => x.id === o) || !Array.isArray(ids)) continue;
    const s = getDone(o); ids.forEach((x) => { if (typeof x === "string" && !s.has(x)) { s.add(x); n++; } }); setDone(o, s);
  }
  return n;
}

async function drill(id) {
  stopTimer(); crumb(`${oborName(id)} · trénink ABCD`);
  const terms = INDEX.terminy[id] || [];
  const pool = (await Promise.all(terms.map((t) => getJSON(`data/${id}/${t.datum}.json`))))
    .flatMap((d) => d.otazky.filter((q) => q.typ === "abcd" && q.spravne && q.trenink !== false).map((q) => ({ ...q, src: d })));
  if (!pool.length) { app.innerHTML = `<p>Pro tento obor zatím nejsou ABCD otázky.</p>`; return; }
  const done = getDone(id);
  const mastered = pool.filter((q) => done.has(qid(q))).length;
  app.innerHTML = `<h1>Trénink ABCD</h1>
    <p class="muted">${oborName(id)} · ${pool.length} otázek celkem · zvládnuto ${mastered}</p>
    <section class="block">
      <h3>Kolik otázek chcete?</h3>
      <div class="row" id="counts">${[10, 20, 40].filter((n) => n < pool.length).map((n) => `<button class="ghost" data-n="${n}">${n}</button>`).join("")}
        <button class="ghost" data-n="0">Všechny</button></div>
      <label class="opt" style="margin-top:1rem"><input type="checkbox" id="skip" ${mastered ? "checked" : ""}>
        <span>Vynechat otázky, které už mám zodpovězené správně (${mastered})</span></label>
    </section>
    <section class="block">
      <h3>Pokrok na jiném zařízení</h3>
      <p class="muted">Pokrok se ukládá jen v tomto prohlížeči. Kódem ho přenesete jinam, třeba z počítače do mobilu.</p>
      <div class="row"><button class="ghost" id="exp">Zobrazit můj kód</button>
        <input id="code" placeholder="Vložte kód SN1-…" style="flex:1;min-width:200px;padding:.6rem .9rem;border:1.5px solid #e5e5e5;border-radius:14px;font:inherit">
        <button class="ghost" id="imp">Načíst kód</button></div>
      <p id="codemsg" class="muted"></p>
      <button class="ghost" id="reset" ${mastered ? "" : "hidden"}>Smazat pokrok v tomto oboru</button>
    </section>`;
  $("#exp").onclick = () => { $("#code").value = makeCode(); $("#code").select(); $("#codemsg").textContent = "Kód zkopírujte a uschovejte (obsahuje všechny obory)."; };
  $("#imp").onclick = () => {
    try { const n = readCode($("#code").value); $("#codemsg").textContent = `Načteno, přibylo ${n} zvládnutých otázek.`; setTimeout(() => drill(id), 900); }
    catch { $("#codemsg").textContent = "Kód se nepodařilo přečíst."; }
  };
  $("#reset").onclick = () => { localStorage.removeItem(`drill:${id}`); drill(id); };
  $("#counts").onclick = (e) => {
    const n = +e.target.dataset.n; if (Number.isNaN(n)) return;
    let list = $("#skip").checked ? pool.filter((q) => !done.has(qid(q))) : pool.slice();
    if (!list.length) { $("#codemsg").textContent = "Všechny otázky už máte zvládnuté. Odškrtněte vynechávání nebo smažte pokrok."; return; }
    for (let i = list.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [list[i], list[j]] = [list[j], list[i]]; }
    if (n) list = list.slice(0, n);
    run(id, list);
  };
}

function run(id, all) {
  let i = 0, ok = 0, answered = 0;
  const show = () => {
    if (i >= all.length) {
      app.innerHTML = `<h1>Hotovo</h1><p><span class="score">${ok} / ${answered} správně</span></p>
        <p class="muted">Správně zodpovězené otázky se příště nebudou opakovat (pokud to necháte zapnuté).</p>
        <div class="row"><button id="again">Další kolo</button><a class="btn ghost" href="#/${id}">Zpět</a></div>`;
      $("#again").onclick = () => drill(id);
      return;
    }
    const q = all[i];
    app.innerHTML = `<p class="muted">Otázka ${i + 1} / ${all.length} · správně ${ok} / ${answered}
      · ${fmtDate(q.src.datum)}${q.src.nazev ? " – " + esc(q.src.nazev) : ""}</p>
      <section class="block q"><h3>${mdInline(q.text)}</h3>
      ${Object.entries(q.moznosti).map(([k, v]) => `<label class="opt" data-k="${k}"><input type="radio" name="o" value="${k}"><span><b>${k})</b> ${mdInline(v)}</span></label>`).join("")}
      <div id="fb"></div></section>
      <div class="row"><button id="next" disabled>Další</button><a class="btn ghost" href="#/${id}">Ukončit</a></div>`;
    app.querySelectorAll("input[name=o]").forEach((inp) => inp.onchange = () => {
      answered++;
      const d = getDone(id);
      if (inp.value === q.spravne) { ok++; d.add(qid(q)); } else d.delete(qid(q));
      setDone(id, d);
      if (answered === 1) gc(`trenink-start/${id}`, true);
      app.querySelectorAll(".opt").forEach((l) => {
        l.querySelector("input").disabled = true;
        if (l.dataset.k === q.spravne) l.classList.add("ok"); else if (l.dataset.k === inp.value) l.classList.add("bad");
      });
      if (q.vysvetleni) $("#fb").innerHTML = `<div class="solution"><div class="lbl">Vysvětlení</div>${md(q.vysvetleni)}</div>`;
      $("#next").disabled = false; $("#next").focus();
    });
    $("#next").onclick = () => { i++; show(); scrollTo(0, 0); };
  };
  show();
}

// GoatCounter: hash routing -> počítáme ručně (stránky) + události
function gc(path, event = false) {
  const send = () => window.goatcounter?.count?.({ path, title: document.title, event });
  if (window.goatcounter?.count) send(); else setTimeout(send, 1500);
}

async function route() {
  gc(location.hash.replace(/^#/, "") || "/");
  INDEX ??= await getJSON("data/index.json");
  const p = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  try {
    if (!p.length) return home();
    if (p.length === 1) return obor(p[0]);
    if (p[1] === "abcd") return drill(p[0]);
    if (p[1] === "termin") return exam(p[0], p[2]);
  } catch (e) { app.innerHTML = `<p>Nepodařilo se načíst data (${esc(e.message)}).</p>`; return; }
  home();
}
addEventListener("hashchange", route);
addEventListener("DOMContentLoaded", route);

// datum poslední aktualizace = datum posledního commitu na GitHubu
addEventListener("DOMContentLoaded", () => {
  fetch("https://api.github.com/repos/petrhrebenar/statnice-nanecisto/commits?per_page=1")
    .then((r) => r.json())
    .then((c) => { const d = new Date(c[0].commit.committer.date); $("#updated").textContent = `${d.getDate()}. ${d.getMonth() + 1}. ${d.getFullYear()}`; })
    .catch(() => { $("#updated").textContent = new Date(document.lastModified).toLocaleDateString("cs-CZ"); });
});

// přepínač vzhledu: světlý / tmavý / podle systému (výchozí)
addEventListener("DOMContentLoaded", () => {
  const sel = $("#theme");
  sel.value = localStorage.getItem("theme") || "system";
  sel.onchange = () => {
    const v = sel.value;
    if (v === "system") { localStorage.removeItem("theme"); delete document.documentElement.dataset.theme; }
    else { localStorage.setItem("theme", v); document.documentElement.dataset.theme = v; }
  };
});
