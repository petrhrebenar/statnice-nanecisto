// Státnice nanečisto – statická aplikace (hash routing, data v data/*.json)
const OBORY = [
  { id: "trest", nazev: "Trestní právo" },
  { id: "sprava", nazev: "Správní právo" },
  { id: "obcan", nazev: "Občanské právo" },
  { id: "obchod", nazev: "Obchodní právo" },
  { id: "ustavko", nazev: "Ústavní právo" },
];
const $ = (s) => document.querySelector(s);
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
}

async function exam(id, datum) {
  const d = await getJSON(`data/${id}/${datum}.json`);
  const key = `exam:${id}:${datum}`;
  const saved = JSON.parse(localStorage.getItem(key + ":ans") || "{}");
  const done = localStorage.getItem(key + ":done") === "1";
  crumb(`${oborName(id)} · ${fmtDate(datum)}${d.nazev ? " · " + d.nazev : ""}`);

  app.innerHTML = `<h1>${esc(d.nazev || "Termín " + fmtDate(datum))}</h1>
    <p class="muted">${d.typ} · ${fmtDate(datum)} · ${d.limit_min} minut${d.uspesnost != null ? ` · úspěšnost termínu ${d.uspesnost} %` : ""}</p>
    <section class="block">${md(d.zadani)}</section>
    <form id="ex">${d.otazky.map((q) => qHTML(q, saved[q.c], done)).join("")}
    <div class="row">${done
      ? `<span class="score" id="score"></span><button type="button" class="ghost" id="reset">Zkusit znovu</button>`
      : `<button>Odevzdat</button>`}</div></form>`;

  const form = $("#ex");
  form.oninput = () => {
    const a = {};
    d.otazky.forEach((q) => {
      if (q.typ === "abcd") { const v = form.querySelector(`input[name=q${q.c}]:checked`); if (v) a[q.c] = v.value; }
      else a[q.c] = form.querySelector(`textarea[name=q${q.c}]`).value;
    });
    localStorage.setItem(key + ":ans", JSON.stringify(a));
  };
  const submit = () => { gc(`odevzdano/${id}/${datum}`, true); form.oninput(); localStorage.setItem(key + ":done", "1"); stopTimer(); exam(id, datum); scrollTo(0, 0); };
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
    $("#reset").onclick = () => { ["ans", "done", "end"].forEach((k) => localStorage.removeItem(key + ":" + k)); exam(id, datum); scrollTo(0, 0); };
  } else {
    startTimer(key, d.limit_min, () => { alertEnd(); });
  }
}
function alertEnd() { const t = $("#timer"); t.textContent = "Čas vypršel"; }

function qHTML(q, ans, done) {
  const uvod = q.uvod ? `<div class="uvod">${md(q.uvod)}</div>` : "";
  let body = "";
  if (q.typ === "abcd") {
    body = Object.entries(q.moznosti).map(([k, v]) => {
      let cls = "";
      if (done) cls = k === q.spravne ? "ok" : k === ans ? "bad" : "";
      return `<label class="opt ${cls}"><input type="radio" name="q${q.c}" value="${k}" ${ans === k ? "checked" : ""} ${done ? "disabled" : ""}>
        <span><b>${k})</b> ${mdInline(v)}</span></label>`;
    }).join("");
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

async function drill(id) {
  stopTimer(); crumb(`${oborName(id)} · trénink ABCD`);
  const terms = INDEX.terminy[id] || [];
  const all = (await Promise.all(terms.map((t) => getJSON(`data/${id}/${t.datum}.json`))))
    .flatMap((d) => d.otazky.filter((q) => q.typ === "abcd" && q.spravne).map((q) => ({ ...q, src: d })));
  for (let i = all.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [all[i], all[j]] = [all[j], all[i]]; }
  let i = 0, ok = 0, answered = 0;
  const show = () => {
    if (i >= all.length) {
      app.innerHTML = `<h1>Hotovo</h1><p class="score">${ok} / ${answered} správně</p>
        <div class="row"><button id="again">Znovu</button><a class="btn" href="#/${id}">Zpět</a></div>`;
      $("#again").onclick = () => drill(id); return;
    }
    const q = all[i];
    app.innerHTML = `<p class="muted">Otázka ${i + 1} / ${all.length} · správně ${ok} / ${answered}
      · ${fmtDate(q.src.datum)}${q.src.nazev ? " – " + esc(q.src.nazev) : ""}</p>
      <section class="block q"><h3>${mdInline(q.text)}</h3>
      ${Object.entries(q.moznosti).map(([k, v]) => `<label class="opt" data-k="${k}"><input type="radio" name="o" value="${k}"><span><b>${k})</b> ${mdInline(v)}</span></label>`).join("")}
      <div id="fb"></div></section>
      <div class="row"><button id="next" disabled>Další</button><a class="btn ghost" href="#/${id}">Ukončit</a></div>`;
    app.querySelectorAll("input[name=o]").forEach((inp) => inp.onchange = () => {
      answered++; if (inp.value === q.spravne) ok++;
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
  if (!all.length) { app.innerHTML = `<p>Pro tento obor zatím nejsou ABCD otázky.</p>`; return; }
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
