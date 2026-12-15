#!/usr/bin/env bash
# droidloom-input-kit installer.
#
# Finds a Droidloom source checkout, applies the mouse/keyboard patch, builds
# the packages and installs them. Run with --help for the options.
set -euo pipefail

KIT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PATCH="$KIT_DIR/patches/droidloom-input.patch"
PIN_COMMIT=708779dbbbc729502261c829978820ca839e6c52
PIN_LABEL="Droidloom source at commit ${PIN_COMMIT:0:7} (tested as 0.1.0-87)"
MIN_DISK_GB=20
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/droidloom-input-kit"
LOG="$STATE_DIR/build.log"
STATE="$STATE_DIR/state.env"

CHECK=0
REBUILD=0
ASSUME_YES=0
CLONE=0
UNDO=0
REVERT_PATCH=0
ALLOW_DIRTY=0
ALLOW_OTHER_COMMIT=0
SRC=${DROIDLOOM_SRC:-}

say() { printf '%s\n' "$*"; }
note() { printf '\n== %s\n' "$*"; }
die() { printf '\nerror: %s\n' "$*" >&2; exit 1; }

usage() {
    cat <<EOF
droidloom-input-kit - mouse and keyboard input for Droidloom

Usage:
  ./install.sh                 find Droidloom, patch it, build, install
  ./install.sh --check         check the machine and the patch, change nothing
  ./install.sh --src DIR       use this Droidloom checkout
  ./install.sh --rebuild       build again without patching; needs the patch applied
  ./install.sh --clone         clone Droidloom to ~/droidloom if none is found
  ./install.sh --yes           do not ask before installing packages
  ./install.sh --undo          put the previous packages back and restart
  ./install.sh --revert-patch  reverse the source patch only
  ./install.sh --allow-dirty   patch a checkout that has local changes
  ./install.sh --allow-other-commit
                               accept a checkout at a different commit

The patch is written for ${PIN_LABEL}.
EOF
}

while [ $# -gt 0 ]; do
    case $1 in
        --check) CHECK=1 ;;
        --rebuild) REBUILD=1 ;;
        --yes|-y) ASSUME_YES=1 ;;
        --clone) CLONE=1 ;;
        --undo) UNDO=1 ;;
        --revert-patch) REVERT_PATCH=1 ;;
        --allow-dirty) ALLOW_DIRTY=1 ;;
        --allow-other-commit) ALLOW_OTHER_COMMIT=1 ;;
        --src) shift; [ $# -gt 0 ] || die "--src needs a path"; SRC=$1 ;;
        --help|-h) usage; exit 0 ;;
        *) die "unknown option: $1 (try --help)" ;;
    esac
    shift
done

[ -r /etc/os-release ] || die "cannot read /etc/os-release; this is not a supported Linux system"
# shellcheck disable=SC1091
. /etc/os-release
DISTRO_ID=${ID:-unknown}
DISTRO_LIKE=${ID_LIKE:-}
case " $DISTRO_ID $DISTRO_LIKE " in
    *" arch "*) PACKAGE_MANAGER=pacman ;;
    *" manjaro "*) PACKAGE_MANAGER=pacman ;;
    *" endeavouros "*) PACKAGE_MANAGER=pacman ;;
    *) PACKAGE_MANAGER=unsupported ;;
esac

if [ "$PACKAGE_MANAGER" = unsupported ]; then
    die "unsupported distribution '${PRETTY_NAME:-$DISTRO_ID}'.
This kit needs an Arch-based system with pacman, because Droidloom ships
pacman packages. Debian, Fedora and others are not supported yet."
fi

for tool in git cargo rustc python3 pacman sudo; do
    command -v "$tool" >/dev/null 2>&1 || die "missing tool '$tool'. Install it first (rustup for cargo and rustc)."
done

mkdir -p "$STATE_DIR"

# ---------------------------------------------------------------- checkout --

