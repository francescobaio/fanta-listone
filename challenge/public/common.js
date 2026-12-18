/* Helpers shared by the three pages (gioca, cambi, classifica). */
(function () {
  "use strict";

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === false || v == null) continue;
      if (k === "class") node.className = v;
      else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? "" : v);
    }
    for (const child of children.flat()) {
      if (child == null || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  const $ = (id) => document.getElementById(id);
  const signed = (n) => (n > 0 ? `+${n}` : String(n));
  const when = (iso) => new Date(iso).toLocaleString("it-IT",
    { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

  /** Time left until iso, in words; null once it has passed. */
  function left(iso) {
    const ms = new Date(iso) - new Date();
    if (ms <= 0) return null;
    const h = Math.floor(ms / 3600000);
    const d = Math.floor(h / 24);
    if (d >= 1) return `${d}g ${h % 24}h`;
    const m = Math.floor((ms % 3600000) / 60000);
    return h ? `${h}h ${m}m` : `${m} minuti`;
  }

  function ago(iso) {
    const minutes = Math.round((new Date() - new Date(iso)) / 60000);
    if (minutes < 1) return "adesso";
    if (minutes < 60) return `${minutes} min fa`;
    const hours = Math.round(minutes / 60);
    if (hours < 24) return `${hours} h fa`;
    return `${Math.round(hours / 24)} g fa`;
  }

  function voterId() {
    let id = localStorage.getItem("fanta-listone-voter");
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem("fanta-listone-voter", id);
    }
    return id;
  }

  /** The public id the leaderboard uses for this browser's voter (score_challenge.py's voter_hash). */
  async function publicId() {
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(voterId()));
    return "v" + Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("").slice(0, 16);
  }

  async function getJSON(url) {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) throw new Error(`${url}: ${response.status}`);
    return response.json();
  }

  const loadChallenge = () => getJSON("data/challenge.json");

  async function loadState() {
    try {
      return await getJSON(`/api/state?voter=${encodeURIComponent(voterId())}`);
    } catch (err) {
      return null;
    }
  }

  window.Fanta = { el, $, signed, when, left, ago, voterId, publicId, getJSON, loadChallenge, loadState };
})();
