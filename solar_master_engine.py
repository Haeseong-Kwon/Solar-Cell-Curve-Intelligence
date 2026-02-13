import os
import pandas as pd
import numpy as np
from supabase import create_client, Client
from scipy.optimize import minimize, fsolve

# --- Configuration ---
SUPABASE_URL = os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("NEXT_PUBLIC_SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise ValueError(
        "Supabase URL and Anon Key must be set as environment variables "
        "(NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY)"
    )

# Assume incident power density (P_in) is 100 mW/cm^2 (standard for solar cell characterization)
P_IN = 100  # mW/cm^2

# --- Physical Constants (from diode_solver.py) ---
q = 1.60218e-19  # Elementary charge (C)
k = 1.38065e-23  # Boltzmann constant (J/K)
T = 300          # Absolute temperature (K), assumed
VT = k * T / q   # Thermal voltage (kT/q)

def get_supabase_client():
    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)

def get_iv_measurements_data():
    """Connects to Supabase and fetches data from 'iv_measurements' table."""
    supabase = get_supabase_client()
    response = supabase.table("iv_measurements").select("*").execute()

    if response.data:
        df = pd.DataFrame(response.data)
        # Ensure numerical types and cell_id is string
        df['voltage'] = pd.to_numeric(df['voltage'], errors='coerce')
        df['current'] = pd.to_numeric(df['current'], errors='coerce')
        if 'cell_id' in df.columns:
            df['cell_id'] = df['cell_id'].astype(str)
        df.dropna(subset=['voltage', 'current'], inplace=True)
        return df
    else:
        print("No data found in 'iv_measurements' table.")
        return pd.DataFrame()

# --- Functions from solar_analyzer.py ---
def analyze_iv_curve(df_single_curve: pd.DataFrame):
    """Analyzes a single I-V curve data to calculate solar cell parameters (Voc, Jsc, FF, PCE)."""
    if df_single_curve.empty or 'voltage' not in df_single_curve.columns or 'current' not in df_single_curve.columns:
        return {
            "Voc": None, "Jsc": None, "Pmax": None,
            "Vmpp": None, "Jmpp": None, "FF": None, "PCE": None
        }

    # Ensure data is sorted by voltage for proper curve analysis
    df_single_curve = df_single_curve.sort_values(by='voltage').reset_index(drop=True)

    voltage = df_single_curve['voltage'].values
    current = df_single_curve['current'].values

    # 1. Voc (Open-circuit voltage): Voltage when current is zero
    try:
        voc_index = np.argmin(np.abs(current))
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
        jsc_index = np.argmin(np.abs(voltage))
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
        "Pmax": pmax,
        "Vmpp": vmpp,
        "Jmpp": jmpp,
        "FF": ff,
        "PCE": pce
    }

# --- Functions from diode_solver.py ---
def estimate_initial_resistances(voltage: np.ndarray, current: np.ndarray):
    """
    Estimates initial series (Rs) and shunt (Rsh) resistances from I-V curve data.
    Assumes data is sorted by voltage.
    """
    if len(voltage) < 5 or len(current) < 5: # Need enough points for derivatives
        return 0.1, 1000 # Default reasonable guesses

    sort_indices = np.argsort(voltage)
    voltage = voltage[sort_indices]
    current = current[sort_indices]

    positive_voltage_indices = np.where(voltage > 0)[0]
    if len(positive_voltage_indices) > 0:
        voc_idx_in_positive_voltage = np.argmin(np.abs(current[positive_voltage_indices]))
        voc_idx = positive_voltage_indices[voc_idx_in_positive_voltage]
    else:
        voc_idx = len(voltage) - 1 # Fallback to last point if no positive voltage

    rs = 0.1 # Default
    if voc_idx > 0 and voc_idx < len(voltage) - 1:
        rs_window_voltage = voltage[voc_idx-1 : voc_idx+2]
        rs_window_current = current[voc_idx-1 : voc_idx+2]
        if len(rs_window_voltage) > 1 and np.diff(rs_window_current).any():
            rs = np.mean(np.diff(rs_window_voltage) / np.diff(rs_window_current))
            rs = abs(rs) if rs >= 0 else 0.1
        
    jsc_idx = np.argmin(np.abs(voltage))
    rsh = 1000 # Default
    if jsc_idx > 0 and jsc_idx < len(voltage) - 1:
        rsh_window_voltage = voltage[jsc_idx-1 : jsc_idx+2]
        rsh_window_current = current[jsc_idx-1 : jsc_idx+2]
        if len(rsh_window_voltage) > 1 and np.diff(rsh_window_current).any():
            rsh = np.mean(np.diff(rsh_window_voltage) / np.diff(rsh_window_current))
            rsh = abs(rsh) if rsh >= 0 else 1000

    rs = max(0.001, min(rs, 5))
    rsh = max(100, min(rsh, 100000))

    return rs, rsh

