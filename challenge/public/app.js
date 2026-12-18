/* Can you beat Claude? The page, in Italian: pick up to three transfers on a real squad, vote,
 * then see Claude's transfers once the market has closed. */
(function () {
  "use strict";

  const ROLES = ["P", "D", "C", "A"];
  const ROLE_SHORT = { P: "Por", D: "Dif", C: "Cen", A: "Att" };
  const ROLE_ONE = { P: "portiere", D: "difensore", C: "centrocampista", A: "attaccante" };
  const STATUS = { injured: "infortunato", left_serie_a: "fuori dalla A", suspended: "squalificato", doubtful: "in dubbio" };
  const ERRORS = {
    nick: "Il nickname deve avere da 2 a 20 caratteri: lettere, numeri, spazi, punti o trattini.",
    nick_taken: "Questo nickname è già preso: scegline un altro.",
    closed: "Il voto è chiuso.",
    too_many: "Troppi voti da questa connessione.",
    transfers: "I cambi non sono validi.",
    database: "Il voto non è disponibile in questo momento. Riprova tra poco.",
  };
  const Rules = window.ChallengeRules;
  const state = { data: null, moves: [], server: null, voted: null, selling: null, tab: "P" };

  /* ---------- helpers ---------- */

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
  const $ = (id) => document.getElementById(id);
  const signed = (n) => (n > 0 ? `+${n}` : String(n));
  const when = (iso) => new Date(iso).toLocaleString("it-IT",
    { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

  function left(iso) {
    const ms = new Date(iso) - new Date();
    if (ms <= 0) return null;
    const h = Math.floor(ms / 3600000);
    const d = Math.floor(h / 24);
    if (d >= 1) return `${d}g ${h % 24}h`;
    const m = Math.floor((ms % 3600000) / 60000);
    return h ? `${h}h ${m}m` : `${m} minuti`;
  }

  function voterId() {
    let id = localStorage.getItem("fanta-listone-voter");
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem("fanta-listone-voter", id);
    }
    return id;
  }

  const check = (moves) => Rules.validate(state.data, moves);
  const moveOf = (name) => state.moves.find((m) => Rules.key(m.out) === Rules.key(name));
  const poolPlayer = (name) => state.data.pool.find((p) => Rules.key(p.name) === Rules.key(name));
  const revealOpen = () => !state.data.reveal_after || new Date() >= new Date(state.data.reveal_after);

  /* ---------- header and lock ---------- */

  function renderTop() {
    const d = state.data;
    const s = state.server;
    $("subtitle").textContent = `Sfida sui cambi della ${d.matchday}ª giornata di Serie A ⚽`;
    const revealed = Boolean(s && s.reveal);
    $("lock").classList.toggle("open", revealed);
    $("lock-title").textContent = revealed ? "Ecco i cambi di Claude 👇" : `Claude ha già scelto i suoi ${d.max_transfers} cambi 🔒`;
    let sub;
    if (revealed) sub = "Confrontali con i tuoi qui sotto.";
    else if (state.voted) sub = `Hai votato! Si sbloccano alla chiusura del mercato, ${when(d.reveal_after)}.`;
    else sub = "Fai i tuoi e votali: poi scopri i suoi.";
    $("lock-sub").textContent = sub;

    const closesIn = left(d.voting_closes);
    let countdown = "";
    if (!s || s.error) countdown = "Voto non ancora attivo";
    else if (s.open && closesIn) countdown = `⏳ Il voto chiude tra ${closesIn}`;
    else if (s.closed) countdown = "Voto chiuso";
    else if (d.voting_opens) countdown = `Il voto apre ${when(d.voting_opens)}`;
    $("countdown").textContent = countdown;
    $("votes-chip").textContent = s && typeof s.votes === "number" ? `🗳️ ${s.votes} ${s.votes === 1 ? "voto" : "voti"}` : "";
    $("commit").textContent = `Cambi di Claude fissati ${when(d.claude_picks_published_at)}. ` +
      `Impronta SHA-256: ${d.claude_picks_sha256}`;
    $("footer-source").textContent = `Prezzi e giocatori: ${d.source}.`;
  }

  function renderSteps() {
    const nickTyped = $("nick").value.trim().length >= 2;
    const done = [state.moves.length > 0 || Boolean(state.voted), nickTyped || Boolean(state.voted), Boolean(state.voted)];
    const current = done.indexOf(false);
    ["step-1", "step-2", "step-3"].forEach((id, i) => {
      $(id).className = done[i] ? "done" : i === current ? "on" : "";
    });
  }

  /* ---------- squad ---------- */

  function playerRow(p, below) {
    return [
      el("span", { class: `role ${p.role}` }, p.role),
      el("span", {},
        el("span", { class: "name" }, p.name, p.status ? el("span", { class: "tag" }, STATUS[p.status] || p.status) : null),
        el("span", { class: "meta" }, p.club), below || null),
      el("span", { class: "price" }, p.price),
    ];
  }

  function renderTabs() {
    const changes = (r) => state.moves.filter((m) => state.data.squad.players
      .some((p) => p.role === r && Rules.key(p.name) === Rules.key(m.out))).length;
    $("tabs").replaceChildren(...ROLES.map((r) => el("button", {
      type: "button", class: "tab", role: "tab", "aria-selected": String(state.tab === r),
      onclick: () => { state.tab = r; renderTabs(); renderSquad(); },
    }, el("span", { class: `role ${r}` }, r), ROLE_SHORT[r],
    changes(r) ? el("span", { class: "badge" }, changes(r)) : null)));
  }

  function renderSquad() {
    const locked = Boolean(state.voted);
    $("squad").replaceChildren(...state.data.squad.players.filter((p) => p.role === state.tab).map((p) => {
      const move = moveOf(p.name);
      const incoming = move && poolPlayer(move.in);
      const below = incoming ? el("span", { class: "swap plus" }, `↳ ${incoming.name} (${incoming.club}, ${incoming.price})`) : null;
      return el("button", {
        type: "button", class: `player${move ? " sold" : ""}`, disabled: locked,
        "aria-label": move ? `Annulla il cambio di ${p.name}` : `Vendi ${p.name}`,
        onclick: () => (move ? undo(p.name) : openSheet(p)),
      }, playerRow(p, below));
    }));
  }

  function renderMoves() {
    const result = check(state.moves);
    $("moves").replaceChildren(...result.steps.map((step) => el("li", { class: "move" },
      el("span", { class: "who" }, el("s", {}, step.out.name), " → ", el("strong", {}, step.in.name), ` (${step.in.club})`),
      el("span", {},
        el("span", { class: `balance ${step.balance >= 0 ? "plus" : "minus"}` }, signed(step.balance)),
        state.voted ? null : el("button", {
          type: "button", class: "undo", "aria-label": `Annulla ${step.out.name}`, onclick: () => undo(step.out.name),
        }, "✕")))));
    $("moves-empty").hidden = state.moves.length > 0;
    const credits = $("bar-credits");
    credits.textContent = result.credits;
    credits.classList.toggle("short", result.credits < 0);
    $("bar-dots").replaceChildren(...Array.from({ length: state.data.max_transfers },
      (_, i) => el("i", { class: i < state.moves.length ? "on" : "" })));
  }

  function renderVote() {
    const s = state.server;
    $("vote-card").hidden = Boolean(state.voted);
    $("vote-button").disabled = !(s && s.open) || Boolean(state.voted);
    const cta = $("bar-cta");
    cta.textContent = state.voted ? (s && s.reveal ? "Claude ›" : "Votato ✓") : "Vota ›";
    cta.setAttribute("href", state.voted ? (s && s.reveal ? "#reveal" : "#party") : "#vote-card");
    $("party").hidden = !state.voted;
    if (state.voted) {
      $("party-text").textContent = revealOpen()
        ? "Scorri giù: ecco i tuoi cambi contro quelli di Claude."
        : `I cambi di Claude si sbloccano alla chiusura del mercato, ${when(state.data.reveal_after)}. ` +
          "Torna qui a vedere chi ha scelto meglio!";
    }
  }

  function renderAll() {
    renderTop();
    renderSteps();
    renderTabs();
    renderSquad();
    renderMoves();
    renderVote();
    renderReveal();
  }

  /* ---------- picking a replacement ---------- */

  function undo(name) {
    state.moves = state.moves.filter((m) => Rules.key(m.out) !== Rules.key(name));
    renderAll();
  }

  function openSheet(player) {
    if (state.moves.length >= state.data.max_transfers) {
      showMessage(`Hai già fatto ${state.data.max_transfers} cambi: annullane uno per cambiare ancora.`, true);
      $("vote-card").scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    state.selling = player;
    const budget = check(state.moves).credits + player.price;
    $("sheet-kicker").textContent = `Vendi ${player.name} (${player.price}) · hai ${budget} crediti`;
    $("sheet-title").textContent = "Chi compri al suo posto?";
    const search = $("sheet-search");
    search.value = "";
    search.placeholder = `🔎 Cerca un ${ROLE_ONE[player.role]} o una squadra`;
    $("sheet").hidden = false;
    document.body.style.overflow = "hidden";
    renderPicks();
  }

  function closeSheet() {
    $("sheet").hidden = true;
    document.body.style.overflow = "";
    state.selling = null;
  }

  function renderPicks() {
    const player = state.selling;
    const query = Rules.key($("sheet-search").value);
    const bought = new Set(state.moves.map((m) => Rules.key(m.in)));
    const budget = check(state.moves).credits + player.price;
    const candidates = state.data.pool.filter((p) => p.role === player.role && !bought.has(Rules.key(p.name)) &&
      (!query || Rules.key(p.name).includes(query) || Rules.key(p.club).includes(query)));
    const row = (p) => {
      const balance = player.price - p.price;
      const after = budget - p.price;
      const below = el("span", { class: `swap ${balance < 0 ? "minus" : "plus"}` },
        `${signed(balance)} crediti`, after < 0 ? ` · ne mancano ${-after}` : "");
      return el("li", {}, el("button", {
        type: "button", class: "player", disabled: after < 0,
        onclick: () => {
          state.moves.push({ out: player.name, in: p.name });
          closeSheet();
          renderAll();
          $("moves-card").scrollIntoView({ behavior: "smooth", block: "nearest" });
        },
      }, playerRow(p, below)));
    };
    const affordable = candidates.filter((p) => p.price <= budget);
    const tooDear = candidates.filter((p) => p.price > budget);
    const list = $("sheet-list");
    list.replaceChildren(...affordable.map(row));
    if (tooDear.length) list.append(el("li", { class: "section" }, "Troppo cari per ora"), ...tooDear.map(row));
    if (!candidates.length) list.append(el("li", { class: "empty" }, "Nessun giocatore trovato."));
  }

  /* ---------- voting ---------- */

  function showMessage(text, isError) {
    const msg = $("form-msg");
    msg.textContent = text;
    msg.classList.toggle("error", Boolean(isError));
  }

  async function submit(event) {
    event.preventDefault();
    const button = $("vote-button");
    button.disabled = true;
    showMessage("Invio…");
    try {
      const response = await fetch("/api/vote", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ voter: voterId(), nick: $("nick").value.trim(), transfers: state.moves }),
      });
      const body = await response.json().catch(() => ({}));
      if (response.ok || body.error === "already_voted") {
        state.voted = body.mine;
        state.moves = body.mine.transfers.slice();
        state.server = Object.assign({}, state.server, { reveal: body.reveal, votes: body.votes });
        showMessage("");
        renderAll();
        $("party").scrollIntoView({ behavior: "smooth", block: "start" });
        return;
      }
      showMessage([ERRORS[body.error] || ERRORS.database, ...(body.details || [])].join(" "), true);
    } catch (err) {
      showMessage("Connessione assente. Riprova.", true);
    }
    button.disabled = false;
  }

  async function share() {
    const text = "Claude ha già scelto i suoi 3 cambi al fanta. Riesci a fare meglio? ⚽🤖";
    const url = location.origin + location.pathname;
    try {
      if (navigator.share) {
        await navigator.share({ title: "Can you beat Claude?", text, url });
        return;
      }
      await navigator.clipboard.writeText(`${text} ${url}`);
      $("share").textContent = "Link copiato ✓";
    } catch (err) {
      /* the person closed the share sheet */
    }
  }

  /* ---------- reveal and results ---------- */

  function side(title, cls, plan, mine) {
    const box = el("div", { class: `side ${cls}` }, el("h3", {}, title));
    if (!plan) {
      box.append(el("p", { class: "hint" }, "Non ha ancora scelto."));
      return box;
    }
    const transfers = plan.transfers || [];
    const mineKeys = new Set((mine || []).map((m) => Rules.transferKey(m)));
    if (!transfers.length) box.append(el("p", {}, "Nessun cambio."));
    else {
      box.append(el("ul", {}, transfers.map((m) => el("li", {}, `${m.out} → `, el("strong", {}, m.in),
        mine && cls !== "you" && mineKeys.has(Rules.transferKey(m)) ? el("span", { class: "same" }, "🤝 come te") : null,
        m.why ? el("span", { class: "why" }, m.why) : null))));
    }
    box.append(el("p", { class: "hint" }, `Crediti finali: ${check(transfers.map((m) => ({ out: m.out, in: m.in }))).credits}`));
    return box;
  }

  function renderReveal() {
    const box = $("reveal");
    const reveal = state.server && state.server.reveal;
    box.hidden = !reveal;
    if (!reveal) return;
    const mine = state.voted ? state.voted.transfers : null;
    const pop = reveal.popular;
    box.replaceChildren(
      el("h2", {}, state.voted ? "Tu contro Claude" : "I cambi di Claude"),
      el("div", { class: "versus" },
        mine ? side("🧑 Tu", "you", { transfers: mine }) : null,
        side("🤖 Claude", "claude", reveal.claude, mine),
        side("👔 Il manager della squadra", "manager", reveal.manager, mine)),
      pop.transfers.length ? el("h2", { class: "spaced" }, "🔥 I cambi più votati") : null,
      pop.transfers.length ? el("ol", { class: "popular" }, pop.transfers.map((m) =>
        el("li", {}, `${m.out} → `, el("strong", {}, m.in), ` · ${m.votes} su ${pop.votes}`))) : null);
  }

  async function renderResults() {
    try {
      const response = await fetch("data/results.json", { cache: "no-store" });
      if (!response.ok) return;
      const last = ((await response.json()).matchdays || []).slice(-1)[0];
      if (!last) return;
      $("results").replaceChildren(
        el("h2", {}, `🏆 Classifica della ${last.matchday}ª giornata`),
        el("table", {},
          el("thead", {}, el("tr", {}, el("th", {}, "#"), el("th", {}, "Chi"), el("th", { class: "num" }, "Punti"))),
          el("tbody", {}, last.ranking.map((r) => el("tr", { class: r.who === "Claude" ? "claude" : "" },
            el("td", {}, r.rank), el("td", {}, r.who === "Manager" ? "Il manager" : r.who),
            el("td", { class: "num" }, r.points))))),
        el("p", { class: "hint" }, "Punti della formazione migliore che la rosa dopo i cambi poteva schierare, con i voti ufficiali."));
      $("results").hidden = false;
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
    renderAll();
    await loadServer();
    renderAll();
    renderResults();
    $("vote-form").addEventListener("submit", submit);
    $("nick").addEventListener("input", renderSteps);
    $("share").addEventListener("click", share);
    $("sheet-search").addEventListener("input", renderPicks);
    document.querySelectorAll("[data-close]").forEach((node) => node.addEventListener("click", closeSheet));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && state.selling) closeSheet(); });
    setInterval(renderTop, 60000);
  }

  start();
})();
