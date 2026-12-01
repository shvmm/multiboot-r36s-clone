#!/usr/bin/env python3.14
"""R36S clone as a small USB monitor for the PC.

Boot the console's "USB network" entry, connect its OTG port to the PC, then:

    py -3.14 -m pip install pillow numpy psutil mss
    py -3.14 r36s_screen.py                 # status dashboard
    py -3.14 r36s_screen.py --mirror        # mirror a monitor (fit to 640x480)
    py -3.14 r36s_screen.py --mirror --monitor 2
    py -3.14 r36s_screen.py --mirror --region 0,0,1280,960

The console's buttons, while the PC's picture is shown on it:
    B           dashboard <-> mirror
    LEFT/RIGHT  dashboard: page (overview, processes); mirror: monitor
    X           mirror: fit the whole monitor <-> 1:1 around the mouse pointer
    A           pause / resume
    FN          (on the console) its own status screen <-> the PC's picture

A whole extra monitor for the console: install a virtual display driver
(e.g. winget install --id=VirtualDrivers.Virtual-Display-Driver -e), give
it a 640x480 resolution (vdd_settings.xml), and mirror that monitor.

Protocol (see net/screen.inc.c): TCP 192.168.7.1:5636; the console says
"R36S screen 1 640x480 rgb565"; the PC sends rectangles ("R36F", x, y, w,
h, bytes, RGB565 pixels); the console sends "K <button> <1|0>" lines.
"""
import argparse
import os
import platform
import queue
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("needs Pillow and numpy:  py -3.14 -m pip install pillow numpy psutil mss")

PORT = 5636
BG, FG, DIM, ACC, WARN, BAD = (14, 18, 26), (225, 230, 238), (120, 130, 150), (80, 180, 255), (255, 190, 60), (255, 90, 80)
GOOD = (90, 210, 120)


# ---- connection --------------------------------------------------------------------


class Console:
    """One connection to the console; send() pictures, keys arrive in .keys."""

    def __init__(self, host, port=PORT, timeout=5):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        hello = b""
        while not hello.endswith(b"\n") and len(hello) < 200:
            c = self.sock.recv(1)
            if not c:
                raise ConnectionError("the console closed the connection")
            hello += c
        parts = hello.decode(errors="replace").split()
        if len(parts) < 5 or parts[:2] != ["R36S", "screen"] or parts[2] != "1":
            raise ConnectionError(f"unexpected greeting: {hello!r}")
        self.w, self.h = (int(v) for v in parts[3].split("x"))
        self.sock.settimeout(None)
        self.keys = queue.Queue()
        self.prev = None  # what the console shows now (RGB565, h x w)
        self.alive = True
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        buf = b""
        try:
            while True:
                d = self.sock.recv(4096)
                if not d:
                    break
                buf += d
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    p = line.decode(errors="replace").split()
                    if len(p) == 3 and p[0] == "K":
                        self.keys.put((p[1], p[2] == "1"))
        except OSError:
            pass
        self.alive = False

    def rect(self, x, y, pix):
        h, w = pix.shape
        self.sock.sendall(struct.pack("<4sHHHHI", b"R36F", x, y, w, h, w * h * 2) + pix.astype("<u2").tobytes())

    def send(self, img):
        """Send what changed since the last picture (img: PIL RGB, console size)."""
        a = np.asarray(img.convert("RGB"), dtype=np.uint16)
        pix = ((a[:, :, 0] >> 3) << 11) | ((a[:, :, 1] >> 2) << 5) | (a[:, :, 2] >> 3)
        if self.prev is None:
            self.rect(0, 0, pix)
            sent = pix.size
        else:
            sent = 0
            band = 16
            changed = [np.any(pix[y:y + band] != self.prev[y:y + band]) for y in range(0, self.h, band)]
            y = 0
            while y < len(changed):  # runs of changed bands, cut to the changed columns
                if not changed[y]:
                    y += 1
                    continue
                y1 = y
                while y1 < len(changed) and changed[y1]:
                    y1 += 1
                r0, r1 = y * band, min(y1 * band, self.h)
                cols = np.nonzero(np.any(pix[r0:r1] != self.prev[r0:r1], axis=0))[0]
                c0, c1 = int(cols[0]), int(cols[-1]) + 1
                self.rect(c0, r0, pix[r0:r1, c0:c1])
                sent += (r1 - r0) * (c1 - c0)
                y = y1
        self.prev = pix
        return sent

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


