"""
Plots for the 1U server chassis thermal study.

Reproduces the two figures used in the case study from the measured data in data/.
Written against the 2023 stack (Python 3.11, NumPy 1.24, Matplotlib 3.7).

Run:
    python3 analysis/plot_results.py
"""

import csv
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thermal_budget import (
    M3S_TO_CFM,
    read_fan_curve,
    read_transient,
    fan_curve_at,
    required_cfm,
    DATA,
    RESULTS,
)


def plot_fan_operating_point():
    flows, pressures = read_fan_curve(os.path.join(DATA, "fan_curve_dc0402812w2b.csv"))

    _, cfm_req = required_cfm(85.0, delta_t_c=10.0)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(flows, pressures, "o-", color="#2b6cb0", lw=2, ms=5,
            label="DC0402812W2B fan curve")

    # system curves for 1, 2 and 4 fans in parallel
    for fans, style in ((1, ":"), (2, "--"), (4, "-")):
        f = np.linspace(0.01, flows[-1], 200)
        p = [fan_curve_at(flows, pressures, fi / fans) for fi in f]
        ax.plot(f, p, style, color="#718096", lw=1.6,
                label=f"{fans} fan" + ("s" if fans > 1 else "") + " in parallel")

    # operating point: 4 fans carrying the required total flow
    per_fan = cfm_req / 4
    p_op = fan_curve_at(flows, pressures, per_fan)
    ax.plot([cfm_req], [p_op], "o", color="#c53030", ms=9, zorder=5,
            label=f"operating point ({cfm_req:.1f} CFM total, {p_op:.0f} Pa)")

    ax.axvline(cfm_req, color="#c53030", lw=1, ls="-.", alpha=0.5)
    ax.set_xlabel("Flow rate (CFM)")
    ax.set_ylabel("Static pressure (Pa)")
    ax.set_title("Fan curve and chassis operating point\n"
                 "4 fans in parallel for an 85 W TDP processor, 10 C allowable rise")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper right")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)

    out = os.path.join(RESULTS, "fan_operating_point.png")
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    print("wrote", os.path.relpath(out, os.path.dirname(RESULTS)))


def plot_transient():
    times, temps = read_transient(os.path.join(DATA, "transient_pcb_temperature.csv"))

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(times, temps, color="#2f855a", lw=1.4, label="PCB face temperature")
    ax.axhline(77.0, color="#c53030", ls="--", lw=1.5,
               label="maximum case temperature (77 C)")

    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Temperature (C)")
    ax.set_title("Transient PCB face temperature\n"
                 "cool-down from start-up, 1000 s record")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_xlim(0, max(times))

    out = os.path.join(RESULTS, "transient_temperature.png")
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    print("wrote", os.path.relpath(out, os.path.dirname(RESULTS)))


if __name__ == "__main__":
    os.makedirs(RESULTS, exist_ok=True)
    plot_fan_operating_point()
    plot_transient()
