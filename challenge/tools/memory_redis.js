/* An in-memory stand-in for the Upstash REST pipeline, with only the commands the API uses.
 * Used by the tests and by the local dev server; production talks to Upstash. */
function memoryRedis() {
  const data = new Map();
  const hash = (k) => {
    if (!data.has(k)) data.set(k, new Map());
    return data.get(k);
  };
  const commands = {
    HLEN: (k) => (data.has(k) ? data.get(k).size : 0),
    HGET: (k, f) => (data.has(k) && data.get(k).has(f) ? data.get(k).get(f) : null),
    HGETALL: (k) => (data.has(k) ? [...data.get(k)].flat() : []),
    HSET: (k, f, v) => { const h = hash(k); const isNew = !h.has(f); h.set(f, String(v)); return isNew ? 1 : 0; },
    HSETNX: (k, f, v) => { const h = hash(k); if (h.has(f)) return 0; h.set(f, String(v)); return 1; },
    HINCRBY: (k, f, n) => { const h = hash(k); const v = Number(h.get(f) || 0) + Number(n); h.set(f, String(v)); return v; },
    INCR: (k) => { const v = Number(data.get(k) || 0) + 1; data.set(k, v); return v; },
    DECR: (k) => { const v = Number(data.get(k) || 0) - 1; data.set(k, v); return v; },
    EXPIRE: () => 1,
  };
  async function redis(list) {
    return list.map(([name, ...args]) => {
      if (!commands[name]) throw new Error(`memory redis: ${name} not supported`);
      return commands[name](...args);
    });
  }
  redis.data = data;
  return redis;
}

module.exports = { memoryRedis };
