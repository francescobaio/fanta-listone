/* La classifica: season leaderboard from data/results.json (written by score_challenge.py). */
(function () {
  "use strict";

  const { el, $, when, getJSON, loadChallenge, loadState, publicId } = window.Fanta;
  const LABEL = { claude: "🤖 Claude", manager: "👔 Il manager" };

  const label = (row, me) => (row.id === me ? `🧑 ${row.who} (tu)` : LABEL[row.id] || row.who);
  const rowClass = (row, me) => [row.id === "claude" ? "claude" : "", row.id === me ? "me" : ""].join(" ").trim();
  const medal = (rank) => ({ 1: "🥇", 2: "🥈", 3: "🥉" }[rank] || rank);
  const place = (row) => (row.played ? medal(row.rank) : "–");

  function stat(value, text) {
    return el("div", { class: "stat" }, el("strong", {}, value), el("span", {}, text));
  }

  function renderHero(results, data, s) {
    const claude = results.standings.find((r) => r.id === "claude");
    const played = results.matchdays;
    if (!played.length) {
      $("hero-title").textContent = "Si parte tutti da 0, Claude compreso";
      $("hero-sub").textContent = `La prima giornata della sfida è la ${data.matchday}ª: il voto chiude ${when(data.voting_closes)}. Chi riesce a stare davanti a Claude?`;
      $("hero-stats").replaceChildren(
        stat(s && typeof s.votes === "number" ? s.votes : "–", "sfidanti già in gara"),
        stat("+1", "punto per ogni sfidante che batti"),
        stat("0", "giornate giocate"));
      return;
    }
    const voters = played.reduce((n, m) => n + m.votes, 0);
    const behind = played.reduce((n, m) => n + (m.voters_behind_claude || 0), 0);
    const pct = voters ? Math.round((100 * behind) / voters) : 0;
    $("hero-title").textContent = claude.rank === 1 ? `Claude è primo con ${claude.points} punti 👑` : `Claude è ${claude.rank}° con ${claude.points} punti`;
    $("hero-sub").textContent = `Ha fatto meglio di ${behind} sfide su ${voters}. Riesci a superarlo?`;
    $("hero-stats").replaceChildren(
      stat(`${pct}%`, "sfidanti battuti da Claude"),
      stat(claude.wins, claude.wins === 1 ? "giornata vinta" : "giornate vinte"),
      stat(Math.min(...played.map((m) => m.claude_rank)), "miglior piazzamento"));
  }

  function renderBoard(results, me) {
    $("board").replaceChildren(...results.standings.map((r) => el("tr", { class: rowClass(r, me) },
      el("td", {}, place(r)), el("td", {}, label(r, me)),
      el("td", { class: "num" }, r.played), el("td", { class: "num strong" }, r.points))));
    const mine = results.standings.find((r) => r.id === me);
    $("board-note").textContent = mine ? `tu sei ${mine.rank}°`
      : results.matchdays.length ? "" : "chi vota entra dopo la prima giornata";
  }

  function renderMatchdays(results, me) {
    const list = results.matchdays.slice().reverse();
    $("matchdays").replaceChildren(...list.map((m, i) => el("details", { class: "card", open: i === 0 },
      el("summary", {}, `Giornata ${m.matchday} · ${m.votes} sfidanti · Claude ${m.claude_rank}°`),
      el("table", { class: "board" },
        el("thead", {}, el("tr", {}, el("th", {}, "#"), el("th", {}, "Chi"), el("th", { class: "num" }, "Fantapunti"),
          el("th", { class: "num" }, "Punti"))),
        el("tbody", {}, m.ranking.map((r) => el("tr", { class: rowClass(r, me) },
          el("td", {}, medal(r.rank)), el("td", {}, label(r, me)), el("td", { class: "num" }, r.points),
          el("td", { class: "num strong" }, r.award ? `+${r.award}` : "–"))))),
      el("p", { class: "hint" }, `Senza nessun cambio la rosa avrebbe fatto ${m.no_transfers}. Mediana degli sfidanti: ${m.voters_median ?? "–"}.`))));
  }

  async function start() {
    const [results, data, s, me] = await Promise.all([getJSON("data/results.json"), loadChallenge(), loadState(), publicId()]);
    renderHero(results, data, s);
    renderBoard(results, me);
    renderMatchdays(results, me);
  }

  start();
})();
