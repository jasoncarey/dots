# AeroSpace + Tuna: Device Hub reference

## Key bindings

For sequences such as **F13 → l → f**, press and release each key separately.
`Option` is `alt` in the AeroSpace config. Commands act on the focused window.

| Action | Binding |
| --- | --- |
| Switch workspace, e.g. Q or R | F13 → q / F13 → r |
| Move window to workspace, e.g. Q | F13 → m → q |
| Toggle floating / tiled | F13 → l → f |
| Horizontal layout | F13 → l → h |
| Vertical layout | F13 → l → v |
| Move tiled window right / left | Option + Shift + L / H |
| Focus window left / right | Option + H / L |
| Shrink focused tile | Option + 9 or Option + Minus |
| Grow focused tile | Option + 0 or Option + Equal |
| Reload AeroSpace config | Option + Shift + Semicolon, then Esc |

Resize bindings adjust by 50 per press: width in a horizontal layout, height in a
vertical layout. Tuna's Combo Mode overlay is configured as hidden, so F13 may
show nothing onscreen.

## Ghostty 2/3 left + Device Hub 1/3 right

With just these two tiled windows on the same workspace:

1. Focus Device Hub. If it is floating, press **F13 → l → f** to tile it.
2. Press **F13 → l → h** for a horizontal layout.
3. Press **Option + Shift + L** to put Device Hub on the right.
4. Press **Option + 9** repeatedly until Device Hub is about one third wide.
   Ghostty expands into the remaining space.
5. Use **Option + 0** if Device Hub becomes too narrow.

There is no exact thirds preset in the current config. These steps give an
approximate 2/3–1/3 split; gaps and window minimum sizes affect the result.

## Floating, dragging, and returning to tiling

Focus Device Hub and press **F13 → l → f**. While floating, drag its title bar to
move it and drag its edges to resize it. Press **F13 → l → f** again to return it
to tiling.

Floating and returning to tiling were both verified after the launch workaround
below. Toggling layout does not relaunch Device Hub.

## Xcode 27 / Device Hub launch bug

Investigated on 2026-10-31 with Xcode 27.0, macOS 27.0.1, and AeroSpace
0.20.2-Beta.

### Symptoms and findings

- After opening Device Hub, window commands and Tuna workspace bindings appeared
  to stop working, although both AeroSpace and Tuna were still running.
- Device Hub was missing from AeroSpace's window list. An AeroSpace process sample
  showed Device Hub (`com.apple.dt.Devices`) with an invalid process ID of `-1`.
- The commands `aerospace layout floating tiling` and
  `aerospace move-node-to-workspace Q` remained stuck. Tuna was waiting for a
  command to finish.
- Restarting Tuna temporarily restored shortcuts, but did not repair Device Hub's
  launch identity. Secure keyboard input was not active when checked.

These observations match the reported
[Device Hub AppKit PID -1 launch issue](https://github.com/openai/codex/issues/44717).
Device Hub's keyboard capture is a separate feature; it was not confirmed as the
cause of this incident.

### Working launch workaround

1. In Device Hub, choose **Device Hub → Quit and Keep Simulators Running**.
2. In Finder, press **Command + Shift + G** and open:

   ```text
   /Applications/Xcode.app/Contents/Applications/DeviceHub.app/Contents/MacOS/
   ```

3. Open the executable named **DeviceHub** directly. For this workaround, use that
   executable instead of `DevicesTrampoline`, the outer `.app`, or Xcode's Device
   Hub launch menu.
4. If Tuna's commands are still stuck, quit and reopen Tuna after relaunching
   Device Hub. During this investigation, the two stalled AeroSpace client
   processes also had to be terminated; their process IDs are session-specific.
5. Test **F13 → r**, then **F13 → q** to switch workspaces and return to Q.

After the direct launch, Device Hub appeared in AeroSpace's window list, floating
and tiling commands completed, and workspace switching succeeded. The simulator
stayed running.

This is a workaround, not a confirmed permanent fix. The problem may recur when
Xcode starts a fresh Device Hub instance through its usual launcher. Keep the
working instance open, or repeat the direct launch if needed.

## Config files

- AeroSpace: [`.aerospace.toml`](.aerospace.toml)
- Tuna bindings: [`../tuna/config.toml`](../tuna/config.toml)

The AeroSpace comment saying layout commands use `leader + .` is stale: the
current Tuna layout group is **F13 → l**.
