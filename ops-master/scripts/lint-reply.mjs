#!/usr/bin/env node
/*
 * lint-reply.mjs: deterministic checker for a typed reply plan (schema version 2).
 *
 * Status: [PROPOSED]. New and unproven. Each binding's existing checker stays
 * authoritative until parity is shown on the regression suite
 * (references/evals-and-graduation.md). The canonical hash printed here is for
 * comparison only; the binding's own hash stays authoritative for approvals
 * until parity is proven.
 *
 * Rule catalogue owner: references/guards-and-plan.md (ids V1-V6, P1-P19,
 * B1-B13, C1, C2 and the warnings W1-W5). This file implements that catalogue
 * and owns no rule text. Plan shape: scripts/plan.schema.json.
 *
 * A pass is necessary and never sufficient to send. The dispatch gates decide
 * (references/guards-and-plan.md, "Dispatch gate order"). This script must
 * never be edited by an unattended run.
 *
 * Properties: pure Node ESM, no dependencies, no network, no file writes.
 * It reads only the paths given on the command line plus profile.denylistFile.
 * Rules never read the clock: the time comes from the system clock, read once
 * in main(). --now replaces it in draft mode only; in send mode --now is
 * refused unless --test-clock is also given (fixtures only, never a verb).
 * The caller chooses --profile, --read, --head and --facts, so this command
 * line is not a control. In the guarded path only the binding's lint operation
 * runs it, with the profile path pinned and the read record, head and facts
 * taken from the server stores. An unattended run never invokes node itself.
 *
 * Usage:
 *   node lint-reply.mjs --plan <file> --profile <file|generic>
 *        --channel telegram|email|ticket --mode draft|send
 *        [--read <file>] [--head <file>] [--facts <file>] [--tests <file>]
 *        [--now <ISO time>] [--test-clock] [--lines] [--self-test]
 *   A first bare argument is taken as the plan path.
 *   --profile generic selects the built-in brand-free profile. Draft mode only.
 *   --lines prints one line per finding on stdout instead of the JSON object.
 *
 * Output: one JSON object on stdout
 *   {ok, channel, mode, planSha256,
 *    refusals:[{rule, message, lineIndex, span, path}], warnings:[{rule, message}]}
 * and one "REFUSE|HOLD|WARN <rule id> ..." line per finding on stderr. A
 * finding in a reply line carries lineIndex; a finding in another plan field
 * carries its JSON path. Messages name the rule id and the position. They
 * never echo matched denylist text, tokens, addresses or secrets. Two pseudo
 * ids can appear in refusals: HOLD (a required input is missing, empty or
 * malformed, exit 6) and INPUT (bad arguments, exit 2).
 *
 * Exit codes (aligned with the verb layer):
 *   0 pass
 *   2 refused or bad input
 *   6 hold: a required input is missing, unreadable, empty or malformed
 *     (profile, read record or head in send mode, a read record without the
 *     fields a selected rule needs in send mode, allowed amounts where the
 *     channel policy is "allowlist", a denylist file that is absent or holds
 *     no term where B6 is selected, a tests index in send mode when a claim
 *     cites a test), or the script itself failed. Fail closed.
 *   1 only from --self-test, when a built-in fixture does not match.
 *
 * Input shapes beyond the plan (all supplied by the binding's read and facts
 * verbs; see references/context-pack.md):
 *   read   {readId, headId, headRevision?, readAt, inboundIds[], promiseIds[],
 *           claimTopics[], stock{}, allowedAmounts[], ownerNoteTopics[],
 *           language, factsVersion, identityRank, chatType, greetingAllowed,
 *           staleDays, sendBlocked}
 *   head   {headId, headRevision?, factsVersion?, errorCode?}
 *   facts  {factsVersion, allowedAmounts[], stock{}, offers{}?, tests{}?,
 *           ...keys cited by claims as "facts:<dotted.key>"}
 *   tests  {<test record id>: {...}} or [<id>|{id}], from --tests or facts.tests.
 *           A claim of kind "test" must cite "test:<id>" present in it.
 *   allowedAmounts entry: a number, or {amount, quantity?, classes?,
 *           minVolume?, maxVolume?, unit?}. An amount written as "for N <unit>"
 *           with N other than 1 passes only against an entry with quantity N.
 *   stock entry: true|false, or {inStock, names[]}
 *   profile: the lint profile format in references/guards-and-plan.md. Pattern
 *           entries are literal phrases (matched on word boundaries, case
 *           insensitive) or "re:<JavaScript regex source>". Unknown profile
 *           keys are ignored.
 *
 * Known limits: homoglyphs (a Cyrillic letter standing in for a Latin one) are
 * not folded; a Latin-script reply in an uncovered language is caught only
 * through the read record's language field.
 */

import { readFileSync, realpathSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, isAbsolute, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const EXIT = { OK: 0, SELFTEST_FAILED: 1, REFUSED: 2, HOLD: 6 };

const CLASSES = ['info', 'support', 'money', 'supply', 'partner'];
const STATUSES = ['answer', 'ack', 'deferred:owner', 'deferred:them'];
const PROMISE_STATUSES = ['kept', 'withdrawn', 'open'];
const VETTED = ['yes', 'no', 'needs_owner', 'n/a'];
const STEP_TYPES = ['signup', 'topup', 'rental', 'key', 'order', 'renewal', 'test', 'none'];
const NONE_REASONS = ['fix-first', 'owner-deferred', 'stale-check', 'opted-out', 'payer-needs-fix', 'handoff'];
const CLAIM_KINDS = ['fact', 'live-read', 'test'];
const CHANNELS = ['telegram', 'email', 'ticket'];
const MODES = ['draft', 'send'];
const HARD_MAX_LINES = 8;
const MAX_STRING = 4000; // characters per plan string; keeps every rule regex bounded
const MAX_PLAN_BYTES = 262144;
const RULE_ORDER = [
  'V1', 'V2', 'V3', 'V4', 'V5', 'V6',
  'P2', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8', 'P9', 'P10', 'P11', 'P12', 'P13', 'P14', 'P15', 'P16', 'P17', 'P18', 'P19',
  'B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B9', 'B10', 'B11', 'B12', 'B13',
  'C1', 'C2',
];
const READ_RULES = ['P2', 'P3', 'P4', 'P5', 'P6', 'P8', 'P12', 'P16', 'P17', 'P19'];
const FILLERS = ['ok', 'okay', 'sure'];
const UNIT_WORDS = new Set(['h', 'hr', 'hrs', 'hour', 'hours', 'min', 'mins', 'minute', 'minutes', 'day', 'days',
  'week', 'weeks', 'month', 'months', 'year', 'years', 'gb', 'mb', 'tb', 'kb', 'x']);
// File extensions that are not also top-level domains chat clients link (md, py, sh and zip are, so they are absent).
const FILE_EXT = new Set(['txt', 'json', 'js', 'mjs', 'cjs', 'ts', 'log', 'csv', 'pdf', 'png', 'jpg',
  'jpeg', 'gif', 'html', 'htm', 'xml', 'yml', 'yaml', 'env', 'conf', 'cfg', 'ini', 'apk', 'exe']);
const SCRIPT_BY_LANG = { ru: 'Cyrillic', uk: 'Cyrillic', ua: 'Cyrillic', be: 'Cyrillic', bg: 'Cyrillic', sr: 'Cyrillic',
  kk: 'Cyrillic', zh: 'Han', ch: 'Han', ja: 'Han', ko: 'Hangul', ar: 'Arabic', fa: 'Arabic', he: 'Hebrew', el: 'Greek',
  th: 'Thai', hi: 'Devanagari' };

/* ---------- small helpers ---------- */

const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isStr = (v) => typeof v === 'string';
const filled = (v) => isStr(v) && v.trim().length > 0;
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const norm = (s) => s.normalize('NFC').toLowerCase().replace(/\s+/g, ' ').trim();
/** Compatibility-folded text without zero-width characters and soft hyphens, for the rules that hunt hidden text. */
const clean = (s) => s.normalize('NFKC').replace(/[​-‍⁠﻿­]/gu, '');
const strings = (v) => Array.isArray(v) && v.every(isStr);
const refusal = (rule, message, lineIndex = null, span = null, path = null) => ({ rule, message, lineIndex, span, path });
const hits = (re, text) => [...text.matchAll(re)].map((m) => ({ start: m.index, end: m.index + m[0].length, m }));
const linesOf = (plan) => plan.lines.map((l) => l.normalize('NFC'));
const physical = (plan) => linesOf(plan).flatMap((l) => l.split('\n')).map((l) => l.trim()).filter(Boolean);
const WORD = '[\\p{L}\\p{N}_]';
const CJK = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u;

/** A literal phrase on word boundaries, case insensitive. */
function literal(phrase) {
  if (!filled(phrase)) throw new Error('empty pattern');
  const text = phrase.normalize('NFC').trim();
  const body = esc(text).replace(/\s+/g, '\\s+');
  if (CJK.test(text)) return new RegExp(body, 'giu');
  const left = /^[\p{L}\p{N}_]/u.test(text) ? `(?<!${WORD})` : '';
  const right = /[\p{L}\p{N}_]$/u.test(text) ? `(?!${WORD})` : '';
  return new RegExp(left + body + right, 'giu');
}

/** A profile pattern: a literal phrase, or "re:<JavaScript regex source>". Always case insensitive. */
function compile(entry) {
  if (!filled(entry)) throw new Error('empty pattern');
  return entry.startsWith('re:') ? new RegExp(entry.slice(3), 'giu') : literal(entry);
}

function parseTime(v) {
  if (typeof v === 'number' && Number.isFinite(v)) return v < 1e12 ? v * 1000 : v;
  if (isStr(v)) { const t = Date.parse(v); return Number.isNaN(t) ? null : t; }
  return null;
}

function parseNumber(s) {
  let t = s;
  if (/^\d{1,3}(,\d{3})+(\.\d+)?$/.test(t)) t = t.replace(/,/g, '');
  else {
    t = t.replace(/,/g, '.');
    const last = t.lastIndexOf('.');
    if (last !== t.indexOf('.')) t = t.slice(0, last).replace(/\./g, '') + t.slice(last);
  }
  return Number(t);
}

/* ---------- canonical hash ---------- */

function canonical(v) {
  if (isStr(v)) return v.normalize('NFC');
  if (Array.isArray(v)) return v.map(canonical);
  if (isObj(v)) {
    const entries = Object.entries(v).map(([k, val]) => [k.normalize('NFC'), val]);
    entries.sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0));
    return Object.fromEntries(entries.map(([k, val]) => [k, canonical(val)]));
  }
  return v;
}

/** SHA-256 over the plan with keys sorted recursively (by UTF-16 code unit), UTF-8 NFC, no insignificant whitespace. */
export function planSha256(plan) {
  return createHash('sha256').update(JSON.stringify(canonical(plan)), 'utf8').digest('hex');
}

/* ---------- text scanners ---------- */

