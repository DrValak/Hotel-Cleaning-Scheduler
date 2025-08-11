# Room Cleaning Scheduler (Baseline vs Optimized)

A small demo project to plan and assign hotel room cleaning tasks based on:
- check-out times
- room type (Normal/VIP)
- floors covered by each staff member
- staff skills
- relative speed
- hourly costs and overtime rules

The pipeline generates:
- baseline vs. optimized assignments
- cost calculation per staff member
- comparative charts
- a PowerPoint presentation summarizing the results

---

## Repository contents

- `next_checkout.py` — Main scheduler:
  - reads rooms and staff CSVs,
  - normalizes/cleans data,
  - produces baseline and optimized assignments,
  - computes costs,
  - writes outputs under `outputs/`.
- `rooms_csv_validate.py` — Validator for `rooms.csv` structure and data types.
- `staff_data_validate.py` — Validator for `employees.csv` structure and data types.
- `rooms.csv` — Sample rooms dataset.
- `employees.csv` — Sample staff dataset.
- `params.yaml` — Planned configuration parameters (reference only; not yet consumed by `next_checkout.py`).
- `presentation.py` — Builds charts (PNGs) and a PowerPoint `outputs/presentation.pptx` from scheduler outputs.
- `outputs/` — Auto-created folder for generated artifacts:
  - `baseline_assignments.csv`
  - `optimized_assignments.csv`
  - `baseline_costs.csv`
  - `optimized_costs.csv`
  - `summary.json`
  - `costs_by_staff.png`, `load_by_staff.png`
  - `presentation.pptx`

---

## Requirements

- Python 3.9+ (recommended)
- Dependencies:
  - pandas
  - matplotlib
  - python-pptx

Install dependencies:
```bash
pip install pandas matplotlib python-pptx
```

Optional (virtual environment):
```bash
python -m venv .venv
# Linux/Mac
source .venv/bin/activate
# Windows
.\.venv\Scripts\activate

pip install pandas matplotlib python-pptx
```

---

## Quick start

1) Validate CSVs (optional but recommended)

- Validate rooms:
```bash
python rooms_csv_validate.py
```

- Validate staff:
```bash
python staff_data_validate.py
```

2) Run the scheduler

- With explicit paths:
```bash
python next_checkout.py rooms.csv employees.csv
```

- Auto-detect input files in current directory:
```bash
python next_checkout.py
```

Outputs are written to `./outputs`:
- `baseline_assignments.csv`
- `optimized_assignments.csv`
- `baseline_costs.csv`
- `optimized_costs.csv`
- `summary.json`

3) Generate presentation and charts
```bash
python presentation.py
```

This creates:
- `outputs/costs_by_staff.png`
- `outputs/load_by_staff.png`
- `outputs/presentation.pptx`

---

## Data specification

### rooms.csv (sample provided)
Required columns:
- `room_number` (numeric)
- `floor` (numeric)
- `room_seq` (numeric)
- `room_type` (string)
  - Mapped to required skill: Single/Double/Twin → `normal`; any type containing “suite” → `vip`
- `estimated_clean_minutes` (numeric)
- `check_out_time` (datetime; e.g., `2025-08-09 10:26`)
- `priority` (string; `Normal` or `VIP`)

Notes:
- Baseline assignment sorts rooms by `check_out_time`.
- `priority` is normalized internally (uppercase/trim).

### employees.csv (sample provided)
Required columns:
- `id` (numeric)
- `nome` (string; used as staff name; code also supports `name`)
- `turno_inicio`, `turno_fim` (HH:MM) — validated by `staff_data_validate.py`; current scheduler does not sequence tasks within shifts
- `max_horas_turno` (numeric; e.g., 8)
- `permite_horas_extra` (boolean-like; `true`/`false`/`1`/`0`)
- `custo_hora` (numeric)
- `custo_hora_extra` (numeric)
- `skills` (string; e.g., `"Normal,VIP"`)
- `andares_cobertos` (string; floors covered, e.g., `"1-4"` or `"1-3,5"`)
- `velocidade_relativa` (numeric; 1.0 = baseline speed; >1 faster, <1 slower)

