# Priority and UX

## Why no single universal language ranking exists

English ranks first across speaker counts, digital purchasing power, and web content share. After English, rankings diverge sharply depending on the metric:

| Metric | Primary examples | What it favors |
|---|---|---|
| **Total speakers** | Ethnologue | Large populations such as Mandarin, Hindi, Spanish, Modern Standard Arabic, French, and Portuguese |
| **Digital purchasing power (online GDP)** | CSA Research eGDP, Translated T-Index | High-spending online markets where Japanese, German, and Chinese outrank larger-population languages like Hindi or Arabic |
| **Web content share** | W3Techs content-language statistics | Languages heavily represented on public websites (English, Spanish, German, Japanese, French, Portuguese), which undercounts app ecosystems and non-public sites |

Consumer research from CSA Research (*Can't Read, Won't Buy*) separates preference from conversion: most consumers prefer product information in their own language, and a substantial share refuse to buy from sites only in another language.

## Rollout bundles and prioritization

Common localization bundles serve as engineering and commercial shorthand rather than mandatory standards:

- **EFIGS / FIGS:** English plus French, Italian, German, and Spanish. Low engineering risk (Latin script, left-to-right) and established Western market coverage
- **LATAM and Brazil:** Add `es-419` (or regional Spanish) and `pt-BR` once core Latin-script infrastructure is proven
- **CJK / CJKV:** Chinese (`zh-Hans`, `zh-Hant`), Japanese (`ja`), Korean (`ko`), and optionally Vietnamese (`vi`). Strong commercial markets with higher layout and font cost (IME input, line wrapping, CJK fonts, double-width terminal cells)
- **RTL (bidirectional):** Arabic (`ar`) and Hebrew (`he`). Treat RTL as an explicit engineering tier because it requires mirrored layout, `<html dir="rtl">`, and CSS logical properties

Choose actual rollout tiers from product analytics, user demand, support requests, and revenue potential:

- **Tier 1:** Core revenue or primary user-base languages
- **Tier 2:** Proven growth markets with clear usage or retention signals
- **Tier 3:** Strategic or long-tail markets added once translation workflows are automated

## Language selector and web UX rules

- **Use endonyms, not flags.** Display each language in its own name (`Français (Canada)`, `Español`, `Deutsch`, `日本語`) so users can recognize it regardless of the active page language. Do not use country flags to represent languages because countries can be multilingual and languages span multiple countries. Flags fit only regional store or country selectors
- **Ordering tradeoffs.** No single sort order works cleanly across scripts. Alphabetical order by endonym or language tag works for short scannable lists; grouping by region or listing top product languages first helps long lists when combined with search
- **Negotiation over GeoIP redirects.** Use saved user preference first, then HTTP `Accept-Language` (RFC 9110) or environment locale (`LANG`), and keep the switcher visible. Avoid forcing redirects from IP geolocation because location does not determine language preference
- **HTML and SEO metadata.** Declare `<html lang="..." dir="...">` (`lang` does not imply text direction). On public multilingual sites, publish reciprocal `hreflang` links pointing to each localized variant including self-references

## Text expansion and pseudo-localization

Translated strings are often much longer than English source text:

- **IBM UI expansion heuristic:** reserve +100–200% extra space for short US English strings up to 10 characters, tapering to +30% for strings over 70 characters
- **Microsoft pseudo-localization heuristic:** expand English strings by ~40% during testing, adding accented characters and delimiters to catch truncation, hardcoded strings, and broken encodings (extreme cases can still reach 200–400%)

Prefer flexible containers, wrapping labels, and CSS logical properties (`margin-inline-start`, `padding-inline-end`, `text-align: start`) over fixed pixel widths and physical `left`/`right` rules.
