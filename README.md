# multiboot-r36s-clone

A boot menu for the R36S clone that puts mainline Linux 7.3.7 and a set of USB
tools next to (d)ArkOS4Clone: an Xbox 360 / USB gamepad, mouse, USB drive and
USB sound card for a PC, a USB network adapter with tcpdump and a serial shell,
a USB monitor for Linux PCs and a USB serial logger.

> [!CAUTION]
> STILL IN STAGING AND MEANT AS AN IDEA. ONLY VERIFIED ON THE R36S CLONE TYPE 2,
> PANEL 1, WITHOUT AMPLIFIER.

## Install

1. Set the card up for (d)ArkOS4Clone the normal way and let it finish its first boot.
2. Download the zip from the [latest release](https://github.com/shvmm/multiboot-r36s-clone/releases/latest)
   (or take the [`boot`](boot) folder), unzip it and copy all its files to the
   card's BOOT partition, replacing `boot.ini`.
3. Put the card back in the console and switch it on.

The menu counts down 4 s to the default entry; any key stops it.
UP/DOWN (or VOL+/VOL-) to move, A (or POWER) to start.

| Entry | What it does |
|---|---|
| Mainline Linux (test) | Linux 7.3.7 with a hardware test screen |
| Gamepad for PC | Xbox 360 or generic gamepad, mouse, USB drive or USB sound card on the OTG port; VOL- + FN for settings |
| dArkOS | starts dArkOS as before |
| USB network (tcpdump) | RNDIS/ECM adapter that captures the traffic, plus a BusyBox shell on a USB serial port |
| USB display (Linux) | a 640x480 monitor for a Linux PC (GUD) |
| Serial logger | OTG port as host: shows and saves what a USB serial adapter or board sends |
| Power off | |

Every entry, its buttons and settings: **[docs/GUIDE.md](docs/GUIDE.md)**.
A ready-to-flash card without dArkOS: [`r36s-clone-mainline-sdcard.img.xz`](r36s-clone-mainline-sdcard.img.xz).

## On the console

<table>
<tr>
<td><img width="260" alt="shot-003" src="https://github.com/user-attachments/assets/de4f7fd2-d968-4e35-9a77-77add83e1adf" /></td>
<td><img width="260" alt="shot-002" src="https://github.com/user-attachments/assets/7dee8632-9904-4636-ba96-97109c18a77a" /></td>
<td><img width="260" alt="shot-001" src="https://github.com/user-attachments/assets/658e4239-0fb2-4bdf-a1dd-030d65612144" /></td>
</tr>
</table>

## Screens (from the emulator tests)

<table>
<tr>
<td align="center"><img width="200" src="docs/screens/boot-menu.png" /><br><sub>Boot menu</sub></td>
<td align="center"><img width="200" src="docs/screens/gamepad-xbox.png" /><br><sub>Xbox 360 controller</sub></td>
<td align="center"><img width="200" src="docs/screens/gamepad-menu.png" /><br><sub>Gamepad settings</sub></td>
<td align="center"><img width="200" src="docs/screens/gamepad-mouse.png" /><br><sub>USB mouse</sub></td>
</tr>
<tr>
<td align="center"><img width="200" src="docs/screens/gamepad-sound.png" /><br><sub>USB sound card</sub></td>
<td align="center"><img width="200" src="docs/screens/net.png" /><br><sub>USB network with tcpdump</sub></td>
<td align="center"><img width="200" src="docs/screens/display.png" /><br><sub>USB display status</sub></td>
<td align="center"><img width="200" src="docs/screens/serial.png" /><br><sub>Serial logger</sub></td>
</tr>
</table>

<sub>The emulator has no battery or PMIC, hence the empty power readings.</sub>

## License

[MIT](LICENSE)
