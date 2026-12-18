/* Can you beat Claude? The voting page, in Italian: pick up to three transfers on a real squad and vote.
 * After voting, cambi.html shows Claude's and everyone else's transfers. */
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

  const { el, $, signed, when, left, voterId } = window.Fanta;

  const check = (moves) => Rules.validate(state.data, moves);
  const moveOf = (name) => state.moves.find((m) => Rules.key(m.out) === Rules.key(name));
  const poolPlayer = (name) => state.data.pool.find((p) => Rules.key(p.name) === Rules.key(name));

  /* ---------- header and lock ---------- */

  function renderTop() {
    const d = state.data;
    const s = state.server;
    $("subtitle").textContent = `Sfida sui cambi della ${d.matchday}ª giornata di Serie A ⚽`;
    const unlocked = Boolean(state.voted || (s && s.closed));
    $("lock").classList.toggle("open", unlocked);
    $("lock-title").textContent = unlocked ? "Cambi di Claude sbloccati 🔓" : `Claude ha già scelto i suoi ${d.max_transfers} cambi 🔒`;
    $("lock-sub").textContent = unlocked ? "Guarda cosa ha scelto lui e cosa hanno scelto gli altri."
      : "Fai i tuoi e vota: subito dopo vedi i suoi e quelli di tutti.";
    $("lock-link").hidden = !unlocked;

    const closesIn = left(d.voting_closes);
    let countdown = "";
    if (!s || s.error) countdown = "Voto non ancora attivo";
    else if (s.open && closesIn) countdown = `⏳ Chiude con il mercato: ${when(d.voting_closes)} (tra ${closesIn})`;
    else if (s.closed) countdown = "Voto chiuso: si aspettano i voti della giornata";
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
    cta.textContent = state.voted ? "Cambi di tutti ›" : "Vota ›";
    cta.setAttribute("href", state.voted ? "/cambi" : "#vote-card");
    $("party").hidden = !state.voted;
  }

  function renderAll() {
    renderTop();
    renderSteps();
    renderTabs();
    renderSquad();
    renderMoves();
    renderVote();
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
        state.server = Object.assign({}, state.server, { votes: body.votes });
        localStorage.setItem("fanta-listone-nick", body.mine.nick);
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

  async function loadServer() {
    state.server = await window.Fanta.loadState();
    if (state.server && state.server.mine) {
      state.voted = state.server.mine;
      state.moves = state.voted.transfers.slice();
    }
  }

  async function start() {
    state.data = await window.Fanta.loadChallenge();
    $("nick").value = localStorage.getItem("fanta-listone-nick") || "";
    renderAll();
    await loadServer();
    renderAll();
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
