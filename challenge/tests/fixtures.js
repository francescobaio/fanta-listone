/* A fictional challenge for the tests: same shape as public/data/challenge.json. */
function player(name, role, price, club = "ALP") {
  return { name, role, club, price };
}

function challenge(overrides = {}) {
  return {
    matchday: 17,
    max_transfers: 3,
    voting_opens: null,
    voting_closes: "2099-01-01T12:00:00+01:00",
    claude_picks_sha256: "0".repeat(64),
    claude_picks_published_at: "2026-12-18T15:00:00+00:00",
    source: "test",
    squad: {
      credits: 5,
      players: [player("Gk One", "P", 10), player("Def One", "D", 8), player("Def Two", "D", 2),
        player("Mid One", "C", 20), player("Fwd One", "A", 30), player("Fwd Two", "A", 4)],
    },
    pool: [player("Gk Star", "P", 16, "BOR"), player("Def Star", "D", 15, "BOR"), player("Mid Star", "C", 26, "BOR"),
      player("Mid Cheap", "C", 6, "CAS"), player("Fwd Star", "A", 36, "BOR"), player("Fwd Cheap", "A", 3, "CAS")],
    ...overrides,
  };
}

const picks = {
  matchday: 17,
  claude: { transfers: [{ out: "Fwd Two", in: "Fwd Cheap", why: "test" }], published_at: "2026-12-18T15:00:00+00:00" },
  manager: null,
};

module.exports = { challenge, picks, player };
