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

- **Use BCP 47 tags.** Follow `language[-script][-region]` (`en`, `fr-CA`, `pt-BR`, `es-419`, `zh-Hans`, `zh-Hant`). Prefer script subtags (`zh-Hans`, `zh-Hant`) over region subtags (`zh-CN`, `zh-TW`) when the distinction is the writing system. Normalize POSIX values such as `fr_CA.UTF-8` to `fr-CA` at the input boundary
- **Keep one base catalog per language.** Avoid maintaining two full catalogs for close regional variants. For French, use one base catalog: choose `fr-CA` when the primary audience is Quebec or Canadian and route `fr` and `fr-FR` to it, or choose neutral `fr` when the primary audience is international and add sparse `fr-CA` overrides only when lexical or formatting differences justify maintenance. Apply the same base-plus-override pattern to other regional pairs such as `es` / `es-419` and `en` / `en-GB`
- **Delegate formatting and plurals to CLDR.** Use Unicode CLDR data through `Intl` (ECMA-402) or an ICU/CLDR library for dates, numbers, currencies, and plural categories. Avoid hand-coded `n === 1` plural checks because rules vary by language (in French, `0` takes singular `one`; in English, `0` takes `other`)
- **Decouple non-language preferences.** Use the locale's region only as a default for currency, timezone, and measurement units. Store and pass explicit `currency`, `timeZone`, and `unit` values when users can choose them independently
- **Select language cleanly.** Resolve user preference in order: explicit saved choice, then `Accept-Language` or `LANG`, then the default locale. Keep a visible switcher instead of forcing GeoIP redirects. Show endonyms (`Français (Canada)`, `Deutsch`, `日本語`) and avoid country flags for languages
- **Prepare layout for expansion and direction.** Set `<html lang="..." dir="...">` on web documents, use CSS logical properties (`margin-inline-start` instead of `margin-left`) so right-to-left (RTL) scripts remain feasible later, and leave room for translated text expansion

## Consult on demand

- Read [standards and formats](references/standards-and-formats.md) for BCP 47 syntax, CLDR `parentLocales` and `likelySubtags` exceptions, `fr-CA` vs `fr-FR` differences, plural categories, and message or interchange schemas (ICU MessageFormat, MessageFormat 2, JSON, Fluent, gettext, XLIFF)
- Read [priority and UX](references/priority-and-ux.md) for language rollout frameworks (EFIGS, CJK, RTL), why market rankings disagree across metrics, selector ordering tradeoffs, and text-expansion heuristics

## Verify the result

Run the project's tests and verify behavior directly on real inputs:

1. **Tag parsing and fallback.** Confirm POSIX input (`fr_CA.UTF-8`), regional variants (`fr-FR` against a `fr-CA` or `fr` catalog), missing keys, and unknown tags resolve to the expected catalog without silent data loss
2. **Plural boundaries.** Test counts `0`, `1`, `2`, and `5` in English and every supported target language
3. **Formatting boundaries.** Check dates, decimal and grouping separators, and currency formatting across at least two distinct locales (such as `en-US` and `fr-CA`)
4. **Layout resilience.** Test short labels with 30–40% longer strings (or pseudo-localization) and check double-width rendering when supporting CJK

After a fix, repeat the affected checks. Report any check you could not run.
