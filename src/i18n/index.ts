import { zh, type Strings } from './zh';

// Chinese is the primary language. Other locales plug in here later and must cover every key of `zh`.
const LOCALES: Record<string, Strings> = { zh };

let current: Strings = zh;

export function setLocale(id: string): void {
  current = LOCALES[id] ?? zh;
}

export type StringKey = keyof Strings;

/** Look up a string; `{name}` placeholders are filled from `vars`. */
export function t(key: StringKey, vars?: Record<string, string | number>): string {
  let s: string = current[key];
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}
