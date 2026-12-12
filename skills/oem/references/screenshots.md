# Find the latest screenshot

Follow the `Rôles` section of `$fleet` for the screenshot location and access. If the fleet skill is absent, look on the current machine. Set `screenshot_dir` to the capture tool's output directory. On macOS, `defaults read com.apple.screencapture location` shows the custom directory when one is configured. Run `ls -lt "$screenshot_dir" | head -2` in the resolved location