def shockley_diode_residual(params, V_data, J_data):
    """
    Calculates the residual for the implicit Shockley diode equation.
    Minimizing the sum of squares of these residuals will fit the parameters.

    J = J_ph - J_0 * exp(q * (V + J*Rs) / (n * k * T)) - (V + J*Rs) / R_sh

    Args:
        params (array-like): [J_ph, J_0, Rs, n, R_sh]
        V_data (np.ndarray): Measured voltages
        J_data (np.ndarray): Measured currents

    Returns:
        np.ndarray: Array of residuals for each data point.
    """
    J_ph, J_0, Rs, n, R_sh = params

    n = max(0.1, n)
    Rs = max(0, Rs)
    R_sh = max(1, R_sh)
    J_0 = max(1e-20, J_0)

    exponent_val = q * (V_data + J_data * Rs) / (n * k * T)

    rhs_exponential_term = J_0 * np.exp(exponent_val)
    rhs_shunt_term = (V_data + J_data * Rs) / R_sh

    J_calculated_rhs = J_ph - rhs_exponential_term - rhs_shunt_term

    residuals = J_data - J_calculated_rhs
    return residuals

def fit_shockley_diode(voltage: np.ndarray, current: np.ndarray):
    """
    Fits the Shockley diode equation to I-V curve data using scipy.optimize.minimize.

    Args:
        voltage (np.ndarray): Measured voltages.
        current (np.ndarray): Measured currents.

    Returns:
        tuple: (fitted_params, success_flag, fitting_error_norm)
               fitted_params is a dict with Jph, J0, Rs, n, Rsh.
               success_flag is boolean indicating successful convergence.
               fitting_error_norm is the sum of squares of residuals.
    """
    if len(voltage) < 5 or len(current) < 5:
        print("Not enough data points for fitting.")
        return None, False, float('inf')

    initial_rs, initial_rsh = estimate_initial_resistances(voltage, current)

    jsc_idx = np.argmin(np.abs(voltage))
    initial_jph = abs(current[jsc_idx]) if abs(current[jsc_idx]) > 1e-6 else 0.03

    initial_j0 = 1e-10
    initial_n = 1.5

    initial_guess = [initial_jph, initial_j0, initial_rs, initial_n, initial_rsh]

    bounds = [
        (0, 1),
        (1e-20, 1e-5),
        (0.001, 10),
        (0.8, 3.0),
        (10, 1000000)
    ]
    bounds[0] = (initial_jph * 0.1, initial_jph * 5) if initial_jph > 0 else (0.001, 100)
    bounds[1] = (1e-15, 1e-5)

    objective_func = lambda params: np.sum(shockley_diode_residual(params, voltage, current)**2)

    try:
        result = minimize(
            objective_func,
            initial_guess,
            method='L-BFGS-B',
            bounds=bounds,
            options={'disp': False, 'maxiter': 2000, 'ftol': 1e-8}
        )

        fitted_params = {
            "Jph": result.x[0],
            "J0": result.x[1],
            "Rs": result.x[2],
            "n": result.x[3],
            "Rsh": result.x[4],
        }

        fitting_error_norm = np.sqrt(result.fun)
        success = result.success

        if not success:
            print(f"Warning: Fitting did not converge. Message: {result.message}")
            if result.nit >= result.maxiter:
                 print(f"Warning: Fitting reached maximum iterations ({result.nit}). Consider increasing maxiter or adjusting initial guesses/bounds.")

        return fitted_params, success, fitting_error_norm

    except Exception as e:
        print(f"Error during fitting: {e}")
        return None, False, float('inf')

