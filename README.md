# Server Chassis Design — Thermal

A 1U rack server chassis with an air shroud, designed and analysed during a summer
internship at **Zoho Corporation** (May–July 2023). This repository is a **case study**:
the engineering narrative, the measured data, and the analysis that reproduces the
results — see [Scope](#scope).

| | |
| --- | --- |
| **Year** | 2023 |
| **Host** | Zoho Corporation, Chennai |
| **Author** | Laeba Sayed |
| **Duration** | May 2023 – July 2023 |

## Contents

- [The problem](#the-problem)
- [Reference hardware](#reference-hardware)
- [Thermal budget](#thermal-budget)
- [Fan selection](#fan-selection)
- [Air shroud design](#air-shroud-design)
- [Design and simulation results](#design-and-simulation-results)
- [Structural analysis](#structural-analysis)
- [What did not work](#what-did-not-work)
- [Data and analysis in this repo](#data-and-analysis-in-this-repo)
- [Scope](#scope)

## The problem

A 1U rack chassis packs a motherboard, one 3.5" hard drive, four DDR4 slots, three PCIe
slots and a processor into a 1.75" tall envelope. That leaves very little vertical room
for airflow, and the fans available at that size are a hard constraint on the whole
design. The task had four parts:

1. Design the 1U chassis as sheet metal.
2. Check the static deflection of the 1.5 mm sheet under load.
3. Run a conjugate heat transfer study to keep the processor's case temperature under its
   limit.
4. Improve cooling by adding an air shroud that directs air over the heat-generating
   parts, and compare configurations.

## Reference hardware

The design was built around commercially available references, all public:

| Item | Part |
| --- | --- |
| Chassis reference | Supermicro SuperChassis **SC504-203B**, 1U |
| Motherboard | A2SDV-16C-TLN5F |
| Initial fan | **FFB0412SHN** — 24 CFM, 267.7 Pa |
| Final fan | **DC0402812W2B** — 31 CFM, 750 Pa |

The processor first chosen was Intel Atom C3a58 (31 W TDP). The thermal study needed
die-level information that was not available for that part, so it moved to an **Intel
Xeon Silver 4110 at 85 W TDP** — a harsher case than the original, which made the cooling
work harder but the study fully specified.

## Thermal budget

Airflow requirement follows directly from the heat load and the temperature rise the
chassis can tolerate:

```
Q = P / (rho * cp * dT)
```

With `P = 85 W`, `dT = 10 C`, `rho = 1.13 kg/m3` and `cp = 1005 J/kg·K`:

```
Q = 85 / (1.13 * 1005 * 10) = 0.00748 m3/s = 15.9 CFM
```

The design point for fan selection was **35 CFM** — roughly double the bare requirement,
which is normal practice to leave margin for duct losses and component derating.

## Fan selection

The 24 CFM fans were rejected on the fan curve. At the flow a 1U chassis needs, their
operating point landed **above** the curve, meaning the fan cannot deliver that flow
against the system's static pressure. That is a physical impossibility, not a marginal
call.

Switching to the DC0402812W2B (31 CFM, 750 Pa) and using **four fans in parallel** puts
the operating point inside the curve with usable pressure margin. In parallel, flows add
while static pressure is shared, which is what makes four small fans able to meet a total
flow no single 1U-height fan can.

![Fan curve and operating point](results/fan_operating_point.png)

The plot shows the chosen fan's curve, the parallel combinations for 1, 2 and 4 fans, and
the resulting operating point at the required total flow.

## Air shroud design

Three shroud geometries were built and simulated with conjugate heat transfer, with
inlet-at-fan and pressure-outlet boundaries. Case temperatures, under a 77 C limit:

| Run | Configuration | Case temperature | Outcome |
| --- | --- | --- | --- |
| 2 | No shroud, 4 × 31 CFM fans | 37.78 C | baseline |
| 3 | Shroud design 1 — partitions between heat zones | 37.39 C | poor: no air reached the hard disk (38.39 C) |
| 4 | Shroud design 2 — reduced height, inclinations, venturi, divergence at the fan near the disk | **34.54 C** | best: air directed through every heat-sink fin, disk at 36.64 C |
| — | Shroud design 3 | — | geometry faulty, air bypassed the heat sink |

Design 1 failed for a specific and instructive reason: partitioning the heat zones gave
each region air but left the hard disk outside any flow path. Design 2 fixed it by
lowering the shroud where air was only passing through, adding inclinations to turn the
flow, and creating a divergence near the fan inlet closest to the disk so air was
deflected towards it. That change bought **3.2 C** on the case temperature and 1.75 C on
the disk.

The lesson worth carrying: a shroud is not about covering components, it is about
removing paths where air can pass without doing work.

## Design and simulation results

The figures follow the order of the work itself.

### 1 — The chassis

![1U chassis design view](results/design/1_chassis_design.png)

### 2 — Baseline: no shroud, 4 external fans

Velocity field, the configuration every shroud was measured against:

![Baseline airflow with no shroud](results/design/2_baseline_no_shroud.gif)

### 3 — Shroud design 1

Partitions between the heat zones. Each region got air, but the hard disk sat outside
every flow path, so it was starved.

![Air shroud design 1](results/design/3_shroud_design_1.gif)

### 4 — Shroud design 2 (best)

Reduced height where air was only passing through, inclinations to turn the flow, and a
divergence at the fan inlet nearest the disk. Case temperature **34.54 C**, disk 36.64 C.

![Air shroud design 2](results/design/4_shroud_design_2.gif)

### 5 — Internal fans, no shroud

The momentum-source variant, which suffered from faulty heat-sink meshing:

![Internal fans without a shroud](results/design/5_internal_fans_no_shroud.gif)

### 6 — Case temperature

![Case temperature without a shroud](results/design/6_case_temperature.png)

## Structural analysis

Static displacement of the 1.5 mm sheet chassis under fixed supports and point loads
totalling 24.29 N:

| Configuration | Tool | Displacement |
| --- | --- | --- |
| Plain 1U chassis | Fusion 360 | 0.13 mm |
| With bends and embossing | Fusion 360 | 0.078 mm |
| With bends and embossing | SimScale (cross-check) | 0.085 mm |
| Final shroud design, under thermal load | SimScale | 0.082 mm |

Bending and embossing the sheet metal nearly halved the deflection — 0.13 mm to 0.078 mm —
for no extra material. The two independent tools agreeing to within 0.007 mm is the useful
part here: it says the model and the boundary conditions were set up correctly.

### 7 — Displacement, plain sheet

![Static displacement without embossing](results/design/7_displacement_plain.gif)

### 8 — Displacement with bends and embossing

![Static displacement with bends and embossing](results/design/8_displacement_embossed.gif)

## What did not work

Two runs were abandoned as faulty setups, and they are recorded because the failure modes
are the transferable part:

- **Runs 5 and 7 — external flow with an external domain.** Adding an external domain for
  natural convection meant the imposed boundary conditions were effectively ignored, and
  the case temperature came out at 82.4 C, above ambient-to-limit sanity. Symptom of a
  setup error, not a hot chassis.
- **Run 6 — internal fans modelled as a momentum source.** A cylindrical primitive with a
  fan momentum source gave 38.41 C but with faulty meshing on the heat sink, so the airflow
  through its fins was not trustworthy.
- **OpenFOAM attempt.** Meshing a heated duct with a heat sink in Salome, then running
  `chtMultiRegionFoam`: the run failed on OpenFOAM 10 due to changed keywords and data
  types, then on OpenFOAM 7 due to erroneous boundary conditions. A conjugate heat
  transfer run without the heat sink succeeded, which localised the fault to the heat sink
  mesh. Parallel `buoyantSimpleFoam` ran correctly; parallel `chtMultiRegionFoam` did not.

## Data and analysis in this repo

Both data files are measurements, digitised from the manufacturer's curves during the
internship:

| File | Contents |
| --- | --- |
| [`data/fan_curve_dc0402812w2b.csv`](data/fan_curve_dc0402812w2b.csv) | Flow vs static pressure, 10 points, free flow 31.5 CFM, shut-off 747 Pa |
| [`data/transient_pcb_temperature.csv`](data/transient_pcb_temperature.csv) | PCB face temperature, 1000 samples over 1000 s, 67.3 C falling to 37.3 C |

```bash
python3 analysis/thermal_budget.py   # operating point, fan count, thermal margins
python3 analysis/plot_results.py     # regenerates both figures in results/
```

`thermal_budget.py` interpolates the fan curve, evaluates the parallel configurations,
picks the operating point and reports the transient peak and final temperature against the
77 C limit. `results/summary.csv` holds the numbers.

![Transient PCB temperature](results/transient_temperature.png)

The final steady value of 37.3 C sits comfortably under the 77 C limit, and the start-up
peak of 68.5 C is within it.

## Scope

This repository is a **methodology case study**: the engineering narrative, the measured
data, and the analysis that reproduces the results. The CAD models and simulation geometry
are not published here.

## References

Public documents the design worked from:

- Supermicro **SC504-203B** 1U chassis datasheet
- Intel **Xeon Scalable** thermal design guide
- Intel **Xeon D-1700** thermal mechanical specification
- Fan datasheets: **FFB0412SHN**, **DC0402812W2B**, San Ace M0011876B
- **PCM45F** thermal interface material datasheet
- Air shroud design considerations — journal literature on baffles and directed flow
  through channels, which is what the shroud geometry is based on

## License

MIT — see [LICENSE](LICENSE). The code and documentation here are by Laeba Sayed, 2023.
