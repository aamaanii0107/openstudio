import os
import subprocess
import shutil
import sqlite3
import csv

# ── Configuration ──────────────────────────────────────────────────────────────
OS_CLI_PATH  = r"C:\openstudioapplication-1.8.0\bin\openstudio.exe"
SEED_MODEL   = "seed_model.osm"
WEATHER_FILE = "Adama-hour.epw"
ORIENTATIONS = [0, 90, 180, 270, 45]
OUTPUT_CSV   = "simulation_results.csv"
CLIMATE_CITY = "Adama"
BASE_MODEL   = "Small"

results = []

for angle in ORIENTATIONS:
    print(f"\n--- Processing Orientation: {angle}° ---")
    run_dir = f"run_{angle}"
    os.makedirs(run_dir, exist_ok=True)

    # 1. Copy seed files
    shutil.copy(SEED_MODEL,   os.path.join(run_dir, "in.osm"))
    shutil.copy(WEATHER_FILE, os.path.join(run_dir, "weather.epw"))

    # 2. Ruby rotation script
    ruby_script = f"""
require 'openstudio'
vt    = OpenStudio::OSVersion::VersionTranslator.new
model = vt.loadModel(OpenStudio::Path.new('in.osm')).get
building = model.getBuilding
building.setNorthAxis({angle})
model.save(OpenStudio::Path.new('in.osm'), true)
puts "Rotation to {angle} deg saved."
"""
    rb_path = os.path.join(run_dir, "rotate_model.rb")
    with open(rb_path, "w") as f:
        f.write(ruby_script)

    # 3. ✅ FIX: correct subcommand is 'execute_ruby_script'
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

    # 4. OSW workflow file
    osw_content = """{
    "seed_file": "in.osm",
    "weather_file": "weather.epw"
}"""
    with open(os.path.join(run_dir, "workflow.osw"), "w") as f:
        f.write(osw_content)

    # 5. Run simulation
    print(f"  Running simulation...")
    sim = subprocess.run(
        f'"{OS_CLI_PATH}" run --workflow workflow.osw',
        cwd=run_dir, shell=True, capture_output=True, text=True
    )

    sql_path = os.path.join(run_dir, "run", "eplusout.sql")

    if not os.path.exists(sql_path):
        print(f"  ❌ Simulation failed — no SQL output.")
        print(sim.stdout[-3000:])
        results.append({"id": f"sim_{angle}", "orientation_deg": angle,
                        "annual_eui_kWh_m2": "ERROR", "climate_city": CLIMATE_CITY,
                        "base_model": BASE_MODEL})
        continue

    # 6. Extract EUI from SQL
    try:
        conn   = sqlite3.connect(sql_path)
        cursor = conn.cursor()

        # Try direct EUI row first (kWh/m²)
        cursor.execute("""
            SELECT Value
            FROM TabularDataWithStrings
            WHERE ReportName      = 'AnnualBuildingUtilityPerformanceSummary'
              AND ReportForString = 'Entire Facility'
              AND TableName       = 'Energy Use Intensity'
              AND RowName         = 'Total Site Energy'
              AND ColumnName      = 'Energy Use Intensity'
        """)
        row = cursor.fetchone()

        if row and float(row[0]) > 0:
            eui = round(float(row[0]), 2)
        else:
            # Fallback: total site energy (GJ) ÷ floor area → kWh/m²
            cursor.execute("""
                SELECT Value FROM TabularDataWithStrings
                WHERE ReportName      = 'AnnualBuildingUtilityPerformanceSummary'
                  AND ReportForString = 'Entire Facility'
                  AND TableName       = 'Building Area'
                  AND RowName         = 'Total Building Area'
                  AND ColumnName      = 'Area'
            """)
            area_row = cursor.fetchone()

            cursor.execute("""
                SELECT Value FROM TabularDataWithStrings
                WHERE ReportName      = 'AnnualBuildingUtilityPerformanceSummary'
                  AND ReportForString = 'Entire Facility'
                  AND TableName       = 'Site to Source Energy Conversion Factors'
                  AND RowName         = 'Total Site Energy'
                  AND ColumnName      = 'Total Energy'
                  AND Units           = 'GJ'
            """)
            energy_row = cursor.fetchone()

            if area_row and energy_row:
                area_m2   = float(area_row[0])
                total_gj  = float(energy_row[0])
                eui = round((total_gj * 277.778) / area_m2, 2)
            else:
                eui = 0.0
                print(f"  ⚠️  Could not find EUI data in SQL — check output tables")

        conn.close()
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

# 7. Write CSV
with open(OUTPUT_CSV, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["id","orientation_deg","annual_eui_kWh_m2","climate_city","base_model"])
    writer.writeheader()
    writer.writerows(results)

print(f"\n✅ Done! Results saved to {OUTPUT_CSV}")