find_checkout() {
    local candidate
    for candidate in \
        "$HOME/droidloom" \
        "$HOME/src/droidloom" \
        "$HOME/git/droidloom" \
        "$HOME/dev/droidloom" \
        "$HOME/Code/droidloom" \
        "$HOME/Projects/droidloom" \
        /opt/droidloom \
        /usr/src/droidloom
    do
        if [ -f "$candidate/graphics/droidloom-wayland/Cargo.toml" ]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    candidate=$(find "$HOME" -maxdepth 4 -type f \
        -path '*/graphics/droidloom-wayland/Cargo.toml' -print -quit 2>/dev/null || true)
    if [ -n "$candidate" ]; then
        printf '%s\n' "${candidate%/graphics/droidloom-wayland/Cargo.toml}"
        return 0
    fi
    return 1
}

if [ -z "$SRC" ]; then
    SRC=$(find_checkout || true)
fi

if [ -z "$SRC" ]; then
    if [ "$CLONE" -eq 0 ] && [ "$CHECK" -eq 0 ]; then
        say "No Droidloom source checkout found in the usual places."
        printf 'Clone Droidloom to ~/droidloom now? [y/N] '
        read -r answer || answer=n
        case $answer in y|Y|yes) CLONE=1 ;; esac
    fi
    if [ "$CLONE" -eq 1 ]; then
        note "Cloning Droidloom to $HOME/droidloom"
        git clone https://github.com/denialwm/droidloom.git "$HOME/droidloom"
        git -C "$HOME/droidloom" checkout --detach "$PIN_COMMIT"
        SRC="$HOME/droidloom"
    else
        die "no Droidloom checkout found.
Build Droidloom first (see its own documentation), then run this script
again, or pass --src DIR, or run with --clone to clone it to ~/droidloom."
    fi
fi

SRC=$(cd "$SRC" && pwd)
[ -f "$SRC/graphics/droidloom-wayland/Cargo.toml" ] || die "$SRC is not a Droidloom checkout"
[ -f "$SRC/packaging/arch/version.json" ] || die "$SRC has no packaging/arch/version.json; this Droidloom is too old or not complete"
[ -f "$SRC/tools/droidloom-update/Cargo.toml" ] || die "$SRC has no droidloom-update tool; this Droidloom is too old"

say "Droidloom checkout: $SRC"

HEAD_COMMIT=$(git -C "$SRC" rev-parse HEAD 2>/dev/null || echo unknown)
if [ "$HEAD_COMMIT" != "$PIN_COMMIT" ]; then
    if [ "$ALLOW_OTHER_COMMIT" -eq 0 ]; then
        die "this checkout is at commit ${HEAD_COMMIT:0:7}, not the tested commit ${PIN_COMMIT:0:7}.
The patch was written and tested against ${PIN_LABEL}.
Use --allow-other-commit to try anyway (the patch may not apply)."
    fi
    say "warning: checkout is at ${HEAD_COMMIT:0:7}, not the tested ${PIN_COMMIT:0:7}"
else
    say "Checkout commit: ${PIN_COMMIT:0:7} (tested)"
fi

DIRTY=$(git -C "$SRC" status --porcelain --untracked-files=no 2>/dev/null || true)
if [ -n "$DIRTY" ]; then
    if [ "$ALLOW_DIRTY" -eq 0 ]; then
        die "the checkout has local changes; the patch needs a clean tree.
Commit or stash them, or pass --allow-dirty to keep them in place."
    fi
    say "warning: checkout has local changes; the patch is applied on top"
fi

# ------------------------------------------------------------- patch check --

if [ "$REBUILD" -eq 1 ]; then
    git -C "$SRC" apply --check --reverse "$PATCH" 2>/dev/null \
        || die "--rebuild needs the patch already applied. Run ./install.sh first, or use a clean checkout."
    say "Patch is already applied; rebuilding only"
else
    if ! git -C "$SRC" apply --check "$PATCH" 2>"$STATE_DIR/apply-check.err"; then
        if ! git -C "$SRC" apply --3way --check "$PATCH" 2>>"$STATE_DIR/apply-check.err"; then
            say "git apply said:"
            sed 's/^/  /' "$STATE_DIR/apply-check.err"
            die "the patch does not apply to this checkout.
It is probably already applied. Use --rebuild to build again, or
use a checkout at commit ${PIN_COMMIT:0:7}."
        fi
    fi
    say "Patch applies to this checkout"
fi

