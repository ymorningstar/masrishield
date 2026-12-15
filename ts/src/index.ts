/** MasriShield TypeScript mirror. Keep behavior byte-identical to the Python package. */

export type Kind = "national_id" | "mobile" | "iban" | "card" | "email";

export interface Entity {
  type: Kind;
  value: string;
  start: number;
  end: number;
}

export interface Token {
  placeholder: string;
  type: Kind;
  original: string;
}

export interface Redaction {
  text: string;
  entities: Entity[];
  tokens: Token[];
  counts: Record<string, number>;
  elapsedMs: number;
}

const ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩";
const EXTENDED_ARABIC_INDIC = "۰۱۲۳۴۵۶۷۸۹";
const DIGITS: Record<string, string> = {};
[...ARABIC_INDIC].forEach((ch, i) => {
  DIGITS[ch] = String(i);
});
[...EXTENDED_ARABIC_INDIC].forEach((ch, i) => {
  DIGITS[ch] = String(i);
});
const BIDI = new Set([..."؜‎‏‪‫‬‭‮⁦⁧⁨⁩"]);
const SEPARATORS: Record<string, string> = { "٫": ".", "٬": ",", "،": "," };

const NATIONAL_ID = /(?<!\d)([23]\d{13})(?!\d)/g;
const MOBILE = /(?<![0-9])(?:\+?20[\s-]?|0)?1[0125](?:[\s-]?\d){8}(?!\d)/g;
const IBAN_CANDIDATE = /(?<![A-Z0-9])(?:EG|SA)(?:[ ]?[A-Z0-9]){2,40}/g;
const CARD_CANDIDATE = /(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)/g;
const EMAIL = /(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+(?![\w-])/g;

const GOVERNORATES = new Set([
  1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23,
  24, 25, 26, 27, 28, 29, 31, 32, 33, 34, 35,
]);

export function normalizeWithMap(text: string): { text: string; map: number[] } {
  let output = "";
  const map: number[] = [];
  for (let index = 0; index < text.length; index += 1) {
    let char = text[index]!;
    if (BIDI.has(char)) continue;
    if (char in DIGITS) char = DIGITS[char]!;
    else if (char in SEPARATORS) char = SEPARATORS[char]!;
    else if (char === "−") char = "-";
    for (const result of char.normalize("NFKC")) {
      output += result;
      map.push(index);
    }
  }
  return { text: output, map };
}

export function egyptNationalIdValid(value: string): boolean {
  if (!/^[23]\d{13}$/.test(value)) return false;
  const century = value[0] === "2" ? 1900 : 2000;
  const year = century + Number(value.slice(1, 3));
  const month = Number(value.slice(3, 5));
  const day = Number(value.slice(5, 7));
  const probe = new Date(Date.UTC(year, month - 1, day));
  if (probe.getUTCFullYear() !== year || probe.getUTCMonth() !== month - 1 || probe.getUTCDate() !== day) {
    return false;
  }
  return GOVERNORATES.has(Number(value.slice(7, 9)));
}

export function canonicalMobile(value: string): string {
  const ascii = [...value].map((char) => DIGITS[char] ?? char).join("");
  let digits = ascii.replace(/\D/g, "");
  if (digits.startsWith("20")) digits = `0${digits.slice(2)}`;
  if (!digits.startsWith("0")) digits = `0${digits}`;
  return digits;
}

export function mobileValid(value: string): boolean {
  const digits = canonicalMobile(value);
  return /^01[0125]\d{8}$/.test(digits);
}

export function luhnValid(digits: string): boolean {
  if (!/^\d{13,19}$/.test(digits)) return false;
  let total = 0;
  let double = false;
  for (let index = digits.length - 1; index >= 0; index -= 1) {
    let digit = Number(digits[index]);
    if (double) {
      digit *= 2;
      if (digit > 9) digit -= 9;
    }
    total += digit;
    double = !double;
  }
  return total % 10 === 0;
}

export function ibanValid(value: string): boolean {
  const compact = value.toUpperCase().replace(/[^A-Z0-9]/g, "");
  const shape = compact.startsWith("EG")
    ? compact.length === 29
    : compact.startsWith("SA")
      ? compact.length === 24
      : false;
  if (!shape || !/^\d{2}$/.test(compact.slice(2, 4))) return false;
  const rearranged = compact.slice(4) + compact.slice(0, 4);
  let numeric = "";
  for (const char of rearranged) {
    numeric += /[A-Z]/.test(char) ? String(char.charCodeAt(0) - 55) : char;
  }
  let remainder = 0;
  for (const digit of numeric) remainder = (remainder * 10 + Number(digit)) % 97;
  return remainder === 1;
}

function add(entities: Entity[], entity: Entity): void {
  if (entities.some((item) => !(entity.end <= item.start || entity.start >= item.end))) return;
  entities.push(entity);
}

export function detect(text: string): Entity[] {
  const { text: normalized, map } = normalizeWithMap(text);
  const entities: Entity[] = [];
  for (const match of normalized.matchAll(NATIONAL_ID)) {
    const value = match[1]!;
    if (!egyptNationalIdValid(value)) continue;
    add(entities, {
      type: "national_id",
      value,
      start: map[match.index!]!,
      end: map[match.index! + match[0].length - 1]! + 1,
    });
  }
  for (const match of normalized.matchAll(MOBILE)) {
    if (!mobileValid(match[0])) continue;
    add(entities, {
      type: "mobile",
      value: canonicalMobile(match[0]),
      start: map[match.index!]!,
      end: map[match.index! + match[0].length - 1]! + 1,
    });
  }
  for (const match of normalized.matchAll(IBAN_CANDIDATE)) {
    const parts = match[0].split(" ");
    let chosen: { trial: string; first: number; last: number } | null = null;
    for (let first = 0; first < parts.length && chosen === null; first += 1) {
      for (let last = parts.length; last > first; last -= 1) {
        const trial = parts.slice(first, last).join("");
        if (ibanValid(trial)) {
          chosen = { trial, first, last };
          break;
        }
      }
    }
    if (chosen === null) continue;
    const source = parts.slice(chosen.first, chosen.last).join(" ");
    const offset = parts.slice(0, chosen.first).reduce((sum, part) => sum + part.length + 1, 0);
    const startIndex = match.index! + offset;
    const compact = chosen.trial.toUpperCase().replace(/[^A-Z0-9]/g, "");
    add(entities, {
      type: "iban",
      value: compact,
      start: map[startIndex]!,
      end: map[startIndex + source.length - 1]! + 1,
    });
  }
  const taken = entities.map((item) => [item.start, item.end] as const);
  for (const match of normalized.matchAll(CARD_CANDIDATE)) {
    const digits = match[0].replace(/\D/g, "");
    if (!luhnValid(digits)) continue;
    const start = map[match.index!]!;
    const end = map[match.index! + match[0].length - 1]! + 1;
    if (taken.some(([left, right]) => !(end <= left || start >= right))) continue;
    add(entities, { type: "card", value: digits, start, end });
  }
  for (const match of normalized.matchAll(EMAIL)) {
    add(entities, {
      type: "email",
      value: match[0].toLowerCase(),
      start: map[match.index!]!,
      end: map[match.index! + match[0].length - 1]! + 1,
    });
  }
  return entities.sort((left, right) => left.start - right.start || left.end - right.end);
}

const KIND_LABELS: Record<Kind, string> = {
  national_id: "NID",
  mobile: "MOB",
  iban: "IBAN",
  card: "CARD",
  email: "EMAIL",
};

export function redact(text: string, prefix = "MS", measure = true): Redaction {
  const started = measure ? performance.now() : 0;
  const entities = detect(text);
  let safe = prefix;
  while (text.includes(`[[${safe}-`)) safe += "X";
  const counters: Record<string, number> = {};
  const tokens: Token[] = [];
  let cursor = 0;
  let output = "";
  for (const entity of entities) {
    const label = KIND_LABELS[entity.type];
    counters[label] = (counters[label] ?? 0) + 1;
    const placeholder = `[[${safe}-${label}-${counters[label]}]]`;
    tokens.push({ placeholder, type: entity.type, original: text.slice(entity.start, entity.end) });
    output += text.slice(cursor, entity.start) + placeholder;
    cursor = entity.end;
  }
  output += text.slice(cursor);
  const counts: Record<string, number> = {};
  for (const entity of entities) counts[entity.type] = (counts[entity.type] ?? 0) + 1;
  return {
    text: output,
    entities,
    tokens,
    counts,
    elapsedMs: measure ? performance.now() - started : 0,
  };
}

export function restore(text: string, tokens: Token[]): string {
  let output = text;
  for (const token of [...tokens].sort((a, b) => b.placeholder.length - a.placeholder.length)) {
    output = output.split(token.placeholder).join(token.original);
  }
  return output;
}
