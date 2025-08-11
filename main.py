#!/usr/bin/env python3
# main.py

import os
import sys
import json
import pandas as pd

OUT_DIR = os.path.join(os.getcwd(), 'outputs')
os.makedirs(OUT_DIR, exist_ok=True)

def find_csv_candidates(search_dirs):
    csvs = []
    for d in search_dirs:
        for root, _, files in os.walk(d):
            for f in files:
                if f.lower().endswith('.csv'):
                    csvs.append(os.path.join(root, f))
    return csvs

def load_csv_guess(path):
    try:
        df = pd.read_csv(path)
    except Exception:
        try:
            df = pd.read_csv(path, encoding='latin1')
        except Exception as e:
            print("Failed to read", path, e)
            return None, None
    cols = [c.lower() for c in df.columns]
    return df, cols

# Normalizers
def normalize_rooms(df):
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    if 'check_out_time' in df.columns:
        df['check_out_time'] = pd.to_datetime(df['check_out_time'], errors='coerce')
    for col in ['room_number','floor','room_seq','estimated_clean_minutes']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    if 'priority' in df.columns:
        df['priority'] = df['priority'].fillna('Normal').astype(str).str.strip().str.upper()
    if 'room_type' in df.columns:
        df['room_type'] = df['room_type'].fillna('').astype(str).str.strip().str.title()
    if 'guest_requests' not in df.columns:
        df['guest_requests'] = ''
    return df

def normalize_staff(df):
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    if 'skills' in df.columns:
        df['skills'] = df['skills'].fillna('').astype(str).str.replace('"','').str.strip()
    else:
        df['skills'] = ''
    if 'andares_cobertos' in df.columns:
        df['andares_cobertos'] = df['andares_cobertos'].fillna('').astype(str).str.replace('"','').str.strip()
    else:
        df['andares_cobertos'] = ''
    for col in ['custo_hora','custo_hora_extra','velocidade_relativa','max_horas_turno']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    if 'permite_horas_extra' in df.columns:
        df['permite_horas_extra'] = df['permite_horas_extra'].astype(str).str.lower().map({'true':True,'false':False,'1':True,'0':False}).fillna(False)
    else:
        df['permite_horas_extra'] = False
    df['name'] = df.get('nome', df.get('name', ''))
    return df

# helpers
def parse_andares(s):
    s = str(s)
    floors = set()
    for part in s.split(','):
        part = part.strip()
        if '-' in part:
            try:
                a,b = part.split('-',1)
                a_i=int(a); b_i=int(b)
                floors.update(range(a_i,b_i+1))
            except:
                continue
        else:
            try:
                floors.add(int(part))
            except:
                continue
    return floors

def normalize_skills(s):
    s = str(s).lower()
    s = s.replace('standart','standard').replace('"','')
    parts = [p.strip() for p in s.split(',') if p.strip()!='']
    return set(parts)

def room_type_to_skill(rt):
    rt_l = str(rt).strip().lower()
    if rt_l in ('single','double','twin'):
        return 'normal'
    if 'suite' in rt_l:
        return 'vip'
    return rt_l if rt_l else 'normal'

def staff_covers_floor_row(s_row, floor):
    floors = s_row.get('floors_set', set())
    if not floors:
        return True
    try:
        return int(floor) in floors
    except:
        return False

def staff_has_skill_for_priority(s_row, priority, needed_skill):
    pr = str(priority).strip().lower()
    skills = s_row.get('skills_set', set())
    if pr == 'vip':
        return 'vip' in skills
    return needed_skill in skills

def effective_minutes(row, staff_row):
    speed = staff_row.get('velocidade_relativa', 1.0)
    try:
        return float(row['estimated_clean_minutes']) / float(speed)
    except:
        return float(row['estimated_clean_minutes'] or 0)

# assignment algorithms
def baseline_assign(rooms_list, staff_df):
    assignments = []
    staff_list = staff_df.to_dict(orient='records')
    idx = 0
    for r in sorted(rooms_list, key=lambda x: (x.get('check_out_time') if x.get('check_out_time') is not None else pd.Timestamp.max)):
        needed_skill = room_type_to_skill(r.get('room_type',''))
        eligible = []
        for s in staff_list:
            if staff_has_skill_for_priority(s, r.get('priority','Normal'), needed_skill) and staff_covers_floor_row(s, r.get('floor')):
                eligible.append(s)
        if not eligible:
            eligible = [s for s in staff_list if staff_covers_floor_row(s, r.get('floor'))]
        if not eligible:
            chosen = staff_list[idx % len(staff_list)]
            idx += 1
        else:
            chosen = eligible[idx % len(eligible)]
            idx += 1
        assignments.append({'room': r, 'staff': chosen})
    return assignments

def optimized_assign(rooms_list, staff_df):
    assignments = []
    staff_list = staff_df.to_dict(orient='records')
    load = {s['id']: 0.0 for s in staff_list}
    assign_map = {s['id']: [] for s in staff_list}
    rooms_sorted = sorted(rooms_list, key=lambda r: float(r.get('estimated_clean_minutes',0)), reverse=True)
    for r in rooms_sorted:
        needed_skill = room_type_to_skill(r.get('room_type',''))
        eligible = []
        for s in staff_list:
            if staff_has_skill_for_priority(s, r.get('priority','Normal'), needed_skill) and staff_covers_floor_row(s, r.get('floor')):
                eligible.append(s)
        if not eligible:
            eligible = [s for s in staff_list if staff_covers_floor_row(s, r.get('floor'))]
        if not eligible:
            eligible = staff_list
        best = None
        best_new = None
        best_eff = None
        for s in eligible:
            eff = effective_minutes(r, s) or float(r.get('estimated_clean_minutes',0))
            cur = load.get(s['id'], 0.0)
            new = cur + eff
            if best is None or new < best_new:
                best = s
                best_new = new
                best_eff = eff
        assignments.append({'room': r, 'staff': best, 'effective_minutes': best_eff})
        load[best['id']] = load.get(best['id'], 0.0) + (best_eff if best_eff is not None else float(r.get('estimated_clean_minutes',0)))
        assign_map[best['id']].append(r)
    return assignments, load, assign_map

