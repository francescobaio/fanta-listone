/* GET /api/state?voter=<id>: is voting open, how many votes, and the reveal (Claude's, the manager's
 * and everyone else's transfers) for whoever may see it: a voter, and everyone once voting has closed. */
const lib = require("./_lib.js");

const VOTER = /^[0-9a-f-]{36}$/i;

module.exports = async function state(req, res) {
  const open = lib.isOpen();
  const closed = lib.isClosed();
  const voter = String((req.query && req.query.voter) || "");
  const p = lib.prefix();
  try {
    const asks = [["HLEN", `${p}:votes`], ["HGETALL", `${p}:tally`]];
    if (VOTER.test(voter)) asks.push(["HGET", `${p}:votes`, voter]);
    const [votes, tally, mine] = await lib.redis(asks);
    const body = { matchday: lib.challenge.matchday, open, closed, votes };
    if (mine) body.mine = JSON.parse(mine);
    if (mine || closed) {
      const [all] = await lib.redis([["HGETALL", `${p}:votes`]]);
      body.reveal = lib.reveal(tally, votes, all, voter);
    }
    return lib.send(res, 200, body);
  } catch (err) {
    return lib.send(res, 503, { matchday: lib.challenge.matchday, open, closed, error: "database", detail: err.message });
  }
};
