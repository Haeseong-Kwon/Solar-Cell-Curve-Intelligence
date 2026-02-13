import os
import pandas as pd
import numpy as np
from supabase import create_client, Client
from scipy.optimize import minimize, fsolve

# --- Physical Constants ---
q = 1.60218e-19  # Elementary charge (C)
k = 1.38065e-23  # Boltzmann constant (J/K)
T = 300          # Absolute temperature (K), assumed
P_IN = 100       # Incident power density (mW/cm^2), assumed
VT = k * T / q   # Thermal voltage (kT/q)

# --- Configuration ---
SUPABASE_URL = os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("NEXT_PUBLIC_SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise ValueError(
        "Supabase URL and Anon Key must be set as environment variables "
        "(NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY)"
    )

def get_supabase_data():
    """Connects to Supabase and fetches data from 'iv_measurements' table.
    Assumes columns: voltage, current, cell_id, sweep_direction.
    """
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    response = supabase.table("iv_measurements").select("*").execute()

    if response.data:
        df = pd.DataFrame(response.data)
        required_cols = ['voltage', 'current', 'cell_id']
        if not all(col in df.columns for col in required_cols):
            raise ValueError(f"Missing one or more required columns in 'iv_measurements': {required_cols}")
        # Ensure numerical types
        df['voltage'] = pd.to_numeric(df['voltage'], errors='coerce')
        df['current'] = pd.to_numeric(df['current'], errors='coerce')
        df.dropna(subset=['voltage', 'current'], inplace=True)
        return df
    else:
        print("No data found in 'iv_measurements' table.")
        return pd.DataFrame()

