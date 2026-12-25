# Refresh YouTube cookies

Use this procedure when asked to refresh, renew or update Transcript's YouTube cookies or login. The request authorizes renewal within the available tool permissions.

The session lives in the age-encrypted fnox entry `YOUTUBE_COOKIES_TXT`, with `as_file = true`. Renewal in the fleet uses the `pascalandy/dotfiles` store. See `docs/secrets/how-to/fnox.md` in that repository for the worktree and deployment procedure.

## 1. Read what the failure says

Run the free check from the machine that failed.

```bash
just transcript-cli auth check
```

Each answer names one cause and one step:

- A passing check needs no renewal. When a download still fails, its error says the sign-in check passed and quotes yt-dlp's own error
- "This machine uses a different YouTube session than the published dotfiles store, and the published one works": the check decrypted the published entry and YouTube accepted it, but this machine still deploys another store, because its dotfiles clone has uncommitted changes or has not applied the latest renewal. No renewal is needed. Run the command the error gives: it deploys only the vault from origin and leaves the clone alone. Never run `chezmoi apply` from that stale clone: it writes the older store back
- "YouTube refused the stored session": renew, as below
- A network failure or rate limit: retry the check later

## 2. Renew and land

Renewal needs a person to sign in, so it runs in a terminal on a machine with a desktop: om1, mbp or any machine with the skills checkout, `chezmoi`, `just`, `uv`, `fnox`, `gh` and a Chromium-family browser. From the skills checkout, preview the plan. The preview opens no browser and writes nothing.

```bash
just transcript-auth-refresh --dry-run
```

Then renew.

```bash
just transcript-auth-refresh
```

With only the installed skill, run `uv run <skill_dir>/scripts/transcript.py auth refresh`.

The command opens a browser window on a new temporary profile, at YouTube's Google sign-in page. Sign in to the YouTube account Transcript should use. The browser saves new cookies to disk within about 30 seconds; once YouTube's login cookies appear there, the command closes the window itself. It then reopens the closed profile headless, on a blank page, to read the decrypted YouTube cookies, and deletes the profile. There is no window to close and no profile to keep closed: no browser is left that could rotate the saved session.

The browser is the first one installed among Helium, Chrome and Chromium. To pick another, set `browser` to its executable in `~/.config/transcript/youtube-session.toml`, or in `$XDG_CONFIG_HOME/transcript/youtube-session.toml` when `XDG_CONFIG_HOME` is an absolute directory. The same optional file can set `user_agent`, to override the User-Agent of the YouTube login check.

```toml
browser = "/absolute/path/to/a/chromium-browser"
# user_agent = "ExampleBrowser/1.0"
```

The sign-in window runs without DevTools, because Chromium marks a browser started with a DevTools pipe as automated, and Google may refuse to sign in such a browser. Only the headless reader, which loads no page, uses a private DevTools pipe, never a network port. Both keep the cookies away from the system keyring, so macOS asks for no Keychain access.

The command creates a temporary linked worktree of the dotfiles clone that `chezmoi source-path` names, branched off its `origin/HEAD`. After the sign-in it checks that YouTube recognizes the saved cookies, writes them to `dot_config/private_fnox/private_config.toml` in the worktree through `fnox set` with the age provider and stdin, restores `as_file = true` if needed, verifies the write through `fnox exec`, and removes the temporary file. It then requires that only that file changed, commits it, pushes, opens the PR and runs `just merge` there, which deploys the updated store across the fleet, as `docs/secrets/how-to/fnox.md` of dotfiles allows for a values-only diff. On success it removes the worktree.

A closed window, an unfinished sign-in after 10 minutes, a failed check or a failed vault write removes the worktree and changes nothing; rerun the command. A failure while landing the verified store keeps the worktree and names it: finish the landing there with `just merge`. When the PR merged and only the deploy missed a machine, the command removes the worktree and names the PR.

To write into a worktree you prepared, pass `--dotfiles-worktree <dotfiles-worktree>`. The command then lands nothing, and its answer lists the steps that land the change.

## 3. Verify

Require exit `0` and `ok: true`. Run `just transcript-cli auth check` on each relevant machine. A machine that `just merge` left alone answers with the different-session error of step 1 and its fix. Report the merged PR and the check results.

Keep cookie contents out of chat, logs and Git.
