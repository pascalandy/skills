---
name: "i18n"
id: "107347"
description: "Use when designing, reviewing, or implementing internationalization (i18n), localization (l10n), BCP 47 locale tags, regional variants such as fr-CA vs fr-FR, language rollout priorities, message schemas, or language selectors."
kind: "dev"
---

# Internationalization (i18n)

Model locale data before choosing a library. Separate language, writing system, region, and user preferences such as currency, timezone, and measurement units.

## Choose the result

| Request | Result |
|---|---|
| Design | Propose the BCP 47 tag set, fallback chain, regional-variant policy, rollout order, and message schema for the target audience and runtime |
| Review | Audit against the [i18n checklist](references/checklist.md). Report each defect with practice ID, location, failing input, and fix |
| Implement or add a language | Update catalogs, fallback matching, formatting calls, and plural or layout tests together |

For advice or review alone, leave files unchanged.

## Apply the checklist

Use the [i18n checklist](references/checklist.md) (`I18N_01`–`I18N_24`) for the requested task:

- For a focused change, apply the relevant items
- For a full compliance audit or new multi-language setup, check every applicable item and skip items outside the project's surface (such as web-only HTML/SEO rules for a CLI)
- Follow existing project contracts first; report preferences separately from defects
- Include the full checklist in the reply when requested

## Consult on demand

- Read [standards and formats](references/standards-and-formats.md) for BCP 47 syntax, CLDR `parentLocales` and `likelySubtags` exceptions, `fr-CA` vs `fr-FR` differences, plural rules, and concrete JSON/ICU/XLIFF schemas
- Read [priority and UX](references/priority-and-ux.md) for language rollout frameworks (FIGS/EFIGS, CJK, RTL), why market rankings disagree across metrics, selector ordering tradeoffs, and text-expansion heuristics

## Verify the result

Run the project's tests and verify behavior directly on real inputs (`I18N_23`, `I18N_24`):

1. **Tag parsing and fallback.** Confirm POSIX input (`fr_CA.UTF-8`, `sr_RS@latin` → `sr-Latn-RS`, `C`), regional variants (`fr-FR`, `fr-BE` against a `fr-CA` or `fr` catalog), script/region maximization (`zh-TW` → `zh-Hant`, `es-MX` → `es-419`, `en-AU` → `en-001` or `en-GB`), missing keys, and unknown tags resolve to the expected catalog without silent data loss
2. **Plural boundaries.** Test every cardinal category supported by each target language (for example `0`, `1`, `2`, and `1000000` in French for `one`/`other`/`many`; `0`, `1`, `2`, `3`, `11`, `100` in Arabic)
3. **Formatting boundaries.** Check dates, times, decimal and grouping separators, and currency formatting across at least two distinct locales (such as `en-US` and `fr-CA`)
4. **Layout resilience.** Test short labels (≤10 characters) at +100–200% length and longer strings at +30–40% (or run pseudo-localization), and check double-width rendering when supporting CJK

After a fix, repeat the affected checks. Report any check you could not run.
