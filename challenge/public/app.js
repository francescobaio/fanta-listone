/* Can you beat Claude? The page, in Italian: pick up to three transfers on a real squad, vote, then see Claude's. */
(function () {
  "use strict";

  const STRINGS = {
    it: {
      eyebrow: "fanta-listone · Serie A 2026/27",
      lead: "Una rosa vera di una lega a listone, tre cambi a disposizione. I cambi di Claude sono già fissati e nascosti: fai i tuoi e scopri chi fa più punti.",
      how_title: "Come funziona",
      how_1: "Tocca un giocatore della rosa e scegli chi comprare al suo posto, nello stesso ruolo. Si compra e si vende alla quotazione attuale.",
      how_2: "Fino a 3 cambi. I crediti alla fine non possono essere negativi. Puoi anche non cambiare nessuno.",
      how_3: "Dopo la giornata vince la rosa che, con i voti veri, avrebbe schierato la formazione migliore. Claude gioca con le stesse regole.",
      squad_title: "La rosa",
      squad_hint: "Tocca un giocatore per venderlo. Toccalo di nuovo per annullare.",
      moves_title: "I tuoi cambi",
      moves_empty: "Nessun cambio: va bene anche così.",
      vote_title: "Vota",
      nick_label: "Il tuo nickname (comparirà in classifica)",
      vote_button: "Invia i miei cambi",
      bar_vote: "Vota",
      credits: "Crediti {n}",
      moves_count: "Cambi {n}/{max}",
      footer_made: "Fatto con fanta-listone, una skill per Claude. Codice aperto su GitHub.",
      footer_source: "Prezzi e lista giocatori: {source}.",
      footer_disclaimer: "Progetto indipendente, non affiliato a Fantacalcio, Leghe Fantacalcio o Lega Serie A.",
      status_open: "Voto aperto",
      status_closes: "Chiude {when}, al primo fischio della {md}ª giornata. Voti finora: {votes}.",
      status_soon: "Il voto apre alla chiusura del mercato, {when}.",
      status_closed: "Voto chiuso per la {md}ª giornata.",
      status_closed_sub: "Voti: {votes}. Classifica dopo i voti ufficiali.",
      status_no_db: "Puoi provare i cambi, ma il voto non è ancora attivo.",
      sell_title: "Vendi {name} ({price}): chi compri?",
      search: "Cerca un {role}…",
      sheet_hint: "Vendendolo hai {n} crediti da spendere.",
      short_by: "mancano {n}",
      max_reached: "Hai già fatto {max} cambi: annullane uno per cambiare ancora.",
      no_players: "Nessun giocatore trovato.",
      role_P: "Portieri", role_D: "Difensori", role_C: "Centrocampisti", role_A: "Attaccanti",
      role_one_P: "portiere", role_one_D: "difensore", role_one_C: "centrocampista", role_one_A: "attaccante",
      status_injured: "infortunato", status_left_serie_a: "fuori dalla Serie A", status_suspended: "squalificato",
      status_doubtful: "in dubbio",
      undo: "annulla",
      sending: "Invio…",
      err_nick: "Il nickname deve avere da 2 a 20 caratteri: lettere, numeri, spazi, punti o trattini.",
      err_nick_taken: "Questo nickname è già stato usato: scegline un altro.",
      err_closed: "Il voto è chiuso.",
      err_too_many: "Troppi voti da questa connessione.",
      err_transfers: "I cambi non sono validi: {details}",
      err_database: "Il voto non è disponibile in questo momento. Riprova tra poco.",
      err_network: "Connessione assente. Riprova.",
      voted: "Voto registrato. Ecco i cambi di Claude.",
      already: "Hai già votato per questa giornata.",
      reveal_title: "Tu contro Claude",
      you: "Tu",
      claude: "Claude",
      manager: "Il manager della squadra",
      manager_pending: "Non ha ancora scelto.",
      no_moves: "Nessun cambio.",
      final_credits: "Crediti finali: {n}",
      popular_title: "I cambi più votati",
      popular_count: "{n} su {total}",
      commit: "Cambi di Claude fissati il {when}. Impronta SHA-256: {hash}",
      results_title: "Classifica",
      results_points: "Punti",
      results_rank: "#",
      results_who: "Chi",
      results_note: "Punti della formazione migliore che la rosa dopo i cambi poteva schierare, con i voti ufficiali.",
    },
  };

  const ROLES = ["P", "D", "C", "A"];
  const S = STRINGS.it;
  const Rules = window.ChallengeRules;

  const state = { data: null, moves: [], server: null, voted: null, selling: null };

  function t(name, vars) {
    return (S[name] || name).replace(/\{(\w+)\}/g, (_, k) => (vars && k in vars ? String(vars[k]) : ""));
  }

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === false || v == null) continue;
      if (k === "class") node.className = v;
      else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? "" : v);
    }
    for (const child of children.flat()) {
      if (child == null || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  function signed(n) {
    return n > 0 ? `+${n}` : String(n);
  }

  function when(iso) {
    return new Date(iso).toLocaleString("it-IT", {
      weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
    });
  }

  function voterId() {
    let id = localStorage.getItem("fanta-listone-voter");
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem("fanta-listone-voter", id);
    }
    return id;
  }

  function check(moves) {
    return Rules.validate(state.data, moves);
  }

  /* ---------- rendering ---------- */

  function renderStatic() {
    document.querySelectorAll("[data-i18n]").forEach((node) => { node.textContent = t(node.dataset.i18n); });
    document.getElementById("footer-source").textContent = t("footer_source", { source: state.data.source });
    document.getElementById("sheet-search").placeholder = "";
  }

  function renderStatus() {
    const box = document.getElementById("status");
    const s = state.server;
    const md = state.data.matchday;
    box.replaceChildren();
    const opens = state.data.voting_opens ? new Date(state.data.voting_opens) : null;
    if (!s || s.error === "database") {
      box.append(el("span", { class: "dot" }), t("status_no_db"));
    } else if (s.open) {
      box.append(el("span", { class: "dot open" }), t("status_open"),
        el("span", { class: "sub" }, t("status_closes", { when: when(state.data.voting_closes), md, votes: s.votes })));
    } else if (!s.closed && opens) {
      box.append(el("span", { class: "dot" }), t("status_soon", { when: when(opens) }));
    } else {
      box.append(el("span", { class: "dot" }), t("status_closed", { md }),
        el("span", { class: "sub" }, t("status_closed_sub", { votes: s.votes })));
    }
    const canVote = Boolean(s && s.open && !state.voted);
    document.getElementById("vote-button").disabled = !canVote;
    document.getElementById("vote-card").hidden = Boolean(state.voted);
  }

  function playerRow(p, extra) {
    const status = p.status ? el("span", { class: "tag out" }, t(`status_${p.status}`)) : null;
    return [
      el("span", { class: `role ${p.role}` }, p.role),
      el("span", {}, el("span", { class: "name" }, p.name, status), el("br"),
        el("span", { class: "meta" }, p.club), extra || null),
      el("span", { class: "price" }, p.price),
    ];
  }

  function renderSquad() {
    const box = document.getElementById("squad");
    box.replaceChildren();
    const locked = Boolean(state.voted);
    for (const role of ROLES) {
      const group = el("div", { class: "role-group" }, el("p", { class: "role-title" }, t(`role_${role}`)));
      for (const p of state.data.squad.players.filter((x) => x.role === role)) {
        const move = state.moves.find((m) => Rules.key(m.out) === Rules.key(p.name));
        const incoming = move && state.data.pool.find((x) => Rules.key(x.name) === Rules.key(move.in));
        const extra = incoming ? el("span", { class: "swap" }, ` → ${incoming.name} (${incoming.price})`) : null;
        group.append(el("button", {
          type: "button", class: `player${move ? " sold" : ""}`, disabled: locked,
          onclick: () => (move ? undo(p.name) : openSheet(p)),
        }, playerRow(p, extra)));
      }
      box.append(group);
    }
  }

  function renderMoves() {
    const list = document.getElementById("moves");
    list.replaceChildren();
    const result = check(state.moves);
    for (const step of result.steps) {
      list.append(el("li", { class: "move" },
        el("span", {}, `${step.out.name} → `, el("strong", {}, step.in.name), ` (${step.in.club})`),
        el("span", {},
          el("span", { class: `balance ${step.balance >= 0 ? "plus" : "minus"}` }, signed(step.balance)), " ",
          state.voted ? null : el("button", { type: "button", class: "link-button", onclick: () => undo(step.out.name) }, t("undo")))));
    }
    document.getElementById("moves-empty").hidden = state.moves.length > 0;
    const pill = document.getElementById("credits-pill");
    pill.textContent = t("credits", { n: result.credits });
    pill.classList.toggle("short", result.credits < 0);
    document.getElementById("bar-credits").textContent = t("credits", { n: result.credits });
    document.getElementById("bar-moves").textContent = t("moves_count", { n: state.moves.length, max: state.data.max_transfers });
  }

  function renderAll() {
    renderStatus();
    renderSquad();
    renderMoves();
    renderReveal();
  }

  /* ---------- transfers ---------- */

  function undo(name) {
    state.moves = state.moves.filter((m) => Rules.key(m.out) !== Rules.key(name));
    renderAll();
  }

  function openSheet(player) {
    if (state.moves.length >= state.data.max_transfers) {
      showMessage(t("max_reached", { max: state.data.max_transfers }), true);
      document.getElementById("form-msg").scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    state.selling = player;
    const sheet = document.getElementById("sheet");
    document.getElementById("sheet-title").textContent = t("sell_title", { name: player.name, price: player.price });
    const search = document.getElementById("sheet-search");
    search.value = "";
    search.placeholder = t("search", { role: t(`role_one_${player.role}`) });
    sheet.hidden = false;
    document.body.style.overflow = "hidden";
    renderPicks();
    search.focus({ preventScroll: true });
  }

  function closeSheet() {
    document.getElementById("sheet").hidden = true;
    document.body.style.overflow = "";
    state.selling = null;
  }

  function renderPicks() {
    const player = state.selling;
    const query = Rules.key(document.getElementById("sheet-search").value);
    const bought = new Set(state.moves.map((m) => Rules.key(m.in)));
    const before = check(state.moves).credits;
    document.getElementById("sheet-hint").textContent = t("sheet_hint", { n: before + player.price });
    const list = document.getElementById("sheet-list");
    list.replaceChildren();
    const candidates = state.data.pool.filter((p) => p.role === player.role && !bought.has(Rules.key(p.name)) &&
      (!query || Rules.key(p.name).includes(query) || Rules.key(p.club).includes(query)));
    for (const p of candidates) {
      const after = before + player.price - p.price;
      const extra = el("span", { class: `swap ${player.price - p.price < 0 ? "minus" : "plus"}` },
        ` ${signed(player.price - p.price)}`, after < 0 ? ` · ${t("short_by", { n: -after })}` : "");
      list.append(el("li", {}, el("button", {
        type: "button", class: "player", disabled: after < 0,
        onclick: () => {
          state.moves.push({ out: player.name, in: p.name });
          closeSheet();
          renderAll();
        },
      }, playerRow(p, extra))));
    }
    if (!candidates.length) list.append(el("li", { class: "hint" }, t("no_players")));
  }

  /* ---------- voting ---------- */

  function showMessage(text, isError) {
    const msg = document.getElementById("form-msg");
    msg.textContent = text;
    msg.classList.toggle("error", Boolean(isError));
  }

  async function submit(event) {
    event.preventDefault();
    const nick = document.getElementById("nick").value.trim();
    const button = document.getElementById("vote-button");
    button.disabled = true;
    showMessage(t("sending"));
    try {
      const response = await fetch("/api/vote", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ voter: voterId(), nick, transfers: state.moves }),
      });
      const body = await response.json().catch(() => ({}));
      if (response.ok || body.error === "already_voted") {
        state.voted = body.mine;
        state.moves = body.mine.transfers.slice();
        state.server = Object.assign({}, state.server, { reveal: body.reveal, votes: body.reveal.popular.votes });
        showMessage(t(response.ok ? "voted" : "already"));
        renderAll();
        document.getElementById("reveal").scrollIntoView({ behavior: "smooth" });
        return;
      }
      const details = (body.details || []).join(" ");
      showMessage(t(S[`err_${body.error}`] ? `err_${body.error}` : "err_database", { details }), true);
    } catch (err) {
      showMessage(t("err_network"), true);
    }
    button.disabled = false;
  }

  function side(title, cls, plan, withWhy) {
    const box = el("div", { class: `side ${cls}` }, el("h3", {}, title));
    if (!plan) return box.append(el("p", { class: "hint" }, t("manager_pending"))), box;
    const transfers = plan.transfers || [];
    if (!transfers.length) box.append(el("p", {}, t("no_moves")));
    else box.append(el("ul", {}, transfers.map((m) => el("li", {}, `${m.out} → `, el("strong", {}, m.in),
      withWhy && m.why ? el("span", { class: "why" }, m.why) : null))));
    const credits = check(transfers.map((m) => ({ out: m.out, in: m.in }))).credits;
    box.append(el("p", { class: "hint" }, t("final_credits", { n: credits })));
    return box;
  }

  function renderReveal() {
    const box = document.getElementById("reveal");
    const reveal = state.server && state.server.reveal;
    box.hidden = !reveal;
    if (!reveal) return;
    const pop = reveal.popular;
    box.replaceChildren(
      el("h2", {}, t("reveal_title")),
      el("div", { class: "versus" },
        state.voted ? side(t("you"), "you", { transfers: state.voted.transfers }) : null,
        side(t("claude"), "claude", reveal.claude, true),
        side(t("manager"), "manager", reveal.manager)),
      el("h2", { class: "spaced" }, t("popular_title")),
      el("ol", { class: "how" }, pop.transfers.map((m) => el("li", {}, `${m.out} → `, el("strong", {}, m.in), " · ",
        t("popular_count", { n: m.votes, total: pop.votes })))),
      el("p", { class: "commit" }, t("commit", {
        when: when(state.data.claude_picks_published_at), hash: state.data.claude_picks_sha256,
      })));
  }

  async function renderResults() {
    try {
      const response = await fetch("data/results.json", { cache: "no-store" });
      if (!response.ok) return;
      const results = await response.json();
      const last = (results.matchdays || []).slice(-1)[0];
      if (!last) return;
      const box = document.getElementById("results");
      const rows = last.ranking.map((r) => el("tr", { class: r.who === "Claude" ? "claude" : "" },
        el("td", {}, r.rank), el("td", {}, r.who), el("td", { class: "num" }, r.points)));
      box.replaceChildren(
        el("h2", {}, `${t("results_title")} · ${last.matchday}`),
        el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, t("results_rank")), el("th", {}, t("results_who")),
          el("th", { class: "num" }, t("results_points")))), el("tbody", {}, rows)),
        el("p", { class: "hint" }, t("results_note")));
      box.hidden = false;
    } catch (err) {
      /* no results yet */
    }
  }

  async function loadServer() {
    try {
      const response = await fetch(`/api/state?voter=${encodeURIComponent(voterId())}`, { cache: "no-store" });
      state.server = await response.json();
      if (state.server.mine) {
        state.voted = state.server.mine;
        state.moves = state.voted.transfers.slice();
      }
    } catch (err) {
      state.server = null;
    }
  }

  async function start() {
    state.data = await (await fetch("data/challenge.json", { cache: "no-store" })).json();
    renderStatic();
    renderAll();
    await loadServer();
    renderAll();
    renderResults();
    document.getElementById("vote-form").addEventListener("submit", submit);
    document.getElementById("sheet-search").addEventListener("input", renderPicks);
    document.querySelectorAll("[data-close]").forEach((node) => node.addEventListener("click", closeSheet));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && state.selling) closeSheet(); });
  }

  start();
})();
