import sqlite3
import pandas as pd
import os

def get_eui(sql_path):
    # Connects to the EnergyPlus SQL output to get the EUI target
    conn = sqlite3.connect(sql_path)
    query = "SELECT Value FROM TabularDataWithStrings WHERE ReportName='AnnualBuildingUtilityPerformanceSummary' AND TableName='Site and Source Energy' AND RowName='Total Site Energy' AND ColumnName='Energy Per Total Building Area';"
    res = conn.execute(query).fetchone()
    conn.close()
    return res[0] if res else 0

data_rows = []
for angle in [0, 90, 180, 270, 45]:
    sql_file = f"run_{angle}/run/eplusout.sql"
    if os.path.exists(sql_file):
        eui = get_eui(sql_file)
        data_rows.append({
            "id": f"sim_{angle}",
            "orientation_deg": angle,
            "annual_eui_kWh_m2": eui,
            "climate_city": "Adama",
            "base_model": "Small"
        })

# Save to your structured CSV
df = pd.DataFrame(data_rows)
df.to_csv("Master_Thesis_Data.csv", index=False)
print("CSV Created!")