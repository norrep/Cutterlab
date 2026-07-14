const COMPACT_BENEFIT_RULES: { pattern: RegExp; label: string }[] = [
  { pattern: /détails.*préserv|moindres détails/i, label: "Détails préservés" },
  { pattern: /adaptée à l'argile|terre/i, label: "Découpe adaptée à l'argile" },
  { pattern: /convient.*pâte|pâte alimentaire/i, label: "Découpe adaptée à la pâte" },
  { pattern: /pâte créative|forme restera nette/i, label: "Forme nette dans la pâte" },
  { pattern: /argile polymère|détails tiendront/i, label: "Détails tenus dans la pâte" },
  { pattern: /renforc|robuste|déforme/i, label: "Structure renforcée" },
  { pattern: /nette et fiable|usage courant/i, label: "Découpe nette et fiable" },
  { pattern: /quotidien|heavy/i, label: "Outil robuste au quotidien" },
];

function firstSentence(text: string): string {
  const sentence = text.split(/[.!?]/)[0]?.trim() ?? text.trim();
  if (sentence.length <= 42) return sentence;
  return `${sentence.slice(0, 39).trim()}…`;
}

export function compactCompanionBenefit(message: string): string {
  const normalized = message.trim();
  if (!normalized) return normalized;

  for (const rule of COMPACT_BENEFIT_RULES) {
    if (rule.pattern.test(normalized)) {
      return rule.label;
    }
  }

  return firstSentence(normalized);
}

export function compactCompanionBenefits(messages: string[], max = 3): string[] {
  const seen = new Set<string>();
  const compact: string[] = [];

  for (const message of messages) {
    const short = compactCompanionBenefit(message);
    if (!short || seen.has(short)) continue;
    seen.add(short);
    compact.push(short);
    if (compact.length >= max) break;
  }

  return compact;
}
