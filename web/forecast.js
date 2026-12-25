// Same rule as src/whatsleft/domain/forecast.py. tests/test_browser_parity.py keeps the two equal.
export const ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"];

const EMPTY = { total: 0, picks: ROLES.map(() => ({})), bans: {}, gone: {} };

const chances = (counts, name) => counts.total - (counts.gone[name] ?? 0);

function leagueRate(league, role, name) {
  const open = chances(league, name);
  return open > 1e-9 ? (league.picks[role][name] ?? 0) / open : 0;
}

function roleShare(league, role, name) {
  const everywhere = league.picks.reduce((sum, table) => sum + (table[name] ?? 0), 0);
  return everywhere > 0 ? (league.picks[role][name] ?? 0) / everywhere : 0;
}

/** Probability of each champion that is left, highest first: [[name, p], ...] */
export function forecast({ params, league, teams }, team, role, used = [], banned = []) {
  const counts = team && Object.hasOwn(teams, team) ? teams[team] : EMPTY; // no team: the league as a whole
  const taken = new Set([...used, ...banned]);
  const names = new Set([...Object.keys(league.picks[role]), ...Object.keys(counts.picks[role])]);
  const scores = [];
  for (const name of names) {
    if (taken.has(name)) continue;
    const evidence = (counts.picks[role][name] ?? 0)
      + params.ban_credit * (counts.bans[name] ?? 0) * roleShare(league, role, name)
      + params.league_weight * leagueRate(league, role, name);
    const rate = evidence / (chances(counts, name) + params.league_weight);
    if (rate > 0) scores.push([name, rate ** params.sharpness]);
  }
  const total = scores.reduce((sum, [, s]) => sum + s, 0);
  return scores.map(([name, s]) => [name, s / total])
    .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
}

/** What one ban does: chance removed, and who gains most from it. */
export function banEffect(tables, team, role, name, used = [], banned = []) {
  const before = new Map(forecast(tables, team, role, used, banned));
  const after = forecast(tables, team, role, used, [...banned, name]);
  const gains = after.map(([n, p]) => [n, p - before.get(n)]).sort((a, b) => b[1] - a[1]);
  return { removed: before.get(name) ?? 0, next: after.slice(0, 3), gains: gains.slice(0, 3) };
}

/** Where this team really differs from everyone else: its forecast minus the league's, biggest first. */
export function habits(tables, team, role, used = [], banned = []) {
  const everyone = new Map(forecast(tables, null, role, used, banned));
  return forecast(tables, team, role, used, banned)
    .map(([name, p]) => ({ name, team: p, league: everyone.get(name) ?? 0 }))
    .sort((a, b) => (b.team - b.league) - (a.team - a.league));
}
