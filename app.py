import streamlit as st
import pandas as pd
import numpy as np
from math import exp
from datetime import datetime

st.set_page_config(
    page_title="Transformer Health Agent",
    page_icon="⚡",
    layout="wide"
)

st.title("⚡ Transformer & Power Distribution Health Agent")

st.markdown("""
Detect transformer failures months before outages occur using:

- IEEE C57.104 Dissolved Gas Analysis (DGA)
- IEC 60076-7 Thermal Aging
- Transformer Health Index (THI)
- Maintenance Risk Prioritization
""")

# -------------------------------------------------------
# STEP 1
# -------------------------------------------------------

st.header("STEP 1 — Fleet Registration")

col1, col2 = st.columns(2)

with col1:
    asset_id = st.text_input("Asset ID", "TR-101")
    rating = st.number_input("Transformer Rating (MVA)", 0.1, 100.0, 5.0)
    primary_voltage = st.number_input("Primary Voltage (kV)", 1.0, 1000.0, 33.0)
    secondary_voltage = st.number_input("Secondary Voltage (kV)", 0.1, 500.0, 11.0)

with col2:
    vector_group = st.text_input("Vector Group", "Dyn11")
    manufacture_year = st.number_input("Manufacture Year", 1950, 2050, 2015)
    oil_type = st.selectbox("Oil Type", ["Mineral Oil", "Natural Ester", "Synthetic Ester"])
    cooling = st.selectbox("Cooling Type", ["ONAN", "ONAF", "OFWF"])

backup = st.radio("Parallel Backup Available?", ["Yes", "No"])

if backup == "No" and rating > 1:
    criticality = "CRITICAL"

elif backup == "No" and rating <= 1:
    criticality = "HIGH"

else:
    criticality = "MEDIUM"

st.success(f"Criticality Classification: {criticality}")

st.divider()

# -------------------------------------------------------
# STEP 2
# -------------------------------------------------------

st.header("STEP 2 — Dissolved Gas Analysis (DGA)")

col1, col2 = st.columns(2)

with col1:
    h2 = st.number_input("H2 (ppm)", 0.0, 10000.0, 50.0)
    ch4 = st.number_input("CH4 (ppm)", 0.0, 10000.0, 40.0)
    c2h2 = st.number_input("C2H2 (ppm)", 0.0, 10000.0, 0.0)

with col2:
    c2h4 = st.number_input("C2H4 (ppm)", 0.0, 10000.0, 20.0)
    c2h6 = st.number_input("C2H6 (ppm)", 0.0, 10000.0, 30.0)

tdcg = h2 + ch4 + c2h2 + c2h4 + c2h6

st.write("### Previous DGA Sample")

months = st.number_input("Months Between Samples", 1, 60, 6)

prev_h2 = st.number_input("Previous H2", 0.0, 10000.0, 20.0)
prev_c2h2 = st.number_input("Previous C2H2", 0.0, 10000.0, 0.0)
prev_tdcg = st.number_input("Previous TDCG", 0.0, 50000.0, 50.0)

# -------------------------------------------------------
# IEEE CONDITION CHECK
# -------------------------------------------------------

def gas_condition(value, limits):
    if value <= limits[0]:
        return 1
    elif value <= limits[1]:
        return 2
    elif value <= limits[2]:
        return 3
    else:
        return 4

conditions = {
    "H2": gas_condition(h2, [100,700,1800]),
    "CH4": gas_condition(ch4, [120,400,1000]),
    "C2H2": gas_condition(c2h2, [1,9,35]),
    "C2H4": gas_condition(c2h4, [50,100,200]),
    "C2H6": gas_condition(c2h6, [65,100,150]),
    "TDCG": gas_condition(tdcg, [720,1920,4630]),
}

max_condition = max(conditions.values())

# -------------------------------------------------------
# ROC
# -------------------------------------------------------

roc_h2 = (h2 - prev_h2) / months
roc_c2h2 = (c2h2 - prev_c2h2) / months
roc_tdcg = (tdcg - prev_tdcg) / months

roc_alert = []

if roc_h2 > 30:
    roc_alert.append(f"H2 ROC = {roc_h2:.1f}")

if roc_c2h2 > 0.5:
    roc_alert.append(f"C2H2 ROC = {roc_c2h2:.1f}")

if roc_tdcg > 100:
    roc_alert.append(f"TDCG ROC = {roc_tdcg:.1f}")

# -------------------------------------------------------
# SIMPLE DUVAL
# -------------------------------------------------------

fault_type = "Normal"

if c2h2 > 35:
    fault_type = "D2 - High Energy Arcing"

elif c2h2 > 10:
    fault_type = "D1 - Low Energy Discharge"

elif c2h4 > 200:
    fault_type = "T3 - Severe Thermal Fault"

elif c2h4 > 100:
    fault_type = "T2 - Thermal Fault"

elif ch4 > c2h4:
    fault_type = "T1 - Mild Thermal Fault"

elif h2 > 500:
    fault_type = "PD - Partial Discharge"

# -------------------------------------------------------
# DGA OUTPUT
# -------------------------------------------------------

