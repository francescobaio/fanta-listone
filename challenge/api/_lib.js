/* Shared code of the API functions. Files starting with "_" are not routes on Vercel.
 * Handlers reach everything through the exported object, so tests can swap the data and the database. */
const crypto = require("node:crypto");

const challenge = require("../public/data/challenge.json");
const picks = require("../picks/current.json");

const MAX_VOTES_PER_ADDRESS = 3;
const ADDRESS_WINDOW_SECONDS = 30 * 24 * 3600;
const POPULAR_SHOWN = 10;
const OTHERS_SHOWN = 200;

/** Voting is open from voting_opens (if set) until voting_closes, the league's market close. */
function isOpen(now = new Date(), env = process.env) {
  if (env.CHALLENGE_ALWAYS_OPEN === "1") return true;
  const opens = lib.challenge.voting_opens ? new Date(lib.challenge.voting_opens) : null;
  return (!opens || now >= opens) && now < new Date(lib.challenge.voting_closes);
}

/** Voting has ended: from now on everyone may see the picks. */
function isClosed(now = new Date()) {
  return now >= new Date(lib.challenge.voting_closes);
}

function prefix() {
  return `challenge:md${lib.challenge.matchday}`;
}

/** Runs Redis commands through the Upstash REST API (set up by Vercel's Upstash integration). */
async function redis(commands, env = process.env) {
  const url = env.KV_REST_API_URL || env.UPSTASH_REDIS_REST_URL;
  const token = env.KV_REST_API_TOKEN || env.UPSTASH_REDIS_REST_TOKEN;
  if (!url || !token) throw new Error("No database configured: connect Upstash Redis to the project.");
  const response = await fetch(`${url}/pipeline`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify(commands),
  });
  if (!response.ok) throw new Error(`Database error ${response.status}`);
  const results = await response.json();
  const failed = results.find((r) => r.error);
  if (failed) throw new Error(`Database error: ${failed.error}`);
  return results.map((r) => r.result);
}

/** A salted hash of the caller's address: enough to limit votes, useless to identify anyone. */
function addressHash(req, env = process.env) {
  const forwarded = String(req.headers["x-forwarded-for"] || "").split(",")[0].trim();
  const address = forwarded || (req.socket && req.socket.remoteAddress) || "unknown";
  return crypto.createHash("sha256").update(`${env.CHALLENGE_SALT || "fanta-listone"}|${address}`).digest("hex").slice(0, 32);
}

/** Most voted transfers, from the tally hash [field, count, field, count, ...]. */
function popular(flatTally, votes) {
  const names = new Map();
  for (const p of lib.challenge.squad.players.concat(lib.challenge.pool)) names.set(lib.key(p.name), p);
  const rows = [];
  for (let i = 0; i < (flatTally || []).length; i += 2) {
    const [outKey, inKey] = flatTally[i].split(">");
    const out = names.get(outKey);
    const incoming = names.get(inKey);
    if (out && incoming) rows.push({ out: out.name, in: incoming.name, role: out.role, votes: Number(flatTally[i + 1]) });
  }
  rows.sort((a, b) => b.votes - a.votes || a.out.localeCompare(b.out));
  return { votes, transfers: rows.slice(0, POPULAR_SHOWN) };
}

/** Everyone else's vote, newest first, from the votes hash [voter, entry, ...]; never the voter ids. */
function others(flatVotes, voter) {
  const rows = [];
  for (let i = 0; i < (flatVotes || []).length; i += 2) {
    if (flatVotes[i] === voter) continue;
    const { nick, transfers, credits, at } = JSON.parse(flatVotes[i + 1]);
    rows.push({ nick, transfers, credits, at });
  }
  rows.sort((a, b) => String(b.at).localeCompare(String(a.at)));
  return rows.slice(0, OTHERS_SHOWN);
}

/** What a voter sees right after voting, and anyone once voting has closed. */
function reveal(flatTally, votes, flatVotes, voter) {
  return {
    claude: lib.picks.claude,
    manager: lib.picks.manager || null,
    popular: popular(flatTally, votes),
    others: others(flatVotes, voter),
  };
}

function send(res, status, body) {
  res.setHeader("Cache-Control", "no-store");
  res.status(status).json(body);
}

const lib = {
  challenge, picks, isOpen, isClosed, prefix, redis, addressHash, reveal, send,
  key: require("../public/rules.js").key,
  validate: require("../public/rules.js").validate,
  transferKey: require("../public/rules.js").transferKey,
  MAX_VOTES_PER_ADDRESS, ADDRESS_WINDOW_SECONDS,
};
module.exports = lib;