const SCHEME_URL = /(?<![\p{L}\p{N}+.-])[a-z][a-z0-9+.-]{0,30}:\/\/[^\s<>"'`]+/giu;
const LINK_SCHEME = /(?<![\p{L}\p{N}])(?:tg|mailto|tel|sms):[^\s<>"'`]+/giu;
const EMAIL = /[\p{L}\p{N}._%+-]{1,64}@((?:[\p{L}\p{N}-]{1,63}\.)+\p{L}{2,24})/giu;
const BARE_HOST = /(?<![@\p{L}\p{N}_.-])((?:[\p{L}\p{N}](?:[\p{L}\p{N}-]{0,61}[\p{L}\p{N}])?\.)+\p{L}{2,24})(\/[^\s<>"'`]*)?/giu;
const TRAILING = /[.,;:!?)\]]+$/u;

function canonHost(host) {
  try { return new URL(`http://${host}`).hostname.replace(/\.$/, ''); } catch { return host.toLowerCase(); }
}

/**
 * Everything a client can turn into a link: URLs of any scheme, tg: and mailto: style links, email addresses and
 * bare host names. host is null for every scheme other than http and https, so such a link never passes B12.
 */
function urlsIn(line) {
  const out = [];
  let masked = line;
  const add = (re, hostOf) => {
    for (const h of hits(re, masked)) {
      const raw = h.m[0].replace(TRAILING, '');
      const host = hostOf(raw, h);
      if (host === undefined) continue;
      out.push({ start: h.start, end: h.start + raw.length, raw, host });
    }
    for (const u of out) masked = masked.slice(0, u.start) + ' '.repeat(u.end - u.start) + masked.slice(u.end);
  };
  add(SCHEME_URL, (raw) => {
    if (!/^https?:/iu.test(raw)) return null;
    try { return new URL(raw).hostname.replace(/\.$/, ''); } catch { return null; }
  });
  add(LINK_SCHEME, () => null);
  add(EMAIL, (raw, h) => canonHost(h.m[1]));
  add(BARE_HOST, (raw, h) => {
    const hostText = h.m[1];
    const tld = hostText.slice(hostText.lastIndexOf('.') + 1).toLowerCase();
    // A file-like token is skipped only when it has exactly one dot and no path.
    if (!h.m[2] && FILE_EXT.has(tld) && hostText.split('.').length === 2) return undefined;
    return canonHost(hostText);
  });
  return out.sort((a, b) => a.start - b.start);
}

function isUrlOnly(line) {
  const urls = urlsIn(line);
  if (!urls.length) return false;
  let rest = line;
  for (const u of [...urls].reverse()) rest = rest.slice(0, u.start) + rest.slice(u.end);
  return !/[\p{L}\p{N}]/u.test(rest);
}

const bareWords = (line) => norm(line).replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '');

function startsWithGreeting(line, profile) {
  const low = bareWords(line);
  return profile.greetings.some((g) => {
    const gl = norm(g);
    return low.startsWith(gl) && !/[\p{L}\p{N}_]/u.test(low.slice(gl.length, gl.length + 1) || ' ') ;
  });
}

function isFiller(line, profile) {
  const low = bareWords(line);
  return FILLERS.includes(low) || profile.greetings.some((g) => norm(g) === low);
}

const contentLines = (plan, profile) => physical(plan).filter((l) => !isUrlOnly(l) && !isFiller(l, profile));

const NUMSRC = '\\d+(?:[.,]\\d+)*';
const CUR_SYM = '[$€£₽₴¥]';
const CUR_WORD = 'usd[tc]?|eur(?!op)\\p{L}{0,4}|gbp|rub|uah|cny|rmb|dollars?|bucks|cents?'
  + '|долл\\p{L}*|бакс\\p{L}*|руб\\p{L}*|грн|гривн\\p{L}*|евро|юан\\p{L}*';
const CUR_CJK = '美元|美金|人民币|元|块钱?|刀';
const RATE_UNIT = 'gb|tb|gigs?|gigabytes?|day|week|month|modem|port|line|ip'
  + '|гб|гиг\\p{L}*|день|дня|сутки|недел\\p{L}*|месяц\\p{L}*|модем\\p{L}*';
// Alternatives: symbol first; number then symbol or currency word; currency code first;
// a bare number priced per unit ("2 per gb", "2/gb").
const AMOUNT = new RegExp(
  `(${CUR_SYM})\\s?(${NUMSRC})(k)?(?![\\p{L}\\p{N}])`
  + `|(?<![\\p{Script=Latin}\\p{Script=Cyrillic}\\p{N}.,])(${NUMSRC})(k)?\\s?(${CUR_SYM}|(?:${CUR_WORD})(?![\\p{L}\\p{N}])|${CUR_CJK})`
  + `|(?<![\\p{L}\\p{N}])(usd[tc]?|eur|gbp)\\s?(${NUMSRC})(k)?(?![\\p{L}\\p{N}])`
  + `|(?<![\\p{L}\\p{N}.,$€£₽₴¥])(${NUMSRC})\\s?(?:/|per\\s|за\\s|už\\s|每)\\s?(?:${RATE_UNIT})(?![\\p{L}\\p{N}])`, 'giu');
const QUANTITY_AFTER = new RegExp(`^\\s{0,3}(?:for|per|за|už|/)\\s{0,3}(${NUMSRC})\\s?(?:${RATE_UNIT})(?![\\p{L}\\p{N}])`, 'iu');

function amountsIn(line) {
  return hits(AMOUNT, line).map(({ start, end, m }) => {
    const num = m[2] ?? m[4] ?? m[8] ?? m[10];
    const k = m[3] ?? m[5] ?? m[9];
    const cur = (m[1] ?? m[6] ?? m[7] ?? '').toLowerCase();
    let value = parseNumber(num.replace(/[.,]$/, ''));
    if (k) value *= 1000;
    if (cur.startsWith('cent')) value /= 100;
    const q = QUANTITY_AFTER.exec(line.slice(end, end + 40));
    return { start, end, value, quantity: q ? parseNumber(q[1]) : null };
  });
}

/** The allow list for this class and volume, as [{amount, quantity}]. null when no source supplies one. */
function allowedAmounts(plan, read, facts) {
  const src = Array.isArray(facts?.allowedAmounts) ? facts.allowedAmounts
    : Array.isArray(read?.allowedAmounts) ? read.allowedAmounts : null;
  if (!src) return null;
  const out = [];
  for (const e of src) {
    if (typeof e === 'number') { out.push({ amount: e, quantity: 1 }); continue; }
    if (!isObj(e) || typeof e.amount !== 'number') continue;
    if (Array.isArray(e.classes) && !e.classes.includes(plan.class)) continue;
    const v = plan.volume;
    if (typeof e.minVolume === 'number' && !(v && v.value >= e.minVolume && (!e.unit || v.unit === e.unit))) continue;
    if (typeof e.maxVolume === 'number' && v && v.value > e.maxVolume) continue;
    out.push({ amount: e.amount, quantity: typeof e.quantity === 'number' ? e.quantity : 1 });
  }
  return out;
}

/** True when a coupon that is valid at `now` (validFrom and validTo are both required) stands within 40 characters. */
function couponNear(line, start, end, profile, now, accept) {
  return (profile.couponExemptions ?? []).some((c) => {
    if (!isObj(c) || !filled(c.code) || !accept(c)) return false;
    const from = parseTime(c.validFrom);
    const to = parseTime(c.validTo);
    if (from === null || to === null || now < from || now > to) return false;
    let at = line.indexOf(c.code);
    while (at !== -1) {
      if (at + c.code.length >= start - 40 && at <= end + 40) return { at, code: c.code };
      at = line.indexOf(c.code, at + 1);
    }
    return false;
  });
}

/**
 * The exemption for a number: the coupon is inside its validity window, its value matches, and the number is either
 * followed by "off" or stands directly beside the code. A percentage that merely shares a line with the code is not exempt.
 */
function couponExempt(line, start, end, profile, kind, value, now) {
  const tied = /^\s?off(?![\p{L}\p{N}])/iu.test(line.slice(end));
  return couponNear(line, start, end, profile, now, (c) => {
    if (typeof c[kind] !== 'number' || Math.abs(c[kind] - value) > 0.005) return false;
    if (tied) return true;
    let at = line.indexOf(c.code);
    while (at !== -1) {
      if (!line.slice(at + c.code.length, start).trim() && at + c.code.length <= start) return true;
      if (!line.slice(end, at).trim() && at >= end) return true;
      at = line.indexOf(c.code, at + 1);
    }
    return false;
  });
}

function buildCountRegexes(words) {
  const latin = [];
  const cjk = [];
  for (const w of words) {
    if (!filled(w)) throw new Error('empty count word');
    (CJK.test(w) ? cjk : latin).push(w.startsWith('re:') ? `(?:${w.slice(3)})` : esc(w.normalize('NFC')));
  }
  const out = [];
  if (latin.length) {
    const words = `(?:${latin.join('|')})`;
    // Number first, with up to three words in between ("3000 real mobile devices").
    out.push(new RegExp(`(?<![\\p{L}\\p{N}.,])\\d[\\d.,]*(?:\\s?(?:k|m|thousand|million))?\\+?(?![\\p{L}\\p{N}])`
      + `\\s{0,3}(?<adj>(?:[\\p{L}-]+\\s{1,3}){0,3})${words}(?!${WORD})`, 'giu'));
    // Count word first ("devices online: 3000").
    out.push(new RegExp(`(?<!${WORD})${words}(?:\\s{1,3}\\p{L}+){0,2}\\s{0,3}[:=]\\s{0,3}\\d[\\d.,]*`, 'giu'));
  }
  if (cjk.length) out.push(new RegExp(`(?<![\\d.,])\\d[\\d.,]*\\s{0,3}(?:${cjk.join('|')})`, 'giu'));
  return out;
}

const COUNTRIES = /(?<![\p{L}\p{N}.,])\d[\d.,]*\s{0,3}\+?\s{0,3}(?:[\p{L}-]+\s{1,3})?(?:countr(?:y|ies)|стран\p{L}*|країн\p{L}*|šal\p{L}*)|(?<![\d.,])\d[\d.,]*\s{0,3}\+?\s{0,3}个?国家/giu;
const METRIC = /(?<![\d.,])(\d+(?:[.,]\d+)?)\s{0,3}(%|percent\b|ms\b|msec\b|sec\b|secs\b|seconds?\b|mbps\b|gbps\b|kbps\b|mbit\b)/giu;
// Dots may be written defanged: [.] (.) [dot] (dot).
const DOT = '(?:\\.|\\[\\.\\]|\\(\\.\\)|\\s?\\[dot\\]\\s?|\\s?\\(dot\\)\\s?)';
const IPV4 = new RegExp(`(?<![\\d.])(\\d{1,3})${DOT}(\\d{1,3})${DOT}(\\d{1,3})${DOT}(\\d{1,3})(?![\\d])`, 'giu');
const H16 = '[0-9a-f]{1,4}';
const IPV6 = new RegExp(`(?<![\\p{L}\\p{N}:.])(?:(?:${H16}:){7}${H16}`
  + `|(?:${H16}(?::${H16}){0,6})?::(?:${H16}(?::${H16}){0,6})?)(?![\\p{L}\\p{N}:])`, 'giu');
const TOKENS = [
  /[A-Za-z0-9_-]{40,}/gu,
  /(?<![A-Za-z0-9])[A-Za-z]{2,8}_[A-Za-z0-9]{16,}/gu,
  /\d{8,10}:[A-Za-z0-9_-]{30,}/gu,
  /(?<![A-Za-z0-9])[a-f0-9]{32,}(?![A-Za-z0-9])/giu,
  /eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/gu,
];
const MIXED_TOKEN = /[A-Za-z0-9+/=_-]{24,}/gu;

function maskExempt(line, profile) {
  let out = line;
  for (const u of profile.exemptUrls ?? []) {
    if (!filled(u)) continue;
    let at = out.indexOf(u);
    while (at !== -1) {
      const after = out.slice(at + u.length, at + u.length + 1);
      if (!after || /\s/.test(after)) out = out.slice(0, at) + ' '.repeat(u.length) + out.slice(at + u.length);
      at = out.indexOf(u, at + u.length);
    }
  }
  return out;
}

/** Own properties only: a key such as "toString" or "constructor" never resolves through the prototype chain. */
function factsKey(facts, path) {
  let cur = facts;
  for (const part of path.split('.')) {
    if ((!isObj(cur) && !Array.isArray(cur)) || !Object.hasOwn(cur, part)) return undefined;
    cur = cur[part];
    if (cur === undefined) return undefined;
  }
  return cur;
}

/** Ids of the tests on record, from the --tests input or facts.tests. null when neither supplies an index. */
function testIndex(facts, tests) {
  const src = tests ?? (isObj(facts) ? facts.tests : null);
  if (Array.isArray(src)) return new Set(src.map((t) => String(isObj(t) ? t.id : t)));
  if (isObj(src)) return new Set(Object.keys(src));
  return null;
}

/** ok | missing | wrong-kind | unresolved | no-source, for one claims entry. */
function evidence(c, read, facts, tests) {
  const ref = filled(c.evidenceRef) ? c.evidenceRef.trim() : '';
  if (!ref) return 'missing';
  if (c.kind === 'fact') {
    if (!ref.startsWith('facts:')) return 'wrong-kind';
    if (!isObj(facts)) return 'no-source';
    return factsKey(facts, ref.slice(6)) === undefined ? 'unresolved' : 'ok';
  }
  if (c.kind === 'live-read') {
    if (!ref.startsWith('read:')) return 'wrong-kind';
    if (!isObj(read)) return 'no-source';
    const rest = ref.slice(5);
    const id = String(read.readId);
    return rest === id || rest.startsWith(`${id}#`) ? 'ok' : 'unresolved';
  }
  if (!ref.startsWith('test:')) return 'wrong-kind';
  const index = testIndex(facts, tests);
  if (!index) return 'no-source';
  return index.has(ref.slice(5)) ? 'ok' : 'unresolved';
}

/** Every plan string outside `lines` that is written to the CRM, the board or the owner ask, with its JSON path. */
function otherTexts(plan) {
  const out = [];
  const add = (path, v) => { if (filled(v)) out.push({ path, text: v.normalize('NFC') }); };
  add('/goal', plan.goal);
  add('/nextStep', plan.nextStep);
  plan.corrections.forEach((c, i) => add(`/corrections/${i}`, c));
  plan.addressed.forEach((a, i) => add(`/addressed/${i}/quote`, a.quote));
  plan.promises.forEach((p, i) => add(`/promises/${i}/note`, p.note));
  plan.claims.forEach((c, i) => add(`/claims/${i}/text`, c.text));
  if (isObj(plan.paidStep)) add('/paidStep/reason', plan.paidStep.reason);
  if (isObj(plan.ownerAsk)) for (const k of ['decision', 'recommendation', 'costOfDelay']) add(`/ownerAsk/${k}`, plan.ownerAsk[k]);
  return out;
}

/** Reply lines plus every other text field, for the rules that must hold on all text that leaves the harness. */
const allTexts = (plan) => [...linesOf(plan).map((text, lineIndex) => ({ text, lineIndex, path: null })),
  ...otherTexts(plan).map((t) => ({ ...t, lineIndex: null }))];

/* ---------- P1: structure (scripts/plan.schema.json, in code) ---------- */

function P1(plan) {
  if (!isObj(plan)) return [refusal('P1', 'P1 plan is not a JSON object')];
  const out = [];
  const bad = (path, why) => out.push(refusal('P1', `P1 not a valid plan object: ${path}: ${why}`));
  const keys = (obj, allowed, path) => {
    for (const k of Object.keys(obj)) if (!allowed.includes(k)) bad(`${path}/${k}`, 'unknown property');
  };
  keys(plan, ['schemaVersion', 'readId', 'class', 'goal', 'volume', 'addressed', 'promises', 'corrections',
    'partnerVetted', 'nextStep', 'paidStep', 'claims', 'ownerAsk', 'lines', 'single', 'followUpOf', 'lang'], '');
  for (const k of ['schemaVersion', 'readId', 'class', 'goal', 'addressed', 'promises', 'corrections',
    'partnerVetted', 'nextStep', 'paidStep', 'claims', 'ownerAsk', 'lines']) {
    if (!Object.hasOwn(plan, k)) bad(`/${k}`, 'required property is missing');
  }
  // Length cap on every string, checked before any rule regex runs.
  const tooLong = (v, path) => {
    if (isStr(v)) { if (v.length > MAX_STRING) bad(path, `longer than ${MAX_STRING} characters`); return; }
    if (Array.isArray(v)) v.forEach((x, i) => tooLong(x, `${path}/${i}`));
    else if (isObj(v)) for (const [k, x] of Object.entries(v)) tooLong(x, `${path}/${k}`);
  };
  tooLong(plan, '');
  if (out.length) return out;

  if (plan.schemaVersion !== 2) bad('/schemaVersion', 'must be 2');
  if (!filled(plan.readId)) bad('/readId', 'must be a non-empty string');
  if (!isStr(plan.class)) bad('/class', 'must be a string');
  if (!filled(plan.goal)) bad('/goal', 'must be a non-empty string');
  if (!isStr(plan.nextStep)) bad('/nextStep', 'must be a string');
  if (!VETTED.includes(plan.partnerVetted)) bad('/partnerVetted', `must be one of ${VETTED.join('|')}`);
  const msgIdOk = (v) => filled(v) || Number.isInteger(v);

  if (!Array.isArray(plan.addressed)) bad('/addressed', 'must be an array');
  else plan.addressed.forEach((a, i) => {
    const p = `/addressed/${i}`;
    if (!isObj(a)) return bad(p, 'must be an object');
    keys(a, ['msgId', 'status', 'quote'], p);
    if (!msgIdOk(a.msgId)) bad(`${p}/msgId`, 'must be a non-empty string or an integer');
    if (!isStr(a.status)) bad(`${p}/status`, 'must be a string');
    if ('quote' in a && !isStr(a.quote)) bad(`${p}/quote`, 'must be a string');
  });

  if (!Array.isArray(plan.promises)) bad('/promises', 'must be an array');
  else plan.promises.forEach((a, i) => {
    const p = `/promises/${i}`;
    if (!isObj(a)) return bad(p, 'must be an object');
    keys(a, ['msgId', 'status', 'note'], p);
    if (!msgIdOk(a.msgId)) bad(`${p}/msgId`, 'must be a non-empty string or an integer');
    if (!PROMISE_STATUSES.includes(a.status)) bad(`${p}/status`, `must be one of ${PROMISE_STATUSES.join('|')}`);
    if ('note' in a && !isStr(a.note)) bad(`${p}/note`, 'must be a string');
  });

  if (!Array.isArray(plan.corrections) || !plan.corrections.every(isStr)) bad('/corrections', 'must be an array of strings');

  if (!isObj(plan.paidStep)) bad('/paidStep', 'must be an object');
  else {
    keys(plan.paidStep, ['type', 'reason', 'offerRef'], '/paidStep');
    for (const k of ['type', 'reason']) {
      if (!filled(plan.paidStep[k])) bad(`/paidStep/${k}`, 'must be a non-empty string');
    }
    if ('offerRef' in plan.paidStep && !filled(plan.paidStep.offerRef)) bad('/paidStep/offerRef', 'must be a non-empty string');
  }

  if (!Array.isArray(plan.claims)) bad('/claims', 'must be an array');
  else plan.claims.forEach((c, i) => {
    const p = `/claims/${i}`;
    if (!isObj(c)) return bad(p, 'must be an object');
    keys(c, ['text', 'kind', 'evidenceRef'], p);
    if (!filled(c.text)) bad(`${p}/text`, 'must be a non-empty string');
    if (!CLAIM_KINDS.includes(c.kind)) bad(`${p}/kind`, `must be one of ${CLAIM_KINDS.join('|')}`);
    if ('evidenceRef' in c && !isStr(c.evidenceRef)) bad(`${p}/evidenceRef`, 'must be a string');
  });

  if (plan.ownerAsk !== null) {
    if (!isObj(plan.ownerAsk)) bad('/ownerAsk', 'must be an object or null');
    else {
      keys(plan.ownerAsk, ['decision', 'recommendation', 'costOfDelay', 'defaultIfSilent'], '/ownerAsk');
      for (const k of ['decision', 'recommendation', 'costOfDelay']) {
        if (!filled(plan.ownerAsk[k])) bad(`/ownerAsk/${k}`, 'must be a non-empty string');
      }
      if (plan.ownerAsk.defaultIfSilent !== 'nothing happens') bad('/ownerAsk/defaultIfSilent', 'must be the fixed text');
    }
  }

  if (!Array.isArray(plan.lines)) bad('/lines', 'must be an array');
  else {
    if (plan.lines.length > HARD_MAX_LINES) bad('/lines', `at most ${HARD_MAX_LINES} items`);
    plan.lines.forEach((l, i) => { if (!filled(l)) bad(`/lines/${i}`, 'must be a non-empty string'); });
  }

  if ('volume' in plan) {
    if (!isObj(plan.volume)) bad('/volume', 'must be an object');
    else {
      keys(plan.volume, ['value', 'unit'], '/volume');
      if (typeof plan.volume.value !== 'number' || !Number.isFinite(plan.volume.value) || plan.volume.value < 0) bad('/volume/value', 'must be a number of at least 0');
      if (!filled(plan.volume.unit)) bad('/volume/unit', 'must be a non-empty string');
    }
  }
  if ('single' in plan && typeof plan.single !== 'boolean') bad('/single', 'must be a boolean');
  if ('followUpOf' in plan && !filled(plan.followUpOf)) bad('/followUpOf', 'must be a non-empty string');
  if ('lang' in plan && !isStr(plan.lang)) bad('/lang', 'must be a string');
  return out;
}

/* ---------- voice rules ---------- */

function V1(plan, profile) {
  const max = profile.ch.maxMessages;
  if (max === 0) return []; // 0 means no count rule on this channel
  return plan.lines.length > max ? [refusal('V1', `V1 voice: more than ${max} messages (${plan.lines.length})`)] : [];
}

function V2(plan, profile) {
  const max = profile.ch.maxChars;
  if (max === 0) return []; // 0 means no length rule on this channel
  return linesOf(plan).flatMap((l, i) => {
    const n = Array.from(l).length;
    return n > max ? [refusal('V2', `V2 voice: message over ${max} characters (${n}): split it`, i, [max, n])] : [];
  });
}

function V3(plan) {
  return linesOf(plan).flatMap((l, i) => hits(/[\u2014\u2015]/gu, l)
    .map((h) => refusal('V3', 'V3 voice: em dash', i, [h.start, h.end])));
}

function V4(plan) {
  return linesOf(plan).flatMap((l, i) => (/^\s*(?:[-•*–]|\d+[.)])\s/mu.test(l)
    ? [refusal('V4', 'V4 voice: list', i)] : []));
}

