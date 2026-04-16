import os
import subprocess
import shutil

# Configuration
OS_CLI_PATH = r"C:\openstudioapplication-1.8.0\bin\openstudio.exe"
SEED_MODEL = "seed_model.osm"
WEATHER_FILE = "Adama-hour.epw"
ORIENTATIONS = [0, 90, 180, 270, 45]

for angle in ORIENTATIONS:
    print(f"--- Processing Orientation: {angle} degrees ---")
    run_dir = f"run_{angle}"
    if not os.path.exists(run_dir):
        os.makedirs(run_dir)

    # 1. Copy files
    shutil.copy(SEED_MODEL, os.path.join(run_dir, "in.osm"))
    shutil.copy(WEATHER_FILE, os.path.join(run_dir, "weather.epw"))

    # 2. Rotation Script
    ruby_rotate_script = f"""
require 'openstudio'
vt = OpenStudio::OSVersion::VersionTranslator.new
model = vt.loadModel('in.osm').get
building = model.getBuilding
building.setNorthAxis({angle})
model.save('in.osm', true)
"""
    with open(os.path.join(run_dir, "rotate_model.rb"), "w") as f:
        f.write(ruby_rotate_script)

    # 3. Create the Workflow file (OSW) - This is the "Key" for the CLI
    osw_content = f"""{{
        "seed_file": "in.osm",
        "weather_file": "weather.epw"
    }}"""
    with open(os.path.join(run_dir, "workflow.osw"), "w") as f:
        f.write(osw_content)

    # 4. EXECUTE
    print(f"    Rotating and Simulating...")
    # First, rotate
    subprocess.run(f'"{OS_CLI_PATH}" rotate_model.rb', cwd=run_dir, shell=True)
    # Second, run workflow
    cmd = f'"{OS_CLI_PATH}" run --workflow workflow.osw'
    result = subprocess.run(cmd, cwd=run_dir, shell=True, capture_output=True, text=True)

    if os.path.exists(os.path.join(run_dir, "run", "eplusout.sql")):
        print(f"    ✅ Success for {angle} degrees")
    else:
        print(f"    ❌ Failed. Check your terminal output.")
        print(result.stdout)

print("\nBatch Complete!")