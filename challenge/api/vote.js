/* POST /api/vote {voter, nick, transfers: [{out, in}]}: one vote per person and matchday. */
const lib = require("./_lib.js");

const VOTER = /^[0-9a-f-]{36}$/i;
const NICK = /^[\p{L}\p{N} ._'-]{2,20}$/u;

module.exports = async function vote(req, res) {
  if (req.method !== "POST") return lib.send(res, 405, { error: "method" });
  if (!lib.isOpen()) return lib.send(res, 403, { error: "closed" });

  const body = req.body || {};
  const voter = String(body.voter || "");
  const nick = String(body.nick || "").trim().replace(/\s+/g, " ");
  if (!VOTER.test(voter)) return lib.send(res, 400, { error: "voter" });
  if (!NICK.test(nick)) return lib.send(res, 400, { error: "nick" });
  const check = lib.validate(lib.challenge, body.transfers);
  if (check.errors.length) return lib.send(res, 400, { error: "transfers", details: check.errors });

  const p = lib.prefix();
  const address = `${p}:address:${lib.addressHash(req)}`;
  try {
    const [already, used] = await lib.redis([
      ["HGET", `${p}:votes`, voter],
      ["INCR", address],
      ["EXPIRE", address, lib.ADDRESS_WINDOW_SECONDS],
    ]);
    if (already) {
      await lib.redis([["DECR", address]]);
      const [votes, tally, all] = await lib.redis([["HLEN", `${p}:votes`], ["HGETALL", `${p}:tally`],
        ["HGETALL", `${p}:votes`]]);
      return lib.send(res, 409, { error: "already_voted", mine: JSON.parse(already), votes,
        reveal: lib.reveal(tally, votes, all, voter) });
    }
    if (used > lib.MAX_VOTES_PER_ADDRESS) {
      await lib.redis([["DECR", address]]);
      return lib.send(res, 429, { error: "too_many" });
    }
    const [free] = await lib.redis([["HSETNX", `${p}:nicks`, lib.key(nick), voter]]);
    if (!free) {
      await lib.redis([["DECR", address]]);
      return lib.send(res, 409, { error: "nick_taken" });
    }

    const entry = {
      nick,
      transfers: check.steps.map((s) => ({ out: s.out.name, in: s.in.name })),
      credits: check.credits,
      at: new Date().toISOString(),
    };
    const writes = [["HSET", `${p}:votes`, voter, JSON.stringify(entry)]];
    for (const t of entry.transfers) writes.push(["HINCRBY", `${p}:tally`, lib.transferKey(t), 1]);
    writes.push(["HLEN", `${p}:votes`], ["HGETALL", `${p}:tally`], ["HGETALL", `${p}:votes`]);
    const results = await lib.redis(writes);
    const [votes, tally, all] = results.slice(-3);
    return lib.send(res, 200, { ok: true, mine: entry, votes, reveal: lib.reveal(tally, votes, all, voter) });
  } catch (err) {
    return lib.send(res, 503, { error: "database", detail: err.message });
  }
};