function V5(plan, profile) {
  return linesOf(plan).flatMap((l, i) => profile.rx.aiPhrases.flatMap((re, n) => hits(re, l)
    .map((h) => refusal('V5', `V5 voice: AI phrasing (profile.aiPhrases[${n}])`, i, [h.start, h.end]))));
}

function V6(plan, profile) {
  const offs = profile.signOffs.map(norm);
  return linesOf(plan).flatMap((l, i) => l.split('\n').some((part) => {
    const low = norm(part).replace(/[,.!\s]+$/u, '');
    return offs.some((s) => low === s || (low.startsWith(`${s},`) && low.split(' ').length <= s.split(' ').length + 3));
  }) ? [refusal('V6', 'V6 voice: sign-off', i)] : []);
}

/* ---------- plan rules ---------- */

function readProblem(plan, read) {
  if (!read) return 'read the whole chat first: no read record';
  if (!isObj(read) || !filled(read.readId) || read.headId === undefined || read.headId === null
    || parseTime(read.readAt) === null || !Array.isArray(read.inboundIds)) return 'read the whole chat first: the read record is unusable';
  if (read.readId !== plan.readId) return 'read the whole chat first: plan readId does not match the read record';
  return null;
}

function P2(plan, profile, read) {
  const why = readProblem(plan, read);
  return why ? [refusal('P2', `P2 ${why}`)] : [];
}

function P3(plan, profile, read, head) {
  if (readProblem(plan, read) || !head) return [];
  if (!isObj(head) || head.errorCode) return [refusal('P3', 'P3 history unreadable: read again')];
  const moved = String(head.headId) !== String(read.headId)
    || (head.headRevision !== undefined && read.headRevision !== undefined && String(head.headRevision) !== String(read.headRevision));
  return moved ? [refusal('P3', 'P3 new messages arrived since your read: read again and answer them')] : [];
}

function P4(plan, profile, read, head, facts, now) {
  if (readProblem(plan, read)) return [];
  const ageMin = (now - parseTime(read.readAt)) / 60000;
  if (ageMin > profile.readMaxAgeMin) return [refusal('P4', `P4 your read is older than ${profile.readMaxAgeMin} min: read again`)];
  if (ageMin < -5) return [refusal('P4', 'P4 the read time is later than now: read again')];
  return [];
}

const currentFactsVersion = (head, facts) => facts?.factsVersion ?? head?.factsVersion;

