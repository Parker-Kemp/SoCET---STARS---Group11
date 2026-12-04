"""
benchmark.py

Runs a sweep of square matrix sizes through the accelerator, checks every
answer against NumPy, and saves a CSV plus plots for the presentation.

Two modes:
    python python/benchmark.py                 #ESTIMATE mode, no board needed
    python python/benchmark.py --port COM5     #FPGA mode, real measurements

ESTIMATE mode uses the clock formula measured in simulation
(clocks = tiles_m * max(tiles_n, 2) * tiles_q * AS + 27) and the UART byte
counts, so the plots can be built before the board works. Every row in the
CSV says which mode produced it.

Output (from the repo's top folder):
    results/benchmarks/<date>_run<N>/benchmark.csv
    results/benchmarks/<date>_run<N>/*.png
"""

import argparse
import csv
import datetime
import os
import time
import numpy as np
import serial
import matplotlib
matplotlib.use("Agg") #save plots to files, no window
import matplotlib.pyplot as plt

import uart_driver as ud

DEFAULT_SIZES = [8, 16, 32, 48, 64, 96, 128, 160] #160 is the biggest the 16 bit clock counter covers
REPEATS = 3 #jobs per size; results are averaged
OVERHEAD_CLOCKS = 27 #fill/drain clocks per job, measured in tb_uart_system
PE_COUNT = ud.AS * ud.AS #64 multiply-accumulate units in the array
BITS_PER_BYTE_ON_WIRE = 10 #UART 8N1: start + 8 data + stop

#plot colors (categorical slots 1-3 of the reference palette)
BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"


def make_run_dir():
    """results/benchmarks/<date>_run<N>, same naming as the testbenches."""
    date = datetime.date.today().isoformat()
    run = 1
    while os.path.isdir(f"results/benchmarks/{date}_run{run}"):
        run += 1
    run_dir = f"results/benchmarks/{date}_run{run}"
    os.makedirs(run_dir)
    return run_dir


def time_numpy(A, B):
    """Fastest of 20 tries, in seconds (NumPy times jump around a lot)."""
    best = None
    for _ in range(20):
        start = time.perf_counter()
        A @ B
        elapsed = time.perf_counter() - start
        if best is None or elapsed < best:
            best = elapsed
    return best


def expected_clocks(tiles):
    """Clock formula from simulation. tiles_n = 1 still takes 2 passes (hardware fix)."""
    tiles_m, tiles_n, tiles_q = tiles
    return tiles_m * max(tiles_n, 2) * tiles_q * ud.AS + OVERHEAD_CLOCKS


def run_fpga_job(ser, A, B):
    """Send one job, read C and the clock count. Returns (C, clocks, bytes_sent, bytes_received, seconds)."""
    message, tiles = ud.build_message(A, B)
    c_bytes = tiles[0] * tiles[2] * ud.AS * ud.AS * 4
    start = time.perf_counter()
    ser.write(message)
    raw = ud.read_exactly(ser, c_bytes)
    count_raw = ud.read_exactly(ser, ud.COUNT_BYTES)
    seconds = time.perf_counter() - start
    C = ud.unpack_c(raw, tiles, A.shape[0], B.shape[1])
    clocks = int.from_bytes(count_raw, "little", signed=False)
    return C, clocks, len(message), len(raw) + len(count_raw), seconds


