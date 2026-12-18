/* Transfer rules of the challenge, shared by the page and the vote API.
 * They follow skill/fanta-listone/scripts/check.py: same role, at most N transfers, nobody bought
 * twice or already owned, and credits that never go below zero. Credits never go below zero in some
 * order exactly when the final balance is not negative (make the sales that free credits first),
 * so the order a voter picks in does not matter. */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.ChallengeRules = api;
})(typeof self !== "undefined" ? self : this, function () {
  /** Same normalization as check.py: accents, dots, spaces and case do not matter. */
  function key(name) {
    return String(name).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");
  }

  /**
   * challenge: {squad: {credits, players: [{name, role, club, price}]}, pool: [...], max_transfers}
   * transfers: [{out: name, in: name}]
   * Returns {errors: [string], steps: [{out, in, balance}], credits}: steps in an order that works.
   */
  function validate(challenge, transfers) {
    const errors = [];
    if (!Array.isArray(transfers)) return { errors: ["Transfers must be a list."], steps: [], credits: null };
    if (transfers.length > challenge.max_transfers) {
      errors.push(`${transfers.length} transfers: the limit is ${challenge.max_transfers}.`);
    }
    const squad = new Map(challenge.squad.players.map((p) => [key(p.name), p]));
    const pool = new Map(challenge.pool.map((p) => [key(p.name), p]));
    const sold = new Set();
    const bought = new Set();
    const steps = [];
    transfers.forEach((t, i) => {
      const where = `Transfer ${i + 1}`;
      const out = squad.get(key(t && t.out));
      const incoming = pool.get(key(t && t.in));
      if (!out) return errors.push(`${where}: '${t && t.out}' is not in the squad.`);
      if (!incoming) return errors.push(`${where}: '${t && t.in}' is not in the list of players.`);
      if (sold.has(key(out.name))) errors.push(`${where}: ${out.name} is already sold.`);
      if (bought.has(key(incoming.name))) errors.push(`${where}: ${incoming.name} is already bought.`);
      if (squad.has(key(incoming.name))) errors.push(`${where}: ${incoming.name} is already in the squad.`);
      if (out.role !== incoming.role) {
        errors.push(`${where}: ${out.name} is ${out.role} but ${incoming.name} is ${incoming.role}; ` +
          "a transfer must stay in the same role.");
      }
      sold.add(key(out.name));
      bought.add(key(incoming.name));
      steps.push({ out, in: incoming, balance: out.price - incoming.price });
    });
    const credits = steps.reduce((c, s) => c + s.balance, challenge.squad.credits);
    if (credits < 0) errors.push(`${-credits} credits short: these transfers cannot be made in any order.`);
    steps.sort((a, b) => b.balance - a.balance);
    return { errors, steps, credits };
  }

  /** The key a transfer is counted under in the tally of popular transfers. */
  function transferKey(t) {
    return `${key(t.out)}>${key(t.in)}`;
  }

  return { key, validate, transferKey };
});
