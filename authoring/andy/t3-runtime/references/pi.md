# Delegate through Pi

- For a T3 Code request to delegate through Pi, use the `delegate_task` tool with `target.providerInstanceId="pi"`. "Pi Opus", "Pi Sol" or "Pi Codex Sol", and "Pi Terra" or "Pi Codex Terra" name the aliases `opus`, `sol` and `terra`. Read `fleet/references/active-models.toml` and resolve the alias to its Pi ID on this machine, or run `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py resolve <alias> --pi`. A version I name explicitly wins over the alias
- Before a Pi delegation, confirm the model and supported levels with `orchestrator_capabilities`
- If I request an effort level, pass that level as Pi's `target.options.thinking`
- After `delegate_task` returns, verify the returned `providerInstanceId`, model, and options
- If the Pi route fails, report the error without selecting native Claude, native Codex, or OpenRouter