AVAIL_GB=$(df -P -k "$SRC" | awk 'NR==2 {printf "%d", $4/1024/1024}')
if [ "$AVAIL_GB" -lt "$MIN_DISK_GB" ]; then
    die "only ${AVAIL_GB} GB free on the checkout disk; the build needs about ${MIN_DISK_GB} GB."
fi
say "Free disk: ${AVAIL_GB} GB (build needs about ${MIN_DISK_GB} GB)"

if command -v podman >/dev/null 2>&1; then :; else
    say "warning: podman not found; the Droidloom build may need it"
fi
if ! pacman -Q droidloom-runtime >/dev/null 2>&1; then
    say "warning: droidloom-runtime is not installed yet; nothing will run until a Droidloom install is present"
fi

IMAGE_VERSION=$(python3 - "$SRC/packaging/arch/version.json" <<'PY'
import json, sys
with open(sys.argv[1]) as handle:
    data = json.load(handle)
print("%s-%s" % (data["version"], data["release"]))
PY
)
say "Droidloom source version: $IMAGE_VERSION"

if [ "$UNDO" -eq 1 ]; then
    # shellcheck disable=SC1090
    [ -f "$STATE" ] && . "$STATE"
    [ -n "${PREV_RUNTIME:-}" ] && [ -n "${PREV_IMAGE:-}" ] || die "no saved versions in $STATE; nothing to undo"
    PACKAGES=()
    for name in "$PREV_RUNTIME" "$PREV_IMAGE"; do
        file=$(ls -1 /var/cache/pacman/pkg/ 2>/dev/null | grep -E "^${name}-${PREV_VERSION}-x86_64\\.pkg\\.tar\\.(zst|xz)$" | head -1)
        [ -n "$file" ] || die "package $name $PREV_VERSION is not in /var/cache/pacman/pkg/
Run: sudo pacman -U /var/cache/pacman/pkg/$name-$PREV_VERSION-*.pkg.tar.*"
        PACKAGES+=("/var/cache/pacman/pkg/$file")
    done
    note "Restoring ${PREV_IMAGE} and ${PREV_RUNTIME} ${PREV_VERSION}"
    sudo pacman -U --noconfirm "${PACKAGES[@]}"
    droidloomctl stop >/dev/null 2>&1 || true
    droidloomctl start || systemctl --user start droidloom.service
    say "Restored ${PREV_VERSION}. Restart your game session."
    exit 0
fi

if [ "$REVERT_PATCH" -eq 1 ]; then
    note "Reversing the source patch in $SRC"
    git -C "$SRC" apply --reverse "$PATCH"
    git -C "$SRC" reset -q
    say "Patch reversed. Rebuild Droidloom to get the old packages back."
    exit 0
fi

if [ "$CHECK" -eq 1 ]; then
    say ""
    say "Check passed. Nothing was built or installed."
    say "Run ./install.sh to patch, build and install."
    exit 0
fi

# ------------------------------------------------------------------ build --

mkdir -p "$STATE_DIR/logs"
RUN_LOG="$STATE_DIR/logs/build-$(date +%Y%m%d-%H%M%S).log"
ln -sfn "$RUN_LOG" "$LOG"

say ""
say "The full log is written to: $RUN_LOG"
say "Follow it with: tail -f $LOG"

# Keep the version numbers moving so pacman sees new packages and keeps the
# old ones in its cache for the rollback.
python3 - "$SRC/packaging/arch/version.json" <<'PY'
import json, sys
path = sys.argv[1]
with open(path) as handle:
    data = json.load(handle)
data["release"] = int(data["release"]) + 1
with open(path, "w") as handle:
    json.dump(data, handle, indent=2)
    handle.write("\n")
PY
NEW_VERSION=$(python3 - "$SRC/packaging/arch/version.json" <<'PY'
import json, sys
with open(sys.argv[1]) as handle:
    data = json.load(handle)
print("%s-%s" % (data["version"], data["release"]))
PY
)
say "Building Droidloom $NEW_VERSION"