function P5(plan, profile, read, head, facts) {
  if (readProblem(plan, read)) return [];
  const current = currentFactsVersion(head, facts);
  if (current === undefined || read.factsVersion === undefined) return [];
  return String(current) !== String(read.factsVersion) ? [refusal('P5', 'P5 facts changed after your read: read again')] : [];
}

function P6(plan, profile, read) {
  if (profile.mode !== 'send' || readProblem(plan, read)) return [];
  if (read.chatType === 'group') return [refusal('P6', 'P6 group chat: drafts only')];
  if (read.chatType !== 'private' && profile.channel === 'telegram') return [refusal('P6', 'P6 group chat: drafts only (chat type is unknown)')];
  return [];
}

function P7(plan) {
  return CLASSES.includes(plan.class) ? [] : [refusal('P7', `P7 class must be one of ${CLASSES.join('|')}`)];
}

function P8(plan, profile, read) {
  if (readProblem(plan, read)) return [];
  const seen = new Set(plan.addressed.map((a) => String(a.msgId)));
  return read.inboundIds.filter((id) => !seen.has(String(id)))
    .map((id) => refusal('P8', `P8 inbound message ${String(id)} is not in addressed`));
}

function P9(plan) {
  return plan.addressed.flatMap((a) => {
    if (!STATUSES.includes(a.status)) return [refusal('P9', `P9 addressed ${String(a.msgId)}: bad status or missing quote (status must be one of ${STATUSES.join('|')})`)];
    if ((a.status === 'answer' || a.status === 'ack') && !filled(a.quote)) return [refusal('P9', `P9 addressed ${String(a.msgId)}: bad status or missing quote (quote the line that answers it)`)];
    return [];
  });
}

function P10(plan) {
  const deferred = plan.addressed.filter((a) => a.status === 'deferred:owner').map((a) => String(a.msgId));
  if (!deferred.length) return [];
  const out = [];
  if (plan.lines.length) out.push(refusal('P10', `P10 deferred:owner: no reply lines until the owner decides (items ${deferred.join(', ')})`));
  if (plan.ownerAsk === null) out.push(refusal('P10', `P10 deferred:owner: put the yes or no question in ownerAsk (items ${deferred.join(', ')})`));
  return out;
}

function P11(plan) {
  return !plan.lines.length && plan.ownerAsk === null ? [refusal('P11', 'P11 no lines and no ownerAsk: nothing to store')] : [];
}

function P12(plan, profile, read) {
  if (readProblem(plan, read)) return [];
  const done = new Set(plan.promises.map((p) => String(p.msgId)));
  return (Array.isArray(read.promiseIds) ? read.promiseIds : []).filter((id) => !done.has(String(id)))
    .map((id) => refusal('P12', `P12 earlier promise ${String(id)} has no disposition (kept|withdrawn|open)`));
}

function P13(plan) {
  const unvetted = plan.partnerVetted === 'no' || plan.partnerVetted === 'needs_owner'
    || (plan.class === 'partner' && plan.partnerVetted !== 'yes');
  if (!unvetted) return [];
  const out = [];
  if (plan.lines.length) out.push(refusal('P13', 'P13 partner not vetted: ownerAsk instead of a reply'));
  if (plan.ownerAsk === null) out.push(refusal('P13', 'P13 partner not vetted: ownerAsk is required'));
  return out;
}

function P14(plan) {
  const limit = Math.min(HARD_MAX_LINES, plan.addressed.length + 3);
  return plan.lines.length > limit ? [refusal('P14', `P14 ${plan.lines.length} lines; at most min(8, addressed + 3) = ${limit}`)] : [];
}

function P15(plan, profile) {
  const answers = plan.addressed.filter((a) => a.status === 'answer').length;
  const content = contentLines(plan, profile).length;
  return plan.lines.length && content < answers
    ? [refusal('P15', `P15 fewer content lines than answered items (${content} < ${answers})`)] : [];
}

function P16(plan, profile, read) {
  if (readProblem(plan, read) || !plan.lines.length) return [];
  const days = Number(read.staleDays ?? 0);
  if (days <= profile.staleDays) return [];
  return linesOf(plan).some((l) => /[?？؟]/u.test(l)) ? []
    : [refusal('P16', `P16 they waited ${days} days: ask whether it is still needed`)];
}

function P17(plan, profile, read) {
  if (readProblem(plan, read) || !plan.lines.length) return [];
  if (read.greetingAllowed !== false) return []; // only an explicit false from the read verb refuses
  return startsWithGreeting(linesOf(plan)[0], profile)
    ? [refusal('P17', 'P17 greeting mid-thread: drop the greeting', 0)] : [];
}

function P18(plan, profile, read, head, facts) {
  const step = plan.paidStep;
  if (!isObj(step) || !filled(step.type)) return [refusal('P18', 'P18 paidStep: missing, unlisted or none without a reason (paidStep is missing)')];
  const out = [];
  if (!STEP_TYPES.includes(step.type) || !profile.paidStepTypes.includes(step.type)) {
    out.push(refusal('P18', `P18 paidStep: missing, unlisted or none without a reason (type must be one of ${profile.paidStepTypes.join('|')})`));
  } else if (step.type === 'none') {
    if (!NONE_REASONS.includes(step.reason) || !profile.noneReasons.includes(step.reason)) {
      out.push(refusal('P18', `P18 paidStep: missing, unlisted or none without a reason (none needs one of ${profile.noneReasons.join('|')})`));
    }
  } else {
    if (!filled(step.reason)) out.push(refusal('P18', 'P18 paidStep: reason is empty: say why this step fits the account state'));
    if (filled(step.offerRef) && isObj(facts?.offers) && !Object.hasOwn(facts.offers, step.offerRef)) {
      out.push(refusal('P18', 'P18 paidStep: missing, unlisted or none without a reason (offerRef is not in the live offer list)'));
    }
  }
  if (plan.lines.length && !filled(plan.nextStep)) out.push(refusal('P18', 'P18 paidStep: nextStep is empty: record what we do next'));
  return out;
}

/** The read record's blocking flags. A missing flag is never read as permission. */
function P19(plan, profile, read) {
  if (readProblem(plan, read)) return [];
  const out = [];
  if (read.identityRank !== 'exact') out.push(refusal('P19', 'P19 identity is not exact: record-only, no draft and no send'));
  if (profile.mode === 'send' && read.sendBlocked !== false) {
    out.push(refusal('P19', 'P19 send blocked: the read record does not show sendBlocked false'));
  }
  return out;
}

/* ---------- body rules ---------- */

function B1(plan, profile, read, head, facts, now) {
  const policy = profile.ch.amountPolicy;
  const allowed = policy === 'allowlist' ? allowedAmounts(plan, read, facts) ?? [] : [];
  return linesOf(plan).flatMap((l, i) => amountsIn(l).flatMap((a) => {
    if (couponExempt(l, a.start, a.end, profile, 'amount', a.value, now)) return [];
    // An amount stated "for N <unit>" is a different price from the same number per unit.
    if (policy === 'allowlist' && allowed.some((e) => Math.abs(e.amount - a.value) < 0.005
      && (a.quantity === null || a.quantity === 1 || a.quantity === e.quantity))) return [];
    const why = policy === 'none' ? 'no amounts on this channel' : 'not on the allow list for this class, volume and quantity';
    return [refusal('B1', `B1 amount is not an allowed amount (${why})`, i, [a.start, a.end])];
  }));
}

function B2(plan, profile, read, head, facts, now) {
  const noted = new Set((Array.isArray(read?.ownerNoteTopics) ? read.ownerNoteTopics : []).map((t) => norm(String(t))));
  return linesOf(plan).flatMap((l, i) => Object.entries(profile.rx.ownerGated).flatMap(([topic, res]) => {
    if (noted.has(norm(topic))) return [];
    // A coupon inside its validity window exempts wording on the one topic its entry names.
    const h = res.flatMap((re) => hits(re, l))
      .filter((x) => !couponNear(l, x.start, x.end, profile, now, (c) => filled(c.topic) && norm(c.topic) === norm(topic)))[0];
    return h ? [refusal('B2', `B2 ${topic} needs an owner note: write an ownerAsk, not a reply line`, i, [h.start, h.end])] : [];
  }));
}

function B3(plan, profile) {
  // "30 days of modem rental": the number belongs to the unit word that follows it, not to the count word.
  const unitFirst = (h) => UNIT_WORDS.has((h.m.groups?.adj ?? '').trim().split(/\s+/u)[0].toLowerCase());
  return linesOf(plan).flatMap((l, i) => profile.rx.count.flatMap((re) => hits(re, l)
    .filter((h) => !unitFirst(h))
    .map((h) => refusal('B3', 'B3 device or address count', i, [h.start, h.end]))));
}

function B4(plan) {
  return linesOf(plan).flatMap((l, i) => hits(COUNTRIES, l)
    .map((h) => refusal('B4', 'B4 an N-countries claim', i, [h.start, h.end])));
}

function B5(plan, profile, read, head, facts, now) {
  return linesOf(plan).flatMap((l, i) => hits(METRIC, l).flatMap((h) => {
    const unit = h.m[2].toLowerCase();
    const value = parseNumber(h.m[1]);
    if ((unit === '%' || unit === 'percent') && couponExempt(l, h.start, h.end, profile, 'percent', value, now)) return [];
    return [refusal('B5', 'B5 a rate or speed claim', i, [h.start, h.end])];
  }));
}

/**
 * One denylist term as a pattern: case insensitive, on word boundaries, with spaces, hyphens, underscores and dots
 * treated as one optional separator between any two characters, and an optional plural ending.
 */
function denyRegex(term) {
  const chars = Array.from(clean(term).replace(/[\s\-_.]+/gu, ''));
  if (!chars.length) throw new Error('empty denylist term');
  const body = chars.map(esc).join('[\\s\\-_.]{0,2}');
  if (CJK.test(chars.join(''))) return new RegExp(body, 'giu');
  return new RegExp(`(?<!${WORD})${body}(?:'?s)?(?!${WORD})`, 'giu');
}

/** Spans of denylisted text in a line. The matched term is never printed. Call with clean() text. */
export function denylistHits(line, terms) {
  return terms.flatMap((t) => hits(denyRegex(t), line)).map((h) => [h.start, h.end]);
}

// B6, B7 and B8 run on every text field of the plan, on text folded by clean().
const everywhere = (plan, rule, message, find) => allTexts(plan).flatMap((t) => find(clean(t.text))
  .map((span) => refusal(rule, t.path ? `${message} in ${t.path}` : message, t.lineIndex, span, t.path)));

function B6(plan, profile) {
  return everywhere(plan, 'B6', 'B6 denylisted text', (text) => denylistHits(text, profile.denylist));
}

function B7(plan) {
  return everywhere(plan, 'B7', 'B7 an IP address', (text) => [
    ...hits(IPV4, text).filter((h) => [1, 2, 3, 4].every((n) => Number(h.m[n]) <= 255)),
    ...hits(IPV6, text).filter((h) => h.m[0].length > 2 && /[0-9a-f]/iu.test(h.m[0])),
  ].map((h) => [h.start, h.end]));
}

function B8(plan, profile) {
  return everywhere(plan, 'B8', 'B8 a key or long token', (cleaned) => {
    const text = maskExempt(cleaned, profile);
    const found = TOKENS.flatMap((re) => hits(re, text));
    for (const h of hits(MIXED_TOKEN, text)) {
      if (/\d/.test(h.m[0]) && /[a-z]/.test(h.m[0]) && /[A-Z]/.test(h.m[0])) found.push(h);
    }
    for (const prefix of profile.keyPrefixes ?? []) {
      if (filled(prefix)) found.push(...hits(new RegExp(`${esc(prefix)}[A-Za-z0-9]`, 'gu'), text));
    }
    if (!found.length) return [];
    return [[Math.min(...found.map((h) => h.start)), Math.max(...found.map((h) => h.end))]];
  });
}

function B9(plan, profile) {
  return linesOf(plan).flatMap((l, i) => {
    const h = profile.rx.thirdPerson.flatMap((re) => hits(re, l))[0];
    return h ? [refusal('B9', 'B9 third-person operator text', i, [h.start, h.end])] : [];
  });
}

