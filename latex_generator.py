import os
import pandas as pd
import numpy as np
from supabase import create_client, Client

# --- Configuration ---
SUPABASE_URL = os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("NEXT_PUBLIC_SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise ValueError(
        "Supabase URL and Anon Key must be set as environment variables "
        "(NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY)"
    )

P_IN = 100 # Incident power density (mW/cm^2), assumed for PCE calculation

def get_supabase_client():
    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)

def get_iv_measurements():
    """Connects to Supabase and fetches data from 'iv_measurements' table."""
    supabase = get_supabase_client()
    response = supabase.table("iv_measurements").select("*").execute()

    if response.data:
        df = pd.DataFrame(response.data)
        # Ensure numerical types
        df['voltage'] = pd.to_numeric(df['voltage'], errors='coerce')
        df['current'] = pd.to_numeric(df['current'], errors='coerce')
        df.dropna(subset=['voltage', 'current'], inplace=True)
        return df
    else:
        print("No data found in 'iv_measurements' table.")
        return pd.DataFrame()

def get_fitting_results():
    """Fetches data from 'iv_fitting_results' table."""
    supabase = get_supabase_client()
    response = supabase.table("iv_fitting_results").select("*").execute()
    if response.data:
        df = pd.DataFrame(response.data)
        df['cell_id'] = df['cell_id'].astype(str) # Ensure cell_id is string for merging
        return df
    else:
        print("No data found in 'iv_fitting_results' table.")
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
    try:
        voc_index = np.argmin(np.abs(current)) # find index where current is closest to zero
        if current[voc_index] > 0 and voc_index + 1 < len(current) and current[voc_index + 1] < 0:
            v1, i1 = voltage[voc_index], current[voc_index]
            v2, i2 = voltage[voc_index+1], current[voc_index+1]
            voc = v1 - i1 * (v2 - v1) / (i2 - i1)
        elif current[voc_index] < 0 and voc_index - 1 >= 0 and current[voc_index - 1] > 0:
            v1, i1 = voltage[voc_index-1], current[voc_index-1]
            v2, i2 = voltage[voc_index], current[voc_index]
            voc = v1 - i1 * (v2 - v1) / (i2 - i1)
        else:
            voc = voltage[voc_index]
    except IndexError:
        voc = voltage[np.argmin(np.abs(current))]


    # 2. Jsc (Short-circuit current density): Current when voltage is zero
    try:
        jsc_index = np.argmin(np.abs(voltage)) # find index where voltage is closest to zero
        if voltage[jsc_index] > 0 and jsc_index + 1 < len(voltage) and voltage[jsc_index + 1] < 0:
            v1, i1 = voltage[jsc_index], current[jsc_index]
            v2, i2 = voltage[jsc_index+1], current[jsc_index+1]
            jsc = i1 - v1 * (i2 - i1) / (v2 - v1)
        elif voltage[jsc_index] < 0 and jsc_index - 1 >= 0 and voltage[jsc_index - 1] > 0:
            v1, i1 = voltage[jsc_index-1], current[jsc_index-1]
            v2, i2 = voltage[jsc_index], current[jsc_index]
            jsc = i1 - v1 * (i2 - i1) / (v2 - v1)
        else:
            jsc = current[jsc_index]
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
    if pmax is not None and P_IN != 0:
        pce = (pmax / P_IN) * 100
    else:
        pce = None

    return {
        "Voc": voc,
        "Jsc": jsc,
        "FF": ff,
        "PCE": pce
    }

