Linux 7.3.7 and the full boot menu for the R36S clone (type 2, panel 1, no amplifier), next to (d)ArkOS4Clone.

**Install:** copy all the files below (or everything in the `r36s-boot-files-*.zip`) to the BOOT partition of a card that has finished dArkOS's first boot, replacing `boot.ini`. Every entry, its buttons and settings: [docs/GUIDE.md](https://github.com/shvmm/multiboot-r36s-clone/blob/main/docs/GUIDE.md).

**Menu entries:** Mainline Linux (test) · Gamepad for PC (Xbox 360 / generic gamepad, USB mouse, USB drive, USB sound card) · dArkOS · USB network (tcpdump, serial shell, PC screen) · USB display (Linux, GUD) · Serial logger · Power off

**New since the first upload:** one menu for everything (the single-boot `boot.ini.mainline` is gone; `extras/boot.ini.single-entry` in the repo is a template for a card that should start only one entry); Linux 7.3.7 (was 7.3.4); mouse, USB sound card and drive modes; USB network entry with a BusyBox serial shell; USB display entry for Linux PCs; serial logger entry; the charger-trick input voltage is kept in the network and display entries too.

Known issue: GNOME 51 may log out when the USB display is plugged into a running session (see the guide).
