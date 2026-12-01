# Guide

Everything here runs from the card's BOOT partition; nothing on the dArkOS
side is changed. Settings files, captures and logs are written to the BOOT
partition too, so they can be edited and read on a PC.

- [Install, update, remove](#install-update-remove)
- [Boot menu](#boot-menu)
- [Mainline Linux (test)](#mainline-linux-test)
- [Gamepad for PC](#gamepad-for-pc): Xbox 360, generic gamepad, USB drive, mouse, sound card
- [USB network (tcpdump)](#usb-network-tcpdump): capture, serial shell, PC screen
- [USB display (Linux)](#usb-display-linux)
- [Serial logger](#serial-logger)
- [Running from the PC's USB port (charger trick)](#running-from-the-pcs-usb-port-charger-trick)
- [Files on the BOOT partition](#files-on-the-boot-partition)
- [What has been tested](#what-has-been-tested)

## Install, update, remove

**Dual boot on a dArkOS4Clone card** (R36S clone, clone type 2, panel 1):

1. Set the card up for dArkOS the normal way (console selection "clone type2
   panel1") and let it finish its first boot, including any automatic
   reboots. Its BOOT partition then has `boot.ini`, `Image`, `uInitrd` and
   `rk3326-r36s-type2-panel1-linux.dtb`, among others.
2. Copy all files from a release's zip (or of the [`boot`](../boot) folder) onto the
   BOOT partition. `boot.ini` is replaced by the menu; `boot.ini.darkos` is
   dArkOS's stock `boot.ini` for going back. The menu starts dArkOS from its
   own `Image`, `uInitrd` and device tree, which stay as they are.
3. Eject safely, put the card in the console, switch on.

| File | What it is |
|---|---|
| `boot.ini` | the boot menu |
| `boot.ini.darkos` | dArkOS's own stock `boot.ini` |
| `Image-mainline` | Linux 7.3.7 kernel |
| `mainline-r36s-clone.fdt` | device tree: test entry |
| `mainline-r36s-clone-gamepad.fdt` | device tree: gamepad, network and display entries (OTG port as a USB device) |
| `mainline-r36s-clone-host.fdt` | device tree: serial logger (OTG port as a USB host) |
| `r36s-hwtest.uInitrd` | test screen |
| `r36s-gamepad.uInitrd` | gamepad / mouse / drive / sound card program |
| `r36s-net.uInitrd` | USB network program with tcpdump and BusyBox |
| `r36s-display.uInitrd` | USB display program |
| `r36s-serial.uInitrd` | serial logger |

An entry whose files are missing is left out of the menu.

**Updating:** copy the files from the new release's zip over the old ones. Your settings
files (`*.cfg`), captures and logs are not part of a release and stay.

**dArkOS updates** may replace `boot.ini`. The console then starts dArkOS
directly; copy the menu's `boot.ini` back.

**Back to dArkOS only:** delete `boot.ini`, rename `boot.ini.darkos` to `boot.ini`.

**One entry without the menu:** normally not needed, since `menu_default`
and `menu_timeout` (below) let the menu start an entry by itself. For a card
that should only ever start one entry, fill in the three placeholders of
[`extras/boot.ini.single-entry`](../extras/boot.ini.single-entry) from the
table in it and use it as `boot.ini`. It is not part of the release.

**Stand-alone card:** [`r36s-clone-mainline-sdcard.img.xz`](../r36s-clone-mainline-sdcard.img.xz)
is a whole card image (bootloader, BOOT partition with all entries, no
dArkOS). Write it with balena Etcher, Raspberry Pi Imager or
`xzcat r36s-clone-mainline-sdcard.img.xz | sudo dd of=/dev/sdX bs=4M`.

## Boot menu

A 4 s countdown to the default entry; any key stops it. D-pad up/down or
VOL+/VOL- move, A or POWER starts. The default entry and the countdown are
`menu_default` (`mainline`, `gamepad`, `darkos`, `net`, `display`, `serial`
or `poweroff`) and `menu_timeout` at the top of `boot.ini`; for example `menu_default "gamepad"`
with `menu_timeout "1"` starts the gamepad after one second unless a key
is pressed.

## Mainline Linux (test)

Linux 7.3.7 with a test screen: buttons, sticks, battery and charger, audio,
display, temperatures, CPU. It has several pages; R1 saves a screenshot to
`screenshots/` on BOOT.

## Gamepad for PC

Connect the console's OTG port to the PC with a USB-C to USB-A (or USB-C to
USB-C) data cable, before or after starting the entry.

| Mode | The PC sees |
|---|---|
| Xbox 360 controller (default) | an Xbox 360 pad (XInput); Windows and Linux have the driver |
| Generic gamepad (HID) | a plain USB gamepad, 13 buttons, hat, two sticks |
| HID + USB drive | the gamepad plus a USB drive |
| USB drive only | just a USB drive |
| USB mouse | a mouse with wheel |
| USB sound card | a 48 kHz 16-bit stereo USB speaker |

Buttons in every mode: VOL+/VOL- brightness, POWER screen off/on, hold POWER
2 s to power off. Hold VOL+ 3 s to switch between Xbox and generic gamepad.

**Settings menu:** hold VOL- and press FN. D-pad up/down chooses, left/right
changes, A changes or leaves, B leaves. It has the mode, button layout (by
position: bottom button = Xbox A; or by the printed labels), stick sampling
rate (16/8/4/2 ms), USB report interval, dead zone, axis inversion,
brightness, the USB drive and its access, OTG port 5 V and the minimum
input voltage. Leaving saves everything to `gamepad.cfg`. While the menu is
open the PC sees the controller at rest.

**USB drive:** offers a card in the second slot (whole card), else the first
FAT/exFAT/NTFS partition after the BOOT partition of the OS card (dArkOS's
EASYROMS), or one picked in the menu; read-write or read-only. The BOOT
partition is never offered. Eject on the PC before unplugging or changing
settings. Not available together with the Xbox controller.

**USB mouse:** left stick moves the pointer (fine near the centre, fast at
full tilt; L2 slow, R2 fast), D-pad moves it a pixel at a time, right stick
scrolls. A or L3 left click, B right click, Y middle click, L1 back, R1
forward.

**USB sound card:** plays on the headphones when they are plugged in, else on
the speaker. VOL+/VOL- set the console's volume; the PC's volume works as
usual. Latency is about 20-50 ms.

In drive-only and sound card modes, A on the status screen reconnects USB by
hand; the console also notices a replugged cable by itself.

## USB network (tcpdump)

Connect the OTG port to a PC, phone, router or anything that can use a USB
Ethernet adapter. The console is an RNDIS adapter on Windows and ECM
elsewhere, has the address 192.168.7.1 and gives the other side an address
by DHCP (from 192.168.7.10). tcpdump runs on the link: packets scroll on the
screen and are saved as `captures/r36s-NNN.pcap` on BOOT (open them in
Wireshark).

A start/stop capturing, B link mode (auto / RNDIS only / ECM only), X clear
the list, Y OTG port 5 V on/off. Filter, extra tcpdump options, file
rotation, DHCP and the rest are in `net.cfg`.

**Serial shell:** the same cable also gives a serial port, a COM port on
Windows and `/dev/ttyACM0` on Linux. Open it with any terminal (PuTTY, Tera
Term, `screen`, minicom; any baud rate) and press Enter for a BusyBox shell
on the console. BOOT is at `/boot`. `exit` starts a fresh shell;
`serial_shell=off` in `net.cfg` removes the port.

**The console as a small screen for the PC** (Windows, Linux, macOS): while
this entry runs, [`tools/r36s_screen.py`](../tools/r36s_screen.py) sends the
PC's picture to the console:

```
py -3.14 -m pip install pillow numpy psutil mss
py -3.14 r36s_screen.py                  # status dashboard (CPU, RAM, GPU, network, disks)
py -3.14 r36s_screen.py --mirror         # a monitor, fitted to 640x480
py -3.14 r36s_screen.py --mirror --monitor 2
```

`r36s_screen.bat` does the same with a double click. On the console, B
switches dashboard / mirror, LEFT/RIGHT change page or monitor, X fits the
whole monitor or shows 1:1 around the pointer, A pauses, FN switches to the
console's own status screen and back. For a whole extra monitor on Windows,
install a virtual display driver (for example
`winget install --id=VirtualDrivers.Virtual-Display-Driver -e`), give it a
640x480 mode and mirror that monitor.

## USB display (Linux)

Connect the OTG port to a Linux PC (kernel 5.13 or newer with the `gud`
driver, as on Ubuntu). The console shows up as a 640x480 monitor named "R36S
clone" in the display settings; extend or mirror the desktop onto it. No
software is needed on the PC. Windows has no driver for this; use the USB
network entry's `r36s_screen.py` there.

FN switches between the PC's picture and the status screen, VOL+/VOL-
brightness, Y OTG port 5 V, A reconnects USB. Settings in `display.cfg`.

Known problem: GNOME 51 (Ubuntu 26.10) can crash and log out when the
display is plugged into a running session. Connecting it at the login
screen works better. `pc_backlight=off` in `display.cfg` is worth trying.
For a report, run [`tools/r36s-gud-diag.sh`](../tools/r36s-gud-diag.sh) on
the PC and include the console's `logs/display-NNN.log`.

## Serial logger

The OTG port becomes a USB host with 5 V out. Plug in a USB serial adapter
(CH340/CH341, CP210x, FTDI, PL2303) or a board with its own USB serial port
(Raspberry Pi Pico, ESP32-S2/S3/C3/C6, Arduino), through an OTG adapter or a
USB-C to USB-C cable to a board with a USB-C port. It opens by itself, and
what arrives scrolls on the screen and is saved as `logs/serial-NNN.log` on
BOOT (one file per connection, with timestamps).

L1/R1 baud rate (1200 to 3000000, including 1500000 for Rockchip debug
ports), B next port, Y timestamps on/off, SELECT text / hex dump, X clear the
screen, A follow / pause, D-pad scroll back, START send Enter, R2 send
Ctrl-C (stops an autoboot). Settings in `serial.cfg`; `dtr_rts=off` there
for boards that reset when a port opens.

## Running from the PC's USB port (charger trick)

With the OTG cable to the PC, plug the DC charger in and pull it out again:
the console then keeps taking part of its power from the PC (the red
charger LED stays on, and the PMIC shows the input as "LIMITING"). With the
minimum input voltage at 4.1 V (gamepad settings menu, `min_input_mv=4100`
in `gamepad.cfg`) and the screen dimmed to about 10 %, the battery no longer
drains and even charges a little. Don't use 4.0 V: it ends that state. The
gamepad, USB network and USB display entries all keep the setting applied;
`net.cfg` and `display.cfg` can set their own `min_input_mv` (0 = the
gamepad's). Software alone cannot start this state; the cables do.

## Files on the BOOT partition

Created by the entries on first start, with comments; edit them on a PC.

| File | Entry |
|---|---|
| `gamepad.cfg` | Gamepad for PC (mostly through its settings menu) |
| `net.cfg` | USB network |
| `display.cfg` | USB display |
| `serial.cfg` | Serial logger |
| `captures/r36s-NNN.pcap` | USB network captures |
| `logs/serial-NNN.log` | serial logger logs |
| `logs/display-NNN.log` | USB display debug logs (`log=off` in `display.cfg`) |
| `screenshots/` | test screen screenshots |

## What has been tested

On the console: boot menu, mainline and dArkOS starting from it, Xbox 360
controller (Windows joy.cpl and XInput), generic gamepad, mouse, USB sound
card (speaker and headphones), serial shell (RNDIS and ECM), serial logger
(CH341 adapter, ESP32 board on a USB-C to USB-C cable), the charger trick at
4.1 V; mouse and sound card on both USB-C to USB-C and USB-C to USB-A
cables. The USB display draws correctly on the console; the GNOME crash
above is open.

In an emulator (QEMU with Linux's own drivers on the PC side): gamepad 81
checks, USB network 66, serial logger 32, USB display 25 (against the real
`gud` driver), boot menu 48 (U-Boot sandbox, including every row of the single-entry template).
