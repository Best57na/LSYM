import type { BankCode } from "@/types/api";

// Same codes as backend/app/schemas/bank.py.
export const BANKS: { code: BankCode; label: string }[] = [
  { code: "kbank", label: "Kasikornbank (K PLUS)" },
  { code: "scb", label: "SCB" },
  { code: "bbl", label: "Bangkok Bank" },
  { code: "ktb", label: "Krungthai" },
  { code: "bay", label: "Krungsri" },
  { code: "ttb", label: "ttb" },
  { code: "gsb", label: "GSB (MyMo)" },
  { code: "baac", label: "BAAC" },
  { code: "kkp", label: "Kiatnakin Phatra" },
  { code: "cimb", label: "CIMB Thai" },
  { code: "uob", label: "UOB" },
  { code: "lhbank", label: "LH Bank" },
  { code: "truemoney", label: "TrueMoney" },
  { code: "other", label: "Other" },
];

export function bankLabel(code: BankCode | null): string | null {
  return code ? (BANKS.find((b) => b.code === code)?.label ?? code) : null;
}
