# droidloom-input-kit

> **WARNING: BETA only (0.3.1). This is an early project and it is not fully tested.
> Use at your own risk.**
>
> - **Current version: `0.3.1`.** It is a **BETA only**. It is **early** and **not fully
>   tested**. It is **not tested** on other machines, distributions or Droidloom versions.
> - It is **still BETA with known problems**. For example, some menus still do not work
>   correctly: the **CubeCraft social menus need extra clicks**. Frame drops are **not fixed
>   yet** (see [Known problems](#known-problems)).
> - It is **not official**, and it is **not affiliated with or endorsed by Droidloom or
>   Mojang**. "Droidloom" and "Minecraft" belong to their owners.
> - This is a **community experiment**. It changes **Droidloom system components**: the
>   Android input engine (`inputflinger`) and the Android framework (`services.jar`).
> - It can **break your desktop session or your Android session**. A bad build can stop the
>   Droidloom window from starting, and you may need a terminal (or a TTY) to recover.
> - **Keep a rollback.** The installer saves the previous package versions and tells you the
>   exact command to go back. Do not skip that step.
> - There is **no warranty** of any kind. See [LICENCE](#licence).

This kit makes a mouse and a keyboard behave normally in Android apps on
[Droidloom](https://github.com/denialwm/droidloom), including Minecraft Bedrock:

- **Mouse-look** — the camera turns when you move the mouse, with no button held.
- **Hidden cursor** — the arrow is hidden while the app holds the pointer, and comes back
  when you leave the game.
- **Clicks** — left, right and middle click, and the wheel, reach the app. The pause menu
  responds to clicks.
- **F11 fullscreen** — the focused window fills the screen and comes back.
- **Less stutter** — relative motion is merged into one event per frame instead of one
  event per mouse sample.
- **Keyboard** — keys arrive as real key events, together with the mouse.
- **Input recovery** — when another window takes the focus (Alt-Tab, a file dialog, a
  notification, fullscreen), the pointer locks again by itself when you come back. No
  click is needed, and `Esc` still frees the mouse.
- **No stuck button** — at the end of a session a held button is cancelled with a
  current time, so Android accepts the cancel instead of rejecting it.

It adds **no game files**, no APKs and no proprietary content. It does not check what
program you run: it only patches Droidloom's input path.

Project page: <https://nonameteem.github.io/droidloom-input-kit/>

## What changed in this release (0.3.1)

This release has the tested `0.1.0-90` code. It fixes the mouse and keyboard input for
Minecraft Bedrock through Droidloom, and it fixes keyboard layout switching in Minecraft.

- **Keyboard layout switching works in Minecraft.** Android now gets the active host
  keyboard language. This includes common Arabic country layouts, such as Arabic.
  The language still changes when you switch it on the host.
- **Mouse input works in Minecraft.** Mouse-look turns the camera with no button held, the
  cursor hides while the game holds the pointer, and clicks and the wheel reach the game.
  The pause menu works with no button held, `F11` toggles fullscreen, and the pointer locks
  again after you come back to the window.
- **Input no longer freezes after the wheel is scrolled while right click is held.**
  Android no longer rejects the button release or cancel with `Down time went backwards`
  and keeps the right button pressed. A regression test covers this path.
- **Right click works correctly.** One right press gives one press. Holding right click
  sends nothing extra, so eating and holding right work. One right release gives one
  release.
- **Higher system priority for the game.** While a game runs, Droidloom and the game get
  a larger share of CPU, disk and memory, and the game's threads inside Android get a
  higher thread priority. This can help with frame drops, but does not fix all of them.

This release also includes the earlier changes from `0.1.0-89`, `0.1.0-88`, `0.1.0-87`
and `0.1.0-79`:

- **Input debug log.** A debug log line shows each press and release that the guest
  gets: `ev=button kind=press|release button=N guest_presses=P guest_releases=R`. Turn it
  on with `touch "$XDG_RUNTIME_DIR/droidloom-input-debug"`.
- **The FPS counter counts real frames.** It counts the frames the compositor reports as
  shown, so the green number at the top left matches the screen. It is on for Minecraft;
  set `DROIDLOOM_FPS=0`, or create `$XDG_RUNTIME_DIR/droidloom-fps-off`, to hide it.
- **The input path costs less.** No allocation per input event, one motion sample per
  frame, and the guest is woken at most once per frame.

## Optional extra: toggle sprint

This extra is **off by default**. It changes nothing until you turn it on.

With it on, **Right Ctrl** toggles sprint in Minecraft:

- Press **Right Ctrl** once: sprint turns on. The game shows a short `SPRINT ON` flash.
- Press **Right Ctrl** again: sprint turns off. The game shows `SPRINT OFF`.
- While sprint is on, moving with `W` sends Left Ctrl to the game, so you do not
  need to hold Ctrl.
- **Left Ctrl** is not changed. It still does what it did before.
- When a menu, inventory or chat opens, the game stops the held Ctrl, so typing is
  not changed. After you close it, sprint works again on your next `W` press.

Turn it on in one of these ways, then restart Minecraft (or `droidloom.service`):

```bash
touch "${XDG_RUNTIME_DIR:-/tmp}/droidloom-toggle-sprint"
```

Or set the environment variable `DROIDLOOM_TOGGLE_SPRINT=1` for the Droidloom
service. To turn the extra off again, remove the marker file:

```bash
rm -f "${XDG_RUNTIME_DIR:-/tmp}/droidloom-toggle-sprint"
```

To test it: turn the extra on, open Minecraft, hold `W` to walk, press Right Ctrl,
then hold `W` again. You should sprint without holding Ctrl. Open chat or the
inventory and type: no Ctrl should stay held. Press Right Ctrl again to stop
sprinting.

## Known problems

This is still **BETA**. These problems are known and are **not fixed yet**:

- **Some menus still do not work correctly.** The **CubeCraft social menus need extra
  clicks**. Other menus may also need an extra click or ignore one click.
- **Frame drops are not fixed yet.** The game can still drop frames in some places,
  especially when a new area loads. This work is not finished.
- **The first key after a language switch can be wrong.** After you switch the keyboard
  language, the first character typed in the Minecraft chat sometimes comes out as a
  stray English letter or symbol before the Arabic. Delete it and keep typing. It is
  still being fixed.
- **Input stopped after scrolling the wheel while the right button was held — fixed in
  `0.3.1`.** Before `0.3.1`, scrolling the mouse wheel while right click was held
  could stop all mouse and keyboard input, even across a game restart. Android rejected
  the release or cancel with `Down time went backwards`. `0.3.1` keeps one down time
  per display and never sends an older one.
- **Mostly AI generated.** See [Mostly AI generated](#mostly-ai-generated).

Please report a problem with the exact menu name, what you clicked, and what happened.

## Scope: Minecraft, through Droidloom, only

This kit is made **only** for playing **Minecraft Bedrock** through **Droidloom**.

- It was **not** tested with other games.
- It was **not** tested with other Minecraft versions.
- It was **not** tested with other emulators.
- It was **not** tested with other launchers.

Other apps may work, but this was not checked. Treat that as a limitation, not a promise.

## Mostly AI generated

Most of this project is **written by AI**, including the patch, the installer and this text.
AI makes mistakes, and some of them are not obvious. Read `patches/droidloom-input.patch`
before you use it, or ask someone who knows Rust and Android input to read it. Keep the
rollback from [Roll back](#roll-back) ready.

## What it changes

Two parts must change, because Android drops normal mouse and keyboard input for a
touch-first system:

1. **Host (Rust, `droidloom-wayland`)** — sends pointer capture, relative motion, absolute
   hover, buttons, the wheel, keys and fullscreen to the compositor; hides and restores the
   cursor. It also carries the pointer-capture protocol changes in
   `droidloom-input-protocol` and `droidloom-denial-protocol`.
2. **Guest (Android)** — `inputflinger` routes the new transaction code
   (`0x00444c06`) to the Droidloom input service, and the framework gains
   `DroidloomPointerCapture`, so an app can ask for a locked pointer.

The kit is one unified diff: `patches/droidloom-input.patch`.

## Requirements

- **Linux, Arch-based preferred** (Arch, Manjaro, EndeavourOS). The installer needs
  `pacman`. Debian, Fedora and others are **not supported yet** and fail with a clear
  message.
- A **Droidloom source checkout**. The installer looks for one in `~/droidloom`,
  `~/src/droidloom`, `~/git/droidloom`, `~/dev/droidloom`, `~/Code/droidloom`,
  `~/Projects/droidloom`, `/opt/droidloom`, `/usr/src/droidloom`, and then searches your
  home folder. You can also pass `--src DIR`, or use `--clone` to clone Droidloom to
  `~/droidloom`.
- `git`, `cargo` and `rustc` (rustup is the easy way), `python3`, `sudo`.
- **About 20 GB of free disk** for the Android build, on the disk that holds the checkout.
- A GPU that Droidloom already works with. **NVIDIA**: this was tested on an RTX 3050
  through Droidloom's GPU forwarding (the cell renders on the host GPU). **Other GPUs**:
  Droidloom supports several, but this kit was only tested on the NVIDIA path.
- The build downloads Android source from public mirrors. A slow or flaky mirror makes the
  build slower; the installer retries on network errors.

**Tested against:** Droidloom `0.3.1`, source commit
`708779dbbbc729502261c829978820ca839e6c52`. The installer refuses a different commit
unless you pass `--allow-other-commit`.

## Install

One command:

```bash
git clone https://github.com/NoNameTeem/droidloom-input-kit.git
cd droidloom-input-kit
./install.sh
```

The installer:

1. checks the distribution, the tools and the free disk;
2. finds the Droidloom checkout (or offers to clone it);
3. checks the commit and that the patch applies;
4. saves the installed package versions for the rollback;
5. applies the patch, bumps the package release number;
6. builds the packages (about 20 GB, several minutes to an hour depending on the machine);
7. installs them with `pacman -U` and restarts the Droidloom service.

Steps you can also run by hand:

```bash
./install.sh --check                     # change nothing, only check
./install.sh --src ~/my/droidloom        # use this checkout
./install.sh --clone                     # clone Droidloom to ~/droidloom
./install.sh --rebuild                   # build again, patch already applied
./install.sh --yes                       # no question before installing
```

Follow the build log:

```bash
tail -f ~/.local/state/droidloom-input-kit/build.log
```

### Graphical window (optional)

```bash
python3 gui.py
```

The window is a thin front end to `install.sh`. The command line is still the main path.

The window shows a status line first:

- the Droidloom checkout it found;
- the commit of that checkout, and whether it is the tested commit;
- whether the patch applies, is already applied, or does not fit;
- the installed Droidloom packages.

Below the status line is the log. It follows new lines by itself.

Buttons: **Check**, **Install**, **Rebuild**, **Uninstall**. A button is disabled while its
step runs and comes back when the step is over. A failure shows a red line that says which
step failed and where the log is.

The password prompt for `pacman` needs a terminal, so **Install**, **Rebuild** and
**Uninstall** open `install.sh` in your terminal emulator. **Check** changes nothing and
runs inside the window.

If no terminal emulator is installed, the window tells you the exact command to run.

## Check that it worked

1. Start an Android app in the Droidloom window.
2. Move the mouse. The camera turns without a button. The cursor is hidden.
3. Left click works. Right click works. The wheel changes the slot.
4. Open a menu and click its buttons. They react.
5. Press `F11`. The window goes fullscreen; press it again to return.
6. `Alt-Tab` away and back. The mouse works and no button sticks.
7. Use the movement keys and the keyboard while you move the mouse.

Package check:

```bash
pacman -Q droidloom-image droidloom-runtime
```

Both must show the new release number that the installer printed.

## Roll back

The installer saves the previous versions in
`~/.local/state/droidloom-input-kit/state.env`.

```bash
./install.sh --undo
```

That runs `pacman -U` with the cached packages of the previous version and restarts the
service. If the cache no longer has them, the installer says which file is missing; install
that version from your own copy, or rebuild without the patch.

By hand:

```bash
sudo pacman -U /var/cache/pacman/pkg/droidloom-image-<old>-x86_64.pkg.tar.zst \
              /var/cache/pacman/pkg/droidloom-runtime-<old>-x86_64.pkg.tar.zst
systemctl --user restart droidloom.service
```

To remove the source changes only:

```bash
./install.sh --revert-patch
```

## Performance

This kit does not make the game fast. Read this before you expect high frames.

**What was measured**

- Tested version: Droidloom `0.3.1`, on CachyOS, KDE Plasma on Wayland, an NVIDIA
  RTX 3050, with Minecraft Bedrock through Droidloom.
- In that one test session the counter showed 60 to 170 frames per second, depending on
  what was on the screen. This is one machine and one game. Do not expect the same number.
- **Not tested:** other games, other Minecraft editions (Java, Education), and other
  emulators or simulators.

**Why frames can be lower**

- The game runs inside an emulator (Droidloom). The emulator itself costs work.
- The patch adds a little work on the host for every mouse sample: it merges the
  samples, scales them and sends them to Android.
- Android renders the game, and the host then copies the picture to your desktop window.

So weak hardware sees lower frames than the same game on a phone or on a native port.
That is expected. It is not a bug.

**Simple things that help**

1. Keep the game's quality settings modest. Turn off or lower fancy graphics first.
2. Lower the render distance. This is usually the biggest win.
3. Close other apps while you play: browsers, video players, chat apps.
4. Do not run a screen recorder or a stream at the same time.
5. Give the machine free memory and free disk space.
6. Use a smaller window if your desktop is slow at large sizes. `F11` fullscreen costs
   more on a big screen.

**About FPS Booster resource packs**

An external **FPS Booster** resource pack for Minecraft Bedrock can help on weak hardware.

- This kit does **not** include, bundle, download or recommend one specific pack.
- This kit does **not** install one for you and does **not** guarantee any result.
- A pack from a third party is your own choice and your own risk. Check where it comes
  from before you use it.

**Later versions**

Later versions of this kit will try to make the host work a little lighter, so frames may
improve a bit. No number is promised, and no date is promised.

## Troubleshooting

These are problems this work hit; they may hit you too.

- **All input stopped after the mouse wheel was scrolled while the right button was
  held** — fixed in `0.3.1`. Android rejected the release or cancel with
  `Down time went backwards` and kept the pointer pressed. Install `0.3.1` or newer.
  If it happens again, look in the guest log for `Inconsistent event` and
  `Down time went backwards`.
- **Input stopped after another window took the focus, then worked again by itself** —
  this is the symptom that `0.1.0-74` fixes. The host keeps Android's pointer request
  across a focus change and locks it again when the window has focus. The journal
  shows `Droidloom input: object=… paused; its window lost focus` and later
  `Droidloom input: object=… resumed; its window has focus`.
- **Slow mouse movement does not turn the view** — fixed in `0.1.0-75`. The host used to
  send samples smaller than one pixel, and the game dropped them. It now keeps the
  sub-pixel rest and sends whole pixels, so slow movement still turns the view.
- **One right click places several blocks, or holding right click repeats forever, or
  eating does not hold** — fixed in `0.1.0-87`. The host now sends the right button
  exactly once on press and once on release, and injects nothing extra while it is held.
- **The pause menu ignores the mouse, or needs a button held** — fixed in `0.1.0-79`.
  After `Esc` the pointer is always free, the guest always gets the absolute position,
  and the pointer is locked again only for a real request from the game that the
  compositor confirms.
- **A mouse button stayed stuck after closing the game** — also fixed in `0.1.0-74`:
  a cancel now carries a current time, so the guest no longer drops it with
  `Down time went backwards`.
- **"the patch does not apply"** — the checkout is at another commit, or the patch is
  already applied. Check `git -C <checkout> rev-parse --short HEAD`; it must be `708779d`.
  Use a clean checkout at that commit, or `--rebuild` if the patch is already in.
- **The patch fails on `0004-droidloom-native-input.patch` or
  `0013-droidloom-pointer-capture.patch`** — those two Android patches are where the input
  path lives. An old or edited version of them in your tree will conflict. Revert your tree
  to the pinned commit first.
- **Clicks and keys stop working after a build** — check the host log first:
  `journalctl --user -u droidloom.service -b`. A rejected key code resets the input state
  inside the guest, and then everything stops. By default the kit does not send synthetic
  keys. Only the optional toggle sprint extra sends a held Left Ctrl while it is on. If
  input stops, turn that extra off, restart the service and report it.
- **The mouse works, but no cursor appears after leaving the game** — the cursor is
  restored by the host. Focus another window once; if the arrow is still missing, restart
  `droidloom.service`.
- **A fullscreen change leaves a black border** — press `F11` twice. This is the
  compositor's window decoration, not the app.
- **The build stops with "early EOF", "unable to access" or "connection reset"** — a mirror
  failed in transit. The installer retries up to 20 times with a 2 minute wait; you can also
  rerun `./install.sh --rebuild`.
- **The build stops with "no space left on device"** — the Android build needs about 20 GB.
  Free space on the checkout disk and run `./install.sh --rebuild`.
- **`screencap` or screenshots hang** — not caused by this kit; screen capture is unreliable
  while the Android session is idle.
- **You cannot log in to the desktop after a bad install** — switch to a TTY
  (`Ctrl-Alt-F2`), log in, and run `./install.sh --undo`.

## Contributing

Issues and pull requests are welcome. Please include:

- your distribution and version, GPU and driver;
- the Droidloom commit (`git -C <checkout> rev-parse --short HEAD`);
- `pacman -Q droidloom-image droidloom-runtime`;
- the build log tail (`~/.local/state/droidloom-input-kit/build.log`);
- the host log: `journalctl --user -u droidloom.service -b --no-pager`.

Keep changes small and keep the patch applicable to the pinned commit. Say which commit and
Droidloom release you tested.

## Licence

MIT. See [LICENSE](LICENSE). This project ships only its own patch, scripts and text. It
contains no Droidloom source, no Android source, no game files and no fonts.
