# Internationalization (i18n) best practices

Each practice has a stable ID. If a rule's meaning changes, retire the old ID and assign a new one.

Skip items that do not apply to the project's surface (for example, web-only HTML/SEO checks for a CLI).

## Identifiers and locale resolution

- [ ] **I18N_01 BCP 47 tags** — Identify locales with canonical BCP 47 tags (`language[-script][-region]`, such as `en`, `fr-CA`, `pt-BR`, `es-419`, `zh-Hans`, `zh-Hant`) rather than custom codes or country names
- [ ] **I18N_02 Script over region** — Use ISO 15924 script subtags (`zh-Hans`, `zh-Hant`, `sr-Latn`, `sr-Cyrl`) instead of country codes (`zh-CN`, `zh-TW`) when the distinction is the writing system
- [ ] **I18N_03 Boundary normalization** — Normalize incoming locale inputs at the system boundary: map meaningful POSIX modifiers to BCP 47 subtags (`sr_RS@latin` → `sr-Latn-RS`), drop encoding suffixes (`.UTF-8`) and non-linguistic modifiers (such as `@euro`), convert `_` to `-`, canonicalize casing, and map `C` or `POSIX` to the default locale
- [ ] **I18N_04 CLDR-aware matching** — Before selecting a catalog, canonicalize the requested tag, maximize its script via CLDR `likelySubtags` (such as `Intl.Locale#maximize()`: `zh-TW` → `zh-Hant-TW`), and follow CLDR `parentLocales` (`es-MX` → `es-419`, `en-AU` → `en-001`) instead of relying on blind truncation alone
- [ ] **I18N_05 Locale precedence** — Resolve the effective message locale in a deterministic order: explicit saved user choice first, then the runtime locale (`Accept-Language` on HTTP; on POSIX `LC_ALL`, `LC_MESSAGES`, then `LANG`, with GNU gettext `LANGUAGE` taking precedence unless the effective locale is `C` or `POSIX`), then the application default

## Catalogs and message schemas

- [ ] **I18N_06 Single base per shared script** — Maintain one base catalog for close regional variants sharing a writing system instead of duplicating full files. For French, choose `fr-CA` as the base when the primary audience is Quebec or Canadian and explicitly route every `fr` tag (`fr`, `fr-FR`, `fr-BE`, `fr-CH`, …) to it because truncation never reaches `fr-CA`, or choose neutral `fr` for an international audience and add sparse `fr-CA` overrides only when lexical or typographic differences justify maintenance. Apply the same pattern to `es`/`es-419` and `en`/`en-GB`
- [ ] **I18N_07 No cross-script fallback** — Keep distinct writing systems in separate catalogs and never fall back across scripts (a missing `zh-Hant` key must fall back to the default language, never to `zh-Hans`)
- [ ] **I18N_08 Message identity** — For key-based catalogs (JSON, ICU, MF2, Fluent), key entries by stable semantic message IDs (`files.exported`) so copy edits do not invalidate translations. For GNU gettext (`.po`/`.pot`), use `msgid` with `msgctxt` to disambiguate homographs
- [ ] **I18N_09 Full sentences and reorderable placeholders** — Keep complete sentences inside each message instead of concatenating fragments. Use named placeholders (`{count}`, `{userName}`) in ICU, MF2, Fluent, or JSON, or reorderable format specifiers (such as `%1$s`) in gettext, so translators can reorder words safely
- [ ] **I18N_10 CLDR plurals and selectors** — Delegate plural and grammatical selection to CLDR-backed tooling (ICU MessageFormat, Unicode MessageFormat 2, Fluent, or gettext `ngettext` with CLDR `Plural-Forms`). Avoid hand-coded `n === 1` checks because rules differ across languages (in French, `0` and `1` take `one` and exact millions take `many`; in English, `0` takes `other`)
- [ ] **I18N_11 Sparse regional overrides** — Store only differing keys in regional override files (`fr-CA.json` over `fr.json`) and verify every override key exists in its base catalog
- [ ] **I18N_12 Interchange identity** — Preserve message IDs and placeholder names when exporting to or importing from translation workflows (such as OASIS XLIFF 2.1 `<unit id="...">`)

## Formatting and user preferences

- [ ] **I18N_13 CLDR formatting** — Format dates, times, numbers, percentages, and currencies through `Intl` (ECMA-402) or an ICU/CLDR library rather than hand-written format patterns or hardcoded separators
- [ ] **I18N_14 Decoupled timezone** — Obtain the timezone from the user's saved preference or device runtime, never from the locale's region subtag
- [ ] **I18N_15 Decoupled currency and units** — Use the transaction's currency code or an explicit user preference rather than overriding monetary currency from the UI locale. Keep measurement units independent when users can choose them
- [ ] **I18N_16 Independent formatting locale** — Keep the user's formatting locale separate from catalog fallback routing so a `fr-CA` user receiving a `fr` catalog still sees Canadian dates, times, and number separators

## Interface, web, and layout

- [ ] **I18N_17 Endonyms without flags** — Display each language in its own name (`Français (Canada)`, `Español`, `Deutsch`, `日本語`) in language pickers and avoid country flags for languages
- [ ] **I18N_18 Visible switcher over GeoIP** — Keep a visible language switcher that persists explicit user choices instead of forcing redirects from IP geolocation
- [ ] **I18N_19 Document metadata and SEO** — Set `<html lang="..." dir="...">` on web documents (`lang` does not set direction) and publish reciprocal `hreflang` links (including self-references) on public multilingual pages
- [ ] **I18N_20 Logical CSS and RTL readiness** — Use CSS logical properties (`margin-inline-start`, `padding-inline-end`, `text-align: start`) instead of physical `left`/`right` rules so right-to-left (RTL) layouts remain feasible
- [ ] **I18N_21 Expansion and CJK resilience** — Use flexible, wrapping containers instead of fixed pixel widths; budget +100–200% length for short labels (≤10 characters) and +30–40% for longer strings, and account for double-width cells when rendering CJK in terminals or grids

## Rollout, CI, and verification

- [ ] **I18N_22 Data-driven rollout tiers** — Pick target languages from product analytics, user demand, support load, and revenue potential rather than a single speaker or web-share list; treat RTL and CJK as explicit engineering tiers
- [ ] **I18N_23 Automated catalog CI checks** — Validate in CI that every translation matches the source-language placeholder set, parses cleanly for its format (requiring `other` on ICU `plural`/`select` arguments and an all-`*` catch-all variant on MF2 matchers without rejecting plain labels, or `msgfmt --check` for gettext), and contains no orphan keys in sparse regional overrides
- [ ] **I18N_24 Behavioral i18n tests** — Test tag parsing and fallback (`fr_CA.UTF-8`, `sr_RS@latin`, `C`, `fr-BE`, `zh-TW`, `es-MX`, `en-AU`, missing keys, unknown tags), every cardinal plural category per supported language, formatting across distinct locales (`en-US`, `fr-CA`, `fr-FR`), and layout under expanded or pseudo-localized strings