def estimate_initial_resistances(voltage: np.ndarray, current: np.ndarray):
    """
    Estimates initial series (Rs) and shunt (Rsh) resistances from I-V curve data.
    Assumes data is sorted by voltage.
    """
    if len(voltage) < 5 or len(current) < 5: # Need enough points for derivatives
        return 0.1, 1000 # Default reasonable guesses

    # Sort data to ensure monotonic increase for differentiation
    sort_indices = np.argsort(voltage)
    voltage = voltage[sort_indices]
    current = current[sort_indices]

    # Rs estimation: inverse of dJ/dV at high forward bias (near Voc region)
    # Find index near Voc (current close to zero, voltage positive)
    # Using np.where to filter for voltage > 0, then argmin on current
    positive_voltage_indices = np.where(voltage > 0)[0]
    if len(positive_voltage_indices) > 0:
        voc_idx_in_positive_voltage = np.argmin(np.abs(current[positive_voltage_indices]))
        voc_idx = positive_voltage_indices[voc_idx_in_positive_voltage]
    else:
        voc_idx = len(voltage) - 1 # Fallback to last point if no positive voltage

    rs = 0.1 # Default
    # Use a small window around Voc_idx to calculate Rs (dV/dI)
    if voc_idx > 0 and voc_idx < len(voltage) - 1:
        rs_window_voltage = voltage[voc_idx-1 : voc_idx+2]
        rs_window_current = current[voc_idx-1 : voc_idx+2]
        if len(rs_window_voltage) > 1 and np.diff(rs_window_current).any():
            rs = np.mean(np.diff(rs_window_voltage) / np.diff(rs_window_current))
            # Rs should be positive
            rs = abs(rs) if rs >= 0 else 0.1
        
    # Rsh estimation: inverse of dJ/dV near Jsc (voltage close to zero)
    jsc_idx = np.argmin(np.abs(voltage)) # Find index near Jsc (voltage close to zero)
    rsh = 1000 # Default
    # Use a small window around Jsc_idx to calculate Rsh (dV/dI)
    if jsc_idx > 0 and jsc_idx < len(voltage) - 1:
        rsh_window_voltage = voltage[jsc_idx-1 : jsc_idx+2]
        rsh_window_current = current[jsc_idx-1 : jsc_idx+2]
        if len(rsh_window_voltage) > 1 and np.diff(rsh_window_current).any():
            rsh = np.mean(np.diff(rsh_window_voltage) / np.diff(rsh_window_current))
            # Rsh should be positive and typically large
            rsh = abs(rsh) if rsh >= 0 else 1000

    # Ensure Rs is positive and not excessively large/small
    rs = max(0.001, min(rs, 5)) # Reasonable range for Rs (Ohms * cm^2)
    # Ensure Rsh is positive and not excessively large/small
    rsh = max(100, min(rsh, 100000)) # Reasonable range for Rsh (Ohms * cm^2)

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

    # Prevent division by zero or log of zero/negative in case of bad initial guesses
    # Also ensure n is positive for physical validity
    n = max(0.1, n)
    # Rs and Rsh must be non-negative. J0 must be non-negative.
    Rs = max(0, Rs)
    R_sh = max(1, R_sh) # Rsh cannot be zero or too small
    J_0 = max(1e-20, J_0) # J0 cannot be zero

    # Calculate the right hand side (RHS) of the equation using J_data
    # We are trying to find params such that J_data - RHS(J_data, V_data, params) is minimized
    exponent_val = q * (V_data + J_data * Rs) / (n * k * T)

    # Handle potential overflow in exponential term for very large arguments
    # Use a safe exponential function or clip arguments
    # max_exp_arg = np.log(np.finfo(float).max / J_0) if J_0 > 0 else np.finfo(float).max
    # exponent_val = np.clip(exponent_val, None, max_exp_arg) # Not perfect, but helps

    rhs_exponential_term = J_0 * np.exp(exponent_val)
    rhs_shunt_term = (V_data + J_data * Rs) / R_sh

    J_calculated_rhs = J_ph - rhs_exponential_term - rhs_shunt_term

    # Residual is the difference between the measured J and the calculated RHS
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

    # 1. Estimate initial Rs and Rsh
    initial_rs, initial_rsh = estimate_initial_resistances(voltage, current)

    # 2. Estimate initial Jph (close to Jsc) and J0, n
    # Approximate Jsc by the current at V=0
    jsc_idx = np.argmin(np.abs(voltage))
    # Ensure initial_jph is positive, roughly related to the magnitude of current at V=0
    initial_jph = abs(current[jsc_idx]) if abs(current[jsc_idx]) > 1e-6 else 0.03 # Default if Jsc is too small

    initial_j0 = 1e-10  # Typical very small value for J0
    initial_n = 1.5     # Typical ideality factor

    initial_guess = [initial_jph, initial_j0, initial_rs, initial_n, initial_rsh]

    # Define bounds for the parameters: [Jph, J0, Rs, n, Rsh]
    # Jph: Should be positive, roughly around Jsc magnitude.
    # J0: Very small positive number (reverse saturation current).
    # Rs: Small positive number.
    # n: Between 1 and 2 (ideality factor).
    # Rsh: Large positive number.
    bounds = [
        (0, 1),           # Jph (A/cm^2 or mA/cm^2): Assuming current is in mA/cm^2, Jsc typically 0-50 mA/cm^2. If A/cm^2 then 0-0.05
        (1e-20, 1e-5),    # J0: Very small positive (A/cm^2 or mA/cm^2). Depends on units.
        (0.001, 10),      # Rs (Ohm * cm^2): Small positive
        (0.8, 3.0),       # n: Ideality factor
        (10, 1000000)     # Rsh (Ohm * cm^2): Large positive
    ]
    # Adjust Jph and J0 bounds to be more flexible, assuming current is in mA/cm^2
    # If Jsc is typically 30 mA/cm^2, then Jph should be around that.
    # Assuming the current from Supabase is in mA/cm^2 based on solar_analyzer.py
    bounds[0] = (initial_jph * 0.1, initial_jph * 5) if initial_jph > 0 else (0.001, 100)
    bounds[1] = (1e-15, 1e-5) # J0 in mA/cm^2

    # Objective function for minimize: sum of squares of residuals
    objective_func = lambda params: np.sum(shockley_diode_residual(params, voltage, current)**2)

    try:
        result = minimize(
            objective_func,
            initial_guess,
            method='L-BFGS-B', # A good general-purpose method that handles bounds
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

        fitting_error_norm = np.sqrt(result.fun) # Root sum of squares of residuals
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

    # Calculate Power (P = V * J)
    power = voltage * current

    # Find Pmax
    pmax = np.max(power)

    # Calculate PCE
    # P_IN is in mW/cm^2. If current is in mA/cm^2 and voltage in V,
    # then Power (V*J) is in mW/cm^2.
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
        dict: A dictionary where keys are cell_ids and values are their HI.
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
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    
    if not fitting_results:
        print("No fitting results to save.")
        return

    # Prepare data for insertion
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
            # Check if response.error is a dictionary with a 'message' key
            error_message = response.error.get('message', str(response.error)) if isinstance(response.error, dict) else str(response.error)
            print(f"Error saving fitting results to Supabase: {error_message}")
    except Exception as e:
        print(f"An unexpected error occurred while saving to Supabase: {e}")

def main():
    print("Fetching I-V data from Supabase...")
    df_iv = get_supabase_data()

    if df_iv.empty:
        print("No I-V data found to analyze. Exiting.")
        return

    print(f"Fetched {len(df_iv)} I-V data points for {df_iv['cell_id'].nunique()} unique cells.")

    all_fitting_results = []
    
    # Process each cell_id for fitting
    for cell_id, cell_df in df_iv.groupby('cell_id'):
        print(f"\nAnalyzing cell_id: {cell_id}")
        
        # For fitting, we take all available voltage and current points for this cell
        voltage_data = cell_df['voltage'].values
        current_data = cell_df['current'].values

        if len(voltage_data) < 10: # Minimum points for a meaningful fit
            print(f"  Skipping fitting for cell {cell_id}: Insufficient data points ({len(voltage_data)}).")
            continue

        fitted_params, success, fitting_error_norm = fit_shockley_diode(voltage_data, current_data)

        if success and fitted_params:
            result_entry = {
                "cell_id": cell_id,
                **fitted_params,
                "fitting_error_norm": fitting_error_norm
            }
            all_fitting_results.append(result_entry)
            print(f"  Fitting successful for cell {cell_id}. Error: {fitting_error_norm:.2e}")
            print(f"    Jph: {fitted_params['Jph']:.2e}, J0: {fitted_params['J0']:.2e}, Rs: {fitted_params['Rs']:.3f}, n: {fitted_params['n']:.2f}, Rsh: {fitted_params['Rsh']:.1f}")
        else:
            print(f"  Fitting failed for cell {cell_id}.")

    # Calculate hysteresis
    print("\nCalculating Hysteresis Index...")
    hysteresis_indices = calculate_hysteresis_index(df_iv)

    # Merge hysteresis results into fitting results
    for result in all_fitting_results:
        cell_id = result["cell_id"]
        if cell_id in hysteresis_indices:
            result["HI"] = hysteresis_indices[cell_id]
            if result["HI"] is not None:
                print(f"  Hysteresis Index for cell {cell_id}: {result['HI']:.2f}%")
            else:
                print(f"  Hysteresis Index for cell {cell_id}: N/A (Insufficient data)")
        else:
            result["HI"] = None
            print(f"  Hysteresis Index for cell {cell_id}: N/A (No sweep direction data)")

    # Save all results to Supabase
    if all_fitting_results:
        print("\nSaving all analysis results to Supabase...")
        save_fitting_results_to_supabase(all_fitting_results)
    else:
        print("\nNo results to save to Supabase.")

    print("\nDiode solver analysis complete.")

if __name__ == "__main__":
    main()