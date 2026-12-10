# Antigravity native image generation (Nano Banana 3)

Use this route only when a request names Antigravity or Nano Banana. Otherwise, follow the Codex plan route in `SKILL.md`.

## 1. Host, plan, and CLI

Native image generation requires a signed-in Antigravity host with `image-generator` or `generate_image` available. Supported hosts are Antigravity App, Antigravity IDE, Antigravity CLI (`agy`), and Antigravity ACP clients such as T3 Code.

`agy` provides no dedicated image subcommand. For terminal runs, send an agent prompt such as `agy -p "..."`.

Quotas and overage credits follow the active plan on a personal Google Account (Free, Google AI Pro, or Google AI Ultra). See [plans](https://antigravity.google/docs/plans) for details. Two models run in sequence:

1. **Director (`image-generator` subagent)**: reads reference images, writes the prompt, calls `generate_image`, checks the output, and retries up to three times
2. **Painter (`generate_image`)**: runs **Nano Banana 3**, selected by the Antigravity server for personal Google Accounts

## 2. Available and unavailable options

`generate_image` exposes four parameters:

- **`Prompt`** (required): visual brief, edit instructions, exact hex codes, named fonts, or a transparency request
- **`ImageName`** (required): short filename stem saved in conversation artifacts
- **`AspectRatio`** (optional, default `1:1`): `"1:1"`, `"2:3"`, `"3:2"`, `"3:4"`, `"4:3"`, `"9:16"`, or `"16:9"`
- **`ImagePaths`** (optional): absolute local paths to images to edit, combine, or use as style references

The Antigravity plan does not expose these controls:

- **Quality**: no `quality` parameter and no painter thinking control
- **Resolution and size**: no `resolution`, `size`, `2K`, or `4K` parameter. Output stays at the server-fixed 1K tier (for example, `1344x756` at `16:9` or `~1024x1024` at `1:1`)
- **Model**: no `model` selector. The server selects Nano Banana 3 automatically and hides its version string
- **Format and transparency**: no `format` or `transparency` parameter. Standard outputs save as `.jpg`. Nano Banana 3 creates transparent PNGs only when `Prompt` asks for transparency
- **Other**: no candidate count (`n`), seed, GIF, animation, or shell tool inside `image-generator`
- **Watermarks**: invisible SynthID and C2PA credentials, with no visible Gemini sparkle watermark

## 3. Steps

1. Confirm that the session runs on an Antigravity host with `image-generator` or `generate_image` available. Outside Antigravity, stop, state that Nano Banana needs an Antigravity host, and offer the Codex plan route
2. If the request requires a quality level, native `2K` or `4K` resolution, or a GIF, stop. If the request requires a model other than Nano Banana 3, stop too. Report the Antigravity plan limit and name the paid routes in [section 4](#4-where-to-get-higher-quality-or-resolution)
3. Send the brief to `image-generator` (or `generate_image` when exposed directly). Set `AspectRatio` to the closest supported value for the 1K budget. Pass one to three absolute local `ImagePaths` for style references or edits. Include visible details, hex codes, named fonts, transparency needs, and exclusions in `Prompt`
4. Inspect the returned image at full resolution for composition, text accuracy, fidelity, and real alpha transparency when requested. If an opaque `.jpg` returns for a transparency request, report that result or offer the Codex plan `--transparent` route. To fix a layout defect, pass the image back through `ImagePaths` and state the change plus what stays unchanged
5. If the caller requested another format, exact pixels, or a different path, convert, crop, resize, and copy the file. Run those operations in the parent agent. Resizing adds pixels, not native detail
6. Deliver the final file path, route (Antigravity plan), model (Nano Banana 3, 1K tier), format, dimensions, post-processing, and unresolved defects

## 4. Where to get higher quality or resolution

When the Antigravity plan's fixed 1K output is not enough, two paid routes exist:

- **OpenRouter (in this skill)**: when the user names the API or OpenRouter, run `image_creator.py`. OpenRouter bills GPT Image 2.6 per image and supports `--model sunburst`, `--model flare`, `--quality` (`low`, `medium`, `high`, `xhigh`, `max`), `--size`, `--candidates`, and `.gif`
- **Gemini Developer API (outside this skill)**: use Google AI Studio with a separate Gemini API key. Google bills that route per image and exposes Nano Banana model selection plus native `2K` and `4K` resolution

Google AI Pro and Google AI Ultra cover Antigravity through native OAuth login only. Those plans exclude the Gemini Developer API, and this skill has no Gemini Developer API backend. Do not run a paid API call without consent, and do not reuse an Antigravity OAuth login in third-party tools. When a request exceeds Antigravity limits, report the limit and the two paid routes above.

## Sources

- [Nano Banana 3 in Antigravity](https://antigravity.google/blog/nano-banana-3/)
- [Antigravity models](https://antigravity.google/docs/models), [plans](https://antigravity.google/docs/plans), and [FAQ](https://antigravity.google/docs/faq)
- [Antigravity hooks](https://antigravity.google/docs/hooks) and [changelog](https://antigravity.google/docs/changelog)
- [Gemini image generation](https://aistudio.google.com/docs/image-generation) and [pricing](https://aistudio.google.com/docs/pricing)
