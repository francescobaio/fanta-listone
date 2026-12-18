/* I cambi di tutti: after voting, Claude's, the manager's and every other voter's transfers. */
(function () {
  "use strict";

  const { el, $, ago, loadChallenge, loadState } = window.Fanta;
  const Rules = window.ChallengeRules;

  function playerIndex(data) {
    const index = new Map();
    for (const p of data.squad.players.concat(data.pool)) index.set(Rules.key(p.name), p);
    return index;
  }

  function transferLine(m, players, badges) {
    const incoming = players.get(Rules.key(m.in));
    return el("li", {}, el("span", { class: `role ${incoming ? incoming.role : ""}` }, incoming ? incoming.role : "?"),
      el("span", {}, el("s", {}, m.out), " → ", el("strong", {}, m.in),
        incoming ? el("span", { class: "meta" }, ` ${incoming.club}`) : null, badges || null,
        m.why ? el("details", { class: "why" }, el("summary", {}, "Perché"), el("p", {}, m.why)) : null));
  }

  function side(title, cls, plan, players, compare) {
    const box = el("div", { class: `side ${cls}` }, el("h3", {}, title));
    if (!plan) {
      box.append(el("p", { class: "hint" }, "Non ha ancora scelto."));
      return box;
    }
    const transfers = plan.transfers || [];
    if (!transfers.length) box.append(el("p", { class: "hint" }, "Nessun cambio."));
    else {
      box.append(el("ul", { class: "transfers" }, transfers.map((m) =>
        transferLine(m, players, compare && compare.has(Rules.transferKey(m)) ? el("span", { class: "same" }, "come te") : null))));
    }
    return box;
  }

  function renderVersus(data, s, players) {
    const mine = s.mine ? s.mine.transfers : null;
    const mineKeys = mine ? new Set(mine.map(Rules.transferKey)) : null;
    const claudeKeys = new Set((s.reveal.claude.transfers || []).map(Rules.transferKey));
    const shared = mine ? mine.filter((m) => claudeKeys.has(Rules.transferKey(m))).length : 0;
    const box = $("versus");
    box.replaceChildren(
      el("h2", {}, mine ? "Tu e Claude" : "I cambi di Claude"),
      mine ? el("p", { class: "hint" }, `${shared} ${shared === 1 ? "cambio" : "cambi"} in comune con Claude`) : null,
      el("div", { class: "versus" },
        mine ? side("Tu", "you", { transfers: mine }, players) : null,
        side("Claude", "claude", s.reveal.claude, players, mineKeys),
        side("Manager della rosa", "manager", s.reveal.manager, players, mineKeys)));
    box.hidden = false;
  }

  function renderPopular(s) {
    const pop = s.reveal.popular;
    if (!pop.transfers.length) return;
    const claudeKeys = new Set((s.reveal.claude.transfers || []).map(Rules.transferKey));
    const top = pop.transfers[0].votes;
    $("popular").replaceChildren(
      el("h2", {}, "I più votati"),
      el("ol", { class: "bars" }, pop.transfers.map((m) => {
        const bar = el("span", { class: "bar-fill" });
        bar.style.width = `${Math.max(6, Math.round((100 * m.votes) / top))}%`;
        return el("li", {},
          el("span", { class: "bar-label" }, el("s", {}, m.out), " → ", el("strong", {}, m.in),
            claudeKeys.has(Rules.transferKey(m)) ? el("span", { class: "same" }, "anche Claude") : null),
          el("span", { class: "bar-track" }, bar),
          el("span", { class: "bar-count" }, `${m.votes}/${pop.votes}`));
      })));
    $("popular").hidden = false;
  }

  function renderOthers(s, players) {
    const others = s.reveal.others || [];
    const claudeKeys = new Set((s.reveal.claude.transfers || []).map(Rules.transferKey));
    const box = $("others");
    box.replaceChildren(el("h2", {}, `Gli altri · ${others.length}`));
    if (!others.length) {
      box.append(el("p", { class: "empty" }, "Ancora nessuno. Invita un amico."));
    } else {
      box.append(el("ul", { class: "ballots" }, others.map((o) => el("li", { class: "ballot" },
        el("p", { class: "ballot-head" }, el("span", {}, o.nick), el("span", { class: "meta" }, ago(o.at))),
        o.transfers.length
          ? el("ul", { class: "transfers" }, o.transfers.map((m) => transferLine(m, players,
            claudeKeys.has(Rules.transferKey(m)) ? el("span", { class: "same" }, "come Claude") : null)))
          : el("p", { class: "hint" }, "Nessun cambio.")))));
    }
    box.hidden = false;
  }

  async function start() {
    const [data, s] = await Promise.all([loadChallenge(), loadState()]);
    $("loading").hidden = true;
    if (!s || !s.reveal) {
      $("locked").hidden = false;
      if (s && typeof s.votes === "number") $("locked-votes").textContent = `${s.votes} ${s.votes === 1 ? "voto" : "voti"} finora`;
      return;
    }
    const players = playerIndex(data);
    renderVersus(data, s, players);
    renderPopular(s);
    renderOthers(s, players);
  }

  start();
})();