def calculate_pce(voltage: np.ndarray, current: np.ndarray):
    """
    Calculates the Power Conversion Efficiency (PCE) for an I-V curve.
    Assumes P_IN is defined globally.
    """
    if len(voltage) == 0 or len(current) == 0:
        return None

    power = voltage * current
    pmax = np.max(power)

    if P_IN != 0:
        pce = (pmax / P_IN) * 100
    else:
        pce = None
    return pce

def calculate_hysteresis_index(df: pd.DataFrame):
    """
    Calculates the Hysteresis Index (HI) for each cell_id if both
    'Forward' and 'Backward' sweeps are available.

    Args:
        df (pd.DataFrame): DataFrame containing I-V data with 'cell_id', 'voltage', 'current',
                           and 'sweep_direction' columns.

    Returns:
        dict: A dictionary where keys are cell_id and values are their HI.
              Returns None for HI if data is insufficient or sweep_direction is missing.
    """
    hysteresis_results = {}

    if 'sweep_direction' not in df.columns:
        print("Warning: 'sweep_direction' column not found. Hysteresis calculation skipped.")
        return {}

    for cell_id, cell_df in df.groupby('cell_id'):
        forward_sweep = cell_df[cell_df['sweep_direction'] == 'Forward']
        backward_sweep = cell_df[cell_df['sweep_direction'] == 'Backward']

        pce_forward = None
        pce_backward = None
        hi = None

        if not forward_sweep.empty:
            pce_forward = calculate_pce(forward_sweep['voltage'].values, forward_sweep['current'].values)

        if not backward_sweep.empty:
            pce_backward = calculate_pce(backward_sweep['voltage'].values, backward_sweep['current'].values)

        if pce_forward is not None and pce_backward is not None:
            hi = abs(pce_forward - pce_backward)
        
        hysteresis_results[cell_id] = hi
    
    return hysteresis_results

def save_fitting_results_to_supabase(fitting_results: list):
    """
    Saves the fitting results to the 'iv_fitting_results' table in Supabase.

    Args:
        fitting_results (list): A list of dictionaries, where each dictionary
                                contains results for a single cell_id.
    """
    supabase = get_supabase_client()
    
    if not fitting_results:
        print("No fitting results to save.")
        return

    data_to_insert = []
    for result in fitting_results:
        data_to_insert.append({
            "cell_id": result.get("cell_id"),
            "J_ph": result.get("Jph"),
            "J_0": result.get("J0"),
            "Rs": result.get("Rs"),
            "n": result.get("n"),
            "R_sh": result.get("Rsh"),
            "HI": result.get("HI"),
            "fitting_error": result.get("fitting_error_norm"),
        })

    try:
        response = supabase.table("iv_fitting_results").insert(data_to_insert).execute()
        if response.data:
            print(f"Successfully saved {len(response.data)} fitting results to Supabase.")
        elif response.error:
            error_message = response.error.get('message', str(response.error)) if isinstance(response.error, dict) else str(response.error)
            print(f"Error saving fitting results to Supabase: {error_message}")
    except Exception as e:
        print(f"An unexpected error occurred while saving to Supabase: {e}")