def compute_costs(assign_map, staff_df):
    rows = []
    staff_by_id = {s['id']: s for s in staff_df.to_dict(orient='records')}
    for sid, rooms_assigned in assign_map.items():
        s = staff_by_id[sid]
        total_minutes = 0.0
        for r in rooms_assigned:
            eff = effective_minutes(r, s)
            total_minutes += eff
        hours = total_minutes / 60.0
        max_hours = s.get('max_horas_turno', 8) if s.get('max_horas_turno') is not None else 8
        normal_hours = min(hours, max_hours)
        extra_hours = max(0.0, hours - max_hours)
        cost = normal_hours * (s.get('custo_hora', 0.0) or 0.0)
        if extra_hours > 0:
            if s.get('permite_horas_extra', False):
                cost += extra_hours * (s.get('custo_hora_extra', s.get('custo_hora',0.0)) or 0.0)
            else:
                cost += extra_hours * (s.get('custo_hora', 0.0) or 0.0)
        rows.append({'staff_id': sid, 'staff_name': s.get('name') or s.get('nome'), 'total_minutes': total_minutes,
                     'hours': hours, 'normal_hours': normal_hours, 'extra_hours': extra_hours, 'cost': cost,
                     'permite_extra': s.get('permite_horas_extra', False)})
    return pd.DataFrame(rows)

def main(argv):
    # allow passing explicit file paths or auto-detect in cwd
    rooms_path = argv[1] if len(argv) > 1 else None
    staff_path = argv[2] if len(argv) > 2 else None

    if not rooms_path or not staff_path:
        print("No paths provided — attempting to auto-detect in current directory.")
        candidates = find_csv_candidates([os.getcwd()])
        print("CSV candidates:", candidates)
        rooms_path = rooms_path or next((p for p in candidates if 'room' in os.path.basename(p).lower() or 'distribution' in os.path.basename(p).lower()), None)
        staff_path = staff_path or next((p for p in candidates if any(x in os.path.basename(p).lower() for x in ['employee','staff','staffs','employees'])), None)

    if not rooms_path or not staff_path:
        print("Could not auto-detect rooms or staff CSVs. Please pass paths: python run_scheduler.py rooms.csv employees.csv")
        return

    print("Using rooms:", rooms_path)
    print("Using staff:", staff_path)

    rooms_df = pd.read_csv(rooms_path, parse_dates=['check_out_time']) if 'check_out_time' in pd.read_csv(rooms_path, nrows=0).columns else pd.read_csv(rooms_path)
    staff_df = pd.read_csv(staff_path)

    rooms = normalize_rooms(rooms_df)
    staff = normalize_staff(staff_df)

    # normalize sets
    staff['skills_set'] = staff['skills'].apply(normalize_skills)
    staff['floors_set'] = staff['andares_cobertos'].apply(parse_andares)

    rooms_list = rooms.to_dict(orient='records')
    baseline = baseline_assign(rooms_list, staff)
    optimized, opt_load, opt_assign_map = optimized_assign(rooms_list, staff)

    baseline_map = {}
    for a in baseline:
        sid = a['staff']['id']
        baseline_map.setdefault(sid, []).append(a['room'])

    baseline_costs = compute_costs(baseline_map, staff)
    optimized_costs = compute_costs(opt_assign_map, staff)

    total_baseline = float(baseline_costs['cost'].sum())
    total_opt = float(optimized_costs['cost'].sum())
    savings = total_baseline - total_opt

    # outputs
    baseline_out = []
    for a in baseline:
        baseline_out.append({'room_number': a['room']['room_number'], 'assigned_staff_id': a['staff']['id'],
                             'assigned_staff_name': a['staff'].get('name') or a['staff'].get('nome'),
                             'estimated_minutes': a['room'].get('estimated_clean_minutes')})
    pd.DataFrame(baseline_out).to_csv(os.path.join(OUT_DIR,'baseline_assignments.csv'), index=False)

    opt_out = []
    for a in optimized:
        opt_out.append({'room_number': a['room']['room_number'], 'assigned_staff_id': a['staff']['id'],
                        'assigned_staff_name': a['staff'].get('name') or a['staff'].get('nome'),
                        'estimated_minutes': a['room'].get('estimated_clean_minutes'), 'effective_minutes': a.get('effective_minutes')})
    pd.DataFrame(opt_out).to_csv(os.path.join(OUT_DIR,'optimized_assignments.csv'), index=False)

    baseline_costs.to_csv(os.path.join(OUT_DIR,'baseline_costs.csv'), index=False)
    optimized_costs.to_csv(os.path.join(OUT_DIR,'optimized_costs.csv'), index=False)

    summary = {
        'rooms_file': rooms_path,
        'staff_file': staff_path,
        'n_rooms': len(rooms_list),
        'n_staff': len(staff),
        'total_baseline_cost': total_baseline,
        'total_optimized_cost': total_opt,
        'savings_estimated': savings
    }
    with open(os.path.join(OUT_DIR,'summary.json'),'w') as f:
        json.dump(summary, f, indent=2)

    print("\n--- Summary ---")
    print(json.dumps(summary, indent=2))
    print("\nOutputs written to", OUT_DIR)

if __name__ == '__main__':
    main(sys.argv)
