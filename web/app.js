/* What's Left, the page itself. The forecast rule lives in forecast.js and is shared with the Python side. */
import { ROLES, forecast, habits } from "./forecast.js";

/* index.html looks after the page (theme button, warning, Try again) until this line runs. The theme button stays there. */
window.started = true;

/* Names load on their own, so a champion you typed stays on screen even when the forecast tables do not arrive. */
const read = async (name) => {
  const answer = await fetch(`data/${name}.json`, { cache: "no-cache" });
  if (!answer.ok) throw new Error(`${name}: ${answer.status}`);
  return answer.json();
};
let NAMES_FILE = { champions: [], teams: [] };
const loadNames = async () => { try { NAMES_FILE = await read("names"); } catch (problem) { console.error(problem); } };
await loadNames();
let TABLES = null, REPLAYS = null, SCORES = null, LOAD_FAILED = false;
const loadTables = async () => { [TABLES, REPLAYS, SCORES] = await Promise.all([read("tables"), read("replays"), read("scores")]); };
try {
  await loadTables();
} catch (problem) {
  LOAD_FAILED = true;
  console.error(problem);
}
// A real series where only one of the five regulars in a role is left.
const FEW = { series: "2026 Season World Championship/Play-In_Round 1_1", team: "Karmine Corp" };

