export function withoutMiddle(text, longest) {
  if (text.length <= longest) return text;
  return `${text.slice(0, longest / 2)} [cut] ${text.slice(-longest / 2)}`;
}

function takeWithin(entries, budget) {
  let used = 0;
  const end = entries.findIndex((entry) => (used += entry.length + 1) > budget);
  return end === -1 ? entries : entries.slice(0, end);
}

export function openingAndLatest(entries, budget) {
  const whole = takeWithin(entries, budget);
  if (whole.length === entries.length) return entries;
  const opening = takeWithin(entries, budget / 2);
  const latest = takeWithin(entries.slice(opening.length).reverse(), budget / 2).reverse();
  const missing = entries.length - opening.length - latest.length;
  return [...opening, `[${missing} left out here]`, ...latest];
}
