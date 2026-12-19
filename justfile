# Bare `just` lists these in file order: the commands you run most, then checks.
# Each recipe is one line that calls one script or tool; logic lives in scripts/
set positional-arguments

# Machine-local recipes, kept outside git; absent on a machine that has none
import? '~/.config/skills/local.just'

[private]
default:
    @{{ just_executable() }} --justfile {{ quote(justfile()) }} --list --unsorted

# Pull main and the private clone, then install skills here
[group('commands')]
[no-exit-message]
sync *args:
    @uv run --quiet scripts/sync.py "$@"

alias ttr := transcript

# Transcribe YouTube videos sequentially
[group('commands')]
[no-exit-message]
transcript url *args:
    @uv run --quiet authoring/andy/transcript/scripts/transcript.py run youtube --url "$@"

# Renew the YouTube session through a sign-in window, then land it in the dotfiles fnox vault
[group('commands')]
[no-exit-message]
transcript-auth-refresh *args:
    @uv run --quiet authoring/andy/transcript/scripts/transcript.py auth refresh "$@"

# Generate, verify, and publish the Head Chefs dashboard at its existing URL
[group('commands')]
[no-exit-message]
refresh-headchefs *args:
    @uv run --quiet authoring/andy/brigade-mode/scripts/replay/headchefs_dashboard.py refresh "$@"

# Generate a local Head Chefs dashboard preview from T3
[group('commands')]
[no-exit-message]
build-headchefs *args:
    @uv run --quiet authoring/andy/brigade-mode/scripts/replay/headchefs_dashboard.py build "$@"

# Check the Head Chefs dashboard preview and its time totals
[group('commands')]
[no-exit-message]
check-headchefs *args:
    @uv run --quiet authoring/andy/brigade-mode/scripts/replay/headchefs_dashboard.py check "$@"

# Read the Head Chefs publication receipt locally
[group('commands')]
[no-exit-message]
status-headchefs *args:
    @uv run --quiet authoring/andy/brigade-mode/scripts/replay/headchefs_dashboard.py status "$@"

# Resume a saved Head Chefs publication attempt
[group('commands')]
[no-exit-message]
retry-headchefs *args:
    @uv run --quiet authoring/andy/brigade-mode/scripts/replay/headchefs_dashboard.py retry "$@"

# Install skills/ into the agent skill directories
[group('commands')]
[no-exit-message]
install-skills *args:
    @uv run --quiet scripts/install_skills.py "$@"

# Compile authoring/ packages into skills/
[group('commands')]
[no-exit-message]
compile-skills *args:
    @uv run --quiet scripts/compile_skills.py "$@"

# Rebuild the skill lists that agents without these skills read on GitHub
[group('commands')]
[no-exit-message]
remote-skills *args:
    @uv run --quiet scripts/remote_skills.py "$@"

# Build the skill and route index by intent
[group('commands')]
[no-exit-message]
skill-navigation *args:
    @uv run --quiet scripts/skill_navigation.py "$@"

# Rebuild docs/INDEX.md from docs/ grouped by Diátaxis quadrant
[group('commands')]
[no-exit-message]
docs-index *args:
    @uv run --quiet scripts/docs_index.py "$@"

# Run any transcript command, such as `--help` or `doctor`
[group('commands')]
[no-exit-message]
transcript-cli *args:
    @uv run --quiet authoring/andy/transcript/scripts/transcript.py "$@"

# Check that this machine's keyring holds every API key the skills name; presence, not validity
[group('commands')]
[no-exit-message]
api-keys-validation *args:
    @uv run --quiet scripts/api_keys_validation.py "$@"

# Run the checks that cover changed inputs
[group('checks')]
[no-exit-message]
check *args:
    @uv run --quiet scripts/check.py "$@"

# Run just check on the pushed HEAD, then mark that commit green on GitHub
[group('checks')]
[no-exit-message]
signoff *args:
    @uv run --quiet scripts/signoff.py "$@"

# Check SKILL.md frontmatter quoting
[group('checks')]
[no-exit-message]
check-frontmatter *args:
    @uv run --quiet scripts/check_frontmatter.py "$@"

# Check documentation links, anchors, reachability, native Markdown, just recipes, and YAML cookbooks
[group('checks')]
[no-exit-message]
check-docs *args:
    @uv run --quiet scripts/check_docs.py "$@"

# Check Mermaid sequence text for unescaped semicolons and hashes
[group('checks')]
[no-exit-message]
check-mermaid-sequence *args:
    @uv run --quiet scripts/check_mermaid_sequence.py "$@"

# Scan staged changes for secrets
[group('checks')]
gitleaks-staged:
    @gitleaks git --staged --no-banner --redact --log-level warn --verbose --no-color

# Check that agents discover the installed skills
[group('checks')]
[no-exit-message]
skills-discover *args:
    @uv run --quiet scripts/discover_skills.py "$@"

# Replay a skill's routing cases through headless Codex
[group('checks')]
[no-exit-message]
replay-routing *args:
    @uv run --quiet scripts/replay_routing.py "$@"

# Validate HEAD as a release candidate
[group('checks')]
[no-exit-message]
release-check version *args:
    @uv run --quiet scripts/release_check.py "$@"