note "Saving the packages to roll back to"
CURRENT_IMAGE=$(pacman -Q droidloom-image 2>/dev/null | awk '{print $2}' || true)
CURRENT_RUNTIME=$(pacman -Q droidloom-runtime 2>/dev/null | awk '{print $2}' || true)
if [ -n "$CURRENT_IMAGE" ] && [ -n "$CURRENT_RUNTIME" ]; then
    cat >"$STATE" <<EOF
PREV_IMAGE=droidloom-image
PREV_RUNTIME=droidloom-runtime
PREV_VERSION=$CURRENT_IMAGE
SOURCE_DIR=$SRC
EOF
    say "Installed now: $CURRENT_IMAGE (runtime $CURRENT_RUNTIME)"
    for file in /var/cache/pacman/pkg/droidloom-image-"$CURRENT_IMAGE"-x86_64.pkg.tar.* \
                /var/cache/pacman/pkg/droidloom-runtime-"$CURRENT_RUNTIME"-x86_64.pkg.tar.*; do
        [ -e "$file" ] || say "warning: $file is not in the pacman cache; --undo will not find it"
    done
else
    say "warning: Droidloom is not installed yet, so there is nothing to roll back to"
fi

if [ "$REBUILD" -eq 0 ]; then
    note "Applying the patch"
    if ! git -C "$SRC" apply --3way "$PATCH"; then
        die "the patch failed while applying; the tree is unchanged where it failed.
Run 'git -C $SRC checkout -- .' to reset it if needed."
    fi
    # --3way stages what it applied; keep the index at HEAD so a plain
    # 'git diff' shows the patch and 'git checkout -- .' can undo it.
    git -C "$SRC" reset -q
fi

note "Building packages (this takes a while, about 20 GB of disk)"
attempt=1
while :; do
    say "Build attempt $attempt"
    if (cd "$SRC" && cargo run --locked -j 1 -p droidloom-package -- build --jobs 4) >>"$RUN_LOG" 2>&1; then
        break
    fi
    if tail -n 60 "$RUN_LOG" | grep -qiE "early eof|unexpected disconnect|unable to access|promisor remote|connection reset|rpc failed|invalid index-pack|could not resolve|unable to connect|operation too slow"; then
        attempt=$((attempt + 1))
        if [ "$attempt" -gt 20 ]; then
            die "the build kept failing on network errors; see $RUN_LOG"
        fi
        say "Network error during the build; waiting 120 s and retrying"
        sleep 120
        continue
    fi
    die "the build failed; see $RUN_LOG"
done

DIST="$SRC/dist/arch/$NEW_VERSION/x86_64"
[ -d "$DIST" ] || die "build reported success but $DIST is missing; see $RUN_LOG"
IMAGE_PKG=$(ls -1 "$DIST"/droidloom-image-"$NEW_VERSION"-x86_64.pkg.tar.* 2>/dev/null | head -1 || true)
RUNTIME_PKG=$(ls -1 "$DIST"/droidloom-runtime-"$NEW_VERSION"-x86_64.pkg.tar.* 2>/dev/null | head -1 || true)
[ -n "$IMAGE_PKG" ] || die "no image package in $DIST"
[ -n "$RUNTIME_PKG" ] || die "no runtime package in $DIST"

if [ "$ASSUME_YES" -eq 0 ]; then
    printf '\nInstall %s now with pacman? [Y/n] ' "$NEW_VERSION"
    read -r answer || answer=y
    case $answer in n|N|no) say "Packages kept in $DIST"; exit 0 ;; esac
fi

note "Installing the packages"
sudo pacman -U --noconfirm "$IMAGE_PKG" "$RUNTIME_PKG"

note "Starting Droidloom"
droidloomctl stop >/dev/null 2>&1 || true
droidloomctl start || systemctl --user start droidloom.service

cat <<EOF

Installed Droidloom $NEW_VERSION with the input patch.

Check it now:
  1. Start your Android app in the Droidloom window.
  2. Move the mouse. The camera must turn without a button.
  3. Left click breaks a block. Right click places one.
  4. Click the pause menu. The buttons must react.
  5. Press F11. The window goes fullscreen and back.
  6. Alt-Tab away and back. The mouse works, no button is stuck.

Roll back with:
  ./install.sh --undo

Package versions and the log are in:
  $STATE_DIR
EOF