def main():
    print("Fetching IV measurements data...")
    df_iv_raw = get_iv_measurements_data()

    if df_iv_raw.empty:
        print("No IV data to analyze. Exiting.")
        return

    print(f"Fetched {len(df_iv_raw)} I-V data points for {df_iv_raw['cell_id'].nunique()} unique cells.")

    all_fitting_results_to_save = []
    hysteresis_indices_overall = calculate_hysteresis_index(df_iv_raw)

    for cell_id, cell_df_raw in df_iv_raw.groupby('cell_id'):
        print(f"
Processing cell_id: {cell_id}")

        # Determine if 'sweep_direction' exists and process accordingly
        if 'sweep_direction' in cell_df_raw.columns and not cell_df_raw['sweep_direction'].isnull().all():
            # If sweep directions are present, we might want to analyze 'Forward' sweep for fitting
            # For simplicity, let's take the 'Forward' sweep for analysis and fitting if available
            # otherwise, just use all data points for that cell
            main_sweep_df = cell_df_raw[cell_df_raw['sweep_direction'] == 'Forward']
            if main_sweep_df.empty:
                print(f"  No 'Forward' sweep found for cell {cell_id}. Using all data for this cell.")
                main_sweep_df = cell_df_raw
            else:
                print(f"  Using 'Forward' sweep for cell {cell_id} analysis.")
        else:
            print(f"  No 'sweep_direction' column or data for cell {cell_id}. Using all data for this cell.")
            main_sweep_df = cell_df_raw

        voltage_data = main_sweep_df['voltage'].values
        current_data = main_sweep_df['current'].values

        # 1. Analyze IV Curve (Voc, Jsc, FF, PCE)
        iv_params = analyze_iv_curve(main_sweep_df)
        print(f"  IV Parameters: Voc={iv_params['Voc']:.3f}V, Jsc={iv_params['Jsc']:.3f}mA/cm², FF={iv_params['FF']:.2f}, PCE={iv_params['PCE']:.2f}%")

        # 2. Fit Shockley Diode Equation
        fitted_params, success, fitting_error_norm = fit_shockley_diode(voltage_data, current_data)

        if success and fitted_params:
            result_entry = {
                "cell_id": cell_id,
                "J_ph": fitted_params['Jph'],
                "J_0": fitted_0['J0'],
                "Rs": fitted_params['Rs'],
                "n": fitted_params['n'],
                "R_sh": fitted_params['Rsh'],
                "fitting_error_norm": fitting_error_norm
            }
            # Add HI if available
            hi_value = hysteresis_indices_overall.get(cell_id)
            if hi_value is not None:
                result_entry["HI"] = hi_value
                print(f"  Hysteresis Index (HI): {hi_value:.2f}%")
            else:
                result_entry["HI"] = None
                print("  Hysteresis Index (HI): N/A")

            all_fitting_results_to_save.append(result_entry)
            print(f"  Diode Fitting Successful. Error: {fitting_error_norm:.2e}")
            print(f"    Fitted: Jph={fitted_params['Jph']:.2e}, J0={fitted_params['J0']:.2e}, Rs={fitted_params['Rs']:.3f}, n={fitted_params['n']:.2f}, Rsh={fitted_params['Rsh']:.1f}")
        else:
            print(f"  Diode Fitting Failed for cell {cell_id}.")
            all_fitting_results_to_save.append({
                "cell_id": cell_id, "J_ph": None, "J_0": None, "Rs": None,
                "n": None, "R_sh": None, "HI": hysteresis_indices_overall.get(cell_id), "fitting_error_norm": None
            })

    # Save all results to Supabase
    if all_fitting_results_to_save:
        print("
Saving all analysis results to Supabase 'iv_fitting_results' table...")
        save_fitting_results_to_supabase(all_fitting_results_to_save)
    else:
        print("
No analysis results to save to Supabase.")

    print("
Solar Master Engine analysis complete.")

if __name__ == "__main__":
    main()