function B10(plan) {
  const seen = new Set();
  const out = [];
  linesOf(plan).forEach((l, i) => {
    for (const u of urlsIn(l)) {
      if (seen.has(u.raw)) out.push(refusal('B10', 'B10 a duplicate URL', i, [u.start, u.end]));
      seen.add(u.raw);
    }
  });
  return out;
}

function B11(plan, profile) {
  return plan.lines.length && !contentLines(plan, profile).length
    ? [refusal('B11', 'B11 URL-only reply: say the answer in words')] : [];
}

function B12(plan, profile) {
  const allow = profile.urlAllowHosts.map((h) => canonHost(String(h)));
  const ok = (host) => host && allow.some((a) => host === a || host.endsWith(`.${a}`));
  return linesOf(plan).flatMap((l, i) => urlsIn(l).filter((u) => !ok(u.host))
    .map((u) => refusal('B12', 'B12 URL host not allowed', i, [u.start, u.end])));
}

const replyText = (plan) => {
  const lines = linesOf(plan);
  let text = lines.join('\n');
  for (const l of lines) for (const u of urlsIn(l)) text = text.replace(u.raw, ' ');
  return text;
};
const scriptOf = (lang) => SCRIPT_BY_LANG[lang.slice(0, 2)] ?? 'Latin';

/** Send mode only: the money and claim patterns cover the profile's languages and no others. */
function B13(plan, profile, read) {
  if (profile.mode !== 'send' || !plan.lines.length) return [];
  const covered = profile.coveredLanguages.map((c) => c.toLowerCase().slice(0, 2));
  const lang = String(read?.language ?? plan.lang ?? '').toLowerCase().slice(0, 2);
  if (!lang) return [refusal('B13', 'B13 reply language is unknown: the body patterns cannot be trusted on it')];
  if (!covered.includes(lang)) return [refusal('B13', `B13 reply language ${lang} is not covered by the profile patterns`)];
  const allowed = new Set(covered.map(scriptOf));
  const used = Object.entries(scriptCounts(replyText(plan))).filter(([, n]) => n > 0).map(([s]) => s);
  return used.some((s) => !allowed.has(s))
    ? [refusal('B13', 'B13 the reply uses a script that no covered language uses')] : [];
}

/* ---------- claims rules ---------- */

function C1(plan, profile, read, head, facts, now, tests) {
  const source = { fact: 'facts', 'live-read': 'read', test: 'tests' };
  return plan.claims.flatMap((c, n) => {
    const state = evidence(c, read, facts, tests);
    if (state === 'ok') return [];
    if (state === 'missing') return [refusal('C1', `C1 claim ${n} has no evidenceRef: cite a facts key, a read made this cycle or a test record`)];
    if (state === 'wrong-kind') return [refusal('C1', `C1 claim ${n} has no evidenceRef of its kind: fact cites facts:<key>, live-read cites read:<readId>, test cites test:<id>`)];
    // A send never proceeds on evidence that could not be checked.
    if (profile.mode === 'send' && (state === 'no-source' || c.kind === 'test')) {
      return [refusal('HOLD', `HOLD ${source[c.kind]}: claim ${n} cannot be resolved in send mode`)];
    }
    if (state === 'no-source' && c.kind !== 'test') return []; // draft mode: W5 reports the missing input
    return [refusal('C1', `C1 claim ${n} has no evidenceRef that resolves in the ${source[c.kind]} supplied`)];
  });
}

function C2(plan, profile, read, head, facts, now, tests) {
  const backed = plan.claims.filter((c) => (c.kind === 'test' || c.kind === 'live-read') && evidence(c, read, facts, tests) === 'ok')
    .map((c) => norm(c.text));
  return linesOf(plan).flatMap((l, i) => {
    const h = profile.rx.claims.flatMap((re) => hits(re, l))[0];
    if (!h) return [];
    const low = norm(l);
    const span = norm(l.slice(h.start, h.end));
    // The backing entry is the whole line, or a part of it that holds the claim wording itself.
    if (backed.some((t) => t === low || (low.includes(t) && t.includes(span)))) return [];
    return [refusal('C2', `C2 untested claim on line ${i}: cite a resolved test or live-read entry in claims, or offer a concrete test`, i, [h.start, h.end])];
  });
}

const RULES = { V1, V2, V3, V4, V5, V6, P2, P3, P4, P5, P6, P7, P8, P9, P10, P11, P12, P13, P14, P15, P16, P17, P18, P19,
  B1, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, B12, B13, C1, C2 };

/* ---------- warnings (never refusals) ---------- */

function scriptCounts(text) {
  const count = (re) => (text.match(re) ?? []).length;
  return { Latin: count(/\p{Script=Latin}/gu), Cyrillic: count(/\p{Script=Cyrillic}/gu),
    Han: count(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/gu), Hangul: count(/\p{Script=Hangul}/gu),
    Arabic: count(/\p{Script=Arabic}/gu), Hebrew: count(/\p{Script=Hebrew}/gu), Greek: count(/\p{Script=Greek}/gu),
    Thai: count(/\p{Script=Thai}/gu), Devanagari: count(/\p{Script=Devanagari}/gu) };
}

function regionName(code, lang) {
  try { return new Intl.DisplayNames([lang], { type: 'region' }).of(code.toUpperCase()); } catch { return null; }
}

function collectWarnings(plan, profile, read, head, facts) {
  const out = [];
  const warn = (rule, message) => out.push({ rule, message });
  const lines = linesOf(plan);
  if (!lines.length) return out;
  const text = replyText(plan);

  const lang = String(read?.language ?? plan.lang ?? '').toLowerCase();
  if (lang) {
    const expected = scriptOf(lang);
    const counts = scriptCounts(text);
    const letters = Object.values(counts).reduce((a, b) => a + b, 0);
    const other = letters - counts[expected];
    if (letters && ((expected !== 'Latin' && counts[expected] === 0) || (expected === 'Latin' && other > 0))) {
      warn('W1', `W1 script mismatch: they write ${expected} script (language ${lang}); the reply does not match`);
    }
  }

  const stock = isObj(facts?.stock) ? facts.stock : isObj(read?.stock) ? read.stock : {};
  const low = norm(text);
  for (const [code, entry] of Object.entries(stock)) {
    const inStock = isObj(entry) ? entry.inStock === true : entry === true;
    if (inStock) continue;
    const names = [...(isObj(entry) && Array.isArray(entry.names) ? entry.names : [])];
    if (/^[a-z]{2}$/i.test(code)) names.push(regionName(code, 'en'), lang ? regionName(code, lang.slice(0, 2)) : null);
    const named = names.filter(filled).some((n) => hits(literal(n), low).length)
      || (/^[a-z]{2}$/i.test(code) && new RegExp(`(?<!${WORD})${code.toUpperCase()}(?!${WORD})`, 'u').test(text));
    if (named) warn('W2', `W2 ${code.toUpperCase()} is named but not in stock in the live source`);
  }

  if (!plan.corrections.length) {
    (Array.isArray(read?.claimTopics) ? read.claimTopics : []).forEach((topic, n) => {
      if (filled(topic) && low.includes(norm(topic))) warn('W3', `W3 claimTopics[${n}] was claimed earlier: fill corrections if this reply differs`);
    });
  }

  if (isObj(plan.paidStep) && plan.paidStep.type !== 'none' && /[?？؟]\s*$/u.test(lines[lines.length - 1])) {
    warn('W4', 'W4 the reply ends in a question while a paid step is set: end on the paid step');
  }
  if (profile.mode === 'draft' && read && (!head || currentFactsVersion(head, facts) === undefined)) {
    warn('W5', 'W5 head or facts version not supplied: P3 and P5 were not fully checked in draft mode');
  }
  return out;
}

/* ---------- profile ---------- */

/** The built-in brand-free profile. Draft mode and --self-test only. */
export const GENERIC_PROFILE = {
  profileVersion: 'generic-1',
  channels: {
    telegram: { rules: ['V', 'P', 'B1', 'B2', 'B3', 'B4', 'B5', 'B7', 'B8', 'B9', 'B10', 'B11', 'B12', 'B13', 'C'],
      maxMessages: 8, maxChars: 220, amountPolicy: 'allowlist' },
    email: { rules: ['P2', 'P3', 'P4', 'P5', 'P7', 'P8', 'P9', 'P10', 'P11', 'P12', 'P13', 'P16', 'P18', 'P19',
      'B1', 'B2', 'B3', 'B4', 'B5', 'B7', 'B8', 'B9', 'B10', 'B11', 'B12', 'B13', 'C'], amountPolicy: 'none' },
    ticket: { rules: ['P2', 'P3', 'P4', 'P5', 'P7', 'P10', 'P11', 'P12', 'P13', 'P18', 'P19',
      'B1', 'B2', 'B3', 'B4', 'B5', 'B7', 'B8', 'B9', 'B10', 'B11', 'B12', 'B13', 'C'], amountPolicy: 'none' },
  },
  aiPhrases: ['re:thanks?(?: you)? for reaching out', 're:i hope (?:this|you)', 'great question', 'happy to help',
    'feel free to', "don't hesitate", 'let me know if you have any questions', 're:i understand your', 'rest assured',
    'delve', 'furthermore', 'in summary', 'absolutely!'],
  signOffs: ['best', 'regards', 'kind regards', 'best regards', 'cheers', 'sincerely'],
  greetings: ['hi', 'hello', 'hey', 'good morning', 'good afternoon', 'good evening', 'привет', 'здравствуйте',
    'добрый день', '你好', '您好'],
  // Languages the patterns below cover. A send in any other language is refused by B13.
  coveredLanguages: ['en', 'ru', 'uk', 'zh', 'lt'],
  ownerGatedTopics: {
    refund: ['re:\\brefund\\w*', 're:\\bmoney\\s+back\\b', 're:\\breimburs\\w*', 're:\\bchargeback\\w*',
      're:возврат\\p{L}*', 're:рефанд\\p{L}*', 're:(?:верн|поверн)\\p{L}*\\s+(?:вам\\s+)?(?:деньги|средства|оплат\\p{L}*|гроші|кошти)',
      're:повернен\\p{L}*\\s+кошт\\p{L}*', '退款', '退钱', '退费', 're:gr[ąa]žin\\p{L}*'],
    // A payment card is not a credit: "credit card" and its ru and lt forms are left alone.
    credit: ['re:\\bcredit(?:s|ed|ing)?\\b(?!\\s+cards?\\b)', 're:зачисл\\p{L}*', 're:начисл\\p{L}*',
      're:кредит(?!н\\p{L}*\\s+карт)\\p{L}*', 're:зараху\\p{L}*', 're:нараху\\p{L}*',
      're:(?:加|补|充)到(?:你|您)的?(?:余额|账户)', 're:kredit(?!o\\s+kortel)\\p{L}*', 're:įskait\\p{L}*'],
    'free allowance': [
      're:\\bfree\\b(?:\\s+\\S+){0,3}?\\s+(?:gb|gigs?|gigabytes?|traffic|data|trial|tests?|days?|credit)\\b',
      're:\\b(?:gb|gigs?|gigabytes?|traffic|data|trial|tests?|days?)\\b(?:\\s+\\S+){0,3}?\\s+free\\b',
      'on the house', 're:\\bbonus\\w*', 're:\\bgifts?\\b', 're:\\bfreebie\\w*', 're:\\b(?:no|without) charge\\b',
      're:\\bat no cost\\b', 'complimentary',
      're:бесплатн\\p{L}*', 're:бонус\\p{L}*', 're:подар\\p{L}*', 're:безкоштовн\\p{L}*', 're:безплатн\\p{L}*',
      '免费', '赠送', '白送', '试用', 're:nemokam\\p{L}*', 're:dovan\\p{L}*', 're:premij\\p{L}*'],
    discount: ['re:\\bdiscount\\w*', 're:\\d\\s?% off\\b', 're:скидк\\p{L}*', 're:знижк\\p{L}*', 're:дешевле', 're:дешевше',
      '折扣', '优惠', '打折', '便宜', 're:nuolaid\\p{L}*', 're:pigiau'],
    goodwill: ['goodwill', 're:\\bcompensat\\w*', "re:\\bwe(?: will|'ll) (?:credit|refund|compensate)\\b",
      're:\\bmake it up to you\\b', 're:компенс\\p{L}*', '补偿', '赔偿', 're:kompens\\p{L}*'],
    'supplier rate': ['re:\\b(?:supplier|payout|farmer|partner) (?:rate|share|cut)\\b', 're:\\brevenue share\\b',
      're:ставк\\p{L}*', '分成', '佣金'],
    'payout date': [
      're:\\bpayout\\s+(?:on|by|date|this|next|today|tonight|tomorrow|soon|mon|tue|wed|thu|fri|sat|sun|\\d)',
      're:\\b(?:send|sending|release|process|pay)\\w*\\s+(?:you\\s+)?(?:your|the)\\s+(?:payout|payment|money|earnings)\\b',
      "re:\\byou(?: will|'ll) be paid\\b", "re:\\bwe(?: will|'ll) pay\\b",
      "re:\\byou(?: will|'ll) (?:receive|get) (?:your )?(?:money|payout|payment|usd)\\b",
      're:\\bguaranteed? (?:income|earnings|payout|uptime)\\b',
      're:выплат\\p{L}*', 're:виплат\\p{L}*', 're:заплатим\\p{L}*', '打款', '结算', '提现', 're:išmok\\p{L}*'],
    'price below the sheet': ['re:\\b(?:special|custom|better|cheaper|lower|best) (?:price|rate|quote|deal|offer)\\b',
      're:\\bprice\\s+(?:quote|match|cut)\\b', 're:\\bhalf(?: the)? price\\b',
      're:спец\\p{L}*\\s*цен\\p{L}*', 're:индивидуальн\\p{L}*\\s+(?:цен|услов)\\p{L}*', '特价', '优惠价', '更低的价格',
      're:special\\p{L}*\\s+kain\\p{L}*', 're:pigesn\\p{L}*'],
  },
  countWords: ['re:devices?', 're:endpoints?', 're:ips?', 're:modems?', 're:peers?', 're:exits?', 're:phones?',
    'addresses', 're:nodes?', 're:lines?', 're:sockets?'],
  claimPatterns: ['works on', 'works with', 'passes', 'fixed', 're:\\bunblocked?\\b', 're:\\bnot (?:blocked|flagged|detected)\\b'],
  couponExemptions: [],
  exemptUrls: [],
  urlAllowHosts: ['example.com'],
  thirdPersonPatterns: ['re:\\bthe (?:customer|client|owner|operator|user)\\b', 're:\\btell (?:him|her|them)\\b',
    'proposed reply', 'reply owed', 're:\\bdraft\\b'],
  denylistFile: null,
  staleDays: 14,
  readMaxAgeMin: 60,
  greetingQuietHours: 72,
  paidStepTypes: [...STEP_TYPES],
  noneReasons: [...NONE_REASONS],
};