st.subheader("DGA Assessment")

df = pd.DataFrame({
    "Gas":["H2","CH4","C2H2","C2H4","C2H6","TDCG"],
    "Value":[h2,ch4,c2h2,c2h4,c2h6,tdcg],
    "Condition":[
        conditions["H2"],
        conditions["CH4"],
        conditions["C2H2"],
        conditions["C2H4"],
        conditions["C2H6"],
        conditions["TDCG"]
    ]
})

st.dataframe(df, use_container_width=True)

st.write(f"**TDCG:** {tdcg:.0f} ppm")
st.write(f"**Condition:** {conditions['TDCG']}")

critical_gas = max(
    {
        "H2":h2,
        "CH4":ch4,
        "C2H2":c2h2,
        "C2H4":c2h4,
        "C2H6":c2h6
    },
    key=lambda x: {
        "H2":h2,
        "CH4":ch4,
        "C2H2":c2h2,
        "C2H4":c2h4,
        "C2H6":c2h6
    }[x]
)

st.write(f"**Most Critical Gas:** {critical_gas}")
st.write(f"**Fault Classification:** {fault_type}")

if roc_alert:
    st.error("ROC Concern: " + ", ".join(roc_alert))
else:
    st.success("No ROC concerns")

# -------------------------------------------------------
# STEP 3
# -------------------------------------------------------

st.header("STEP 3 — Thermal Aging")

wti = st.number_input("WTI Temperature (°C)", 0.0, 200.0, 85.0)

gradient = st.number_input(
    "Hot Spot Gradient (°C)",
    0.0,
    30.0,
    12.0
)

theta_h = wti + gradient

FAA = exp((15000/383) - (15000/(273+theta_h)))

st.write(f"Hot Spot Temperature = {theta_h:.1f} °C")
st.write(f"FAA = {FAA:.2f}")

annual_hours = 8760
equivalent_aging = FAA * annual_hours

design_life = 180000

remaining_life = max(
    design_life - equivalent_aging,
    0
)

st.write(
    f"Estimated Remaining Life: "
    f"{remaining_life:,.0f} hours"
)

# -------------------------------------------------------
# STEP 4
# -------------------------------------------------------

st.header("STEP 4 — Transformer Health Index")

pi = st.number_input(
    "Polarisation Index (PI)",
    0.0,
    10.0,
    2.2
)

bdv = st.number_input(
    "Oil BDV (kV)",
    0.0,
    100.0,
    65.0
)

acidity = st.number_input(
    "Oil Acidity (mgKOH/g)",
    0.0,
    2.0,
    0.05
)

water = st.number_input(
    "Water Content (ppm)",
    0.0,
    100.0,
    10.0
)

hotspots = st.checkbox("Thermal Hotspots Present")
oil_leaks = st.checkbox("Oil Leaks Present")

# DGA SCORE

if max_condition == 1:
    dga_score = 35
elif max_condition == 2:
    dga_score = 25
elif max_condition == 3:
    dga_score = 15
else:
    dga_score = 0

# PI SCORE

if pi > 2:
    ir_score = 25
elif pi >= 1.5:
    ir_score = 18
elif pi >= 1:
    ir_score = 10
else:
    ir_score = 0

# OIL SCORE

oil_score = 20

if bdv < 60:
    oil_score -= 7

if acidity > 0.1:
    oil_score -= 7

if water > 20:
    oil_score -= 6

oil_score = max(oil_score, 0)

# VISUAL

visual_score = 20

if hotspots:
    visual_score -= 10

if oil_leaks:
    visual_score -= 10

visual_score = max(visual_score, 0)

thi = dga_score + ir_score + oil_score + visual_score

st.metric("Transformer Health Index", f"{thi}/100")

# -------------------------------------------------------
# STEP 5
# -------------------------------------------------------

st.header("STEP 5 — Risk Report")

if thi < 30 or c2h2 > 35:
    status = "IMMEDIATE"
    action = "Notify operations director and plan de-energisation"

elif thi < 50:
    status = "URGENT"
    action = "Monthly DGA, reduce loading, procure spare"

elif thi < 70:
    status = "PLANNED"
    action = "Schedule outage within 6 months"

else:
    status = "ROUTINE"
    action = "Standard monitoring"

report = pd.DataFrame({
    "Asset ID":[asset_id],
    "Rating (MVA)":[rating],
    "THI":[thi],
    "Status":[status],
    "Critical Finding":[fault_type],
    "Recommended Action":[action]
})

st.dataframe(report, use_container_width=True)

st.subheader("Single Point of Failure")

if backup == "No":
    st.error("No backup transformer available.")
else:
    st.success("Backup transformer available.")

st.subheader("Standards Referenced")

st.markdown("""
- IEEE C57.104 – Dissolved Gas Analysis
- IEC 60076-7 – Loading Guide & Thermal Aging
- BS EN 61936 – Power Installations
- IEC 62271 – High Voltage Switchgear & Controlgear
""")

st.warning("""
Transformer failures can result in fire,
explosion, environmental damage and
extended production outages.

Recommendations are intentionally conservative.
""")