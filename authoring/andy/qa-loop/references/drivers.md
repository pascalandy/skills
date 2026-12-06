# Drivers

Read this file when you are the QA agent and a scenario names a surface. Each section gives the command that shows the driver is available, the commands that drive the app, and the commands that capture the evidence. The commands are for a macOS QA machine. On another system, use its capture tool and name it in the report.

## Captures and videos

The QA machine needs `ffmpeg` (`brew install ffmpeg`). Check it with `ffmpeg -version`.

```bash
# One capture of the whole screen, or of a rectangle given in points: x,y,width,height
/usr/sbin/screencapture -x "$RUN/shots/S1-01.png"
/usr/sbin/screencapture -x -R451,565,210,346 "$RUN/shots/S1-01.png"
sips -g pixelWidth -g pixelHeight "$RUN/shots/S1-01.png"

# Find the screen device: read the index N of "Capture screen 0"
ffmpeg -hide_banner -f avfoundation -list_devices true -i "" 2>&1 | grep -i "capture screen"

# Record a scenario: start, drive the app, then stop
ffmpeg -hide_banner -y -f avfoundation -framerate 30 -capture_cursor 1 -i "N:none" \
  -t 300 -vf scale=1920:-2 -pix_fmt yuv420p "$RUN/flows/S1.mp4" </dev/null >"$RUN/flows/S1.log" 2>&1 &
REC=$!
# ... the actions of the scenario ...
kill -INT "$REC"; wait "$REC"
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=codec_name,width,height,nb_read_frames:format=duration -of default=nw=1 "$RUN/flows/S1.mp4"
```

To record one window only, replace `scale=1920:-2` with `crop=<width>:<height>:<x>:<y>` in pixels. On a Retina screen, one point is two pixels. `-t 300` limits a recording to 5 minutes if the stop step fails. Record with `ffmpeg`, because `screencapture -V` keeps less than one second of a five-second request. A session that cannot capture the screen, such as a plain SSH session, fails the preflight.

## `gui`: Cua

Check Cua with `cua --version` and `cua do --no-record status`. The status names the target desktop: it must be the one under test. When the fleet skill is installed, its `references/CUA-MINI.md` gives the setup of the QA machine.

Cua records a trajectory of each `do` call unless it gets `--no-record`. Pass `--no-record` on every call, because the evidence of the run is the captures above.

```bash
cua do --no-record window ls "<App name>"                          # the window id
cua do --no-record a11y tree --window "<window id>" --depth 12       # the elements, and a snapshot_id
cua do --no-record a11y act "<element id>" press --snapshot "<snapshot_id>"
cua do --no-record window focus "<window id>"
cua do --no-record type "<text>"
cua do --no-record key tab
cua do --no-record hotkey cmd+a
```

Read the accessibility tree. Act on an element by its id and the `snapshot_id` from that same tree. Then read the tree again to see the result. When Cua says the snapshot is stale, read the tree again before you choose an element. Use `cua do --no-record screenshot --save <path>` and a click by coordinates only for a control the tree does not show, one click per capture.

## `terminal`: herdr

The QA machine needs `herdr` (`brew install herdr`). Check it with `herdr --version`. Work in a session you name for the run, never in an existing one.

```bash
nohup herdr --session "<run id>" server </dev/null >/dev/null 2>&1 &                       # a headless server for this run
herdr session list --json                                          # repeat until the session shows "running":true
herdr --session "<run id>" workspace create --no-focus --label qa --cwd "<dir>"            # the pane id is .result.root_pane.pane_id
herdr --session "<run id>" pane read "<pane>" --source visible --lines 30                  # the screen now
herdr --session "<run id>" pane run "<pane>" "<command>"
herdr --session "<run id>" pane send-text "<pane>" "<text>"                                # types the text, without Enter
herdr --session "<run id>" pane send-keys "<pane>" enter                                   # also: ctrl+d, q
herdr --session "<run id>" pane wait-output "<pane>" --regex "<pattern>" --source recent-unwrapped --timeout 10000
herdr --session "<run id>" pane read "<pane>" --source recent-unwrapped --lines 200
herdr --session "<run id>" pane read "<pane>" --source recent-unwrapped --lines 200 --format ansi
herdr --session "<run id>" pane process-info --pane "<pane>"                               # the program in front
herdr session stop "<run id>" --json; herdr session delete "<run id>" --json
```

- Read the pane before the first command. A shell can open on a question of its own, such as an update prompt, that takes the first key you send. Answer the question, then send the first command
- `pane run` returns when the server accepts the command, not when the command ends. Wait for its output
- `wait-output` matches one line at a time, and it also sees the command you typed. Use `--regex` with a pattern anchored on the output, such as `^exit=[0-9]+$`. `wait-output` exits 1 on a timeout, and without `--timeout` it waits forever
- To record an exit code, run `<command>; echo "exit=$?"` and read it back
- A shell alias can clear the screen and lose the earlier output. Call the real program, such as `/bin/ls`
- Save each scenario's transcript twice, as text in `$RUN/terminal/S1.txt` and with `--format ansi` in `$RUN/terminal/S1.ansi`
- `herdr pane help` gives the syntax of the installed version

## `web`: agent-browser

Load the `agent-browser` skill, which owns the installation and the session rules. Check the tool with `agent-browser --version`. Open one session named for the run, and close it at the end.

```bash
agent-browser --session "<run id>" open "<url>"
agent-browser --session "<run id>" snapshot                          # the page as a user reads it
agent-browser --session "<run id>" click "<ref>"
agent-browser --session "<run id>" fill "<ref>" "<text>"
agent-browser --session "<run id>" screenshot "$RUN/shots/S1-01.png"
agent-browser --session "<run id>" record start "$RUN/flows/S1.webm"
agent-browser --session "<run id>" record stop
agent-browser --session "<run id>" close
```

When a command differs on the installed version, run `agent-browser --help`.
