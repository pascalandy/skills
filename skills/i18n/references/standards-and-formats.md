# Standards and formats

## BCP 47 tags and matching

BCP 47 (RFC 5646 and RFC 4647) defines standard language tags and matching rules:

- **Order of subtags:** `language[-extlang][-script][-region][-variant]` followed by optional extensions and private-use subtags
- **Registries:** two-letter primary languages come from ISO 639-1 and three-letter codes from ISO 639-2/3; four-letter scripts come from ISO 15924 (`Hans`, `Hant`, `Latn`, `Cyrl`); regions use two-letter ISO 3166-1 codes (`CA`, `FR`, `BR`) or three-digit UN M.49 numeric codes (`419` for Latin America and the Caribbean, `001` for World)
- **Matching modes (RFC 4647):** Filtering returns a set of matching tags (Basic matches prefixes; Extended supports wildcards across intervening subtags). Lookup returns one best match by progressively truncating subtags until a match is found

## CLDR inheritance and non-obvious fallbacks

Unicode CLDR (UTS #35) defines locale data inheritance from a locale to `root`. Simple right-to-left truncation works for many tags, such as `fr-CA -> fr -> root`, but CLDR defines explicit `parentLocales` overrides and `likelySubtags` expansions that simple truncation misses:

- **`en-AU` -> `en-001` -> `en` -> `root`:** Commonwealth English inherits international English (`en-001`) rather than US-default `en` directly
- **`fr-FR`:** In CLDR, `fr-FR` inherits directly from `fr` with no separate overrides
- **`pt-PT` vs `pt-BR`:** Both truncate to `pt`, while CLDR sets `pt-PT` as the explicit parent of several other Portuguese locales such as `pt-AO` and `pt-MZ`
- **Chinese tags:** `likelySubtags` maps `zh -> zh-Hans-CN`, `zh-Hant -> zh-Hant-TW`, and `zh-HK -> zh-Hant-HK`. Tagging catalogs `zh-Hans` and `zh-Hant` names the writing system directly rather than relying on region inference

CLDR locale-data inheritance governs dates, numbers, and formatting. Application string-catalog fallback is separate and depends on the runtime library:

- **i18next** supports sparse regional catalogs natively (missing keys in `fr-CA` fall back to `fr` and then the configured fallback chain)
- **FormatJS / React Intl** falls back from a missing locale message to the descriptor's `defaultMessage`; regional catalog cascades such as `fr-CA -> fr` must be composed by the application or build step
- **TMS platforms differ:** Crowdin supports configurable dialect fallback cascades (with warnings about cross-language plural mismatches), whereas Lokalise treats language pairs such as `en` and `en_CA` as separate translation-memory pairs

## Regional differences: `fr-CA` vs `fr-FR`

Documented differences between Canadian French (CLDR, OQLF, Government of Canada) and France French (CLDR, Journal officiel de France):

| Area | `fr-CA` | `fr-FR` |
|---|---|---|
| Short Gregorian date (CLDR) | `y-MM-dd` (ISO 8601 style for tables and forms; prose spells out the month) | `dd/MM/y` |
| Number grouping and decimal | Comma decimal, non-breaking space grouping (`1 234,56`) | Comma decimal, narrow no-break space grouping (`1 234,56`) |
| Default currency | CAD after amount with space (`1 234,56 $`) | EUR after amount with space (`1 234,56 €`) |
| Punctuation before `;`, `!`, `?` | No space by default (thin space optional where supported) | Thin space before `;`, `!`, `?`, and `:` |
| Everyday lexicon tendencies | `courriel`, `magasinage`, `fin de semaine` | `mail` (`courriel` is also officially recommended), `shopping`, `week-end` |

## Plural categories

CLDR defines six plural categories: `zero`, `one`, `two`, `few`, `many`, and mandatory `other`. Each language uses only the categories it needs:

- **French cardinal:** `0` and `1` (values 0.0 to 1.99) belong to `one` (`0 fichier`, `1 fichier`)
- **English cardinal:** `0` belongs to `other` (`0 files`), while `1` belongs to `one` (`1 file`)
- **Explicit zero:** Exact-match forms such as `=0` (in ICU) or `count="0"` are separate from the language's `zero` category and take precedence when supplied

Keep complete sentences inside plural and select branches when practical so translators can reorder words and preserve grammatical agreement.

## Message and interchange formats

| Format | Best fit | Notes |
|---|---|---|
| **ICU MessageFormat 1.x** | Runtime message syntax in JS, Java, Go, C++ | Mature support for `plural` and `select`; avoid deprecated `choice` |
| **Unicode MessageFormat 2 (MF2)** | Next-generation standard syntax | Approved and stable in Unicode UTS #35 / CLDR Part 9; verify runtime support before adopting in JS (`Intl.MessageFormat` is an in-progress TC39 proposal) |
| **JSON catalogs** | Web and app string storage | Simple for developers; pair with ICU or MF2 syntax for plurals and selectors |
| **Mozilla Fluent (`.ftl`)** | Rich UI strings with attributes and grammatical variants | Groups related attributes such as `label` and `placeholder` under one message |
| **GNU gettext (`.po`/`.pot`)** | POSIX CLIs and open-source ecosystems | Wide Linux tooling, less expressive for complex gender or multi-variable agreement |
| **OASIS XLIFF 2.1** | Exchange between repositories and CAT/TMS tools | Workflow interchange standard, not a runtime application format |