def main():
    print("Fetching IV measurements...")
    df_iv_raw = get_iv_measurements()

    print("Fetching IV fitting results...")
    df_fitting = get_fitting_results()

    if df_iv_raw.empty and df_fitting.empty:
        print("No data available from either table. Exiting.")
        return

    # Process IV measurements to get Voc, Jsc, FF, PCE for each cell
    iv_params_list = []
    if not df_iv_raw.empty:
        # Group by cell_id and other identifiers if needed (e.g., sweep_id)
        # For simplicity, let's assume one set of IV data per cell_id for now
        # If multiple sweeps per cell_id, this needs more sophisticated handling (e.g., average, latest)
        
        # Determine unique cell_ids and iterate
        unique_cell_ids = df_iv_raw['cell_id'].unique()
        for cell_id in unique_cell_ids:
            cell_df = df_iv_raw[df_iv_raw['cell_id'] == cell_id].copy()
            
            # Simple approach: use the first available data for the cell_id if no sweep_direction
            # Or assume the first half of points is a "forward" sweep if no explicit direction
            if 'sweep_direction' in cell_df.columns:
                main_sweep_df = cell_df[cell_df['sweep_direction'] == 'Forward']
                if main_sweep_df.empty: # Fallback if no explicit 'Forward'
                    main_sweep_df = cell_df.sort_values(by='voltage').iloc[:len(cell_df)//2]
            else:
                main_sweep_df = cell_df.sort_values(by='voltage') # Just sort if no sweep info

            if not main_sweep_df.empty:
                params = analyze_iv_curve(main_sweep_df)
                params['cell_id'] = str(cell_id)
                iv_params_list.append(params)
    df_iv_params = pd.DataFrame(iv_params_list)

    if df_iv_params.empty and df_fitting.empty:
        print("No processed IV parameters or fitting results. Exiting.")
        return

    # Merge IV parameters with fitting results
    # Use outer join to keep all cell_ids
    combined_df = pd.merge(df_iv_params, df_fitting, on='cell_id', how='outer', suffixes=('_iv', '_fit'))
    
    # Rename R_sh from fitting results to Rsh to match expected column in generate_latex_table
    if 'R_sh' in combined_df.columns:
        combined_df.rename(columns={'R_sh': 'Rsh'}, inplace=True)

    if combined_df.empty:
        print("No combined data available for LaTeX table. Exiting.")
        return

    print(f"Successfully prepared data for {len(combined_df)} unique cells.")
    print("Combined DataFrame head for LaTeX table generation:")
    print(combined_df.head())

    # Generate and print LaTeX table
    latex_output = generate_latex_table(combined_df)
    print("\n--- Generated LaTeX Table ---")
    print(latex_output)
    print("--- End LaTeX Table ---")

if __name__ == "__main__":
    main()

def generate_latex_table(data_df: pd.DataFrame):
    """
    Generates a LaTeX table string from the combined solar cell data.

    Args:
        data_df (pd.DataFrame): DataFrame containing 'cell_id', 'Voc', 'Jsc', 'FF', 'PCE', 'Rs', 'R_sh'.

    Returns:
        str: A string containing the LaTeX table code.
    """
    if data_df.empty:
        return "\\documentclass{article}\n\\begin{document}\nNo data available to generate table.\n\\end{document}"

    # Define columns to include and their LaTeX headers
    columns = ['cell_id', 'Voc', 'Jsc', 'FF', 'PCE', 'Rs', 'R_sh']
    latex_headers = {
        'cell_id': 'Cell ID',
        'Voc': '$V_{oc}$ (V)',
        'Jsc': '$J_{sc}$ (mA/cm$^2$)',
        'FF': 'FF (\\%)', # Using \\% for LaTeX percent symbol
        'PCE': 'PCE (\\%)', # Using \\% for LaTeX percent symbol
        'Rs': '$R_s$ ($\\Omega$cm$^2$)',
        'R_sh': '$R_{sh}$ ($\\Omega$cm$^2$)'
    }

    # Start LaTeX table environment
    latex_string = "\\documentclass{article}\n"
    latex_string += "\\usepackage{amsmath}\n"
    latex_string += "\\usepackage{booktabs}\n" # For better horizontal rules
    latex_string += "\\begin{document}\n"
    latex_string += "\\begin{table}[h!]\n"
    latex_string += "\\centering\n"
    latex_string += "\\caption{Solar Cell Parameters}\n"
    latex_string += "\\label{tab:solar_cell_params}\n"
    
    # Determine number of columns for tabular environment
    num_cols = len(columns)
    column_format = 'l' + 'c' * (num_cols - 1) # Left align Cell ID, center others
    latex_string += f"\\begin{{tabular}}{{{column_format}}}\n"
    latex_string += "\\toprule\n"

    # Add table headers
    header_row = " & ".join([latex_headers.get(col, col) for col in columns]) + " \\\\\n"
    latex_string += header_row
    latex_string += "\\midrule\n"

    # Add data rows
    for index, row in data_df.iterrows():
        row_values = []
        for col in columns:
            value = row.get(col)
            if pd.isna(value):
                row_values.append("--")
            elif col == 'PCE' or col == 'FF': # Format as percentage
                row_values.append(f"{value:.2f}")
            elif col == 'Jsc':
                row_values.append(f"{value:.2f}")
            elif col == 'Voc':
                row_values.append(f"{value:.3f}")
            elif col == 'Rs':
                row_values.append(f"{value:.3f}")
            elif col == 'R_sh':
                row_values.append(f"{value:.1f}")
            else:
                row_values.append(str(value))
        latex_string += " & ".join(row_values) + " \\\\\n"
    
    latex_string += "\\bottomrule\n"
    latex_string += "\\end{tabular}\n"
    latex_string += "\\end{table}\n"
    latex_string += "\\end{document}\n"

    return latex_string

if __name__ == "__main__":
    main()
