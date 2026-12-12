# Patch set

`droidloom-input.patch` is one unified diff for the Droidloom source checkout.

Base: Droidloom commit `708779dbbbc729502261c829978820ca839e6c52`
(tested as packages `0.1.0-74`).

What is inside, by area:

- `graphics/droidloom-wayland/` — pointer capture, relative motion merging, hidden cursor
  with restore, absolute hover, buttons, wheel, keys, `F11` fullscreen, and the new
  `capture_cursor.rs`, `mouse.rs`, `pointer_capture.rs`.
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
- `tools/droidloom-source/`, `tools/droidloom-update/` — resumable source staging and
  parallel fetch, so a slow mirror does not restart the build.

Deliberately **not** included: the sprint toggle, the frame counter and their overlay. They
are not part of this result.

Apply with:

```bash
git -C <checkout> apply --3way patches/droidloom-input.patch
```

Remove with:

```bash
git -C <checkout> apply --reverse patches/droidloom-input.patch
```
