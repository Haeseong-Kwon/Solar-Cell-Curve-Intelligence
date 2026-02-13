import os
import pandas as pd
import numpy as np
from supabase import create_client, Client

# --- Configuration ---
# Ensure these environment variables are set in your shell or .env file
# before running the script.
SUPABASE_URL = os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("NEXT_PUBLIC_SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise ValueError(
        "Supabase URL and Anon Key must be set as environment variables "
        "(NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY)"
    )

# Assume incident power density (P_in) is 100 mW/cm^2 (standard for solar cell characterization)
P_IN = 100  # mW/cm^2

def get_supabase_data():
    """Connects to Supabase and fetches data from 'iv_measurements' table."""
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    response = supabase.table("iv_measurements").select("*").execute()

    if response.data:
        return pd.DataFrame(response.data)
    else:
        print("No data found in 'iv_measurements' table.")
        return pd.DataFrame()

def analyze_iv_curve(df: pd.DataFrame):
    """Analyzes I-V curve data to calculate solar cell parameters."""
    if df.empty or 'voltage' not in df.columns or 'current' not in df.columns:
        return {
            "Voc": None, "Jsc": None, "Pmax": None,
            "Vmpp": None, "Jmpp": None, "FF": None, "PCE": None
        }

    # Ensure data is sorted by voltage for proper curve analysis
    df = df.sort_values(by='voltage').reset_index(drop=True)

    voltage = df['voltage'].values
    current = df['current'].values

    # 1. Voc (Open-circuit voltage): Voltage when current is zero
    # Find the voltage value where current is closest to zero or crosses zero.
    # We'll use linear interpolation if a direct zero point isn't available.
    try:
        voc_index = np.argmin(np.abs(current)) # find index where current is closest to zero
        # Handle cases where current crosses zero
        if current[voc_index] > 0 and voc_index + 1 < len(current) and current[voc_index + 1] < 0:
            # Interpolate between current[voc_index] and current[voc_index+1]
            v1, i1 = voltage[voc_index], current[voc_index]
            v2, i2 = voltage[voc_index+1], current[voc_index+1]
            voc = v1 - i1 * (v2 - v1) / (i2 - i1)
        elif current[voc_index] < 0 and voc_index - 1 >= 0 and current[voc_index - 1] > 0:
            # Interpolate between current[voc_index-1] and current[voc_index]
            v1, i1 = voltage[voc_index-1], current[voc_index-1]
            v2, i2 = voltage[voc_index], current[voc_index]
            voc = v1 - i1 * (v2 - v1) / (i2 - i1)
        else:
            voc = voltage[voc_index] # Use the voltage at the closest current to zero
    except IndexError:
        voc = voltage[np.argmin(np.abs(current))]


    # 2. Jsc (Short-circuit current density): Current when voltage is zero
    # Find the current value where voltage is closest to zero or crosses zero.
    try:
        jsc_index = np.argmin(np.abs(voltage)) # find index where voltage is closest to zero
        # Handle cases where voltage crosses zero
        if voltage[jsc_index] > 0 and jsc_index + 1 < len(voltage) and voltage[jsc_index + 1] < 0:
            # Interpolate between voltage[jsc_index] and voltage[jsc_index+1]
            v1, i1 = voltage[jsc_index], current[jsc_index]
            v2, i2 = voltage[jsc_index+1], current[jsc_index+1]
            jsc = i1 - v1 * (i2 - i1) / (v2 - v1)
        elif voltage[jsc_index] < 0 and jsc_index - 1 >= 0 and voltage[jsc_index - 1] > 0:
            # Interpolate between voltage[jsc_index-1] and voltage[jsc_index]
            v1, i1 = voltage[jsc_index-1], current[jsc_index-1]
            v2, i2 = voltage[jsc_index], current[jsc_index]
            jsc = i1 - v1 * (i2 - i1) / (v2 - v1)
        else:
            jsc = current[jsc_index] # Use the current at the closest voltage to zero
    except IndexError:
        jsc = current[np.argmin(np.abs(voltage))]


    # 3. Maximum Power Point (MPP): Find Vmpp, Jmpp, Pmax
    power = voltage * current
    pmax_index = np.argmax(power)
    pmax = power[pmax_index]
    vmpp = voltage[pmax_index]
    jmpp = current[pmax_index]

    # 4. FF (Fill Factor)
    if voc is not None and jsc is not None and voc != 0 and jsc != 0:
        ff = (vmpp * jmpp) / (voc * jsc)
    else:
        ff = None

    # 5. PCE (Power Conversion Efficiency)
    # PCE = (Pmax / P_IN) * 100% or (Voc * Jsc * FF / P_IN) * 100%
    # Using Pmax directly, assuming P_IN is in mW/cm^2 and Jsc is mA/cm^2 and Voc is V
    # So Pmax is in mW/cm^2 (V * mA/cm^2)
    if pmax is not None and P_IN != 0:
        pce = (pmax / P_IN) * 100
    else:
        pce = None

    return {
        "Voc": voc,
        "Jsc": jsc,
        "Pmax": pmax,
        "Vmpp": vmpp,
        "Jmpp": jmpp,
        "FF": ff,
        "PCE": pce
    }

def main():
    print("Fetching data from Supabase...")
    df = get_supabase_data()

    if df.empty:
        print("No data to analyze. Exiting.")
        return

    print("Analyzing I-V curve...")
    # Assuming all data belongs to one curve for this simplified example
    # In a real scenario, you'd iterate over cell_id or other identifiers
    params = analyze_iv_curve(df)

    print("
--- Solar Cell Parameters Report ---")
    if params["Voc"] is not None:
        print(f"Voc (Open-circuit Voltage): {params['Voc']:.3f} V")
    else:
        print("Voc (Open-circuit Voltage): N/A")

    if params["Jsc"] is not None:
        print(f"Jsc (Short-circuit Current Density): {params['Jsc']:.3f} mA/cm²")
    else:
        print("Jsc (Short-circuit Current Density): N/A")

    if params["Pmax"] is not None:
        print(f"Pmax (Maximum Power): {params['Pmax']:.3f} mW/cm²")
    else:
        print("Pmax (Maximum Power): N/A")

    if params["Vmpp"] is not None:
        print(f"Vmpp (Voltage at MPP): {params['Vmpp']:.3f} V")
    else:
        print("Vmpp (Voltage at MPP): N/A")

    if params["Jmpp"] is not None:
        print(f"Jmpp (Current Density at MPP): {params['Jmpp']:.3f} mA/cm²")
    else:
        print("Jmpp (Current Density at MPP): N/A")

    if params["FF"] is not None:
        print(f"FF (Fill Factor): {params['FF']:.3f}")
    else:
        print("FF (Fill Factor): N/A")

    if params["PCE"] is not None:
        print(f"PCE (Power Conversion Efficiency): {params['PCE']:.2f}%")
    else:
        print("PCE (Power Conversion Efficiency): N/A")

if __name__ == "__main__":
    main()