def run_one(size, ser, baud, rng):
    """One job of size x size x size. Returns a dict (one CSV row)."""
    A = rng.integers(-128, 128, size=(size, size))
    B = rng.integers(-128, 128, size=(size, size))
    C_numpy = A @ B
    numpy_s = time_numpy(A, B)

    message, tiles = ud.build_message(A, B)
    predicted = expected_clocks(tiles)
    count_wrapped = predicted > 2**(8 * ud.COUNT_BYTES) - 1

    if ser is None:
        #ESTIMATE mode
        mode = "estimate"
        clocks = predicted
        bytes_sent = len(message)
        bytes_received = tiles[0] * tiles[2] * ud.AS * ud.AS * 4 + ud.COUNT_BYTES
        compute_s = clocks / ud.CLK_FREQ
        transfer_s = (bytes_sent + bytes_received) * BITS_PER_BYTE_ON_WIRE / baud
        round_trip_s = transfer_s + compute_s
        wrong = 0
    else:
        #FPGA mode
        mode = "fpga"
        C_fpga, clocks, bytes_sent, bytes_received, round_trip_s = run_fpga_job(ser, A, B)
        wrong = int(np.count_nonzero(C_fpga != C_numpy))
        if count_wrapped:
            clocks = predicted #counter wrapped, fall back to the formula
            mode = "fpga (clocks estimated, counter wrapped)"
        compute_s = clocks / ud.CLK_FREQ
        transfer_s = round_trip_s - compute_s

    macs = size * size * size #useful multiply-accumulates in A @ B
    return {
        "mode": mode,
        "size": size,
        "tiles_m": tiles[0], "tiles_n": tiles[1], "tiles_q": tiles[2],
        "wrong_values": wrong,
        "clocks": clocks,
        "compute_us": compute_s * 1e6,
        "transfer_ms": transfer_s * 1e3,
        "round_trip_ms": round_trip_s * 1e3,
        "numpy_us": numpy_s * 1e6,
        "bytes_sent": bytes_sent,
        "bytes_received": bytes_received,
        "gmacs_per_s": macs / compute_s / 1e9,
        "utilization_pct": 100 * macs / (clocks * PE_COUNT),
        "speedup_vs_sequential": macs / clocks, #a 1-MAC-per-clock design needs macs clocks
    }


def average_by_size(rows):
    """Average every number column over the repeats of each size."""
    sizes = []
    for row in rows:
        if row["size"] not in sizes:
            sizes.append(row["size"])
    averaged = []
    for size in sizes:
        group = [row for row in rows if row["size"] == size]
        avg = {"size": size, "mode": group[0]["mode"]}
        for key in group[0]:
            if key not in ("size", "mode"):
                total = 0
                for row in group:
                    total += row[key]
                avg[key] = total / len(group)
        averaged.append(avg)
    return averaged


def style_axes(ax, title, ylabel):
    ax.set_title(title, loc="left", color=TEXT, fontsize=13)
    ax.set_xlabel("matrix size N (N x N times N x N)", color=TEXT_2)
    ax.set_ylabel(ylabel, color=TEXT_2)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=TEXT_2)


def label_end(ax, x, y, text, color, below=False):
    """Direct label at the right end of a line (below the point if a reference line is in the way)."""
    if below:
        ax.annotate(text, (x, y), xytext=(0, -16), textcoords="offset points",
                    ha="center", va="center", color=TEXT, fontsize=10)
    else:
        ax.annotate(text, (x, y), xytext=(6, 0), textcoords="offset points",
                    va="center", color=TEXT, fontsize=10)
    ax.plot([x], [y], "o", color=color, markersize=8,
            markeredgecolor="white", markeredgewidth=2)


