# Patch set

`droidloom-input.patch` is one unified diff for the Droidloom source checkout.

Base: Droidloom commit `708779dbbbc729502261c829978820ca839e6c52`
(tested as packages `0.3.1`).

What is inside, by area:

- `graphics/droidloom-wayland/` — pointer capture, relative motion merging, hidden cursor
  with restore, absolute hover, buttons, wheel, keys, `F11` fullscreen, and the new
  `capture_cursor.rs`, `mouse.rs`, `pointer_capture.rs`, `relative.rs`, `diag.rs`,
  `overlay.rs`.
- `graphics/droidloom-input-protocol/`, `graphics/droidloom-denial-protocol/` — the records
  the host and the guest exchange.
- `android/inputflinger/0004-droidloom-native-input.patch` — the transaction range now
  includes `0x00444c06`; without it the guest never sees the capture request.
- `android/framework/0013-droidloom-pointer-capture.patch` and
  `android/framework/droidloom-window-policy/…/DroidloomPointerCapture.java` — the framework
  side that lets an app lock the pointer.
- `android/framework/droidloom-window-policy/` (Rust, JNI, Java) — routed input, key events,
  capture state and the app-token injection.
- Input reliability (`0.1.0-74`): the host keeps Android's capture request across a focus
  change and locks again on focus, `Esc` still frees the mouse, one log line marks the
  pause and the resume, and an injected cancel carries a current, monotonic time so
  Android never rejects it with `Down time went backwards` (no stuck button).
- `0.3.1`: the active host keyboard layout is sent to Android as the layout changes.
  Common Arabic country layouts, such as Arabic (Iraq), `ara`, `eg`, `sy`, `jo`, `lb`,
  `sa`, `ma`, `dz(ar)` and `tn`, map to Android's Arabic layout. Includes the regression
  test `common_arabic_country_layouts_switch_the_guest_layout`.
- `0.1.0-89`: the guest keeps one non-decreasing injected down time per display.
  A scroll while a pointer touches reuses the gesture down time, and release/cancel
  events are clamped to the same value, so Android no longer rejects them with
  `Down time went backwards` after scrolling while the right button is held. Includes
  the regression test `a_scroll_while_right_is_held_keeps_release_and_focus_cancel_accepted`.
- `0.1.0-88`: higher system priority for the game — cgroup v2 CPU, disk and memory
  shares for the Droidloom services, lower OOM score for the Android cell, and a higher
  thread priority for the active game inside Android.
- `0.1.0-87`: the captured-position resync and the stale hover run for the left button
  only. A right press is sent once, a right release once, and nothing is injected while
  the right button is held. A debug log line `ev=button kind=press|release …` shows the
  press and release counts the guest gets.
- `0.1.0-79`: a capture starts only when the compositor confirms the lock, so between
  `Esc` and a new request the guest takes absolute motion and clicks — the pause menu
  works with no button held. The frame counter counts the frames the compositor reports
  as shown. Input work per event is smaller: no allocation per event, one motion sample
  per frame, guest woken at most once per frame.
- `tools/droidloom-source/`, `tools/droidloom-update/` — resumable source staging and
  parallel fetch, so a slow mirror does not restart the build.

The optional sprint toggle is in this patch and starts **off**. Turn it on for Minecraft
with `DROIDLOOM_TOGGLE_SPRINT=1` or the marker
`$XDG_RUNTIME_DIR/droidloom-toggle-sprint`. When it is on, Right Ctrl toggles sprint on and
off. The host holds Left Ctrl for the game only while `W` is pressed during play, and
releases it when a menu, inventory or chat opens. Left Ctrl is not changed. The frame
counter is in this patch and starts **on** for Minecraft only; hide it with
`DROIDLOOM_FPS=0` or the marker `$XDG_RUNTIME_DIR/droidloom-fps-off`.

Apply with:

```bash
git -C <checkout> apply --3way patches/droidloom-input.patch
```

Remove with:

```bash
git -C <checkout> apply --reverse patches/droidloom-input.patch
```
