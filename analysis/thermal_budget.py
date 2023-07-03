"""
Fan selection and thermal budget for a 1U server chassis.

Both inputs are measured data digitised from the manufacturer's fan curves:

    data/fan_curve_dc0402812w2b.csv   flow (m3/s) vs static pressure (Pa)
    data/transient_pcb_temperature.csv  transient PCB face temperature (K)

Run:
    python3 analysis/thermal_budget.py
"""

import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
RESULTS = os.path.join(ROOT, "results")

# M3/s -> CFM. 1 m3/s = 2118.88 CFM.
M3S_TO_CFM = 2118.88

# Design targets, from the thermal design guide's criterion:
# the processor's maximum case temperature must stay under this.
MAX_CASE_TEMPERATURE_C = 77.0

# Fan model chosen for the parallel bank.
FAN_MODEL = "DC0402812W2B"


def read_fan_curve(path):
    """Return (flow_cfm, pressure_pa) lists for the fan curve."""
    flows, pressures = [], []
    with open(path) as f:
        for row in csv.DictReader(f):
            flows.append(float(row["flow_m3_per_s"]) * M3S_TO_CFM)
            pressures.append(float(row["static_pressure_pa"]))
    return flows, pressures


def read_transient(path):
    """Return (time_s, temperature_c) lists for the PCB face trace."""
    times, temps = [], []
    with open(path) as f:
        for row in csv.DictReader(f):
            times.append(float(row["time_s"]))
            temps.append(float(row["pcb_face_temperature_k"]) - 273.15)
    return times, temps


def fan_curve_at(curve_flows, curve_pressures, flow_cfm):
    """Interpolate the static pressure a single fan can deliver at a given flow."""
    if flow_cfm <= curve_flows[0]:
        return curve_pressures[0]
    if flow_cfm >= curve_flows[-1]:
        return 0.0
    for i in range(1, len(curve_flows)):
        if flow_cfm <= curve_flows[i]:
            f0, f1 = curve_flows[i - 1], curve_flows[i]
            p0, p1 = curve_pressures[i - 1], curve_pressures[i]
            frac = (flow_cfm - f0) / (f1 - f0)
            return p0 + frac * (p1 - p0)
    return 0.0


def system_curve(curve_flows, curve_pressures, fans, cfm_required):
    """
    Operating point of `fans` identical fans in parallel.

    In parallel, flows add and the static pressure is common, so for a target
    total flow each fan carries cfm_required / fans. The point is only valid if
    that per-fan flow sits inside the fan's own curve.
    """
    per_fan = cfm_required / fans
    available = fan_curve_at(curve_flows, curve_pressures, per_fan)
    free_flow = curve_flows[-1]
    valid = per_fan <= free_flow
    return {
        "fans": fans,
        "per_fan_cfm": per_fan,
        "available_pressure_pa": available,
        "free_flow_cfm": free_flow,
        "valid": valid,
    }


def required_cfm(heat_load_w, delta_t_c, air_density=1.13, cp=1005.0):
    """
    Volumetric airflow needed to carry `heat_load_w` with a `delta_t_c` rise.

        Q = P / (rho * cp * dT)

    Returns m3/s and CFM.
    """
    m3s = heat_load_w / (air_density * cp * delta_t_c)
    return m3s, m3s * M3S_TO_CFM


def main():
    flows, pressures = read_fan_curve(os.path.join(DATA, "fan_curve_dc0402812w2b.csv"))
    times, temps = read_transient(os.path.join(DATA, "transient_pcb_temperature.csv"))

    print(f"Fan: {FAN_MODEL}")
    print(f"  curve: {len(flows)} points, "
          f"free flow {flows[-1]:.2f} CFM, shut-off {pressures[0]:.1f} Pa")
    print()

    # Thermal budget: 85 W TDP processor, allow a 10 C rise across the chassis.
    tdp_w = 85.0
    m3s, cfm = required_cfm(tdp_w, delta_t_c=10.0)
    print(f"Thermal budget ({tdp_w:.0f} W TDP, 10 C allowable rise):")
    print(f"  required flow: {m3s:.5f} m3/s = {cfm:.2f} CFM")
    print()

    print("Parallel fan banks:")
    best = None
    for fans in (1, 2, 4):
        point = system_curve(flows, pressures, fans, cfm)
        mark = "valid" if point["valid"] else "INVALID (above fan curve)"
        print(f"  {fans} fan(s): {point['per_fan_cfm']:6.2f} CFM each, "
              f"{point['available_pressure_pa']:7.1f} Pa available  -> {mark}")
        if point["valid"]:
            best = point
    print()

    if best:
        print(f"Selected: {best['fans']} fans in parallel, "
              f"{best['available_pressure_pa']:.1f} Pa of static pressure margin at the "
              f"operating point.")
    print()

    start_c = temps[0]
    peak_c = max(temps)
    steady_c = sum(temps[-50:]) / 50.0
    print(f"Transient PCB face temperature ({len(times)} samples, "
          f"{times[-1] - times[0]:.0f} s):")
    print(f"  start    {start_c:6.2f} C")
    print(f"  peak     {peak_c:6.2f} C")
    print(f"  final    {steady_c:6.2f} C averaged over the last 50 s")
    status = "within" if steady_c < MAX_CASE_TEMPERATURE_C else "ABOVE"
    print(f"  limit    {MAX_CASE_TEMPERATURE_C:.0f} C -> {status} the limit")
    print()

    os.makedirs(RESULTS, exist_ok=True)
    out = os.path.join(RESULTS, "summary.csv")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["quantity", "value", "unit"])
        w.writerow(["fan_model", FAN_MODEL, ""])
        w.writerow(["fan_free_flow", round(flows[-1], 2), "CFM"])
        w.writerow(["fan_shutoff_pressure", round(pressures[0], 1), "Pa"])
        w.writerow(["tdp", tdp_w, "W"])
        w.writerow(["required_flow", round(cfm, 2), "CFM"])
        w.writerow(["selected_fans_in_parallel", best["fans"] if best else "", ""])
        w.writerow(["operating_pressure", round(best["available_pressure_pa"], 1) if best else "", "Pa"])
        w.writerow(["transient_peak", round(peak_c, 2), "C"])
        w.writerow(["transient_final", round(steady_c, 2), "C"])
        w.writerow(["max_case_temperature", MAX_CASE_TEMPERATURE_C, "C"])
    print("wrote", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