def make_plots(avg, run_dir, mode_note):
    sizes = [row["size"] for row in avg]

    #1) where the time goes: UART transfer vs FPGA compute vs NumPy on the PC (log scale)
    transfer = [row["transfer_ms"] * 1000 for row in avg] #in us
    compute = [row["compute_us"] for row in avg]
    numpy_t = [row["numpy_us"] for row in avg]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.plot(sizes, transfer, color=BLUE, linewidth=2, marker="o", markersize=8,
            markeredgecolor="white", markeredgewidth=2, label="UART transfer")
    ax.plot(sizes, compute, color=ORANGE, linewidth=2, marker="o", markersize=8,
            markeredgecolor="white", markeredgewidth=2, label="FPGA compute")
    ax.plot(sizes, numpy_t, color=AQUA, linewidth=2, marker="o", markersize=8,
            markeredgecolor="white", markeredgewidth=2, label="NumPy on PC")
    ax.set_yscale("log")
    style_axes(ax, f"Time per job ({mode_note})", "time (microseconds, log scale)")
    label_end(ax, sizes[-1], transfer[-1], "UART transfer", BLUE)
    label_end(ax, sizes[-1], compute[-1], "FPGA compute", ORANGE)
    label_end(ax, sizes[-1], numpy_t[-1], "NumPy on PC", AQUA)
    ax.legend(frameon=False, loc="upper left")
    ax.set_xlim(0, sizes[-1] * 1.25)
    fig.tight_layout()
    fig.savefig(os.path.join(run_dir, "time_breakdown.png"), dpi=150)
    plt.close(fig)

    #2) throughput of the array vs its peak (64 MACs per clock at 50 MHz = 3.2 GMAC/s)
    gmacs = [row["gmacs_per_s"] for row in avg]
    peak = PE_COUNT * ud.CLK_FREQ / 1e9
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.axhline(peak, color=TEXT_2, linewidth=1, linestyle="--")
    ax.annotate(f"peak {peak:.1f} GMAC/s", (sizes[0], peak), xytext=(0, 6),
                textcoords="offset points", color=TEXT_2, fontsize=10)
    ax.plot(sizes, gmacs, color=BLUE, linewidth=2, marker="o", markersize=8,
            markeredgecolor="white", markeredgewidth=2)
    label_end(ax, sizes[-1], gmacs[-1], f"{gmacs[-1]:.2f}", BLUE, below=True)
    style_axes(ax, f"FPGA compute throughput ({mode_note})", "GMAC/s")
    ax.set_ylim(0, peak * 1.15)
    ax.set_xlim(0, sizes[-1] * 1.15)
    fig.tight_layout()
    fig.savefig(os.path.join(run_dir, "throughput.png"), dpi=150)
    plt.close(fig)

    #3) speedup over a sequential multiplier (1 MAC per clock, same 50 MHz clock)
    speedup = [row["speedup_vs_sequential"] for row in avg]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.axhline(PE_COUNT, color=TEXT_2, linewidth=1, linestyle="--")
    ax.annotate(f"ideal {PE_COUNT}x (one MAC per PE per clock)", (sizes[0], PE_COUNT),
                xytext=(0, 6), textcoords="offset points", color=TEXT_2, fontsize=10)
    ax.plot(sizes, speedup, color=BLUE, linewidth=2, marker="o", markersize=8,
            markeredgecolor="white", markeredgewidth=2)
    label_end(ax, sizes[-1], speedup[-1], f"{speedup[-1]:.1f}x", BLUE, below=True)
    style_axes(ax, f"Speedup vs sequential multiplier ({mode_note})", "speedup (x)")
    ax.set_ylim(0, PE_COUNT * 1.15)
    ax.set_xlim(0, sizes[-1] * 1.15)
    fig.tight_layout()
    fig.savefig(os.path.join(run_dir, "speedup.png"), dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", help="FPGA serial port, e.g. COM5 (leave out for ESTIMATE mode)")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--sizes", type=int, nargs="+", default=DEFAULT_SIZES)
    parser.add_argument("--repeats", type=int, default=REPEATS)
    args = parser.parse_args()

    for size in args.sizes:
        if size < 1 or size > ud.MAX:
            parser.error(f"sizes must be between 1 and {ud.MAX}")

    ser = None
    if args.port:
        ser = serial.Serial(args.port, args.baud, timeout=2.0)
        ser.reset_input_buffer()
    mode_note = "measured on FPGA" if ser is not None else "estimated, no board"

    rng = np.random.default_rng(0)
    rows = []
    for size in args.sizes:
        for rep in range(args.repeats):
            row = run_one(size, ser, args.baud, rng)
            rows.append(row)
            print(f"N={size:3d} run {rep + 1}: wrong {row['wrong_values']}, "
                  f"clocks {row['clocks']}, round trip {row['round_trip_ms']:.1f} ms")
    if ser is not None:
        ser.close()

    run_dir = make_run_dir()
    with open(os.path.join(run_dir, "benchmark.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    avg = average_by_size(rows)
    make_plots(avg, run_dir, mode_note)

    #summary table
    print()
    print(f"{'N':>4} {'clocks':>8} {'compute us':>11} {'transfer ms':>12} {'numpy us':>9} "
          f"{'GMAC/s':>7} {'util %':>7} {'speedup':>8} {'wrong':>6}")
    for row in avg:
        print(f"{row['size']:>4} {row['clocks']:>8.0f} {row['compute_us']:>11.1f} "
              f"{row['transfer_ms']:>12.1f} {row['numpy_us']:>9.1f} {row['gmacs_per_s']:>7.2f} "
              f"{row['utilization_pct']:>7.1f} {row['speedup_vs_sequential']:>8.1f} "
              f"{row['wrong_values']:>6.0f}")
    total_wrong = sum(row["wrong_values"] for row in rows)
    print(f"\nmode: {mode_note}, total wrong values: {total_wrong}")
    print(f"saved CSV and plots to {run_dir}")


if __name__ == "__main__":
    main()
