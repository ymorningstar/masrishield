import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import {
  detect,
  egyptNationalIdValid,
  ibanValid,
  luhnValid,
  redact,
  restore,
} from "../src/index";

interface Case {
  input: string;
  redacted: string;
  entities: { type: string; value: string; start: number; end: number }[];
  tokens: { placeholder: string; type: string; original: string }[];
}

const fixturePath = fileURLToPath(new URL("../../fixtures/parity.json", import.meta.url));
const cases: Case[] = JSON.parse(readFileSync(fixturePath, "utf8")).cases;

describe("Python/TypeScript parity fixtures", () => {
  for (const [index, item] of cases.entries()) {
    it(`matches the Python result for case ${index + 1}`, () => {
      const entities = detect(item.input);
      expect(entities).toEqual(item.entities);
      const result = redact(item.input, "MS", false);
      expect(result.text).toBe(item.redacted);
      expect(result.tokens).toEqual(item.tokens);
      expect(restore(result.text, result.tokens)).toBe(item.input);
    });
  }
});

describe("Egyptian validators", () => {
  it("accepts structurally valid national IDs and rejects impossible dates", () => {
    expect(egyptNationalIdValid("29801011234567")).toBe(true);
    expect(egyptNationalIdValid("29802301234567")).toBe(false);
    expect(egyptNationalIdValid("19801011234567")).toBe(false);
  });

  it("checks Luhn and IBAN mod-97", () => {
    expect(luhnValid("4111111111111111")).toBe(true);
    expect(luhnValid("4111111111111112")).toBe(false);
    expect(ibanValid("EG801234567890123456789012345")).toBe(true);
    expect(ibanValid("EG811234567890123456789012345")).toBe(false);
    expect(ibanValid("SA2612345678901234567890")).toBe(true);
  });
});