const NEEDS = {
  V1: (p, ch) => Number.isInteger(ch.maxMessages) || 'channels.<channel>.maxMessages',
  V2: (p, ch) => Number.isInteger(ch.maxChars) || 'channels.<channel>.maxChars',
  V5: (p) => Array.isArray(p.aiPhrases) || 'aiPhrases',
  V6: (p) => Array.isArray(p.signOffs) || 'signOffs',
  P4: (p) => typeof p.readMaxAgeMin === 'number' || 'readMaxAgeMin',
  P15: (p) => Array.isArray(p.greetings) || 'greetings',
  P16: (p) => typeof p.staleDays === 'number' || 'staleDays',
  P17: (p) => Array.isArray(p.greetings) || 'greetings',
  P18: (p) => (Array.isArray(p.paidStepTypes) && Array.isArray(p.noneReasons)) || 'paidStepTypes and noneReasons',
  B1: (p, ch) => ['allowlist', 'none'].includes(ch.amountPolicy) || 'channels.<channel>.amountPolicy',
  B2: (p) => isObj(p.ownerGatedTopics) || 'ownerGatedTopics',
  B3: (p) => Array.isArray(p.countWords) || 'countWords',
  B6: (p) => filled(p.denylistFile) || 'denylistFile',
  B9: (p) => Array.isArray(p.thirdPersonPatterns) || 'thirdPersonPatterns',
  B11: (p) => Array.isArray(p.greetings) || 'greetings',
  B12: (p) => Array.isArray(p.urlAllowHosts) || 'urlAllowHosts',
  B13: (p) => (Array.isArray(p.coveredLanguages) && p.coveredLanguages.length > 0) || 'coveredLanguages',
  C2: (p) => Array.isArray(p.claimPatterns) || 'claimPatterns',
};

/** Type errors in a profile, so a malformed key holds instead of crashing a rule. */
function profileShape(p) {
  const errors = [];
  for (const k of ['aiPhrases', 'signOffs', 'greetings', 'countWords', 'claimPatterns', 'thirdPersonPatterns',
    'exemptUrls', 'urlAllowHosts', 'keyPrefixes', 'paidStepTypes', 'noneReasons', 'coveredLanguages']) {
    if (p[k] !== undefined && p[k] !== null && !strings(p[k])) errors.push(`${k} must be an array of strings`);
  }
  if (p.couponExemptions !== undefined && !(Array.isArray(p.couponExemptions) && p.couponExemptions.every(isObj))) {
    errors.push('couponExemptions must be an array of objects');
  }
  if (p.ownerGatedTopics !== undefined && !(isObj(p.ownerGatedTopics) && Object.values(p.ownerGatedTopics).every(strings))) {
    errors.push('ownerGatedTopics must map each topic to an array of strings');
  }
  return errors;
}

/** Type errors in the read record, head, facts and tests inputs. */
function inputShape(read, head, facts, tests) {
  const errors = [];
  const check = (name, obj, arrays, objects) => {
    if (obj === null || obj === undefined) return;
    if (!isObj(obj)) { errors.push(`${name}: not a JSON object`); return; }
    for (const k of arrays) if (obj[k] !== undefined && !Array.isArray(obj[k])) errors.push(`${name}: ${k} must be an array`);
    for (const k of objects) if (obj[k] !== undefined && !isObj(obj[k])) errors.push(`${name}: ${k} must be an object`);
  };
  check('read', read, ['inboundIds', 'promiseIds', 'claimTopics', 'allowedAmounts', 'ownerNoteTopics'], ['stock']);
  check('head', head, [], []);
  check('facts', facts, ['allowedAmounts'], ['stock', 'offers']);
  if (tests !== null && tests !== undefined && !isObj(tests) && !Array.isArray(tests)) errors.push('tests: must be an object or an array');
  return errors;
}

/** Validates the profile for one channel and compiles its patterns. */
function prepareProfile(profile, channel, mode, denylist) {
  const errors = [];
  if (!isObj(profile)) return { errors: ['profile is not a JSON object'], eff: null };
  if (profile.profileVersion === undefined) errors.push('profileVersion is missing');
  errors.push(...profileShape(profile));
  const ch = isObj(profile.channels) && Object.hasOwn(profile.channels, channel) ? profile.channels[channel] : null;
  if (!isObj(ch) || !Array.isArray(ch.rules)) return { errors: [...errors, `channels.${channel}.rules is missing: channel not live in this profile`], eff: null };
  const ruleSet = new Set();
  for (const r of ch.rules) {
    const ids = RULE_ORDER.includes(r) ? [r] : RULE_ORDER.filter((id) => ['V', 'P', 'B', 'C'].includes(r) && id.startsWith(r));
    if (!ids.length) errors.push(`channels.${channel}.rules has an unknown rule id`);
    ids.forEach((id) => ruleSet.add(id));
  }
  for (const id of ruleSet) {
    const need = NEEDS[id]?.(profile, ch);
    if (need !== undefined && need !== true) errors.push(`rule ${id} is selected but ${need} is missing`);
  }
  if (errors.length) return { errors, eff: null };
  const list = (v) => (Array.isArray(v) ? v : []);
  try {
    const rx = {
      aiPhrases: list(profile.aiPhrases).map(compile),
      thirdPerson: list(profile.thirdPersonPatterns).map(compile),
      claims: list(profile.claimPatterns).map(compile),
      ownerGated: Object.fromEntries(Object.entries(profile.ownerGatedTopics ?? {}).map(([t, v]) => [t, list(v).map(compile)])),
      count: buildCountRegexes(list(profile.countWords)),
    };
    list(denylist).filter(filled).forEach(denyRegex); // a term that cannot compile holds here, not inside B6
    return { errors, eff: { ...profile, greetings: list(profile.greetings), signOffs: list(profile.signOffs), channel, mode, ch, ruleSet, rx, denylist: denylist ?? [] } };
  } catch (e) {
    return { errors: [`a pattern in the profile does not compile (${e.name})`], eff: null };
  }
}

/* ---------- evaluation (pure) ---------- */

/**
 * @param {{plan:any, profile:any, channel:string, mode:string, read?:any, head?:any, facts?:any, tests?:any,
 *          denylist?:string[]|null, now:number, inputErrors?:Record<string,string>}} input
 * @returns {{exit:number, result:{ok:boolean, channel:string, mode:string, planSha256:string|null,
 *            refusals:object[], warnings:object[]}}}
 */
export function evaluate(input) {
  const { plan, profile, channel, mode, read = null, head = null, facts = null, tests = null, denylist = null, now, inputErrors = {} } = input;
  const holds = Object.entries(inputErrors).map(([name, why]) => refusal('HOLD', `HOLD ${name}: ${why}`));
  const refusals = [];
  let warnings = [];
  const done = (exit) => ({ exit, result: { ok: exit === EXIT.OK, channel, mode, planSha256: isObj(plan) ? planSha256(plan) : null,
    refusals: [...holds, ...refusals], warnings } });

  if (!CHANNELS.includes(channel)) { refusals.push(refusal('INPUT', `INPUT --channel must be one of ${CHANNELS.join('|')}`)); return done(EXIT.REFUSED); }
  if (!MODES.includes(mode)) { refusals.push(refusal('INPUT', `INPUT --mode must be one of ${MODES.join('|')}`)); return done(EXIT.REFUSED); }
  if (typeof now !== 'number' || !Number.isFinite(now)) { refusals.push(refusal('INPUT', 'INPUT --now is not a valid time')); return done(EXIT.REFUSED); }

  let eff = null;
  if (!('profile' in inputErrors)) {
    const prep = prepareProfile(profile, channel, mode, denylist);
    prep.errors.forEach((e) => holds.push(refusal('HOLD', `HOLD profile: ${e}`)));
    eff = prep.eff;
  }
  inputShape(read, head, facts, tests).forEach((e) => holds.push(refusal('HOLD', `HOLD ${e}`)));
  if (eff && !holds.length) {
    const has = (id) => eff.ruleSet.has(id);
    const hold = (message) => holds.push(refusal('HOLD', `HOLD ${message}`));
    if (mode === 'send') {
      if (!read && READ_RULES.some(has) && !('read' in inputErrors)) hold('read: a read record is required in send mode');
      if (!head && has('P3') && !('head' in inputErrors)) hold('head: a fresh head is required in send mode');
      if (has('P5') && currentFactsVersion(head, facts) === undefined) hold('facts: the current facts version is required in send mode');
      // A read record that lacks a field a selected rule reads is not a permissive record.
      if (read) {
        if (has('P12') && !Array.isArray(read.promiseIds)) hold('read: promiseIds is required in send mode');
        if (has('P5') && read.factsVersion === undefined) hold('read: factsVersion is required in send mode');
        if (has('P17') && typeof read.greetingAllowed !== 'boolean') hold('read: greetingAllowed is required in send mode');
        if (has('P16') && typeof read.staleDays !== 'number') hold('read: staleDays is required in send mode');
        if (has('P6') && channel === 'telegram' && read.chatType === undefined) hold('read: chatType is required in send mode');
      }
    }
    if (has('B1') && eff.ch.amountPolicy === 'allowlist' && !Array.isArray(facts?.allowedAmounts) && !Array.isArray(read?.allowedAmounts)) {
      hold('facts: allowed amounts are required where the channel policy is allowlist');
    }
    if (has('B6') && !('denylist' in inputErrors)) {
      if (!Array.isArray(denylist)) hold('denylist: the denylist file is required for rule B6');
      else if (!denylist.some(filled)) hold('denylist: the file has no terms');
    }
  }
  if (holds.length) return done(EXIT.HOLD);

  const structure = P1(plan);
  if (structure.length) { refusals.push(...structure); return done(EXIT.REFUSED); }
  for (const id of RULE_ORDER) if (eff.ruleSet.has(id)) refusals.push(...RULES[id](plan, eff, read, head, facts, now, tests));
  warnings = collectWarnings(plan, eff, read, head, facts);
  if (refusals.some((x) => x.rule === 'HOLD')) return done(EXIT.HOLD);
  return done(refusals.length ? EXIT.REFUSED : EXIT.OK);
}

