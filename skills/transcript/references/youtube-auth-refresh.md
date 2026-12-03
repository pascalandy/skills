# Refresh YouTube cookies

Use this procedure when asked to refresh, renew or update Transcript's YouTube cookies or login. The request authorizes renewal within the available tool permissions.

The session lives in the age-encrypted fnox entry `YOUTUBE_COOKIES_TXT`, with `as_file = true`. Renewal in the fleet uses the `pascalandy/dotfiles` store. See `docs/operations/secrets.md` in that repository for the worktree and deployment procedure.

## 1. Check the current session

Run the free check from any machine with the deployed fnox entry.

```bash
just transcript-cli auth check
```

- A passing check needs no renewal
- If YouTube refuses the stored session or cannot confirm it, sign in again in the configured Helium profile and close its window before renewing
- For a network failure or rate limit, retry the check later

## 2. Configure the Mac that exports cookies

Create `~/.config/transcript/youtube-session.toml` on the Mac with the Helium profile. If `XDG_CONFIG_HOME` is set to an absolute directory, use `$XDG_CONFIG_HOME/transcript/youtube-session.toml`.

```toml
browser_data_dir = "/absolute/path/to/browser-data"
profile_name = "Automation profile"
keychain_service = "Example Safe Storage"
keychain_account = "example-account"
# user_agent = "ExampleBrowser/1.0"
```

- Set `browser_data_dir` to the Helium data directory that contains `Local State`. In the intended profile, open `chrome://version` and use the parent of its `Profile Path`. Absolute paths and paths starting with `~/` work. The selected profile's database may be at `Cookies` or `Network/Cookies`
- Set `profile_name` to that profile's displayed name. Use a dedicated profile for the YouTube account Transcript should use. After signing in, open `https://www.youtube.com/robots.txt` in that profile and close its window
- Set `keychain_service` and `keychain_account` to the service and account of the browser's generic password item in Keychain Access. The TOML file holds these identifiers only. Keychain supplies the password when the exporter runs. If prompted in the unlocked desktop session, choose `Always Allow`
- Set `user_agent` only to override the User-Agent of the YouTube login check. The default comes from the pinned yt-dlp release. A machine that only consumes the fnox session or uses `--cookies FILE` can run the check without a local TOML file

Keep the TOML file local. Keep the cookies in fnox and the browser encryption key in Keychain.

## 3. Renew and land

On the source Mac, open the unlocked desktop terminal, with `chezmoi`, `just`, `uv`, `fnox` and `gh` available. If working remotely, run the command in the source Mac's authorized desktop session so Keychain can prompt. From the skills checkout, preview the plan. The preview reads no cookie and writes nothing.

```bash
just transcript-auth-refresh --dry-run
```

Run the same command without `--dry-run` once the local configuration is ready.

```bash
just transcript-auth-refresh
```

With only the installed skill, run `uv run <skill_dir>/scripts/transcript.py auth refresh` on the same Mac.

The command creates a temporary linked worktree of the dotfiles clone that `chezmoi source-path` names, branched off its `origin/HEAD`. It exports YouTube cookies into a private temporary file and checks that YouTube recognizes the session. After a successful check it writes to `dot_config/private_fnox/private_config.toml` in the worktree through `fnox set` with the age provider and stdin, restores `as_file = true` if needed, verifies the write through `fnox exec`, and removes the temporary file. It then requires that only that file changed, commits it, pushes, opens the PR and runs `just merge` there, which deploys the updated store across the fleet, as `docs/operations/secrets.md` of dotfiles allows for a values-only diff. On success it removes the worktree.

A failed export, check or vault write removes the worktree and changes nothing; rerun the command. A failure while landing the verified store keeps the worktree and names it: finish the landing there with `just merge`. When the PR merged and only the deploy missed a machine, the command removes the worktree and names the PR.

To write into a worktree you prepared, pass `--dotfiles-worktree <dotfiles-worktree>`. The command then lands nothing, and its answer lists the steps that land the change.

## 4. Verify

Require exit `0` and `ok: true`. Run `just transcript-cli auth check` on each relevant machine. A machine whose dotfiles clone has uncommitted changes keeps its old store until that clone is clean, because `fleet-pull` leaves it alone. Running `chezmoi apply` from that stale clone writes its older store back. Report the merged PR and the check results.

Keep cookie contents and Keychain passwords out of chat, logs and Git.
