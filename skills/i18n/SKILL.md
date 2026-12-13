---
name: "i18n"
description: "Use when designing, reviewing, or implementing internationalization (i18n), localization (l10n), BCP 47 locale tags, regional variants such as fr-CA vs fr-FR, language rollout priorities, message schemas, or language selectors."
kind: "dev"
---

# Internationalization (i18n)

Model locale data before choosing a library. Separate language, writing system, region, and user preferences such as currency, timezone, and measurement units.

## Choose the result

| Request | Result |
|---|---|
| Design | Propose the BCP 47 tag set, fallback chain, regional-variant policy, rollout order, and message schema for the target audience and runtime |
| Review | Audit locale tags, fallback resolution, plural handling, text direction, and language switching. Report each defect with location, failing input, and fix |
| Implement or add a language | Update catalogs, fallback matching, formatting calls, and plural or layout tests together |

For advice or review alone, leave files unchanged.

## Core standards

- **Use BCP 47 tags and CLDR-aware matching.** Follow `language[-script][-region]` (`en`, `fr-CA`, `pt-BR`, `es-419`, `zh-Hans`, `zh-Hant`). Prefer script subtags (`zh-Hans`, `zh-Hant`) over region subtags (`zh-CN`, `zh-TW`) when the distinction is the writing system. Normalize POSIX values such as `fr_CA.UTF-8` to `fr-CA` at the input boundary. Before matching catalogs, canonicalize the requested tag, maximize its script via CLDR `likelySubtags` (such as `Intl.Locale#maximize()`: `zh-TW` → `zh-Hant-TW`), and follow CLDR `parentLocales` (`es-MX` → `es-419`, `en-AU` → `en-001`) instead of relying on blind truncation alone
- **Keep one base catalog per shared-script language.** Avoid duplicating full catalogs across close regional variants that share a writing system, while keeping distinct scripts separate (`zh-Hans` and `zh-Hant` must not fall back into each other). For French, maintain one base catalog: choose `fr-CA` when the primary audience is Quebec or Canadian and route every `fr` tag (`fr`, `fr-FR`, `fr-BE`, `fr-CH`, …) to it with an explicit mapping (truncation never reaches `fr-CA`), or choose neutral `fr` when the primary audience is international and add sparse `fr-CA` overrides only when lexical or typographic differences justify maintenance. Apply the same base-plus-override pattern to other shared-script regional pairs such as `es` / `es-419` and `en` / `en-GB`
- **Delegate formatting and plurals to CLDR.** Use Unicode CLDR data through `Intl` (ECMA-402) or an ICU/CLDR library for dates, numbers, currencies, and plural categories. Avoid hand-coded `n === 1` plural checks because rules vary by language (in French, `0` and `1` take singular `one`, and exact millions take `many`; in English, `0` takes `other`)
- **Decouple non-language preferences.** Never derive timezone from a locale region (use the user or device timezone) or override a transaction's currency from the UI locale (use the transaction currency or explicit user preference). Keep the formatting locale independent from catalog fallback routing so a user with `fr-CA` formatting who receives a `fr` catalog still sees Canadian dates and numbers
- **Select language cleanly.** Resolve user preference in order: explicit saved choice, then the runtime's effective message locale (`Accept-Language` on HTTP; on POSIX `LC_ALL`, `LC_MESSAGES`, then `LANG`, with GNU gettext `LANGUAGE` taking precedence unless the effective locale is `C` or `POSIX`, which maps to the default locale), then the default locale. Keep a visible switcher instead of forcing GeoIP redirects. Show endonyms (`Français (Canada)`, `Deutsch`, `日本語`) and avoid country flags for languages
- **Prepare layout for expansion and direction.** Set `<html lang="..." dir="...">` on web documents, use CSS logical properties (`margin-inline-start` instead of `margin-left`) so right-to-left (RTL) scripts remain feasible later, and leave room for translated text expansion

## Consult on demand

- Read [standards and formats](references/standards-and-formats.md) for BCP 47 syntax, CLDR `parentLocales` and `likelySubtags` exceptions, `fr-CA` vs `fr-FR` differences, plural categories, and message or interchange schemas (ICU MessageFormat, MessageFormat 2, JSON, Fluent, gettext, XLIFF)
- Read [priority and UX](references/priority-and-ux.md) for language rollout frameworks (EFIGS, CJK, RTL), why market rankings disagree across metrics, selector ordering tradeoffs, and text-expansion heuristics

## Verify the result

Run the project's tests and verify behavior directly on real inputs:

1. **Tag parsing and fallback.** Confirm POSIX input (`fr_CA.UTF-8`, `C`), regional variants (`fr-FR`, `fr-BE` against a `fr-CA` or `fr` catalog), script/region maximization (`zh-TW` → `zh-Hant`, `es-MX` → `es-419`, `en-AU` → `en-001` or `en-GB`), missing keys, and unknown tags resolve to the expected catalog without silent data loss
2. **Plural boundaries.** Test every cardinal category supported by each target language (for example `0`, `1`, `2`, and `1000000` in French for `one`/`other`/`many`; `0`, `1`, `2`, `3`, `11`, `100` in Arabic)
3. **Formatting boundaries.** Check dates, times, decimal and grouping separators, and currency formatting across at least two distinct locales (such as `en-US` and `fr-CA`)
4. **Layout resilience.** Test short labels (≤10 characters) at +100–200% length and longer strings at +30–40% (or run pseudo-localization), and check double-width rendering when supporting CJK

After a fix, repeat the affected checks. Report any check you could not run.
