# Creating a PowerPoint presentation with visuals from the scheduler outputs.
# This will read files and generate charts and a PPTX.
# The generated file will be saved to /outputs/presentation.pptx.

from pathlib import Path
import os
import pandas as pd
import matplotlib.pyplot as plt
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

BASE_DIR = Path(__file__).parent  # HHS Folder
OUT_DIR = BASE_DIR / "outputs"
PNG_DIR = OUT_DIR

# Create the folder for outputs if dont exists
os.makedirs(OUT_DIR, exist_ok=True)

PPT_PATH = OUT_DIR / "presentation.pptx"
PNG_COST = PNG_DIR / "costs_by_staff.png"
PNG_LOAD = PNG_DIR / "load_by_staff.png"


# Load data (try multiple filenames)
def load_if_exists(name):
    p = OUT_DIR / name
    return pd.read_csv(p) if p.exists() else None

opt_costs = load_if_exists("optimized_costs.csv")
base_costs = load_if_exists("baseline_costs.csv")
opt_assign = load_if_exists("optimized_assignments.csv")
summary = None
summary_path = OUT_DIR / "summary.json"
if summary_path.exists():
    import json
    summary = json.load(open(summary_path))

# Fallback: if files missing, create small dummies
if opt_costs is None and base_costs is None:
    # create small dummy frames
    staff_names = ["Ana","João","Maria","Pedro","Sofia","Paulo"]
    opt_costs = pd.DataFrame({
        "staff_id":[1,2,3,4,5,6],
        "staff_name":staff_names,
        "cost":[100,80,90,70,60,50],
        "hours":[6,5,6,4,3,2]
    })
    base_costs = opt_costs.copy()
if opt_assign is None:
    opt_assign = pd.DataFrame(columns=["room_number","assigned_staff_id","assigned_staff_name","estimated_minutes","effective_minutes"])

# Chart 1: costs by staff (optimized vs baseline if available)
plt.figure(figsize=(8,4))
if base_costs is not None:
    merged = pd.merge(base_costs[['staff_name','cost']], opt_costs[['staff_name','cost']], on='staff_name', suffixes=('_base','_opt'))
    x = range(len(merged))
    plt.bar([i-0.2 for i in x], merged['cost_base'], width=0.4)
    plt.bar([i+0.2 for i in x], merged['cost_opt'], width=0.4)
    plt.xticks(x, merged['staff_name'], rotation=45, ha='right')
    plt.title("Cost per staff: baseline vs optimized")
    plt.tight_layout()
else:
    plt.bar(opt_costs['staff_name'], opt_costs['cost'])
    plt.title("Cost per staff (optimized)")
    plt.tight_layout()
plt.savefig(PNG_COST)
plt.close()

# Chart 2: load (hours) by staff (optimized)
plt.figure(figsize=(8,4))
if 'hours' in opt_costs.columns:
    plt.bar(opt_costs['staff_name'], opt_costs['hours'])
    plt.title("Estimated hours per staff (optimized)")
    plt.tight_layout()
else:
    # try compute from loads if available
    plt.bar(opt_costs['staff_name'], opt_costs['cost'])
    plt.title("Estimated load per staff (proxy)")
    plt.tight_layout()
plt.savefig(PNG_LOAD)
plt.close()

# Create PPTX
prs = Presentation()
# Title slide
title_slide_layout = prs.slide_layouts[0]
slide = prs.slides.add_slide(title_slide_layout)
title = slide.shapes.title
subtitle = slide.placeholders[1]
title.text = "Room Cleaning Scheduler — Demo"
subtitle.text = "Auto-generated presentation\nPrepared for interview demo"

# Summary slide
bullet_slide_layout = prs.slide_layouts[1]
slide = prs.slides.add_slide(bullet_slide_layout)
title = slide.shapes.title
title.text = "Summary"
body = slide.shapes.placeholders[1].text_frame
body.text = f"Rooms file: {summary.get('rooms_file') if summary else 'N/A'}"
p = body.add_paragraph()
p.text = f"Staff file: {summary.get('staff_file') if summary else 'N/A'}"
p.level = 1
p = body.add_paragraph()
p.text = f"Number of rooms: {summary.get('n_rooms') if summary else len(opt_assign)}"
p.level = 1
p = body.add_paragraph()
p.text = f"Number of staff: {summary.get('n_staff') if summary else len(opt_costs)}"
p.level = 1
p = body.add_paragraph()
p.text = f"Baseline cost: €{summary.get('total_baseline_cost') if summary else 'N/A'}"
p.level = 1
p = body.add_paragraph()
p.text = f"Optimized cost: €{summary.get('total_optimized_cost') if summary else 'N/A'}"
p.level = 1
p = body.add_paragraph()
p.text = f"Estimated savings: €{summary.get('savings_estimated') if summary else 'N/A'}"
p.level = 1

# Add cost chart slide
slide = prs.slides.add_slide(prs.slide_layouts[5])
title = slide.shapes.title
title.text = "Cost comparison"
left = Inches(0.5)
top = Inches(1.5)
pic = slide.shapes.add_picture(str(PNG_COST), left, top, width=Inches(9))

# Add load chart slide
slide = prs.slides.add_slide(prs.slide_layouts[5])
title = slide.shapes.title
title.text = "Workload (hours) per staff"
left = Inches(0.5)
top = Inches(1.5)
pic = slide.shapes.add_picture(str(PNG_LOAD), left, top, width=Inches(9))

# Add assignments table slide (top 10)
slide = prs.slides.add_slide(prs.slide_layouts[5])
title = slide.shapes.title
title.text = "Top assignments (optimized)"
rows = min(11, len(opt_assign)+1)  # +1 for header
cols = 5
left = Inches(0.5)
top = Inches(1.5)
width = Inches(9)
height = Inches(4.5)
table = slide.shapes.add_table(rows, cols, left, top, width, height).table
# headers
headers = ['room_number','assigned_staff_id','assigned_staff_name','estimated_minutes','effective_minutes']
for j,h in enumerate(headers):
    table.cell(0,j).text = h
# fill rows
for i, (_, r) in enumerate(opt_assign.head(10).iterrows(), start=1):
    table.cell(i,0).text = str(r.get('room_number',''))
    table.cell(i,1).text = str(r.get('assigned_staff_id',''))
    table.cell(i,2).text = str(r.get('assigned_staff_name',''))
    table.cell(i,3).text = str(r.get('estimated_minutes',''))
    table.cell(i,4).text = str(r.get('effective_minutes',''))

prs.save(PPT_PATH)

print("Presentation created at", PPT_PATH)
print("PNG files created:", PNG_COST, PNG_LOAD)