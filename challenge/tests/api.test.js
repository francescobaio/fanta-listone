/* The vote and state endpoints, with an in-memory database and a fictional challenge. */
const test = require("node:test");
const assert = require("node:assert/strict");
const lib = require("../api/_lib.js");
const vote = require("../api/vote.js");
const state = require("../api/state.js");
const { memoryRedis } = require("../tools/memory_redis.js");
const fixtures = require("./fixtures.js");

const VOTER = "11111111-1111-4111-8111-111111111111";
const OTHER = "22222222-2222-4222-8222-222222222222";

function fresh(overrides) {
  lib.challenge = fixtures.challenge(overrides);
  lib.picks = fixtures.picks;
  lib.redis = memoryRedis();
  delete process.env.CHALLENGE_ALWAYS_OPEN;
}

async function call(handler, { method = "GET", body, query, address = "10.0.0.1" } = {}) {
  const res = { statusCode: 0, headers: {}, body: null };
  res.setHeader = (k, v) => { res.headers[k] = v; };
  res.status = (code) => { res.statusCode = code; return res; };
  res.json = (data) => { res.body = data; return res; };
  await handler({ method, body, query: query || {}, headers: { "x-forwarded-for": address } }, res);
  return res;
}

const ballot = (overrides) => ({ voter: VOTER, nick: "Tester", transfers: [{ out: "Fwd Two", in: "Fwd Cheap" }], ...overrides });

test("a valid vote is saved and answered with Claude's picks", async () => {
  fresh();

  const res = await call(vote, { method: "POST", body: ballot() });

  assert.equal(res.statusCode, 200);
  assert.deepEqual(res.body.mine.transfers, [{ out: "Fwd Two", in: "Fwd Cheap" }]);
  assert.equal(res.body.mine.credits, 6);
  assert.deepEqual(res.body.reveal.claude, fixtures.picks.claude);
  assert.deepEqual(res.body.reveal.popular, { votes: 1, transfers: [{ out: "Fwd Two", in: "Fwd Cheap", role: "A", votes: 1 }] });
});

test("before voting, the state does not reveal Claude's picks", async () => {
  fresh();

  const res = await call(state, { query: { voter: VOTER } });

  assert.equal(res.statusCode, 200);
  assert.equal(res.body.open, true);
  assert.equal(res.body.reveal, undefined);
});

test("after voting, the state reveals the picks to that voter only", async () => {
  fresh();
  await call(vote, { method: "POST", body: ballot() });

  const mine = await call(state, { query: { voter: VOTER } });
  const other = await call(state, { query: { voter: OTHER } });

  assert.deepEqual(mine.body.reveal.claude, fixtures.picks.claude);
  assert.equal(other.body.reveal, undefined);
  assert.equal(other.body.votes, 1);
});

test("once voting has closed, everyone sees the picks", async () => {
  fresh({ voting_closes: "2000-01-01T00:00:00Z" });

  const res = await call(state, { query: { voter: OTHER } });

  assert.equal(res.body.closed, true);
  assert.deepEqual(res.body.reveal.claude, fixtures.picks.claude);
});

test("votes are refused outside the voting window", async () => {
  fresh({ voting_opens: "2098-01-01T00:00:00Z" });

  const res = await call(vote, { method: "POST", body: ballot() });

  assert.equal(res.statusCode, 403);
  assert.equal(res.body.error, "closed");
});

test("invalid transfers are refused with the reasons", async () => {
  fresh();

  const res = await call(vote, { method: "POST", body: ballot({ transfers: [{ out: "Fwd Two", in: "Mid Cheap" }] }) });

  assert.equal(res.statusCode, 400);
  assert.equal(res.body.error, "transfers");
  assert.match(res.body.details[0], /same role/);
});

test("a second vote from the same person is refused and shows the first one", async () => {
  fresh();
  await call(vote, { method: "POST", body: ballot() });

  const res = await call(vote, { method: "POST", body: ballot({ nick: "Again", transfers: [] }) });

  assert.equal(res.statusCode, 409);
  assert.equal(res.body.error, "already_voted");
  assert.equal(res.body.mine.nick, "Tester");
});

test("a nickname can be used once per matchday, whatever its case", async () => {
  fresh();
  await call(vote, { method: "POST", body: ballot() });

  const res = await call(vote, { method: "POST", body: ballot({ voter: OTHER, nick: "TESTER" }), address: "10.0.0.2" });

  assert.equal(res.statusCode, 409);
  assert.equal(res.body.error, "nick_taken");
});

test("at most three votes come from one address", async () => {
  fresh();
  for (let i = 0; i < 3; i++) {
    const voter = `${i}${VOTER.slice(1)}`;
    assert.equal((await call(vote, { method: "POST", body: ballot({ voter, nick: `Player ${i}` }) })).statusCode, 200);
  }

  const res = await call(vote, { method: "POST", body: ballot({ voter: OTHER, nick: "Player 4" }) });

  assert.equal(res.statusCode, 429);
});

test("nicknames with markup or the wrong length are refused", async () => {
  fresh();

  for (const nick of ["<b>x</b>", "a", "x".repeat(21)]) {
    const res = await call(vote, { method: "POST", body: ballot({ nick }) });
    assert.equal(res.body.error, "nick", nick);
  }
});

test("only POST can vote", async () => {
  fresh();

  assert.equal((await call(vote, { method: "GET" })).statusCode, 405);
});

test("a database failure is reported, not hidden", async () => {
  fresh();
  lib.redis = async () => { throw new Error("down"); };

  const res = await call(vote, { method: "POST", body: ballot() });

  assert.equal(res.statusCode, 503);
  assert.equal(res.body.error, "database");
});

test("before the market closes, a voter's vote is saved but the picks stay locked", async () => {
  fresh({ reveal_after: "2098-06-01T00:00:00Z" });

  const res = await call(vote, { method: "POST", body: ballot() });
  const later = await call(state, { query: { voter: VOTER } });

  assert.equal(res.statusCode, 200);
  assert.equal(res.body.reveal, undefined);
  assert.equal(res.body.votes, 1);
  assert.equal(later.body.reveal, undefined);
  assert.equal(later.body.mine.nick, "Tester");
});

test("after the market closes, voters see the picks while voting is still open", async () => {
  fresh({ reveal_after: "2000-01-01T00:00:00Z" });
  await call(vote, { method: "POST", body: ballot() });

  const mine = await call(state, { query: { voter: VOTER } });
  const other = await call(state, { query: { voter: OTHER } });

  assert.deepEqual(mine.body.reveal.claude, fixtures.picks.claude);
  assert.equal(other.body.reveal, undefined);
});
