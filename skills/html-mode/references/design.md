# Design direction

Read when visual decisions remain open.

## Team defaults

For `html-mode`, use these defaults unless user or project decisions override them.

- Keep layout dense and scannable, like a specification. No hero or decorative cards, pills, or other chrome
- Use the `omarchy` theme by default. When an artifact offers a theme switcher, include only `omarchy`, `ember`, and `t3-chat`
- Label a theme switcher `Thème` in French or `Theme` in English. Write the active theme to the `?theme=` query parameter with `history.replaceState` so bookmarks preserve the choice
- Avoid marketing voice, em dashes, and light-gray subtitle lines above sections

### Preferred themes

Define tokens once with `light-dark()` on `:root[data-theme="<id>"]`. Add a `@media (prefers-color-scheme: light)` fallback for the default theme. Verify 4.5:1 text contrast on every surface in light and dark color schemes.

| Theme (`data-theme`) | Color scheme | Canvas (`--bg`) | Surface (`--surface`) | Raised (`--surface-2`) | Border (`--border`) | Ink (`--ink`) | Muted (`--ink-muted`) | Active (`--active-bg`, `--active-ink`) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `omarchy` (default) | Dark | `#1a1b26` | `#20212d` | `#252734` | `#2b2d3b` | `#c0caf5` | `#9aa5ce` | `#7aa2f7`, `#0f111a` |
| `omarchy` (default) | Light | `#e6e7ed` | `#f0f1f5` | `#dfe1ea` | `#c0c4d6` | `#1a1b26` | `#4e5470` | `#2e59b8`, `#ffffff` |
| `ember` | Dark | `oklch(0.2459 0.0191 42.04)` | `oklch(0.2997 0.0172 39.97)` | `oklch(0.3513 0.0157 37.59)` | `oklch(0.4410 0.0402 48.81)` | `oklch(0.9903 0.0084 325.64)` | `#c2b8b4` | `oklch(0.7622 0.1241 52.08)`, `oklch(0.2220 0.0348 328.98)` |
| `ember` | Light | `oklch(0.9765 0.0027 60.73)` | `oklch(0.9600 0.0027 47.51)` | `oklch(0.9423 0.0115 50.79)` | `oklch(0.8706 0.0132 39.43)` | `oklch(0.2220 0.0348 328.98)` | `#564f4c` | `#9c4d2c`, `#ffffff` |
| `t3-chat` | Dark | `oklch(0.2281 0.0204 307.47)` | `oklch(0.2671 0.0202 311.80)` | `oklch(0.2799 0.0216 309.53)` | `oklch(0.3600 0.0280 310.00)` | `oklch(0.9807 0.0041 301.43)` | `#c9b5c4` | `oklch(0.4607 0.1853 4.10)`, `#ffffff` |
| `t3-chat` | Light | `oklch(0.9824 0.0101 325.65)` | `oklch(0.9718 0.0129 321.89)` | `oklch(0.9539 0.0197 315.67)` | `oklch(0.8950 0.0250 328.00)` | `oklch(0.3257 0.1161 325.04)` | `#6b3656` | `#a32162`, `#ffffff` |

## Pages for readers

For readers outside the team, such as a client page from a source document, replace the defaults above:

- Take branding from the source. Trace raster logos with `potrace` and sample their colours. Never replace a logo with type
- Open with one headline and one line, then content. Put secondary marks, such as partner badges, in the footer
- In split layouts, put text left and the map or picture right
- As readers progress, highlight the current part elsewhere on the page
- Organize real information with a metaphor, such as a stage map or ticket title. Remove decoration without information, such as punch holes or stamps
- No purple accent. Light surfaces may resemble paper. For dark palettes, use the quality bar
- Before components, set tokens for two section spacings, one radius scale, two durations, and one easing. Use `--t-quick` for hover and `--t-state` for state changes

## Choose a register

Choose direction from subject, audience, and purpose. Base composition on the subject's materials, tools, notation, or work context.

- Workmanlike for operational plans, briefs, and tools. Use quiet hierarchy, precise spacing, and restrained styling
- Editorial for explainers, launches, research stories, and presentations needing stronger composition and deliberate pacing
- Expressive when an immersive visual or interaction is part of the message

Keep wireframes low fidelity. Match styling to the review question.

Before CSS, record visual premise, hierarchy, layout, color roles, type roles, density, and meaningful interaction. Use the brief to choose color and font counts. System fonts are valid. Embed custom fonts only when their value justifies their weight and their license permits it.

## Compose deliberately

- Use a consistent type scale and prose lines around 65 characters. Balance headings and space paragraphs
- Space sibling groups with grid or flex gaps. Keep the cascade simple so component rules preserve layout
- Use tabular numerals where numbers align in columns
- Use numbering, dividers, labels, and grouping for actual hierarchy or sequence
- Name effects in control labels. Explain failures and recovery in errors
- Keep status colors distinct from decorative accents and pair them with another state cue
- Emphasize the argument and keep surrounding content quieter

When a page supports light and dark color schemes, define tokens for components. Put OS-preference rules before explicit root `data-theme` rules so manual selection wins. Verify every active theme in both color schemes. For single-theme projects, omit the theme switcher.

Before delivery, check that content shaped the composition. If a different subject could reuse the design unchanged, revise hierarchy, notation, type, or interaction within the user's chosen style.
