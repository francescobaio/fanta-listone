/* La classifica: season leaderboard from data/results.json (written by score_challenge.py). */
(function () {
  "use strict";

  const { el, $, getJSON, loadChallenge, loadState, publicId } = window.Fanta;
  const LABEL = { claude: "Claude", manager: "Manager della rosa" };

  const label = (row, me) => (row.id === me ? `${row.who} (tu)` : LABEL[row.id] || row.who);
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
      $("hero-title").textContent = "Tutti a 0, Claude compreso";
      $("hero-sub").textContent = `Si parte con la ${data.matchday}ª giornata.`;
      $("hero-stats").replaceChildren(
        stat(s && typeof s.votes === "number" ? s.votes : "–", "sfidanti"),
        stat("0", "giornate"),
        stat(new Date(data.voting_closes).toLocaleDateString("it-IT", { day: "numeric", month: "short" }), "chiude il voto"));
      return;
    }
    const voters = played.reduce((n, m) => n + m.votes, 0);
    const behind = played.reduce((n, m) => n + (m.voters_behind_claude || 0), 0);
    const pct = voters ? Math.round((100 * behind) / voters) : 0;
    $("hero-title").textContent = `Claude è ${claude.rank}° con ${claude.points} punti`;
    $("hero-sub").textContent = `Ha fatto meglio di ${behind} sfidanti su ${voters}.`;
    $("hero-stats").replaceChildren(
      stat(`${pct}%`, "battuti da Claude"),
      stat(claude.wins, claude.wins === 1 ? "giornata vinta" : "giornate vinte"),
      stat(`${Math.min(...played.map((m) => m.claude_rank))}°`, "miglior posto"));
  }

  function renderBoard(results, me) {
    $("board").replaceChildren(...results.standings.map((r) => el("tr", { class: rowClass(r, me) },
      el("td", {}, place(r)), el("td", {}, label(r, me)),
      el("td", { class: "num" }, r.played), el("td", { class: "num strong" }, r.points))));
    const mine = results.standings.find((r) => r.id === me);
    $("board-note").textContent = mine ? `tu sei ${mine.rank}°`
      : results.matchdays.length ? "" : "chi vota entra dopo la giornata";
  }

  function renderMatchdays(results, me) {
    const list = results.matchdays.slice().reverse();
    $("matchdays").replaceChildren(...list.map((m, i) => el("details", { class: "card", open: i === 0 },
      el("summary", {}, `${m.matchday}ª giornata · Claude ${m.claude_rank}° su ${m.ranking.length}`),
      el("table", { class: "board" },
        el("thead", {}, el("tr", {}, el("th", {}, "#"), el("th", {}, "Chi"), el("th", { class: "num" }, "Fantapunti"),
          el("th", { class: "num" }, "Punti"))),
        el("tbody", {}, m.ranking.map((r) => el("tr", { class: rowClass(r, me) },
          el("td", {}, medal(r.rank)), el("td", {}, label(r, me)), el("td", { class: "num" }, r.points),
          el("td", { class: "num strong" }, r.award ? `+${r.award}` : "–"))))),
      el("p", { class: "hint" }, `Senza cambi: ${m.no_transfers} fantapunti.`))));
  }

  async function start() {
    const [results, data, s, me] = await Promise.all([getJSON("data/results.json"), loadChallenge(), loadState(), publicId()]);
    renderHero(results, data, s);
    renderBoard(results, me);
    renderMatchdays(results, me);
  }

  start();
})();
