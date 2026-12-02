"""
mlp_infer.py

Runs the trained MLP (from mlp_train.py) in INT8, the way the FPGA does it,
and compares accuracy against the original float model.

Without --port the INT8 matrix multiplies run in NumPy (no board needed).
With --port they run on the FPGA, and the script checks the FPGA gives
exactly the same answers as NumPy.

Run from the repo's top folder (VS Code terminal):
    python python/mlp_infer.py                 #NumPy only
    python python/mlp_infer.py --port COM5     #on the FPGA

How INT8 works here (each real number = integer * scale):
    pixels: already integers 0..16, real value = pixel / 16    -> scale 1/16
    weights: W_int = round(W / scale_w), scale_w = max|W| / 127
    layer 1 on FPGA: acc = X_int @ W1_int                     (INT32 result)
    back on PC: h = acc * scale_x * scale_w1 + b1, then ReLU
    requantize: h_int = round(h / scale_h), scale_h = max h (training set) / 127
    layer 2 on FPGA: acc = h_int @ W2_int
    back on PC: scores = acc * scale_h * scale_w2 + b2, prediction = highest score
"""

import argparse
import time
import numpy as np
import serial

import uart_driver as ud
from mlp_train import load_data, WEIGHTS_FILE

BATCH = ud.MAX #A can have at most 256 rows, so send at most 256 images per job
SCALE_X = 1.0 / 16.0 #pixel value p means p/16 in the float model


def quantize_weights(W):
    """Float weights -> INT8 integers and the scale to get back to float."""
    scale = np.max(np.abs(W)) / 127.0
    W_int = np.round(W / scale).astype(np.int64)
    W_int = np.clip(W_int, -128, 127)
    return W_int, scale


def fpga_matmul(ser, A, B):
    """One job on the FPGA: returns (C, clock count). Same steps as uart_driver.main()."""
    m = A.shape[0]
    q = B.shape[1]
    message, tiles = ud.build_message(A, B)
    c_bytes = tiles[0] * tiles[2] * ud.AS * ud.AS * 4
    ser.write(message)
    raw = ud.read_exactly(ser, c_bytes)
    count_raw = ud.read_exactly(ser, ud.COUNT_BYTES)
    C = ud.unpack_c(raw, tiles, m, q)
    clocks = int.from_bytes(count_raw, "little", signed=False)
    return C, clocks


def int8_matmul(A, B, ser, stats):
    """A @ B with INT8 inputs. Splits A into batches of at most 256 rows.
    Uses the FPGA if ser is given, otherwise NumPy. Adds clock counts to stats."""
    results = []
    for start in range(0, A.shape[0], BATCH):
        A_batch = A[start:start + BATCH]
        expected = A_batch @ B #NumPy answer (exact, integers)
        if ser is None:
            results.append(expected)
        else:
            C, clocks = fpga_matmul(ser, A_batch, B)
            stats["clocks"] += clocks
            stats["jobs"] += 1
            stats["mismatches"] += int(np.count_nonzero(C != expected))
            results.append(C)
    return np.vstack(results)


def float_predict(x_pixels, p):
    """The original float model (reference)."""
    x = x_pixels / 16.0
    h = np.maximum(x @ p["W1"] + p["b1"], 0) #ReLU
    scores = h @ p["W2"] + p["b2"]
    return np.argmax(scores, axis=1)


def int8_predict(x_pixels, q, ser, stats):
    """INT8 model: matrix multiplies in INT8 (FPGA or NumPy), the rest on the PC."""
    #layer 1
    acc1 = int8_matmul(x_pixels, q["W1_int"], ser, stats)
    h = acc1 * SCALE_X * q["scale_w1"] + q["b1"]
    h = np.maximum(h, 0) #ReLU (no bias or ReLU in hardware, so it's done here)
    h_int = np.clip(np.round(h / q["scale_h"]), 0, 127).astype(np.int64)
    #layer 2
    acc2 = int8_matmul(h_int, q["W2_int"], ser, stats)
    scores = acc2 * q["scale_h"] * q["scale_w2"] + q["b2"]
    return np.argmax(scores, axis=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", help="FPGA serial port, e.g. COM5 (leave out to use NumPy)")
    parser.add_argument("--baud", type=int, default=115200)
    args = parser.parse_args()

    x_train, x_test, y_train, y_test = load_data()
    p = np.load(WEIGHTS_FILE) #float weights from mlp_train.py

    #Quantize weights to INT8
    q = {"b1": p["b1"], "b2": p["b2"]}
    q["W1_int"], q["scale_w1"] = quantize_weights(p["W1"])
    q["W2_int"], q["scale_w2"] = quantize_weights(p["W2"])

    #Pick scale_h from the biggest hidden value on the TRAINING set (calibration)
    acc1 = x_train @ q["W1_int"]
    h_train = np.maximum(acc1 * SCALE_X * q["scale_w1"] + q["b1"], 0)
    q["scale_h"] = np.max(h_train) / 127.0

    #Float reference accuracy
    float_pred = float_predict(x_test, p)
    float_acc = np.mean(float_pred == y_test)

    #INT8 accuracy (NumPy or FPGA)
    ser = None
    if args.port:
        ser = serial.Serial(args.port, args.baud, timeout=2.0)
        ser.reset_input_buffer()
    stats = {"clocks": 0, "jobs": 0, "mismatches": 0}

    start = time.perf_counter()
    int8_pred = int8_predict(x_test, q, ser, stats)
    total_time = time.perf_counter() - start
    if ser is not None:
        ser.close()
    int8_acc = np.mean(int8_pred == y_test)

    #Results
    backend = f"FPGA on {args.port}" if ser is not None else "NumPy"
    print(f"test images: {len(y_test)}")
    print(f"float accuracy: {float_acc * 100:.1f}%")
    print(f"INT8 accuracy:  {int8_acc * 100:.1f}%  ({backend})")
    print(f"predictions that changed float -> INT8: {int(np.sum(float_pred != int8_pred))}")
    if ser is not None:
        print(f"FPGA jobs: {stats['jobs']}, total compute clocks: {stats['clocks']} "
              f"({stats['clocks'] / ud.CLK_FREQ * 1e6:.1f} us at 50 MHz)")
        print(f"FPGA vs NumPy wrong values: {stats['mismatches']} (should be 0)")
        print(f"total time including UART: {total_time:.2f} s")


if __name__ == "__main__":
    main()