# ---- drawing helpers ---------------------------------------------------------------


def font(size, bold=False):
    names = (["consolab.ttf", "DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf", "Menlo.ttc"] if bold else
             ["consola.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf", "Menlo.ttc"])
    dirs = [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"), "/usr/share/fonts/truetype/dejavu",
            "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/TTF", "/System/Library/Fonts", ""]
    for n in names:
        for d in dirs:
            try:
                return ImageFont.truetype(os.path.join(d, n) if d else n, size)
            except OSError:
                pass
    return ImageFont.load_default(size)


def human(n, unit="B"):
    for p in ("", "K", "M", "G", "T"):
        if abs(n) < 1000 or p == "T":
            return f"{n:.0f} {p}{unit}" if p == "" else f"{n:.1f} {p}{unit}"
        n /= 1000


def bar(d, x, y, w, h, frac, colour=ACC):
    frac = max(0.0, min(1.0, frac))
    d.rectangle([x, y, x + w, y + h], fill=(32, 38, 52))
    if frac > 0:
        c = BAD if frac > 0.9 else WARN if frac > 0.75 else colour
        d.rectangle([x, y, x + int(w * frac), y + h], fill=c)


def graph(d, x, y, w, h, values, vmax, colour=ACC, label=""):
    d.rectangle([x, y, x + w, y + h], fill=(22, 27, 38), outline=(40, 48, 64))
    if len(values) > 1 and vmax > 0:
        step = w / (len(values) - 1)
        pts = [(x + i * step, y + h - min(1.0, v / vmax) * (h - 2) - 1) for i, v in enumerate(values)]
        d.polygon(pts + [(x + w, y + h), (x, y + h)], fill=tuple(c // 3 for c in colour))
        d.line(pts, fill=colour, width=2)
    if label:
        d.text((x + 4, y + 2), label, font=F_SMALL, fill=DIM)


# ---- dashboard ---------------------------------------------------------------------


class Dashboard:
    PAGES = ("overview", "processes")

    def __init__(self, size):
        import psutil  # only the dashboard needs it

        self.ps = psutil
        self.w, self.h = size
        self.page = 0
        self.hist_cpu, self.hist_rx, self.hist_tx = [], [], []
        self.net0 = psutil.net_io_counters()
        self.disk0 = psutil.disk_io_counters()
        self.t0 = time.monotonic()
        psutil.cpu_percent(percpu=True)
        self.gpu, self.gpu_t = None, 0
        self.procs, self.procs_t = [], 0
        self.rates = (0, 0, 0, 0)

    def key(self, name):
        if name in ("LEFT", "RIGHT"):
            self.page = (self.page + (1 if name == "RIGHT" else -1)) % len(self.PAGES)

    def _gpu(self):  # NVIDIA only, through nvidia-smi, every 2 s
        if time.monotonic() - self.gpu_t < 2:
            return self.gpu
        self.gpu_t = time.monotonic()
        exe = shutil.which("nvidia-smi")
        if not exe:
            return None
        try:
            out = subprocess.run([exe, "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
                                  "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=2,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
            n, u, t, mu, mt = [v.strip() for v in out.splitlines()[0].split(",")]
            self.gpu = (n, float(u), float(t), float(mu), float(mt))
        except (OSError, ValueError, IndexError, subprocess.SubprocessError):
            self.gpu = None
        return self.gpu

    def _sample(self):
        ps = self.ps
        now = time.monotonic()
        dt = max(0.2, now - self.t0)
        n, dk = ps.net_io_counters(), ps.disk_io_counters()
        rx, tx = (n.bytes_recv - self.net0.bytes_recv) / dt, (n.bytes_sent - self.net0.bytes_sent) / dt
        rd = wr = 0
        if dk and self.disk0:
            rd, wr = (dk.read_bytes - self.disk0.read_bytes) / dt, (dk.write_bytes - self.disk0.write_bytes) / dt
        self.net0, self.disk0, self.t0 = n, dk, now
        self.rates = (rx, tx, rd, wr)
        cores = ps.cpu_percent(percpu=True)
        for hist, v in ((self.hist_cpu, sum(cores) / max(1, len(cores))), (self.hist_rx, rx), (self.hist_tx, tx)):
            hist.append(v)
            del hist[:-120]
        return cores

    def render(self):
        cores = self._sample()
        img = Image.new("RGB", (self.w, self.h), BG)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, self.w, 30], fill=(24, 30, 44))
        d.text((10, 5), platform.node(), font=F_BIG, fill=FG)
        d.text((self.w - 10, 5), time.strftime("%H:%M:%S"), font=F_BIG, fill=ACC, anchor="ra")
        up = int(time.time() - self.ps.boot_time())
        d.text((self.w // 2, 9), f"up {up // 86400}d {up % 86400 // 3600}h {up % 3600 // 60}m   "
               f"{self.PAGES[self.page]} {self.page + 1}/{len(self.PAGES)}", font=F_SMALL, fill=DIM, anchor="ma")
        if self.page == 0:
            self._overview(d, cores)
        else:
            self._processes(d)
        d.text((self.w // 2, self.h - 16), "LEFT/RIGHT page   B mirror   A pause", font=F_SMALL, fill=DIM,
               anchor="ma")
        return img

    def _overview(self, d, cores):
        ps, W = self.ps, self.w
        cpu = self.hist_cpu[-1]
        d.text((10, 40), "CPU", font=F_MID, fill=DIM)
        d.text((70, 36), f"{cpu:3.0f}%", font=F_HUGE, fill=FG)
        freq = ps.cpu_freq()
        if freq and freq.current:
            d.text((10, 70), f"{freq.current / 1000:.2f} GHz, {len(cores)} threads", font=F_SMALL, fill=DIM)
        graph(d, 200, 38, W - 210, 60, self.hist_cpu, 100, ACC, "CPU, last 2 min")
        cols = 16 if len(cores) > 16 else max(1, len(cores))
        rows = (len(cores) + cols - 1) // cols
        cw = (W - 20) // cols
        for i, c in enumerate(cores[:64]):
            r, k = divmod(i, cols)
            bar(d, 10 + k * cw, 106 + r * 12, cw - 4, 8, c / 100)
        y = 112 + rows * 12
        vm = ps.virtual_memory()
        d.text((10, y), "RAM", font=F_MID, fill=DIM)
        d.text((70, y), f"{human(vm.used)} of {human(vm.total)}", font=F_MID, fill=FG)
        bar(d, 330, y + 4, W - 340, 14, vm.percent / 100, GOOD)
        y += 28
        gpu = self._gpu()
        if gpu:
            n, u, t, mu, mt = gpu
            d.text((10, y), "GPU", font=F_MID, fill=DIM)
            d.text((70, y), f"{u:3.0f}%  {t:.0f} C  {mu / 1024:.1f}/{mt / 1024:.0f} GB", font=F_MID, fill=FG)
            bar(d, 330, y + 4, W - 340, 14, u / 100, (200, 120, 255))
            y += 28
        temps = []
        try:
            for name, entries in (getattr(ps, "sensors_temperatures", lambda: {})() or {}).items():
                for e in entries[:1]:
                    temps.append(f"{(e.label or name)[:10]} {e.current:.0f}C")
        except (OSError, AttributeError):
            pass
        if temps:
            d.text((10, y), "Temp", font=F_MID, fill=DIM)
            d.text((70, y), "   ".join(temps[:4]), font=F_SMALL, fill=FG)
            y += 24
        rx, tx, rd, wr = self.rates
        d.text((10, y), "Net", font=F_MID, fill=DIM)
        d.text((70, y), f"down {human(rx, 'B/s')}   up {human(tx, 'B/s')}", font=F_MID, fill=FG)
        y += 24
        top = max(max(self.hist_rx), max(self.hist_tx), 1e3)
        graph(d, 10, y, (W - 30) // 2, 56, self.hist_rx, top, GOOD, "download")
        graph(d, 20 + (W - 30) // 2, y, (W - 30) // 2, 56, self.hist_tx, top, WARN, "upload")
        y += 64
        d.text((10, y), "Disk", font=F_MID, fill=DIM)
        d.text((70, y), f"read {human(rd, 'B/s')}   write {human(wr, 'B/s')}", font=F_MID, fill=FG)
        y += 24
        for p in ps.disk_partitions(all=False):
            if y > self.h - 70:
                break
            try:
                u = ps.disk_usage(p.mountpoint)
            except (OSError, PermissionError):
                continue
            d.text((10, y), p.mountpoint[:12], font=F_SMALL, fill=FG)
            d.text((120, y), f"{human(u.free)} free of {human(u.total)}", font=F_SMALL, fill=DIM)
            bar(d, 330, y + 3, W - 340, 10, u.percent / 100, GOOD)
            y += 18
        bat = ps.sensors_battery() if hasattr(ps, "sensors_battery") else None
        if bat:
            d.text((10, self.h - 40), f"Battery {bat.percent:.0f}% {'charging' if bat.power_plugged else ''}",
                   font=F_SMALL, fill=FG)

    def _processes(self, d):
        ps = self.ps
        if time.monotonic() - self.procs_t > 2:
            self.procs_t = time.monotonic()
            rows = []
            for p in ps.process_iter(["name", "memory_info"]):
                if p.pid == 0:  # Windows' "System Idle Process"
                    continue
                try:
                    rows.append((p.cpu_percent(None), p.info["memory_info"].rss if p.info["memory_info"] else 0,
                                 p.info["name"] or "?", p.pid))
                except (ps.NoSuchProcess, ps.AccessDenied):
                    pass
            rows.sort(reverse=True)
            self.procs = rows
        ncpu = ps.cpu_count() or 1
        d.text((10, 40), "process", font=F_MID, fill=DIM)
        d.text((380, 40), "CPU", font=F_MID, fill=DIM)
        d.text((520, 40), "memory", font=F_MID, fill=DIM)
        y = 66
        for cpu, rss, name, pid in self.procs[:19]:
            d.text((10, y), f"{name[:28]}", font=F_SMALL, fill=FG)
            d.text((300, y), f"{pid}", font=F_SMALL, fill=DIM)
            d.text((380, y), f"{cpu / ncpu:5.1f}%", font=F_SMALL, fill=FG)
            bar(d, 440, y + 4, 60, 8, cpu / ncpu / 100)
            d.text((520, y), human(rss), font=F_SMALL, fill=FG)
            y += 19


# ---- mirror ------------------------------------------------------------------------


def cursor_pos():
    if platform.system() == "Windows":
        import ctypes
        import ctypes.wintypes

        p = ctypes.wintypes.POINT()
        if ctypes.windll.user32.GetCursorPos(ctypes.byref(p)):
            return p.x, p.y
    return None


class Mirror:
    def __init__(self, size, monitor, region):
        import mss  # only the mirror needs it

        self.sct = (getattr(mss, "MSS", None) or mss.mss)()
        if platform.system() == "Windows":  # real pixels, not scaled ones
            try:
                import ctypes

                ctypes.windll.shcore.SetProcessDpiAwareness(2)
            except (OSError, AttributeError):
                pass
        self.w, self.h = size
        self.monitor = monitor
        self.region = region
        self.zoom = False

    def key(self, name):
        n = len(self.sct.monitors) - 1
        if name in ("LEFT", "RIGHT") and not self.region and n > 0:
            self.monitor = (self.monitor - 1 + (1 if name == "RIGHT" else -1)) % n + 1
        elif name == "X":
            self.zoom = not self.zoom

    def area(self):
        if self.region:
            x, y, w, h = self.region
            return {"left": x, "top": y, "width": w, "height": h}
        mons = self.sct.monitors
        return mons[self.monitor if 0 < self.monitor < len(mons) else 1]

    def render(self):
        a = dict(self.area())
        cur = cursor_pos()
        if self.zoom:  # 1:1 around the pointer, inside the chosen area
            cx, cy = cur if cur else (a["left"] + a["width"] // 2, a["top"] + a["height"] // 2)
            w, h = min(self.w, a["width"]), min(self.h, a["height"])
            left = min(max(cx - w // 2, a["left"]), a["left"] + a["width"] - w)
            top = min(max(cy - h // 2, a["top"]), a["top"] + a["height"] - h)
            a = {"left": left, "top": top, "width": w, "height": h}
        shot = self.sct.grab(a)
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        scale = min(self.w / shot.size[0], self.h / shot.size[1])
        if abs(scale - 1) > 1e-3:
            img = img.resize((max(1, round(shot.size[0] * scale)), max(1, round(shot.size[1] * scale))),
                             Image.Resampling.BILINEAR, reducing_gap=2.0)
        out = Image.new("RGB", (self.w, self.h), (0, 0, 0))
        ox, oy = (self.w - img.size[0]) // 2, (self.h - img.size[1]) // 2
        out.paste(img, (ox, oy))
        if cur and a["left"] <= cur[0] < a["left"] + a["width"] and a["top"] <= cur[1] < a["top"] + a["height"]:
            x, y = ox + (cur[0] - a["left"]) * scale, oy + (cur[1] - a["top"]) * scale
            arrow = [(x, y), (x, y + 16), (x + 4, y + 12), (x + 7, y + 19), (x + 10, y + 18), (x + 7, y + 11),
                     (x + 12, y + 11)]
            ImageDraw.Draw(out).polygon(arrow, fill=(255, 255, 255), outline=(0, 0, 0))
        return out


class Pattern:  # --test: colour bars, a moving box and a counter, no extra libraries
    def __init__(self, size):
        self.w, self.h = size
        self.n = 0

    def key(self, name):
        pass

    def render(self):
        img = Image.new("RGB", (self.w, self.h), (0, 0, 0))
        d = ImageDraw.Draw(img)
        cols = [(255, 255, 255), (255, 255, 0), (0, 255, 255), (0, 255, 0), (255, 0, 255), (255, 0, 0), (0, 0, 255)]
        for i, c in enumerate(cols):
            d.rectangle([i * self.w // 7, 0, (i + 1) * self.w // 7, self.h // 2], fill=c)
        x = (self.n * 8) % (self.w - 60)
        d.rectangle([x, self.h // 2 + 40, x + 60, self.h // 2 + 100], fill=(255, 128, 0))
        d.text((10, self.h - 40), f"frame {self.n}", font=F_MID, fill=FG)
        self.n += 1
        return img


# ---- main --------------------------------------------------------------------------


def main():
    global F_SMALL, F_MID, F_BIG, F_HUGE
    ap = argparse.ArgumentParser(description="R36S clone as a small USB monitor (boot its USB network entry)")
    ap.add_argument("--host", default="192.168.7.1", help="the console's address (default 192.168.7.1)")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--mirror", action="store_true", help="start mirroring a monitor instead of the dashboard")
    ap.add_argument("--monitor", type=int, default=1, help="monitor to mirror, 1 = the first (default)")
    ap.add_argument("--region", help="mirror this area instead: x,y,width,height")
    ap.add_argument("--fps", type=float, default=20, help="mirror frames per second (default 20)")
    ap.add_argument("--test", action="store_true", help="send a test pattern")
    ap.add_argument("--once", action="store_true", help="send one picture and exit")
    args = ap.parse_args()
    if sys.version_info < (3, 14):
        print(f"note: written for Python 3.14 (this is {platform.python_version()}); use py -3.14", file=sys.stderr)
    region = tuple(int(v) for v in args.region.split(",")) if args.region else None
    F_SMALL, F_MID, F_BIG, F_HUGE = font(13), font(16), font(18, True), font(26, True)

    while True:
        try:
            con = Console(args.host, args.port)
        except OSError as e:
            print(f"waiting for the console at {args.host}:{args.port} ({e})", flush=True)
            time.sleep(2)
            continue
        size = (con.w, con.h)
        print(f"connected: {con.w}x{con.h}", flush=True)
        views = {}

        def view(name):
            if name not in views:
                views[name] = (Pattern(size) if name == "test" else Dashboard(size) if name == "dash"
                               else Mirror(size, args.monitor, region))
            return views[name]

        mode = "test" if args.test else "mirror" if args.mirror else "dash"
        paused = False
        try:
            while con.alive:
                t0 = time.monotonic()
                while True:
                    try:
                        name, down = con.keys.get_nowait()
                    except queue.Empty:
                        break
                    if not down:
                        continue
                    if name == "B" and not args.test:
                        mode = "mirror" if mode == "dash" else "dash"
                        con.prev = None
                    elif name == "A":
                        paused = not paused
                    else:
                        view(mode).key(name)
                if not paused:
                    try:
                        img = view(mode).render()
                    except ImportError as e:
                        print(f"{e}: py -3.14 -m pip install pillow numpy psutil mss", file=sys.stderr)
                        return 1
                    con.send(img)
                if args.once:
                    con.close()
                    return 0
                period = 1.0 if mode == "dash" else 1.0 / max(1.0, args.fps)
                time.sleep(max(0.0, period - (time.monotonic() - t0)))
        except OSError as e:
            print(f"connection lost ({e})", flush=True)
        con.close()
        time.sleep(1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
