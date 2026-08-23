#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CONVEY live plotter, 8 ADC channels (µV) + IMU, from the reference firmware's CSV stream.

  python plot_serial.py --port COM5            # live (needs pyserial)
  python plot_serial.py --demo                 # SYNTHETIC data, no hardware, for filming/demo only

The demo mode generates a plausible-looking 8-channel signal (1/f + bursts + 50 Hz residue) and a
slow IMU trace purely so the UI can be shown. It is NOT a measurement of anything.
"""
import argparse, collections, sys, time, threading
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

FS = 4000          # firmware default (CONFIG1 0x92)
WIN_S = 4.0        # seconds shown
N = int(FS * WIN_S)

class Source:
    def __init__(self):
        self.buf = [collections.deque(maxlen=N) for _ in range(8)]
        self.imu = collections.deque(maxlen=400)
        self.seq = 0
        self.lock = threading.Lock()
        self.status = ""

class SerialSource(Source):
    def __init__(self, port, baud=921600):
        super().__init__()
        import serial  # pyserial
        self.ser = serial.Serial(port, baud, timeout=0.1)
        threading.Thread(target=self.run, daemon=True).start()
    def run(self):
        while True:
            line = self.ser.readline().decode("ascii", "ignore").strip()
            if not line:
                continue
            if line.startswith("#"):
                self.status = line[1:].strip(); continue
            f = line.split(",")
            if len(f) < 10:
                continue
            try:
                vals = [float(x) for x in f[2:10]]
            except ValueError:
                continue
            with self.lock:
                self.seq = int(f[0])
                for ch in range(8): self.buf[ch].append(vals[ch])
                if len(f) >= 16:
                    self.imu.append([int(x) for x in f[10:16]])

class DemoSource(Source):
    """Synthetic waveforms. Marked SYNTHETIC in the plot title."""
    def __init__(self):
        super().__init__()
        self.t = 0.0
        self.rng = np.random.default_rng(1)
        threading.Thread(target=self.run, daemon=True).start()
    def run(self):
        dt = 1.0 / FS
        pink = np.zeros(8)
        while True:
            n = 200
            t = self.t + np.arange(n) * dt
            with self.lock:
                for ch in range(8):
                    pink[ch] = 0.995 * pink[ch] + 0.6 * self.rng.standard_normal()
                    burst = (np.sin(2 * np.pi * 0.25 * t + ch) > 0.8) * self.rng.standard_normal(n) * 40
                    mains = 3.0 * np.sin(2 * np.pi * 50 * t)
                    sig = 0.7 * self.rng.standard_normal(n) + pink[ch] + burst + mains + 8 * np.sin(2 * np.pi * (1.2 + 0.1 * ch) * t)
                    self.buf[ch].extend(sig.tolist())
                self.seq += n
                if self.seq % 40 == 0:
                    self.imu.append([int(2048 * np.sin(0.8 * t[-1])), int(300 * np.cos(0.5 * t[-1])), 16384, 0, 0, int(50 * np.sin(t[-1]))])
            self.t += n * dt
            time.sleep(n * dt)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port"); ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--demo", action="store_true", help="synthetic data, no hardware")
    a = ap.parse_args()
    if a.demo: src = DemoSource()
    elif a.port: src = SerialSource(a.port, a.baud)
    else: ap.error("--port COMx or --demo")

    plt.style.use("dark_background")
    fig, axes = plt.subplots(9, 1, figsize=(12, 9), sharex=False, gridspec_kw={"height_ratios": [1] * 8 + [1.4]})
    title = "CONVEY, SYNTHETIC DEMO DATA (no hardware)" if a.demo else "CONVEY, live"
    fig.suptitle(title, color="#ff6b6b" if a.demo else "#e8ecf1", fontsize=13, weight="bold")
    lines = []
    tt = np.arange(N) / FS
    for ch in range(8):
        ax = axes[ch]; (ln,) = ax.plot(tt, np.zeros(N), lw=0.6, color=plt.cm.tab10(ch))
        ax.set_ylabel(f"ch{ch+1}\nµV", rotation=0, labelpad=18, fontsize=8); ax.set_xlim(0, WIN_S); ax.set_ylim(-100, 100)
        ax.tick_params(labelsize=7); ax.set_xticklabels([])
        lines.append(ln)
    aximu = axes[8]; imu_lines = [aximu.plot([], [], lw=0.8, label=l)[0] for l in ("ax", "ay", "az")]
    aximu.set_ylabel("IMU accel\n(raw)", rotation=0, labelpad=24, fontsize=8); aximu.legend(loc="upper right", fontsize=7); aximu.tick_params(labelsize=7)
    aximu.set_xlabel("samples (100 Hz)", fontsize=8)
    status = fig.text(0.01, 0.01, "", fontsize=8, color="#7d8a99")

    def update(_):
        with src.lock:
            for ch in range(8):
                d = np.fromiter(src.buf[ch], dtype=float)
                y = np.zeros(N); y[N - len(d):] = d; lines[ch].set_ydata(y)
                if len(d) > 100:
                    r = max(20.0, 1.2 * np.percentile(np.abs(d), 99)); axes[ch].set_ylim(-r, r)
            im = np.array(src.imu) if len(src.imu) else np.zeros((1, 6))
            for i, ln in enumerate(imu_lines): ln.set_data(np.arange(len(im)), im[:, i])
            aximu.set_xlim(0, max(400, len(im))); aximu.set_ylim(im[:, :3].min() - 500, im[:, :3].max() + 500)
            status.set_text(f"seq {src.seq}   {src.status}")
        return lines + imu_lines + [status]

    FuncAnimation(fig, update, interval=50, blit=False, cache_frame_data=False)
    plt.tight_layout(rect=(0, 0.02, 1, 0.96)); plt.show()

if __name__ == "__main__":
    main()
