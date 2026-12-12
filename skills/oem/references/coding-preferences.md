# Coding preferences

Prefer focused end-to-end tests that catch real bugs. Use comments to explain intent and usage, link relevant issues or PRs, and update or move comments with the code. Match security measures to the risk, including for development and maintainer-only features.

Use `README.md` for the user's view of a project and `AGENTS.md` for how an agent runs and changes it.

## TypeScript

Prefer inferred types that adapt to changes. Avoid `any` and functions that only wrap a type assertion. Use idiomatic TypeScript.

- When the project leaves the choice open, prefer Convex, Tailwind, React, Vite and pnpm
- When building more complex web and React Native apps, I like to pull in Zustand, React Query, TanStack Start, Clerk (or better-auth if self-hosting), and ArkType (or zod if perf isn't an issue)

## Tooling

- Default to `pnpm` for JavaScript and TypeScript. Use alternatives like `bun` only when already present in the project. Exclude `npm` and `yarn`
- On macOS, pnpm owns global JavaScript and TypeScript CLI applications. Use the skill's pnpm update command even when an embedded guide recommends npm, npx, yarn, Bun installation or a self-updater. Bun may run existing scripts, but must not install or update global applications
- Prefer `gh` for GitHub, `shellcheck` and `shfmt` for shell, `ruff`, `pyright`, and `bandit` for Python, and `biome` for JavaScript and TypeScript
- Run CI through project commands such as `just`, `lefthook`, `pnpm run typecheck`, and `pnpm run lint` — prefer wrapping checks within a `justfile`
