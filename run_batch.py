import os
import subprocess
import shutil
import sqlite3
import csv
import glob

# ── Configuration ──────────────────────────────────────────────────────────────
OS_CLI_PATH  = r"C:\openstudioapplication-1.8.0\bin\openstudio.exe"
SEED_MODEL   = "seed_model.osm"
WEATHER_FILE = "Adama-hour.epw"
ORIENTATIONS = [0, 90, 180, 270, 45]
OUTPUT_CSV   = "simulation_results.csv"
CLIMATE_CITY = "Adama"
BASE_MODEL   = "Small"

def find_sql(run_dir):
    """Search multiple possible locations for eplusout.sql"""
    candidates = [
        # Standard OSW output location
        os.path.join(run_dir, "run", "eplusout.sql"),
        # Sometimes written here
        os.path.join(run_dir, "eplusout.sql"),
    ]
    # Check local candidates first
    for path in candidates:
        if os.path.exists(path):
            return path

    # Search in AppData/Local/Temp for osmodel-* folders
    temp_dir = os.environ.get("LOCALAPPDATA", "") + r"\Temp"
    pattern  = os.path.join(temp_dir, "osmodel-*", "resources", "run", "eplusout.sql")
    matches  = sorted(glob.glob(pattern), key=os.path.getmtime, reverse=True)
    if matches:
        print(f"    Found SQL in temp: {matches[0]}")
        return matches[0]

    return None

def extract_eui(sql_path):
    """Extract EUI in kWh/m² from eplusout.sql"""
    conn   = sqlite3.connect(sql_path)
    cursor = conn.cursor()

    # Method 1: direct MJ/m² column → convert to kWh/m²
    cursor.execute("""
        SELECT Value FROM TabularDataWithStrings
        WHERE ReportName      = 'AnnualBuildingUtilityPerformanceSummary'
          AND ReportForString = 'Entire Facility'
          AND TableName       = 'Site and Source Energy'
          AND RowName         = 'Total Site Energy'
          AND ColumnName      = 'Energy Per Conditioned Building Area'
          AND Units           = 'MJ/m2'
    """)
    row = cursor.fetchone()
    if row:
        val = float(row[0].strip())
        if val > 0:
            conn.close()
            return round(val / 3.6, 2)   # MJ/m² → kWh/m²

    # Method 2: total GJ ÷ area
    cursor.execute("""
        SELECT Value FROM TabularDataWithStrings
        WHERE ReportName      = 'AnnualBuildingUtilityPerformanceSummary'
          AND ReportForString = 'Entire Facility'
          AND TableName       = 'Site and Source Energy'
          AND RowName         = 'Total Site Energy'
          AND ColumnName      = 'Total Energy'
          AND Units           = 'GJ'
    """)
    energy_row = cursor.fetchone()

    cursor.execute("""
        SELECT Value FROM TabularDataWithStrings
        WHERE TableName  = 'Building Area'
          AND RowName    = 'Net Conditioned Building Area'
          AND ColumnName = 'Area'
    """)
    area_row = cursor.fetchone()

    conn.close()

    if energy_row and area_row:
        gj    = float(energy_row[0].strip())
        area  = float(area_row[0].strip())
        if gj > 0 and area > 0:
            return round((gj * 277.778) / area, 2)

    return None   # truly zero or missing

results = []

for angle in ORIENTATIONS:
    print(f"\n--- Processing Orientation: {angle}° ---")
    run_dir = f"run_{angle}"
    os.makedirs(run_dir, exist_ok=True)

    shutil.copy(SEED_MODEL,   os.path.join(run_dir, "in.osm"))
    shutil.copy(WEATHER_FILE, os.path.join(run_dir, "weather.epw"))

    # Ruby rotation
    ruby_script = f"""
require 'openstudio'
vt    = OpenStudio::OSVersion::VersionTranslator.new
model = vt.loadModel(OpenStudio::Path.new('in.osm')).get
building = model.getBuilding
building.setNorthAxis({angle})
model.save(OpenStudio::Path.new('in.osm'), true)
puts "Rotation to {angle} deg saved."
"""
    with open(os.path.join(run_dir, "rotate_model.rb"), "w") as f:
        f.write(ruby_script)

    rot = subprocess.run(
        f'"{OS_CLI_PATH}" execute_ruby_script rotate_model.rb',
        cwd=run_dir, shell=True, capture_output=True, text=True
    )
    if rot.returncode != 0:
        print(f"  ❌ Rotation failed:\n{rot.stderr}")
        results.append({"id": f"sim_{angle}", "orientation_deg": angle,
                        "annual_eui_kWh_m2": "ERROR", "climate_city": CLIMATE_CITY,
                        "base_model": BASE_MODEL})
        continue
    print(f"  ✅ Rotation OK — {rot.stdout.strip()}")

    # OSW
    with open(os.path.join(run_dir, "workflow.osw"), "w") as f:
        f.write('{\n  "seed_file": "in.osm",\n  "weather_file": "weather.epw"\n}')

    # Run simulation
    print(f"  Running simulation...")
    subprocess.run(
        f'"{OS_CLI_PATH}" run --workflow workflow.osw',
        cwd=run_dir, shell=True, capture_output=True, text=True
    )

    # ✅ Find SQL wherever OpenStudio wrote it
    sql_path = find_sql(run_dir)

    if not sql_path:
        print(f"  ❌ SQL not found anywhere — simulation may have failed.")
        results.append({"id": f"sim_{angle}", "orientation_deg": angle,
                        "annual_eui_kWh_m2": "ERROR", "climate_city": CLIMATE_CITY,
                        "base_model": BASE_MODEL})
        continue

    # Extract EUI
    try:
        eui = extract_eui(sql_path)
        if eui is None:
            print(f"  ⚠️  Simulation ran but EUI = 0 — model may have no loads/HVAC")
            eui = 0.0
        else:
            print(f"  ✅ EUI = {eui} kWh/m²")
    except Exception as e:
        print(f"  ❌ SQL read error: {e}")
        eui = "ERROR"

    results.append({
        "id":                f"sim_{angle}",
        "orientation_deg":   angle,
        "annual_eui_kWh_m2": eui,
        "climate_city":      CLIMATE_CITY,
        "base_model":        BASE_MODEL,
    })

# Write CSV
with open(OUTPUT_CSV, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["id","orientation_deg","annual_eui_kWh_m2","climate_city","base_model"])
    writer.writeheader()
    writer.writerows(results)

print(f"\n✅ Done! Results saved to {OUTPUT_CSV}")