#!/bin/bash
# Collects what is needed to debug the R36S clone "USB display (Linux)" entry
# on a Linux PC. Run it on the PC with the console connected (and again after
# a crash or logout), then send the file it writes.
#   bash r36s-gud-diag.sh
# Uses sudo for dmesg, the USB descriptor and the gud driver's statistics.
out="$HOME/r36s-gud-diag-$(date +%Y%m%d-%H%M%S).txt"
sec() { printf '\n===== %s\n' "$*"; }
run() { printf '$ %s\n' "$*"; "$@" 2>&1; }
{
sec "system"
run date
run uname -a
grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release
echo "session: XDG_SESSION_TYPE=$XDG_SESSION_TYPE XDG_CURRENT_DESKTOP=$XDG_CURRENT_DESKTOP"
run gnome-shell --version
dpkg-query -W -f='${Package} ${Version}\n' 'libmutter*' mutter-common gnome-shell xserver-xorg-core 2>/dev/null
lspci -k 2>/dev/null | grep -A3 -E 'VGA|3D|Display'

sec "gud driver"
run modinfo -F filename gud
run modinfo -F version gud
lsmod | grep -E '^gud|drm_shmem|lz4' || echo "(gud not loaded)"

sec "USB"
lsusb | grep -i '1d50:614d' || echo "(the console is not on the USB bus as a display)"
sudo lsusb -v -d 1d50:614d 2>/dev/null | head -60

sec "DRM devices and connectors"
for c in /sys/class/drm/card*; do
	[ -e "$c/device/driver" ] && echo "$(basename "$c") driver $(basename "$(readlink -f "$c/device/driver")")"
done
for c in /sys/class/drm/card*-*; do
	[ -f "$c/status" ] || continue
	echo "$(basename "$c"): $(cat "$c/status") $(cat "$c/enabled" 2>/dev/null) modes: $(tr '\n' ' ' < "$c/modes")"
done
ls /sys/class/backlight/ 2>/dev/null

sec "gud statistics and state (debugfs, as root)"
sudo sh -c 'for d in /sys/kernel/debug/dri/*/; do
	[ -e "$d/stats" ] || continue
	echo "--- $d"; cat "$d/name" "$d/stats"; head -80 "$d/state"
done' 2>&1

sec "kernel log (gud, USB, DRM)"
sudo dmesg -T 2>/dev/null | grep -iE 'gud|1d50|usb [0-9]+-[0-9.]+:|drm|R36S' | tail -200

sec "this boot's journal: desktop and crashes"
journalctl -b --no-pager -o short-monotonic 2>/dev/null |
	grep -iE 'gnome-shell|mutter|gud|gdm|xwayland|segfault|core dump|coredump|kms|drm|crtc|logind.*session|R36S' | tail -400

sec "crashes"
coredumpctl list --no-pager 2>/dev/null | tail -10
coredumpctl info --no-pager gnome-shell 2>/dev/null | sed -n '1,120p'
ls -l /var/crash 2>/dev/null

sec "saved monitor layout"
cat "$HOME/.config/monitors.xml" 2>/dev/null
} > "$out" 2>&1
echo "written: $out"
