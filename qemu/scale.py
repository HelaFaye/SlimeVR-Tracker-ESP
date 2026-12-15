#!/usr/bin/env python3
"""Board values for N ICM-45686s on I2SPI chains, for the scale scenarios: nodes of 16
channels (external-gate nodes), 15 to a chain (240 sensors); past that, a second chain
at 0x14 with its own strobe, on the same I2C pins. The same part on every channel.

    scale.py N            -> the board values (JSON), for SLIMEVR_OVERRIDE_DEFAULTS
    scale.py N --qemu     -> the matching QEMU devices, one per line (for check_scale.py)
"""
import json
import sys

PER_CHAIN = 15 * 16
CHAINS = [("a", 0x13, "10"), ("b", 0x14, "6")]       # name, address, strobe pin


def layout(n):
    """(sensor index, chain name, node, channel) for each of n sensors."""
    out = []
    for i in range(n):
        c, k = divmod(i, PER_CHAIN)
        out.append((i, CHAINS[c][0], k // 16 + 1, k % 16))
    return out


def board(n):
    chains = {name: {"scl": "9", "sda": "8", "strobe": strobe, "baseAddress": addr}
              for name, addr, strobe in CHAINS[:(n - 1) // PER_CHAIN + 1]}
    return {
        "SPI": {"sck": "12", "miso": "13", "mosi": "11", "clock": 4000000,
                "bitOrder": "MSBFIRST", "mode": "SPI_MODE3"},
        "REMOTE_CS": chains,
        "SENSORS": [{"protocol": "SPI", "imu": "IMU_ICM45686", "rotation": "DEG_270",
                     "cs": {"type": "attiny", "node": node, "channel": ch, "chain": chain}}
                    for _, chain, node, ch in layout(n)],
        "BATTERY": {"type": "BAT_EXTERNAL", "r1": 10, "r2": 40.2, "shieldR": 0, "pin": "A2"},
        "LED": {"LED_PIN": "LED_BUILTIN", "LED_INVERTED": True},
    }


def qemu(n):
    """-device arguments: the IMUs (imu0..), each chain with its nodes and links, and each
    chain's strobe pin wired to it."""
    args = []
    for i in range(n):
        args += ["-device", "icm45686-spi,bus=spi2,cs=%d,id=imu%d,gyro-z=%d" % (i, i, 1000 * (i % 50 + 1))]
    lay = layout(n)
    for name, addr, strobe in CHAINS:
        mine = [x for x in lay if x[1] == name]
        if not mine:
            continue
        nodes = sorted({node for _, _, node, _ in mine})
        links = ":".join("0x%02x=imu%d" % (node << 4 | ch, i) for i, _, node, ch in mine)
        args += ["-device", "i2spi-chain,bus=i2c0,address=%#x,id=chain-%s,nodes=%s,links=%s"
                 % (addr, name, "/".join("%d:16" % n_ for n_ in nodes), links)]
        args += ["-device", "esp32s3.pin-link,pin=%s,dev=chain-%s,line=strobe,pull=up" % (strobe, name)]
    return args


if __name__ == "__main__":
    n = int(sys.argv[1])
    if not 1 <= n <= 255:
        sys.exit("N: 1..255 (one byte of sensor id)")
    if "--qemu" in sys.argv:
        print("\n".join(qemu(n)))
    else:
        json.dump(board(n), sys.stdout, indent=1)
        print()
