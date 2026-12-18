/* The transfer rules shared by the page and the API, against hand-worked examples. */
const test = require("node:test");
const assert = require("node:assert/strict");
const { validate, key } = require("../public/rules.js");
const { challenge } = require("./fixtures.js");

test("names match regardless of accents, dots, spaces and case", () => {
  assert.equal(key("Soulè M."), key("soule m"));
});

test("making no transfer is valid and keeps the credits", () => {
  const result = validate(challenge(), []);

  assert.deepEqual(result.errors, []);
  assert.equal(result.credits, 5);
});

test("credits follow every sale and purchase", () => {
  // 5 + (30 - 36) + (4 - 3) = 0
  const result = validate(challenge(), [{ out: "Fwd One", in: "Fwd Star" }, { out: "Fwd Two", in: "Fwd Cheap" }]);

  assert.deepEqual(result.errors, []);
  assert.equal(result.credits, 0);
});

test("the order the voter picks in does not matter when the total is affordable", () => {
  // Buying first would go to 5 - 6 = -1, but the sale that frees credits is made first.
  const result = validate(challenge({ squad: { ...challenge().squad, credits: 0 } }),
    [{ out: "Mid One", in: "Mid Star" }, { out: "Fwd One", in: "Fwd Cheap" }]);

  assert.deepEqual(result.errors, []);
  assert.equal(result.credits, 21);
  assert.equal(result.steps[0].out.name, "Fwd One");
});

test("transfers that end below zero are refused with the shortfall", () => {
  // 5 + (20 - 26) + (8 - 15) = -8
  const result = validate(challenge(), [{ out: "Mid One", in: "Mid Star" }, { out: "Def One", in: "Def Star" }]);

  assert.deepEqual(result.errors, ["8 credits short: these transfers cannot be made in any order."]);
});

test("a transfer must stay in the same role", () => {
  const result = validate(challenge(), [{ out: "Fwd Two", in: "Mid Cheap" }]);

  assert.match(result.errors[0], /^Transfer 1: Fwd Two is A but Mid Cheap is C; a transfer must stay in the same role\.$/);
});

test("no more transfers than the limit", () => {
  const four = [{ out: "Gk One", in: "Gk Star" }, { out: "Def Two", in: "Def Star" },
    { out: "Fwd Two", in: "Fwd Cheap" }, { out: "Mid One", in: "Mid Cheap" }];

  assert.ok(validate(challenge({ squad: { ...challenge().squad, credits: 99 } }), four).errors
    .includes("4 transfers: the limit is 3."));
});

test("a player cannot be sold or bought twice", () => {
  const result = validate(challenge(), [{ out: "Fwd Two", in: "Fwd Cheap" }, { out: "Fwd Two", in: "Fwd Star" },
    { out: "Fwd One", in: "Fwd Cheap" }]);

  assert.ok(result.errors.includes("Transfer 2: Fwd Two is already sold."));
  assert.ok(result.errors.includes("Transfer 3: Fwd Cheap is already bought."));
});

test("players outside the squad or the pool are refused", () => {
  const result = validate(challenge(), [{ out: "Nobody", in: "Fwd Cheap" }, { out: "Fwd Two", in: "Ghost" }]);

  assert.deepEqual(result.errors, ["Transfer 1: 'Nobody' is not in the squad.",
    "Transfer 2: 'Ghost' is not in the list of players."]);
});

test("a player already in the squad cannot be bought", () => {
  const data = challenge();
  data.pool.push({ name: "Fwd One", role: "A", club: "ALP", price: 30 });

  const result = validate(data, [{ out: "Fwd Two", in: "Fwd One" }]);

  assert.ok(result.errors.includes("Transfer 1: Fwd One is already in the squad."));
});

test("anything but a list of transfers is refused", () => {
  assert.deepEqual(validate(challenge(), "all of them").errors, ["Transfers must be a list."]);
});

test("ending exactly one credit short is refused", () => {
  // 5 + (20 - 26) = -1
  const result = validate(challenge(), [{ out: "Mid One", in: "Mid Star" }]);

  assert.deepEqual(result.errors, ["1 credits short: these transfers cannot be made in any order."]);
});