const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => s.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`), pct = (p) => `${Math.round(p * 100)}%`, said = (p) => p < 0.05 ? `${(p * 100).toFixed(1)}%` : pct(p), one = (p) => `${(p * 100).toFixed(1)}%`, num = (n) => n.toLocaleString("en-US");
const short = (t) => t.replace(/ \(.*\)/, "");
const day = (d, y) => new Date(d + "T00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", year: y ? "numeric" : undefined, timeZone: "UTC" });
const query = new URLSearchParams(location.search), PRESET = query.get("state") || "";
const FEWEST = 30; // below this many earlier calls we show the count, never a percent

/* ---- track record of calls like this one ---- */
/** With bans entered we answer from the runs where this game's bans were known too, not from the ban-free ones. */
/** Record for as many bans as were entered: one ban known is far weaker than all ten. */
const banned = () => SCORES.test_by_bans[Math.min(S.bans.length, 10)];
function bins(game) {
  if (S.bans.length) { const a = banned(); return (game ? a.by_game[game] : a).bins; }
  return (game ? SCORES.test_by_game[game] : SCORES.test).forecast.bins;
}
const top3 = (g) => S.bans.length ? banned().by_game[g].top3 : SCORES.test_by_game[g].forecast.top3;
function record(game, p) {
  if (p < 0.05) return null;
  return bins(game).find((b) => p >= b.from - 1e-9 && (p < b.from + 0.1 - 1e-9 || b.from >= 0.9 - 1e-9)) ?? { claims: 0 };
}
function recordText(game, p) {
  const r = record(game, p);
  if (!r) return "under 5%, not checked";
  return r.claims < FEWEST ? `only ${r.claims} calls like this before` : `came true <b>${pct(r.observed)}</b> of ${num(r.claims)}`;
}
function bar(said, r, scale) {
  const real = r && r.claims >= FEWEST ? r.observed : null, w = (x) => `${Math.min(100, x / scale * 100).toFixed(2)}%`;
  return `<span class="bar ${real === null ? "none" : ""}">${real === null ? "" : `<i class="said" style="width:${w(said)}"></i><i class="real" style="width:${w(real)}"></i>`}<i class="tick" style="left:${w(said)}"></i></span>`;
}

/* ---- state ---- */
const byGame = (series) => series.slice(1).map((g, i) => g.used_before.filter((n) => !series[i].used_before.includes(n)));
let EXAMPLE, example, KEYS;
/** Everything that hangs off the replays; run again when a retry brings them in. */
function fromReplays() {
  EXAMPLE = REPLAYS ? Object.entries(REPLAYS).find(([, v]) => v[0]?.date === "2026-05-23")?.[0] ?? null : null;
  example = EXAMPLE ? byGame(REPLAYS[EXAMPLE]) : [[], [], [], []];
  KEYS = Object.keys(REPLAYS ?? {}).sort((a, b) => REPLAYS[b][0].date.localeCompare(REPLAYS[a][0].date));
}
fromReplays();
let TEAMS, NAMES;
/** Teams to choose from and champions to type; run again when a retry brings them in. */
function fromNames() {
  TEAMS = NAMES_FILE.teams.length ? NAMES_FILE.teams : Object.keys(TABLES?.teams ?? {});
  NAMES = NAMES_FILE.champions.length ? NAMES_FILE.champions
    : [...new Set((TABLES?.league.picks ?? []).flatMap((t) => Object.keys(t)))].sort();
}
fromNames();
const firstTeam = () => TEAMS.includes("FlyQuest") ? "FlyQuest" : TEAMS[0] ?? "";
const S = { team: firstTeam(), game: EXAMPLE ? 3 : 1, gone: [[...example[0]], [...example[1]], [], []], bans: [], example: !!EXAMPLE, broken: LOAD_FAILED, open: {}, all: {}, msg: "", hit: "", past: EXAMPLE, cal: 0 };
if (PRESET === "empty") Object.assign(S, { game: 1, gone: [[], [], [], []], example: false });
if (PRESET === "ban") S.bans = ["Syndra"];
if (PRESET === "game5") Object.assign(S, { game: 5, gone: example.map((x) => [...x]) });
if (PRESET === "partial") Object.assign(S, { gone: [[...example[0]], example[1].slice(0, 6), [], []], example: false });
if (PRESET === "few" && REPLAYS) { const s = byGame(REPLAYS[FEW.series]); Object.assign(S, { team: FEW.team, game: s.length + 1, gone: [0, 1, 2, 3].map((i) => s[i] ?? []), example: false }); }
if (PRESET === "broken") S.broken = true;
/* A refresh keeps what you entered. Links with ?state= open that state instead and save nothing. */
const SAVED = (() => { try { return PRESET ? {} : JSON.parse(localStorage.getItem("whatsleft") ?? "{}"); } catch { return {}; } })();
if (SAVED.gone?.length === 4 && SAVED.gone.every(Array.isArray) && (!TEAMS.length || TEAMS.includes(SAVED.team))) {
  Object.assign(S, { team: SAVED.team, game: Math.min(5, Math.max(1, +SAVED.game || 1)), gone: SAVED.gone.map((g) => g.slice(0, 10)), bans: (SAVED.bans ?? []).slice(0, 10), example: !!SAVED.example && !!EXAMPLE });
}
const save = () => { if (PRESET) return; try { localStorage.setItem("whatsleft", JSON.stringify({ team: S.team, game: S.game, gone: S.gone, bans: S.bans, example: S.example, theme: document.documentElement.dataset.theme })); } catch { /* private mode: nothing kept, nothing breaks */ } };
const used = () => S.gone.slice(0, S.game - 1).flat();
const plain = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
// What coaches type in a hurry.
const SHORT = { j4: "Jarvan IV", lb: "LeBlanc", gp: "Gangplank", ww: "Warwick", asol: "Aurelion Sol", mf: "Miss Fortune", tf: "Twisted Fate", tk: "Tahm Kench", mundo: "Dr. Mundo", kog: "Kog'Maw", cass: "Cassiopeia", kass: "Kassadin", morg: "Morgana", naut: "Nautilus", ez: "Ezreal", xin: "Xin Zhao", yi: "Master Yi", ks: "Kai'Sa", rek: "Rek'Sai" };
function find(q) {
  const k = plain(q); if (!k) return [];
  const score = (n) => SHORT[k] === n ? -1 : plain(n).startsWith(k) ? 0 : n.split(/[\s'’]+/).some((w) => plain(w).startsWith(k)) ? 1 : n.split(" ").map((w) => w[0]).join("").toLowerCase() === k ? 1 : 9;
  return NAMES.map((n) => [score(n), n]).filter((x) => x[0] < 9).sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : 1)).slice(0, 6).map((x) => x[1]);
}
/** Row that the next typed champion goes to: first unfinished game, else the game just played, skipping games already full. */
const target = () => { let i = S.gone.slice(0, S.game - 1).findIndex((g) => g.length < 10); if (i >= 0) return i + 1; let t = S.game; while (t <= 4 && S.gone[t - 1].length >= 10) t++; return t; };
const wentIn = (name) => S.gone.slice(0, Math.max(S.game - 1, Math.min(target(), 4))).findIndex((g) => g.includes(name)) + 1;

function add(name) {
  const was = wentIn(name); S.hit = "";
  if (was) { S.msg = `<b>${esc(name)}</b> already went in game ${was}. Nothing changed.`; S.hit = name; return false; }
  const t = target(); if (t > 4) return false;
  const moved = t >= S.game; if (moved) { S.game = t + 1; S.bans = []; }
  S.gone[t - 1].push(name); S.bans = S.bans.filter((b) => b !== name); S.example = false;
  const n = S.gone[t - 1].length; S.msg = n === 10 ? `Game ${t} is complete.` : `<b>${esc(name)}</b> is gone. ${10 - n} to go for game ${t}.`;
  return true;
}

/* ---- next game ---- */
/** Regular: at least 5% of the team's recent picks in that role (recent games weigh more). */
function regulars(team, i) { const p = TABLES.teams[team].picks[i], all = Object.values(p).reduce((a, b) => a + b, 0); return Object.keys(p).filter((n) => p[n] / all >= 0.05); }
function call() {
  const u = used(); let best = null;
  ROLES.forEach((r, i) => { const top = forecast(TABLES, S.team, i, u, S.bans)[0]; if (top && (!best || top[1] > best.p)) best = { r, n: top[0], p: top[1] }; });
  if (!best) return "";
  const r = record(S.game, best.p), t = esc(short(S.team));
  const like = !r || r.claims < FEWEST ? `Only ${r?.claims ?? 0} earlier calls were that high in game ${S.game}, too few to check.` : `Calls like that in game ${S.game} came true <b>${pct(r.observed)}</b> of the time, out of ${num(r.claims)}.`;
  return `<section class="call"><div><h1 tabindex="-1">${t}, game&nbsp;${S.game}: ${esc(best.n)} ${best.r.toLowerCase()} is the likeliest pick.</h1><p>We say <b>${pct(best.p)}</b>. ${like}${S.game === 5 ? " Game 5 is where we are weakest: use this as a shortlist, not an answer." : ""}</p></div>
  <div class="key" aria-hidden="true"><span><i class="k3"></i>What we say</span><span><i class="k1"></i>How often calls like it came true</span><span><i class="k2"></i>Said, but did not happen</span></div></section>`;
}
function role(name, i) {
  const u = used(), now = forecast(TABLES, S.team, i, u, S.bans), before = new Map(forecast(TABLES, S.team, i, u)), here = S.bans.filter((b) => (before.get(b) ?? 0) >= 0.01);
  const played = regulars(S.team, i), left = played.filter((n) => !u.includes(n) && !S.bans.includes(n)).length, low = left <= 2;
  const habit = habits(TABLES, S.team, i, u, S.bans)[0], stands = habit && habit.team - habit.league >= 0.03;
  const rows = now.slice(0, 5).map(([n, p]) => {
    const up = here.length ? Math.round(p * 100) - Math.round((before.get(n) ?? 0) * 100) : 0;
    return `<button class="pick" data-key="${i}:${esc(n)}" data-ban="${esc(n)}"><span class="l1"><span class="n">${esc(n)}</span><span class="p">${up > 0 ? `<em>was ${pct(before.get(n))}</em>` : ""}${said(p)}</span></span>${bar(p, record(S.game, p), Math.max(0.5, now[0][1]))}<span class="l2"><span>${recordText(S.game, p)}</span><span class="do">Ban</span></span></button>`;
  }).join("");
  return `<section class="role ${S.all[i] ? "all" : ""}" data-role="${i}"><h2>${name}</h2><p class="pool ${low ? "low" : ""}">${low ? `Only ${left} of their ${played.length} regulars left. The rest leans on what the league picks.` : `${left} of their ${played.length} regulars left`}</p>${rows}<button class="more" data-more="${i}">Show 2 more</button>
  ${here.map((b) => `<div class="banned"><button data-unban="${esc(b)}"><span><s>${esc(b)}</s> banned</span><u>Undo</u></button></div>`).join("")}
  <p class="habit">${stands ? `<b>${esc(habit.name)} is their habit</b>${pct(habit.team)} for them, ${habit.league < 0.005 ? "under 1%" : pct(habit.league)} across the league` : "No pick here stands out from the league."}</p></section>`;
}
function setup() {
  const t = target(), over = t > 4, n = over ? 0 : S.gone[t - 1].length;
  return `<p class="tag">Every champion played is gone. See what they have left, and how much to trust it.</p><section class="setup"><div class="side"><div><label class="label" for="team">Opponent</label><select class="field" id="team">${[...TEAMS].sort().map((x) => `<option value="${esc(x)}" ${x === S.team ? "selected" : ""}>${esc(short(x))}</option>`).join("")}</select></div>
  <div><span class="label" id="gl">Next game${SCORES ? ", and how often the pick was in our top 3" : ""}</span><div class="games" role="group" aria-labelledby="gl">${[1, 2, 3, 4, 5].map((g) => `<button data-game="${g}" aria-pressed="${g === S.game}">${g}${SCORES ? `<small>${pct(top3(g))}</small>` : ""}</button>`).join("")}</div></div></div>
  <div><div class="entry"><label class="label" for="type">Champions already played, by either team</label><input class="field" id="type" role="combobox" aria-expanded="false" aria-controls="list" aria-autocomplete="list" autocomplete="off" autocapitalize="off" spellcheck="false" ${over ? "disabled" : ""} ${S.hit ? 'aria-invalid="true"' : ""} placeholder="${over ? "All four games are in" : `Type a name from game ${t}, then Enter`}">${used().length ? `<button class="text" data-clear>Start empty</button>` : `<button class="text" data-example>Show an example</button>`}<ul class="list" id="list" role="listbox" hidden></ul></div>
  <p class="msg" role="status">${S.msg || (S.example ? `<span class="soft">Example: game${S.game > 2 ? `s 1 ${S.game > 3 ? "to" : "and"} ${S.game - 1}` : " 1"} of Cloud9 v FlyQuest, May 23. The forecast uses matches through Nov 14, 2026.</span>` : used().length ? "" : `<span class="soft">Nothing is gone yet. This is their game 1 forecast.</span>`)}</p>
  ${S.game > 1 ? `<ol class="gone">${S.gone.slice(0, S.game - 1).map((g, i) => { const open = S.open[i] ?? (g.length < 10 || g.includes(S.hit)); return `<li class="${open ? "" : "shut"}"><h3><button class="text fold" data-fold="${i}" aria-expanded="${open}" style="text-decoration:none;min-height:0;text-align:left;font-weight:650"><span>Game ${i + 1} <small>${g.length === 10 ? "10 gone" : `${g.length} of 10`}</small></span><small class="phone">${open ? "Hide" : "Show"}</small></button></h3><div class="names">${g.length ? g.map((x) => `<button data-take="${esc(x)}" class="${x === S.hit ? "hit" : ""}" aria-label="${esc(x)}, gone. Press to put back">${esc(x)}</button>`).join("") : `<span class="soft">Nothing entered yet</span>`}</div></li>`; }).join("")}</ol>` : ""}</div></section>`;
}
function next() {
  const bans = S.bans.length ? `<div class="bans"><span>Trying ${S.bans.length} ban${S.bans.length > 1 ? "s" : ""}. Track records now come from ${num(banned().forecasts)} forecasts made with ${S.bans.length === 1 ? "only the first ban" : `the first ${Math.min(S.bans.length, 10)} bans`} known.</span><button class="text" data-nobans>Clear bans</button></div>` : "";
  return setup() + (S.broken ? broke() : call() + bans + `<div class="roles">${ROLES.map(role).join("")}</div><p class="note">Regular: at least 5% of their recent picks in that role. Press a champion to ban it and see who moves up.</p>`);
}

const broke = () => `<section class="broke"><h2>The forecast tables did not load.</h2><p>We show no numbers rather than old ones. The champions you typed are still here.</p><button class="btn" data-retry>Try again</button></section>`;

/* ---- past series ---- */
const YES = `<svg aria-hidden="true" viewBox="0 0 13 13" fill="none" stroke="currentColor" stroke-width="2.6"><path d="m1 7 4 4 7-9"/></svg>`, NO = `<svg aria-hidden="true" viewBox="0 0 13 13" fill="none" stroke="currentColor" stroke-width="2"><path d="m2 2 9 9m0-9-9 9"/></svg>`;
const foe = (g) => Object.keys(g.teams).find((t) => t !== "Cloud9"), held = (g) => g.teams[foe(g)].roles.filter((r) => r.forecast.slice(0, 3).some((f) => f[0] === r.actual)).length;
const wins = (v) => { const w = v.filter((g) => g.winner === "Cloud9").length; return [w, v.length - w]; };
function past() {
  const v = REPLAYS[S.past], t = foe(v[0]), [w, l] = wins(v), counts = v.map(held), at = KEYS.indexOf(S.past);
  return `<div class="past"><nav class="series" aria-label="Series"><h2><span>Cloud9 in 2026</span><span>Right of 5, by game</span></h2>${KEYS.map((k) => { const x = REPLAYS[k], [a, b] = wins(x); return `<a href="#past" data-past="${esc(k)}" ${k === S.past ? 'aria-current="true"' : ""}><span class="soft">${day(x[0].date)}</span><span><b>${esc(short(foe(x[0])))}</b> <span class="soft">${a}–${b}</span></span><span class="h">${x.map(held).join("")}</span></a>`; }).join("")}</nav>
  <section class="show"><div class="pickone"><button data-step="1" aria-label="Earlier series" ${at === KEYS.length - 1 ? "disabled" : ""}>‹</button><select class="field" id="pastsel" aria-label="Series">${KEYS.map((k) => { const x = REPLAYS[k], [a, b] = wins(x); return `<option value="${esc(k)}" ${k === S.past ? "selected" : ""}>${day(x[0].date)}, ${esc(short(foe(x[0])))} ${a}–${b}</option>`; }).join("")}</select><button data-step="-1" aria-label="Later series" ${at === 0 ? "disabled" : ""}>›</button></div>
  <h1 tabindex="-1">Cloud9 ${w}–${l} ${esc(short(t))}: ${counts.reduce((a, b) => a + b)} of ${v.length * 5} picks were in our top 3.</h1><p>${esc(v[0].event)}, ${day(v[0].date, 1)}. Each forecast used only matches played before that game. Under each role: our top 3, then what ${esc(short(t))} really played.</p>
  <div class="grid"><div class="g head"><span></span>${ROLES.map((r) => `<span>${r}</span>`).join("")}</div>${v.map((g, gi) => `<div class="g"><div><h3>Game ${g.n}</h3><p class="w">${esc(short(g.winner))} won</p><p class="big">${counts[gi]}<small> of 5</small></p></div>${g.teams[t].roles.map((r, i) => { const top = r.forecast.slice(0, 3), ok = top.some((f) => f[0] === r.actual); return `<div class="cell"><span class="r">${ROLES[i]}</span><ol aria-label="We said">${top.map((f) => `<li class="${f[0] === r.actual ? "on" : ""}"><span>${esc(f[0])}</span><span>${pct(f[1])}</span></li>`).join("")}</ol><div><p class="act ${ok ? "y" : ""}">${ok ? YES : NO}<span><span class="sr">${ok ? "In our top 3: " : "Missed: "}</span>${esc(r.actual)}</span></p>${ok ? "" : `<p class="of">we said ${r.actual_p < 0.005 ? "under 1%" : pct(r.actual_p)}</p>`}</div></div>`; }).join("")}</div>`).join("")}</div></section></div>`;
}

/* ---- how often right ---- */
function right() {
  const t = SCORES.test, by = SCORES.test_by_game, o = S.cal ? by[S.cal] : t, bins = o.forecast.bins, a = SCORES.test_after_bans;
  const m = (n, sub, x, us) => `<div class="m ${us ? "us" : ""}"><span>${n}<small>${sub}</small></span><span class="t"><i style="width:${(x / 0.7 * 100).toFixed(1)}%"></i></span><b>${one(x)}</b></div>`;
  return `<section class="lead"><h1 tabindex="-1">The league’s last two weeks tell you more than your opponent’s last 20 games.</h1><p>We forecast ${num(t.forecasts)} real picks from ${t.series} series in 2026. Settings were chosen on 2025 matches only.</p></section>
  <section class="sec first"><div><h2>Real pick in the top 3</h2><p>Per role, before any bans.</p></div><div>${m("Opponent’s last 20 games", "The usual sheet", t.sheet.top3)}${m("Same sheet, used champions crossed out", "The sheet, kept up to date", t.crossed_out.top3)}${m("What the league picked lately", "Used champions removed", t.league.top3)}${m("What’s Left", "League first, then their habits", t.forecast.top3, 1)}${m("What’s Left, once bans are in", `The crossed-out sheet gets ${one(a.crossed_out)}`, a.forecast, 1)}</div></section>
  <section class="sec"><div><h2>When we say 30%, does it happen 30% of the time?</h2><p>${["Mostly, up to 30%. Above that we are too sure of ourselves.", "Yes. In game 1 we are, if anything, too careful.", "Close. Game 2 holds up to 40%.", "Up to 20%. After that we overstate it.", "Only under 20%. Above that we overstate it.", "Not above 10%. We said 30 to 40% 168 times and were right 15% of the time."][S.cal]}</p></div><div><div class="seg" role="group" aria-label="Game">${["All", 1, 2, 3, 4, 5].map((g, i) => `<button data-cal="${i}" aria-pressed="${i === S.cal}">${i ? "" : ""}${g}</button>`).join("")}</div>${bins.map((b) => { const lo = Math.round(b.from * 100), few = b.claims < FEWEST; return `<div class="c"><span class="say">${lo || 5}–${lo + 10}%</span>${bar(b.stated, b, 0.7)}<span class="res">${few ? `<span class="soft">only ${b.claims}, too few to say</span>` : `came true <b>${pct(b.observed)}</b> <span class="soft">of ${num(b.claims)}</span>`}</span></div>`; }).join("")}</div></section>
  <section class="sec"><div><h2>It gets harder every game</h2><p>Top 3 holds the real pick. The lead is over the crossed-out sheet, with its 95% range.</p></div><div><table><thead><tr><th>Game</th><th class="wide">Series</th><th>Crossed out</th><th>League</th><th>What’s Left</th><th>Lead</th></tr></thead><tbody>${[1, 2, 3, 4, 5].map((g) => { const x = by[g], [d, lo, hi] = x.lead_over_crossed_out_top3, f = (n) => (n * 100).toFixed(1).replace("-", "−"); return `<tr><th scope="row">${g}</th><td class="wide">${x.series}</td><td>${one(x.crossed_out.top3)}</td><td>${one(x.league.top3)}</td><td class="b">${one(x.forecast.top3)}</td><td>${lo > 0 ? `+${f(d)} <span class="soft">(${f(lo)} to ${f(hi)})</span>` : `<b>Unclear</b> <span class="soft">(${f(lo)} to ${f(hi)})</span>`}</td></tr>`; }).join("")}</tbody></table></div></section>
  <section class="sec"><div><h2>Where not to trust it</h2></div><ul class="weak"><li><b>Game 5.</b> ${one(by[5].forecast.top3)} against ${one(by[5].crossed_out.top3)}, on ${by[5].series} series. We do not claim a lead. The league’s picks alone got ${one(by[5].league.top3)}.</li><li><b>High numbers late in a series.</b> In game 5 we said 30 to 40% and were right 15% of the time, out of 168.</li><li><b>Who wins.</b> We do not forecast it. Nothing in our data supports a number.</li><li><b>What we cannot see.</b> Scrims, roster changes and side choice are not in the data.</li></ul></section>
  <section class="sec"><div><h2>Is the match data right?</h2></div><p>We compared it with the official GRID records for 1,682 games. Every champion picked was the same.</p></section>`;
}

/** Try the tables again for real; only reload once they answer, so a failed retry keeps what was typed. */
async function retry(button) {
  if (PRESET === "broken") { S.broken = false; return draw("h1"); } // the shown-on-purpose state has nothing to fetch
  button.disabled = true;
  button.textContent = "Trying again…";
  const nameless = !NAMES_FILE.champions.length;
  if (nameless) await loadNames();
  const useNames = () => { fromNames(); if (!TEAMS.includes(S.team)) S.team = firstTeam(); };
  try {
    await loadTables();
    if (nameless) useNames();
    fromReplays();
    S.past ??= EXAMPLE;
    S.broken = false;
    draw("h1");
  } catch (problem) {
    console.error(problem);
    if (nameless && NAMES_FILE.champions.length) { useNames(); return draw("[data-retry]"); } // names came, tables did not: typing works now
    button.disabled = false;
    button.textContent = "Try again";
  }
}

/* ---- draw: rows slide to their new place, bars grow from their old width ---- */
const still = matchMedia("(prefers-reduced-motion: reduce)");
function draw(focus) {
  const page = location.hash.slice(1) || query.get("page") || "next", old = new Map($$(".pick").map((e) => [e.dataset.key, { y: e.getBoundingClientRect().top - e.parentNode.getBoundingClientRect().top, w: $$(".bar i", e).map((b) => [b.className, b.style.width, b.style.left]) }]));
  $("#app").innerHTML = page === "next" || !page ? next() : S.broken ? broke() : page === "past" ? past() : right();
  save();
  $$(".nav a").forEach((a) => a.hash === "#" + page ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  if (old.size && !still.matches) for (const e of $$(".pick")) {
    const was = old.get(e.dataset.key), t = { duration: 240, easing: "cubic-bezier(.2,.8,.2,1)" };
    if (!was) { e.animate([{ opacity: 0 }, { opacity: 1 }], t); continue; }
    const dy = was.y - (e.getBoundingClientRect().top - e.parentNode.getBoundingClientRect().top); if (dy) e.animate([{ transform: `translateY(${dy}px)` }, { transform: "none" }], t);
    for (const b of $$(".bar i", e)) { const x = was.w.find((q) => q[0] === b.className); if (x) b.animate([{ width: x[1] || undefined, left: x[2] || undefined }, { width: b.style.width || undefined, left: b.style.left || undefined }].map((k) => Object.fromEntries(Object.entries(k).filter((q) => q[1]))), t); }
  }
  if (focus) $(focus)?.focus({ preventScroll: true });
}
let pickAt = 0, found = [];
function suggest() {
  const i = $("#type"), l = $("#list"); found = find(i.value); pickAt = Math.min(pickAt, Math.max(0, found.length - 1));
  l.hidden = !i.value.trim(); i.setAttribute("aria-expanded", String(!l.hidden)); i.removeAttribute("aria-invalid");
  l.innerHTML = found.length ? found.map((n, k) => `<li role="option" id="o${k}" data-pick="${esc(n)}" aria-selected="${k === pickAt}"><span>${esc(n)}</span>${wentIn(n) ? `<small>went in game ${wentIn(n)}</small>` : ""}</li>`).join("") : `<li role="option" aria-disabled="true"><small>No champion starts with that</small></li>`;
  found.length ? i.setAttribute("aria-activedescendant", "o" + pickAt) : i.removeAttribute("aria-activedescendant");
}
const enter = (name) => { add(name); pickAt = 0; draw("#type"); };
/** Several names at once (pasted or typed with commas): add what we know, and say what we left out and why. */
function many(text) {
  const parts = text.split(/[,;\t\r\n]+/).map((x) => x.trim()).filter(Boolean), out = [];
  let n = 0;
  for (const x of parts) {
    const f = find(x)[0];
    if (!f) out.push(`${esc(x)} (no such champion)`);
    else if (add(f)) n++;
    else out.push(wentIn(f) ? `${esc(f)} (already in game ${wentIn(f)})` : `${esc(f)} (all four games are in)`);
  }
  S.hit = "";
  S.msg = `${n} champion${n === 1 ? "" : "s"} added.${out.length ? ` Left out: ${out.join(", ")}.` : ""}`;
  pickAt = 0; draw("#type");
}
// A text field drops line breaks on paste, so read the clipboard ourselves.
document.addEventListener("paste", (e) => { if (e.target.id !== "type") return; const t = e.clipboardData?.getData("text") ?? ""; if (!/[,;\t\r\n]/.test(t.trim())) return; e.preventDefault(); many(t); });
// A phone keyboard covers the lower half, and the browser only keeps the field itself in sight.
// So measure what is really visible, once the keyboard has settled and whenever the list opens, and lift the field if the list would not fit.
const LIST_ROOM = 260; // a list not open yet: six names, the most it shows
const seen = window.visualViewport;
function lift() {
  const i = $("#type"), l = $("#list");
  if (!seen || !i || document.activeElement !== i || seen.scale > 1.01 || innerHeight - seen.height < 120) return; // no keyboard up
  const end = l.hidden ? i.getBoundingClientRect().bottom + LIST_ROOM : l.getBoundingClientRect().bottom;
  if (end > seen.offsetTop + seen.height) i.scrollIntoView({ block: "start", behavior: "instant" });
}
let settling;
const settle = () => { clearTimeout(settling); settling = setTimeout(lift, 150); };
seen?.addEventListener("resize", settle);
document.addEventListener("focusin", (e) => { if (e.target.id === "type") settle(); });
document.addEventListener("input", (e) => {
  if (e.target.id !== "type") return;
  if (/[,;\t]/.test(e.target.value)) return many(e.target.value);
  pickAt = 0; suggest(); lift(); settle();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && !/INPUT|SELECT/.test(e.target.tagName) && $("#type")) { e.preventDefault(); return $("#type").focus(); }
  if (e.target.id !== "type") return;
  if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (found.length) { pickAt = (pickAt + (e.key === "ArrowDown" ? 1 : -1) + found.length) % found.length; suggest(); } }
  else if ((e.key === "Enter" || (e.key === "Tab" && e.target.value)) && found.length && e.target.value) { e.preventDefault(); enter(found[pickAt]); }
  else if (e.key === "Escape") { e.target.value = ""; suggest(); }
  else if (e.key === "Backspace" && !e.target.value) { const g = S.gone.slice(0, S.game - 1).filter((x) => x.length).pop(); if (g) { const n = g.pop(); S.example = false; S.hit = ""; S.msg = `<b>${esc(n)}</b> is back.`; draw("#type"); } }
});
document.addEventListener("click", (e) => {
  const b = e.target.closest("button,a,li[data-pick]"), d = b?.dataset;
  if (!b) return;
  if (d.pick) return enter(d.pick);
  if (d.ban) { const i = b.closest(".role").dataset.role; if (S.bans.length === 10) { S.msg = "A game has ten bans at most. Undo one to try another."; return draw(`[data-role="${i}"] [data-ban="${CSS.escape(d.ban)}"]`); } S.msg = ""; S.bans.push(d.ban); return draw(`[data-role="${i}"] [data-unban="${CSS.escape(d.ban)}"]`); }
  if (d.unban) { const i = b.closest(".role").dataset.role; S.bans = S.bans.filter((x) => x !== d.unban); return draw(`[data-role="${i}"] [data-ban="${CSS.escape(d.unban)}"]`); }
  if ("nobans" in d) { S.bans = []; return draw(".pick"); }
  if (d.game) { S.game = +d.game; S.msg = S.hit = ""; S.bans = []; if (S.example) example.forEach((g, i) => { if (i < S.game - 1) S.gone[i] = [...g]; }); return draw(`[data-game="${d.game}"]`); }
  if (d.take) { S.gone = S.gone.map((g) => g.filter((x) => x !== d.take)); S.example = false; S.hit = ""; S.msg = `<b>${esc(d.take)}</b> is back.`; return draw("#type"); }
  if (d.fold) { S.open[d.fold] = b.getAttribute("aria-expanded") !== "true"; return draw(`[data-fold="${d.fold}"]`); }
  if (d.more) { S.all[d.more] = true; return draw(`[data-role="${d.more}"] .pick:nth-of-type(4)`); }
  if ("clear" in d) { Object.assign(S, { game: 1, gone: [[], [], [], []], bans: [], example: false, msg: "", hit: "" }); return draw("#type"); }
  if ("example" in d && !EXAMPLE) { S.msg = "The example comes with the forecast tables. Press Try again first."; return draw("#type"); }
  if ("example" in d) { Object.assign(S, { team: "FlyQuest", game: 3, gone: [[...example[0]], [...example[1]], [], []], bans: [], example: true, msg: "", hit: "" }); return draw("#type"); }
  if ("retry" in d) return retry(b);
  if (d.past) { e.preventDefault(); S.past = d.past; const y = $(".series").scrollTop; draw(`[data-past="${CSS.escape(d.past)}"]`); $(".series").scrollTop = y; return; }
  if (d.step) { S.past = KEYS[KEYS.indexOf(S.past) + +d.step]; return draw(`[data-step="${d.step}"]`); }
  if (d.cal) { S.cal = +d.cal; return draw(`[data-cal="${d.cal}"]`); }
});
// pointerdown, not click: iPhone Safari sends no click from plain text
document.addEventListener("pointerdown", (e) => { const l = $("#list"); if (l && !l.hidden && !e.target.closest(".entry")) { l.hidden = true; $("#type").setAttribute("aria-expanded", "false"); } });
document.addEventListener("change", (e) => { if (e.target.id === "team") { S.team = e.target.value; S.bans = []; S.example = false; draw("#team"); } if (e.target.id === "pastsel") { S.past = e.target.value; draw("#pastsel"); } });
addEventListener("hashchange", () => { draw(); scrollTo(0, 0); show(); });
const show = () => { const l = $(".series"), a = l && $("[aria-current]", l); if (a) l.scrollTop = Math.max(0, a.offsetTop - l.clientHeight / 2); };
if (PRESET === "twice") add("Lee Sin");
draw();
show();
