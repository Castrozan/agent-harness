const CALL_WINDOW = 20;
const TOKEN_STEPS = [100_000, 200_000, 300_000];
const COMPACTION_FLOORS = [
  { compactions: 8, level: 3 },
  { compactions: 3, level: 2 },
  { compactions: 1, level: 1 },
];
const REPEATED_READS_THAT_RAISE_A_LEVEL = 2;
const LEVELS = [
  { name: "sharp", color: "green" },
  { name: "ok", color: "cyan" },
  { name: "fading", color: "yellow" },
  { name: "dumb", color: "red" },
];

export function rememberCall(recentCalls, readKey) {
  return [...recentCalls, readKey ?? ""].slice(-CALL_WINDOW);
}

export function countRepeatedReads(recentCalls) {
  const reads = recentCalls.filter(Boolean);
  return reads.length - new Set(reads).size;
}

export function declineLevel({ tokens = 0, compactions = 0, recentCalls = [] }) {
  if (!tokens && !compactions) return undefined;
  const repeatedReads = countRepeatedReads(recentCalls);
  const fromTokens = TOKEN_STEPS.filter((step) => tokens >= step).length;
  const fromCompactions =
    COMPACTION_FLOORS.find((floor) => compactions >= floor.compactions)?.level ?? 0;
  const raise = repeatedReads >= REPEATED_READS_THAT_RAISE_A_LEVEL ? 1 : 0;
  const level = Math.min(LEVELS.length - 1, Math.max(fromTokens, fromCompactions) + raise);
  const details = [
    tokens > 0 && `${Math.round(tokens / 1000)}k`,
    compactions > 0 && `${compactions}c`,
    repeatedReads > 0 && `${repeatedReads}r`,
  ].filter(Boolean);
  return { ...LEVELS[level], text: [LEVELS[level].name, ...details].join(" ") };
}