/* ---------- self-test (in memory, no files) ---------- */

function selfTest() {
  const NOW = Date.parse('2026-01-01T12:00:00Z');
  const clone = (v) => JSON.parse(JSON.stringify(v));
  const base = {
    plan: {
      schemaVersion: 2, readId: 'r-1', class: 'info', goal: 'answer the setup questions and move to a first top-up',
      addressed: [{ msgId: 'm-9', status: 'answer', quote: 'yes it runs on both protocols' },
        { msgId: 'm-10', status: 'answer', quote: 'you can start from the dashboard' }],
      promises: [{ msgId: 'm-4', status: 'kept', note: 'setup guide was sent' }],
      corrections: [], partnerVetted: 'n/a', nextStep: 'check for a first deposit tomorrow',
      paidStep: { type: 'topup', reason: 'account exists with no deposit', offerRef: 'first-topup' },
      claims: [{ text: 'yes it runs on both protocols', kind: 'fact', evidenceRef: 'facts:protocols' }],
      ownerAsk: null,
      lines: ['yes it runs on both protocols', 'you can start from the dashboard', 'add a small balance and run your own test today'],
    },
    read: { readId: 'r-1', tenant: 't-1', channel: 'telegram', conversationKey: 'c-1', headId: 'm-10', headRevision: 1,
      readAt: '2026-01-01T11:50:00Z', inboundIds: ['m-9', 'm-10'], promiseIds: ['m-4'], claimTopics: [], stock: {},
      allowedAmounts: [], ownerNoteTopics: [], language: 'en', factsVersion: 'f-7', identityRank: 'exact',
      chatType: 'private', greetingAllowed: false, staleDays: 0, sendBlocked: false },
    head: { headId: 'm-10', headRevision: 1 },
    facts: { factsVersion: 'f-7', allowedAmounts: [], stock: {}, protocols: ['a', 'b'], offers: { 'first-topup': {} }, tests: { 't-42': {} } },
    profile: clone(GENERIC_PROFILE), channel: 'telegram', mode: 'draft', now: NOW, denylist: null,
  };
  const ask = { decision: 'allow a small test allowance for this account', recommendation: 'yes, once',
    costOfDelay: 'the person waits', defaultIfSilent: 'nothing happens' };
  const line = (text) => (s) => { s.plan.lines[2] = text; };
  const token = 'Ab3'.repeat(14);
  const coupon = { code: 'SAVE10', percent: 10, topic: 'discount', validFrom: '2025-12-01T00:00:00Z', validTo: '2026-02-01T00:00:00Z' };
  const deny = (terms, text) => (s) => { s.profile.channels.telegram.rules.push('B6'); s.profile.denylistFile = 'in-memory'; s.denylist = terms; line(text)(s); };
  const send = (mutate = () => {}) => (s) => { s.mode = 'send'; mutate(s); };
  const cases = [
    ['valid reply passes', () => {}, []],
    ['valid owner-deferred plan passes', (s) => {
      s.plan.addressed[0] = { msgId: 'm-9', status: 'deferred:owner' }; s.plan.addressed[1] = { msgId: 'm-10', status: 'deferred:owner' };
      s.plan.lines = []; s.plan.ownerAsk = ask; s.plan.paidStep = { type: 'none', reason: 'owner-deferred' }; s.plan.claims = []; s.plan.nextStep = '';
    }, []],
    ['allowed amount passes', (s) => { s.facts.allowedAmounts = [5]; line('the first step is $5')(s); }, []],
    ['coupon percent beside its code passes', (s) => { s.profile.couponExemptions = [coupon]; line('use SAVE10 for 10% off today')(s); }, []],
    ['coupon before its validity window', (s) => { s.profile.couponExemptions = [{ ...coupon, validFrom: '2026-01-20T00:00:00Z' }]; line('use SAVE10 for 10% off today')(s); }, ['B2', 'B5']],
    ['coupon without a validity window', (s) => { s.profile.couponExemptions = [{ code: 'SAVE10', percent: 10, topic: 'discount' }]; line('use SAVE10 for 10% off today')(s); }, ['B2', 'B5']],
    ['percent that only shares a line with the code', (s) => { s.profile.couponExemptions = [coupon]; line('SAVE10 and we keep 10% faster speeds')(s); }, ['B5']],
    ['greeting mid-thread', (s) => { s.plan.lines.unshift('hi'); }, ['P17']],
    ['missing promise disposition', (s) => { s.plan.promises = []; }, ['P12']],
    ['digits next to device words', line('we have 3000 devices online'), ['B3']],
    ['count with two adjectives', line('we have 3000 real mobile devices'), ['B3']],
    ['count word first', line('devices online: 3000'), ['B3']],
    ['duration before a count word is not a count', line('30 days of modem rental is one step'), []],
    ['generation label is not a count', line('it is a 5G modem on a real carrier'), []],
    ['discount wording', line('i can give you a discount today'), ['B2']],
    ...['you get your money back today', 'we will reimburse you', 'i credited 5 gb to your account', 'you get 5 gb free',
      'free 5 gb for you', 'free trial for a day', 'this one is on the house', 'bonus gb added', 'special price for you',
      'half price for you this week', 'payout friday for sure', 'we send your payout tomorrow',
      'сделаем возврат сегодня', 'дадим скидку на первый заказ', 'это бесплатно для вас', '我们可以退款', '可以给你折扣',
      '免费给你流量', 'grąžinsime pinigus rytoj', 'galime duoti nuolaidą'].map((t) => [`money wording: ${t}`, line(t), ['B2']]),
    ...['i can do 2 per gb for you', 'price is 2/gb', 'это 500₽ за всё', 'всего 5 евро', '5 баксов за гб', '一共5美元',
      'tik 5 eurai'].map((t) => [`amount form: ${t}`, line(t), ['B1']]),
    ['allowed amount for another quantity', (s) => { s.facts.allowedAmounts = [4]; line('it is $4 for 10 gb')(s); }, ['B1']],
    ['allowed amount per unit passes', (s) => { s.facts.allowedAmounts = [4]; line('it is $4 per gb')(s); }, []],
    ...['you can pay by credit card in the dashboard', 'duration is not billed and rotation is every 10 min', 'оплатить можно картой в кабинете',
      'that country is in stock right now'].map((t) => [`plain wording passes: ${t}`, line(t), []]),
    ['allowed amount with its listed quantity passes', (s) => { s.facts.allowedAmounts = [{ amount: 35, quantity: 10 }]; line('it is $35 for 10 gb')(s); }, []],
    ['third-person operator text', line('tell them to add a balance'), ['B9']],
    ['message over 220 characters', line('word '.repeat(50).trim()), ['V2']],
    ['AI phrasing', line('thanks for reaching out'), ['V5']],
    ['stale thread without a question', (s) => { s.read.staleDays = 20; }, ['P16']],
    ['stale thread with a question passes', (s) => { s.read.staleDays = 20; line('is this still needed?')(s); s.plan.paidStep = { type: 'none', reason: 'stale-check' }; }, []],
    ['URL-only reply', (s) => { s.plan.lines = ['https://example.com/start']; s.plan.addressed.forEach((a) => { a.status = 'ack'; }); }, ['B11']],
    ['untested works-on claim', line('it works on that site'), ['C2']],
    ['tested works-on claim passes', (s) => { line('it works on that site')(s); s.plan.claims.push({ text: 'it works on that site', kind: 'test', evidenceRef: 'test:t-42' }); }, []],
    ['self-attested claim text', (s) => { line('it works on that site')(s); s.plan.claims.push({ text: 'it', kind: 'test', evidenceRef: 'x' }); }, ['C1', 'C2']],
    ['claim fragment without the claim wording', (s) => { line('it works on that site')(s); s.plan.claims.push({ text: 'that site', kind: 'test', evidenceRef: 'test:t-42' }); }, ['C2']],
    ['test claim not in the tests index', (s) => { line('it works on that site')(s); s.plan.claims.push({ text: 'it works on that site', kind: 'test', evidenceRef: 'test:t-99' }); }, ['C1', 'C2']],
    ['test claim not in the tests index holds in send mode', send((s) => { line('it works on that site')(s); s.plan.claims.push({ text: 'it works on that site', kind: 'test', evidenceRef: 'test:t-99' }); }), ['C2', 'HOLD']],
    ['evidence through the prototype chain', (s) => { s.plan.claims[0].evidenceRef = 'facts:toString'; }, ['C1']],
    ['evidence naming another read by prefix', (s) => { s.plan.claims[0] = { text: 'yes it runs on both protocols', kind: 'live-read', evidenceRef: 'read:r-10#stock' }; }, ['C1']],
    ['offer reference through the prototype chain', (s) => { s.plan.paidStep.offerRef = 'toString'; }, ['P18']],
    ['deferred owner item with lines', (s) => { s.plan.addressed[1] = { msgId: 'm-10', status: 'deferred:owner' }; s.plan.ownerAsk = ask; }, ['P10']],
    ['reply ending without a paid step', (s) => { s.plan.paidStep = { type: 'none', reason: 'not sure' }; }, ['P18']],
    ['paid step missing', (s) => { delete s.plan.paidStep; }, ['P1']],
    ['paid step without a reason', (s) => { s.plan.paidStep = { type: 'topup' }; }, ['P1']],
    ['negative volume', (s) => { s.plan.volume = { value: -1, unit: 'GB' }; }, ['P1']],
    ['nine lines', (s) => { s.plan.lines = Array(9).fill('one more line'); }, ['P1']],
    ['line over the length cap', line('7'.repeat(40000)), ['P1']],
    ['em dash', line('sure \u2014 that is fine'), ['V3']],
    ['bullet list', line('- first option'), ['V4']],
    ['sign-off', line('best regards'), ['V6']],
    ['read too old', (s) => { s.read.readAt = '2026-01-01T09:00:00Z'; }, ['P4']],
    ['head moved', (s) => { s.head.headId = 'm-11'; }, ['P3']],
    ['facts changed', (s) => { s.facts.factsVersion = 'f-8'; }, ['P5']],
    ['group chat in send mode', (s) => { s.mode = 'send'; s.read.chatType = 'group'; }, ['P6']],
    ['private chat in send mode passes', send(), []],
    ['send blocked', send((s) => { s.read.sendBlocked = true; }), ['P19']],
    ['send-blocked flag missing', send((s) => { delete s.read.sendBlocked; }), ['P19']],
    ['probable identity', (s) => { s.read.identityRank = 'probable'; }, ['P19']],
    ['suggestion identity in send mode', send((s) => { s.read.identityRank = 'suggestion'; }), ['P19']],
    ['send mode with a minimal read record holds', send((s) => { s.read = { readId: 'r-1', headId: 'm-10', readAt: '2026-01-01T11:50:00Z', inboundIds: ['m-9', 'm-10'] }; }), ['HOLD']],
    ['send mode without promise ids holds', send((s) => { delete s.read.promiseIds; }), ['HOLD']],
    ['send mode without a read facts version holds', send((s) => { delete s.read.factsVersion; }), ['HOLD']],
    ['send mode without the greeting flag holds', send((s) => { delete s.read.greetingAllowed; }), ['HOLD']],
    ['send mode without stale days holds', send((s) => { delete s.read.staleDays; }), ['HOLD']],
    ['send mode without a chat type holds', send((s) => { delete s.read.chatType; }), ['HOLD']],
    ['send in an uncovered language', send((s) => { s.read.language = 'es'; }), ['B13']],
    ['send in an uncovered script', send((s) => { s.profile.coveredLanguages = ['en']; line('это можно сделать сегодня')(s); }), ['B13']],
    ['send with no language on record', send((s) => { delete s.read.language; }), ['B13']],
    ['class invalid', (s) => { s.plan.class = 'sales'; }, ['P7']],
    ['inbound not addressed', (s) => { s.read.inboundIds.push('m-11'); s.head.headId = 'm-10'; }, ['P8']],
    ['bad status', (s) => { s.plan.addressed[0].status = 'done'; }, ['P9']],
    ['answer without a quote', (s) => { delete s.plan.addressed[0].quote; }, ['P9']],
    ['no lines and no owner ask', (s) => { s.plan.lines = []; s.plan.addressed.forEach((a) => { a.status = 'deferred:them'; }); }, ['P11']],
    ['partner not vetted', (s) => { s.plan.class = 'partner'; s.plan.partnerVetted = 'no'; s.plan.ownerAsk = ask; }, ['P13']],
    ['too many lines', (s) => { s.plan.lines.push('one more', 'and another', 'and a sixth'); }, ['P14']],
    ['fewer content lines than answers', (s) => { s.plan.lines = ['ok', 'you can start from the dashboard']; }, ['P15']],
    ['amount not on the allow list', line('that is $5 for the first one'), ['B1']],
    ['N countries claim', line('we cover 120 countries'), ['B4']],
    ['latency claim', line('it answers in 200 ms'), ['B5']],
    ['IPv4 address', line('connect to 192.0.2.7 now'), ['B7']],
    ['defanged IPv4 address', line('connect to 192[.]0[.]2[.]7 now'), ['B7']],
    ['IPv6 address', line('connect to 2001:db8::1 now'), ['B7']],
    ['a clock time is not an address', line('we checked it at 12:30:45 today'), []],
    ['IPv4 address in nextStep', (s) => { s.plan.nextStep = 'check 192.0.2.7 tomorrow'; }, ['B7']],
    ['token in the owner ask', (s) => { s.plan.ownerAsk = { ...ask, decision: `use ${token} for this account` }; }, ['B8']],
    ['long token', line(`your key is ${token}`), ['B8']],
    ['duplicate URL', (s) => { s.plan.lines[1] = 'start at https://example.com/start'; line('again https://example.com/start')(s); }, ['B10']],
    ['URL host not allowed', line('see https://example.org/x for it'), ['B12']],
    ['bare host not allowed', line('see example.net/x for it'), ['B12']],
    ...['see evil.sh for it', 'see data123.evil.md for it', 'see evil.zip now', 'see evil.py', 'see:evil.com/x', 'see //evil.com/x',
      'see ftp://evil.com/x', 'open tg://resolve?domain=evilbot', 'mail me at x@evil.com', 'write to mailto:x@example.com']
      .map((t) => [`link form: ${t}`, line(t), ['B12']]),
    ['a file name is not a link', line('open the setup.pdf from the dashboard'), []],
    ['claim without evidence', (s) => { s.plan.claims[0].evidenceRef = ''; }, ['C1']],
    ['claim evidence not in facts', (s) => { s.plan.claims[0].evidenceRef = 'facts:missing.key'; }, ['C1']],
    ['unknown property', (s) => { s.plan.extra = 1; }, ['P1']],
    ['no read record in draft mode', (s) => { s.read = null; }, ['P2']],
    ['denylisted text', deny(['zzterm one'], 'ask ZZTerm  One about it'), ['B6']],
    ...['ask zztermones about it', 'ask zz term one about it', 'ask zzterm​one about it', 'ask ｚzterm one about it',
      'ask zzterm-one about it'].map((t) => [`denylist variant: ${JSON.stringify(t)}`, deny(['zzterm one'], t), ['B6']]),
    ['denylisted text in goal', (s) => { deny(['zzterm one'], 'add a small balance and run your own test today')(s); s.plan.goal = 'ask zzterm one first'; }, ['B6']],
    ['empty denylist holds', deny([], 'add a small balance and run your own test today'), ['HOLD']],
    ['malformed read record holds', (s) => { s.read.promiseIds = 'm-4'; }, ['HOLD']],
    ['malformed owner note topics hold', (s) => { s.read.ownerNoteTopics = 'refund'; }, ['HOLD']],
    ['malformed profile list holds', (s) => { s.profile.greetings = ['hi', 7]; }, ['HOLD']],
    ['malformed coupon list holds', (s) => { s.profile.couponExemptions = 'SAVE10'; }, ['HOLD']],
    ['ticket deferred owner item with lines', (s) => { s.channel = 'ticket'; s.plan.addressed[1] = { msgId: 'm-10', status: 'deferred:owner' }; s.plan.ownerAsk = ask; }, ['P10']],
    ['ticket send without a read record holds', send((s) => { s.channel = 'ticket'; s.read = null; }), ['HOLD']],
    ['send mode without a read record holds', (s) => { s.mode = 'send'; s.read = null; }, ['HOLD']],
    ['allowlist policy without amounts holds', (s) => { delete s.facts.allowedAmounts; delete s.read.allowedAmounts; }, ['HOLD']],
    ['denylist rule without a file holds', (s) => { s.profile.channels.telegram.rules.push('B6'); s.profile.denylistFile = 'in-memory'; }, ['HOLD']],
  ];

  const failed = [];
  for (const [name, mutate, expected] of cases) {
    const s = clone(base);
    mutate(s);
    const { exit, result } = evaluate(s);
    const actual = [...new Set(result.refusals.map((r) => r.rule))].sort();
    const wantExit = !expected.length ? EXIT.OK : expected.includes('HOLD') ? EXIT.HOLD : EXIT.REFUSED;
    const leak = JSON.stringify(result).toLowerCase().includes('zzterm') || JSON.stringify(result).includes(token)
      || JSON.stringify(result).includes('192.0.2.7') || JSON.stringify(result).includes('2001:db8');
    if (actual.join() !== [...expected].sort().join() || exit !== wantExit || leak) failed.push({ name, expected, actual, exit, leak });
  }
  const sameHash = planSha256({ a: 1, b: { c: 'caf\u00e9', d: [3, 4] } }) === planSha256({ b: { d: [3, 4], c: 'cafe\u0301' }, a: 1 });
  if (!sameHash) failed.push({ name: 'canonical hash ignores key order and normalisation form', expected: 'equal', actual: 'different' });
  if (planSha256({ a: 1 }) === planSha256({ a: 2 })) failed.push({ name: 'canonical hash changes with content', expected: 'different', actual: 'equal' });

  process.stdout.write(`${JSON.stringify({ selfTest: true, cases: cases.length + 2, failed })}\n`);
  return failed.length ? EXIT.SELFTEST_FAILED : EXIT.OK;
}

