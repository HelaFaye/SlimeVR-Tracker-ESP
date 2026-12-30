#!/usr/bin/env python3
"""How many sensors one tracker carries on I2SPI: N ICM-45686s (the same part on every
channel) behind nodes of 16 channels, 240 to a chain (scale.py lays them out). For each
image, built for its N:

- the firmware finds and configures all N (its own log), no panic, no reset;
- the server hears every one of them as working, and gets rotations from every one;
- each IMU's FIFO was read, and no two chip selects were ever asserted together;
- what it costs: free heap after setup (the firmware logs it), rotation packets per
  sensor per second of the run, and each IMU's FIFO backlog at the end (a full FIFO
  drops frames: the host isn't visiting it often enough).

QEMU's CPU is not an ESP32-S3's speed, so rates here are only relative; the SPI and I2C
transfers themselves are timed at the configured clocks.

    check_scale.py IMAGES WORKDIR N [N ...]       (IMAGES/scale-<N>/flash.bin)
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_i2spi as base  # noqa: E402  (its stand-in server, check(), and boards' boot)
from check_i2spi import Server, check, boot, FATAL  # noqa: E402
import scale  # noqa: E402

SENSOR_OK = 1
RUN_SECONDS = int(os.environ.get("SCALE_SECONDS", "30"))
# SCALE_ICOUNT=2: virtual time follows instructions (4 ns each, ~250 MIPS, about an
# S3's speed) instead of the host's clock, so rates in virtual time mean something
ICOUNT = os.environ.get("SCALE_ICOUNT")
# sleep=off: idle virtual time doesn't follow the host's clock either (qemu_esp32's
# AGENTS.md); the 2026-12-01 runs in docs/I2SPI.md used sleep=on
ICOUNT_SLEEP = os.environ.get("SCALE_ICOUNT_SLEEP", "off")


def virtual_seconds(node):
    """imu0 turns about Z at 1 degree a second of virtual time: its angle is the clock."""
    import math
    w = qom(node, "imu0", "attitude-w") / 1e6
    return math.degrees(2 * math.acos(max(-1.0, min(1.0, w))))


def qom(node, dev, prop):
    return node.qmp("qom-get", path="/machine/peripheral/" + dev, property=prop)


def run(n, images, work, server):
    flash = os.path.join(images, "scale-%d" % n, "flash.bin")
    print("%d sensors" % n)
    if not check("its image was built", os.path.exists(flash), flash):
        return None
    server.reset()
    extra = scale.qemu(n) + (["-icount", "shift=%s,sleep=%s" % (ICOUNT, ICOUNT_SLEEP)] if ICOUNT else [])
    node = boot("esp32s3-supermini", flash, work, name="scale-%d" % n, wifi=True, extra=extra)
    result = {"n": n}
    try:
        configured = node.wait_for(r"(\d+) sensor\(s\) configured", 600)
        got = int(configured.group(1)) if configured else None
        check("the firmware configures all %d (it says %s)" % (n, got), got == n)
        end = time.time() + 180
        while server.peer is None and time.time() < end and node.proc.poll() is None:
            time.sleep(0.5)
        check("it joins Wi-Fi and finds the server", server.peer is not None)
        start = dict(server.rotations)
        v0 = virtual_seconds(node)
        time.sleep(RUN_SECONDS)
        dt = virtual_seconds(node) - v0              # virtual seconds (imu0's clock)
        result["virtual_s"] = dt
        rot = {s: server.rotations.get(s, 0) - start.get(s, 0) for s in range(n)}
        ok = [s for s in range(n) if server.state.get(s) == SENSOR_OK]
        streaming = [s for s in range(n) if rot[s] > 0]
        check("the server hears all %d working (%d do)" % (n, len(ok)), len(ok) == n)
        check("all %d stream rotations (%d do)" % (n, len(streaming)), len(streaming) == n)
        unread = [i for i in range(n) if qom(node, "imu%d" % i, "frames-read") == 0]
        # Frames left waiting: an IMU's FIFO holds 409 (8 KB); full means frames dropped
        backlog = [qom(node, "imu%d" % i, "fifo-frames") for i in range(n)]
        result.update(backlog_max=max(backlog), backlog_full=sum(b >= 400 for b in backlog))
        check("every IMU's FIFO was read (%d weren't)" % len(unread), not unread)
        chains = ["chain-" + c[0] for c in scale.CHAINS[:(n - 1) // scale.PER_CHAIN + 1]]
        fights = sum(qom(node, c, "fights") for c in chains)
        fights += sum(qom(node, "imu%d" % i, "fights") for i in range(n))
        check("never two chip selects at once", fights == 0, fights)
        log = node.log()
        heap = re.findall(r"Free heap after sensors: (\d+) internal \(largest block \d+\), (\d+) PSRAM", log)
        m = FATAL.search(log)
        check("no panic, no reset", m is None, m and m.group(0))
        # The server takes bundles, as SlimeVR's does
        check("it sends bundles (%d)" % server.bundles, server.bundles > 0)
        # WiFiUDP drops what passes its buffer, so an oversized bundle arrives cut short
        check("no bundle cut short (%d of %d)" % (server.truncated, server.bundles), server.truncated == 0)
        with open(node.log_path, errors="replace") as f:      # UART0, where the core logs
            result["send_failures"] = f.read().count("could not send data")
        total = sum(rot.values())
        result.update(configured=got, working=len(ok), streaming=len(streaming),
                      per_sensor_hz=total / n / dt if n else 0, total_hz=total / dt,
                      heap="%s internal, %s PSRAM" % heap[-1] if heap else "?")
        print("     over %(virtual_s).1f virtual s: %(working)d working, %(total_hz).0f rotation packets/s in all, "
              "%(per_sensor_hz).2f per sensor; FIFO backlog up to %(backlog_max)d frames "
              "(%(backlog_full)d full); %(send_failures)d failed UDP sends; free heap %(heap)s" % result)
    finally:
        node.stop()
    return result


def main():
    images, work = sys.argv[1], sys.argv[2]
    sizes = [int(a) for a in sys.argv[3:]]
    os.makedirs(work, exist_ok=True)
    server = Server()
    server.start()
    results = []
    try:
        for n in sizes:
            results.append(run(n, images, work, server))
    finally:
        server.running = False
    print("\n  N    configured  working  streaming  packets/s/sensor  FIFO full  free heap")
    for r in results:
        if r:
            print("  %-4d %-11s %-8s %-10s %-17.2f %-10s %s" % (
                r["n"], r.get("configured"), r.get("working"), r.get("streaming"),
                r.get("per_sensor_hz", 0), r.get("backlog_full"), r.get("heap")))
    print("%s: %d failure(s)" % ("PASS" if not base.fails else "FAIL", base.fails))
    return 1 if base.fails else 0


if __name__ == "__main__":
    sys.exit(main())