Normalizations in code:
- `skills` are lowercased, quotes removed, and split; minor typos like “standart” → “standard”.
- `andares_cobertos` is parsed into a set of floors, supporting ranges (`2-6`) and lists (`1,3,5`).
- `permite_horas_extra` is mapped to boolean; default is `False` if missing.
- Staff name is taken from `nome` (or `name` if present).

---

## How the scheduler works

1) Data normalization
- Rooms: trims headers, converts `check_out_time` to datetime (when present), casts numerics.
- Staff: cleans `skills`, parses `andares_cobertos` into floor sets, casts numerics and booleans, keeps `velocidade_relativa`.

2) Baseline assignment
- Sort rooms by `check_out_time` (earliest first).
- For each room, find eligible staff by:
  - required skill (from `room_type` and `priority`)
  - floor coverage
- If none match skill, relax to floor-only; if still none, assign round-robin across all staff.

3) Optimized assignment
- Greedy load balancing:
  - Sort rooms by `estimated_clean_minutes` (descending).
  - Assign each room to the eligible staff member that yields the lowest new total load.
  - Effective minutes for a staff member = `estimated_clean_minutes / velocidade_relativa`.

4) Cost computation
- For each staff member:
  - Sum effective minutes to hours.
  - Normal hours = min(hours, `max_horas_turno`) × `custo_hora`.
  - Overtime hours = max(0, hours - `max_horas_turno`):
    - If `permite_horas_extra` is true → use `custo_hora_extra` (fallback to `custo_hora` if missing).
    - Otherwise, charged at `custo_hora`.
- Produces `baseline_costs.csv`, `optimized_costs.csv`, and a `summary.json` with totals and estimated savings.

---

## Outputs

- `baseline_assignments.csv`:
  - columns: `room_number`, `assigned_staff_id`, `assigned_staff_name`, `estimated_minutes`
- `optimized_assignments.csv`:
  - columns: above + `effective_minutes` (minutes adjusted by staff speed)
- `baseline_costs.csv`, `optimized_costs.csv`:
  - columns: `staff_id`, `staff_name`, `total_minutes`, `hours`, `normal_hours`, `extra_hours`, `cost`, `permite_extra`
- `summary.json`:
  - `rooms_file`, `staff_file`, `n_rooms`, `n_staff`, `total_baseline_cost`, `total_optimized_cost`, `savings_estimated`
- Charts and presentation (from `presentation.py`):
  - `costs_by_staff.png` — baseline vs. optimized per-staff cost (if both present)
  - `load_by_staff.png` — estimated hours per staff (optimized)
  - `presentation.pptx` — title, summary, charts, and top assignments table

---

## Configuration and roadmap

`params.yaml` contains planned parameters (setup/inspection buffers, movement times, cost multipliers, shift/pause rules, VIP multipliers, ready-to-check-in targets, performance base). These are not yet consumed by `next_checkout.py`.

Planned improvements:
- Read and apply `params.yaml` to incorporate buffers, travel times, and VIP multipliers.
- Respect shift start/end times, required breaks, and time windows for rooms.
- Sequence tasks feasibly within shifts (routing on same floor, elevator penalties).
- Advanced overtime rules and compliance constraints.
- Make the engine fully configurable without code changes.

---

## Tips and troubleshooting

- Auto-detection rules (when running without arguments):
  - Rooms file: name contains “room” or “distribution”
  - Staff file: name contains “employee”, “staff”, “staffs”, or “employees”
- Encoding: schedulers attempt default UTF-8, then fall back to `latin1` if needed.
- If `check_out_time` is present in the rooms CSV header, it’s parsed as datetime; otherwise treated as plain text.

---

## Limitations

- No intra-shift scheduling or travel-time modeling yet; optimization balances total workload only.
- Overtime cost model is simple (linear) and may not match complex legal/contract rules.
- Some column names are in Portuguese to match sample data (e.g., `andares_cobertos`, `permite_horas_extra`, `velocidade_relativa`).

---

## License

Choose a license and add it as `LICENSE` (e.g., MIT, Apache-2.0).

---

## Maintainer

- @DrValak