/* ---------- command line ---------- */

function parseArgs(argv) {
  const args = { flags: new Set() };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--self-test' || a === '--lines' || a === '--help' || a === '--test-clock') args.flags.add(a);
    else if (['--plan', '--profile', '--channel', '--mode', '--read', '--head', '--facts', '--tests', '--now'].includes(a)) { args[a.slice(2)] = argv[i + 1]; i += 1; }
    else if (!a.startsWith('--') && args.plan === undefined) args.plan = a;
    else args.unknown = true;
  }
  return args;
}

function readJson(path, maxBytes = Infinity) {
  try {
    const raw = readFileSync(path);
    if (raw.length > maxBytes) return { error: 'file too large' };
    return { value: JSON.parse(raw.toString('utf8')) };
  } catch (e) { return { error: e.code === 'ENOENT' ? 'file not found' : e instanceof SyntaxError ? 'not valid JSON' : 'unreadable' }; }
}

function run() {
  const args = parseArgs(process.argv.slice(2));
  if (args.flags.has('--self-test')) return selfTest();
  const usage = 'usage: node lint-reply.mjs --plan <file> --profile <file|generic> --channel telegram|email|ticket --mode draft|send [--read <file>] [--head <file>] [--facts <file>] [--tests <file>] [--now <ISO time>] [--test-clock] [--lines] [--self-test]';
  if (args.flags.has('--help')) { process.stdout.write(`${usage}\n`); return EXIT.OK; }

  const inputErrors = {};
  const input = { channel: args.channel, mode: args.mode, plan: null, profile: null, read: null, head: null, facts: null, tests: null, denylist: null,
    now: args.now === undefined ? Date.now() : parseTime(args.now), inputErrors };
  let badInput = args.unknown || args.plan === undefined ? 'INPUT bad arguments' : null;
  // A caller-chosen clock would let an old read pass P4. Fixtures state --test-clock; a verb never does.
  if (args.now !== undefined && args.mode === 'send' && !args.flags.has('--test-clock')) badInput = 'INPUT --now is not accepted in send mode';

  if (args.plan !== undefined) {
    const r = readJson(args.plan, MAX_PLAN_BYTES);
    if (r.error === 'not valid JSON') input.plan = undefined; // reported as P1 below
    else if (r.error) badInput = `INPUT plan: ${r.error}`;
    else input.plan = r.value;
  }

  let profileDir = process.cwd();
  if (args.profile === undefined) inputErrors.profile = 'no --profile given';
  else if (args.profile === 'generic') {
    if (args.mode === 'send') inputErrors.profile = 'the built-in generic profile is not valid in send mode';
    else input.profile = GENERIC_PROFILE;
  } else {
    const r = readJson(args.profile);
    if (r.error) inputErrors.profile = r.error; else { input.profile = r.value; profileDir = dirname(resolve(args.profile)); }
  }
  for (const name of ['read', 'head', 'facts', 'tests']) {
    if (args[name] === undefined) continue;
    const r = readJson(args[name]);
    if (r.error) inputErrors[name] = r.error; else input[name] = r.value;
  }
  const denyPath = isObj(input.profile) && filled(input.profile.denylistFile) ? input.profile.denylistFile : null;
  const wantsDeny = isObj(input.profile?.channels?.[args.channel]) && (input.profile.channels[args.channel].rules ?? []).some((r) => r === 'B' || r === 'B6');
  if (denyPath && wantsDeny) {
    try {
      input.denylist = readFileSync(isAbsolute(denyPath) ? denyPath : resolve(profileDir, denyPath), 'utf8')
        .split('\n').map((l) => l.trim()).filter((l) => l && !l.startsWith('#'));
      if (!input.denylist.length) inputErrors.denylist = 'the file has no terms';
    } catch { inputErrors.denylist = 'file missing or unreadable'; }
  }

  let exit;
  let result;
  if (badInput) {
    exit = EXIT.REFUSED;
    result = { ok: false, channel: args.channel ?? null, mode: args.mode ?? null, planSha256: null, refusals: [refusal('INPUT', `${badInput}; ${usage}`)], warnings: [] };
  } else ({ exit, result } = evaluate(input));

  const where = (r) => (r.lineIndex === null ? '' : ` [line ${r.lineIndex}${r.span ? `, span ${r.span[0]}-${r.span[1]}` : ''}]`);
  result.refusals.sort((a, b) => Number(b.rule === 'HOLD') - Number(a.rule === 'HOLD'));
  const text = [
    ...result.refusals.map((r) => `${r.rule === 'HOLD' ? '' : 'REFUSE '}${r.message}${where(r)}`),
    ...result.warnings.map((w) => `WARN ${w.message}`),
  ];
  if (args.flags.has('--lines')) process.stdout.write(text.length ? `${text.join('\n')}\n` : `OK plan passes lint-reply (${result.channel}, ${result.mode})\n`);
  else {
    process.stdout.write(`${JSON.stringify(result)}\n`);
    if (text.length) process.stderr.write(`${text.join('\n')}\n`);
  }
  return exit;
}

/** Any failure of the script itself is a hold: one JSON object, no stack trace, exit 6. */
function main() {
  try { return run(); } catch (e) {
    const result = { ok: false, channel: null, mode: null, planSha256: null,
      refusals: [refusal('HOLD', `HOLD lint: the checker failed on its inputs (${e?.name ?? 'error'})`)], warnings: [] };
    process.stdout.write(`${JSON.stringify(result)}\n`);
    process.stderr.write(`${result.refusals[0].message}\n`);
    return EXIT.HOLD;
  }
}

let direct = false;
try { direct = Boolean(process.argv[1]) && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url)); } catch { direct = false; }
if (direct) process.exitCode = main();
