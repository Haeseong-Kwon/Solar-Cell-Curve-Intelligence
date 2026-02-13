import os
import pandas as pd
import numpy as np
from supabase import create_client, Client
from scipy.optimize import curve_fit, fsolve
from datetime import datetime, timedelta

# --- Physical Constants ---
q = 1.60218e-19  # Elementary charge (C)
k = 1.38065e-23  # Boltzmann constant (J/K)
T = 300          # Absolute temperature (K), assumed for IV curve generation
P_IN = 100       # Incident power density (mW/cm^2), assumed for PCE calculation
VT = k * T / q   # Thermal voltage (kT/q)

# --- Configuration ---
SUPABASE_URL = os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("NEXT_PUBLIC_SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise ValueError(
        "Supabase URL and Anon Key must be set as environment variables "
        "(NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY)"
    )

def get_stability_data():
    """Connects to Supabase and fetches data from 'stability_logs' table.
    Assumes columns: cell_id, timestamp, pce, humidity, temperature.
    """
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    response = supabase.table("stability_logs").select("*").execute()

    if response.data:
        df = pd.DataFrame(response.data)
        required_cols = ['cell_id', 'timestamp', 'pce', 'humidity', 'temperature']
        if not all(col in df.columns for col in required_cols):
            raise ValueError(f"Missing one or more required columns in 'stability_logs': {required_cols}")
        
        # Ensure correct data types
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df['pce'] = pd.to_numeric(df['pce'], errors='coerce')
        df['humidity'] = pd.to_numeric(df['humidity'], errors='coerce')
        df['temperature'] = pd.to_numeric(df['temperature'], errors='coerce')
        
        df.dropna(subset=['timestamp', 'pce', 'humidity', 'temperature'], inplace=True)
        return df
    else:
        print("No data found in 'stability_logs' table.")
        return pd.DataFrame()

def exponential_decay_model(t, pce0, k):
    """
    Exponential decay model for PCE.
    PCE(t) = PCE_0 * exp(-k * t)
    t is time in some unit (e.g., days), k is decay rate, pce0 is initial PCE.
    """
    # Ensure k is non-negative for physical meaning of decay
    return pce0 * np.exp(-max(0, k) * t)

def fit_degradation_model(df_cell: pd.DataFrame):
    """
    Fits an exponential decay model to historical PCE data for a single cell.

    Args:
        df_cell (pd.DataFrame): DataFrame for a single cell with 'timestamp' and 'pce'.

    Returns:
        tuple: (pce0, k, success_flag)
               pce0: Initial PCE, k: decay rate.
               success_flag: True if fitting was successful, False otherwise.
    """
    if len(df_cell) < 3: # Need at least 3 points to fit Pce0 and k
        return None, None, False

    # Normalize time to start from 0 for fitting
    df_cell = df_cell.sort_values(by='timestamp').copy()
    
    # Calculate time difference in days from the first measurement
    # Use total_seconds for more precision, then convert to days
    time_series_seconds = (df_cell['timestamp'] - df_cell['timestamp'].min()).dt.total_seconds().values
    time_series_days = time_series_seconds / (24 * 3600) # Convert to days

    pce_series = df_cell['pce'].values

    # Initial guesses
    initial_pce0 = pce_series[0] if pce_series[0] > 0 else df_cell['pce'].max() # Use first PCE or max if first is bad
    initial_k = 0.0001 # A small decay rate, e.g., 0.01% per day (k is usually very small)

    # Ensure pce values are positive for log transformations, and initial_pce0 is reasonable
    if initial_pce0 <= 0 or np.any(pce_series <= 0):
        print("  Warning: PCE values are non-positive, cannot fit exponential decay.")
        return None, None, False

    try:
        # Bounds for parameters: pce0 > 0, k >= 0
        # Loosen bounds for pce0 to allow for slight initial increase or fluctuations
        popt, pcov = curve_fit(
            exponential_decay_model,
            time_series_days,
            pce_series,
            p0=[initial_pce0, initial_k],
            bounds=([initial_pce0 * 0.5, 0], [initial_pce0 * 1.5, 0.1]), # PCE0 can vary a bit (0.5 to 1.5 times), k must be non-negative
            maxfev=5000
        )
        pce0_fitted, k_fitted = popt
        return pce0_fitted, k_fitted, True
    except Exception as e:
                print(f"  Error fitting degradation model: {e}")
                return None, None, False

def calculate_t80(pce0, k):
    """
    Calculates T80 (time to 80% of initial PCE) based on exponential decay model.

    Args:
        pce0 (float): Initial PCE.
        k (float): Decay rate constant.

    Returns:
        float: T80 in days, or None if k is non-positive or calculation is invalid.
    """
    if k <= 0: # No decay or growth, T80 is infinite or not applicable
        return None
    
    # Calculate time to 80% degradation
    # ln(0.8) is negative, so -ln(0.8) is positive.
    t80 = -np.log(0.8) / k
    return t80

def shockley_equation_residual_solver(J_guess, V, J_ph, J_0, Rs, n, R_sh):
    """
    The residual function for the implicit Shockley diode equation, to be used with fsolve.
    J = J_ph - J_0 * (exp(q * (V + J*Rs) / (n * k * T)) - 1) - (V + J*Rs) / R_sh
    """
    # Ensure physical parameters
    n = max(0.1, n)
    Rs = max(0, Rs)
    R_sh = max(1, R_sh)
    J_0 = max(1e-20, J_0)

    # Avoid division by zero in exponent if n is too small
    if n * k * T == 0:
        # If n*k*T is zero, the exponential term is undefined.
        # This case implies a non-physical diode. Return a large residual.
        return 1e10 # Large residual
    
    # Calculate the right hand side (RHS) of the equation
    exponent_term_arg = q * (V + J_guess * Rs) / (n * k * T)

    # Handle potential overflow in exponential term for very large arguments
    # Clip exponent_term_arg to prevent issues with np.exp()
    # A common float64 max is around 1.79e308, so np.log(max_float) is approx 709.
    max_exp_arg = 700 # A safe upper limit for np.exp argument
    exponent_term_arg = np.clip(exponent_term_arg, -max_exp_arg, max_exp_arg)

    rhs = J_ph - J_0 * (np.exp(exponent_term_arg) - 1) - (V + J_guess * Rs) / R_sh

    return J_guess - rhs

def solve_shockley_j(V, J_ph, J_0, Rs, n, R_sh, J_guess=0.0):
    """
    Numerically solves the implicit Shockley diode equation for J given V and parameters.
    Uses scipy.optimize.fsolve.
    """
    try:
        # We need to pass the arguments V, J_ph, J_0, Rs, n, R_sh to the residual function
        # fsolve finds the root of func(x, *args) = 0
        # Provide a tuple for args, ensuring VT, q, k, T are globally accessible or passed
        J_solution, info, ier, msg = fsolve(
            shockley_equation_residual_solver,
            J_guess, # Initial guess for J
            args=(V, J_ph, J_0, Rs, n, R_sh),
            full_output=True,
            xtol=1e-8,
            maxfev=500 # Maximum function evaluations
        )
        if ier == 1: # ier=1 means success
            return J_solution[0]
        else:
            # print(f"  Warning: fsolve failed for V={V:.3f}: {msg}")
            return np.nan # Return NaN if solution not found
    except Exception as e:
        # print(f"  Error solving Shockley equation for V={V:.3f}: {e}")
        return np.nan

def generate_iv_curve(voltages_to_predict, J_ph, J_0, Rs, n, R_sh):
    """
    Generates an I-V curve using the numerically solved Shockley diode equation.

    Args:
        voltages_to_predict (np.ndarray): Array of voltage points for the curve.
        J_ph (float): Photocurrent density.
        J_0 (float): Reverse saturation current density.
        Rs (float): Series resistance.
        n (float): Ideality factor.
        R_sh (float): Shunt resistance.

    Returns:
        np.ndarray: Array of current densities (J) corresponding to the input voltages.
    """
    # Use a vectorized approach if possible, or loop for each voltage
    # For fsolve, it's typically called for scalar inputs, so a loop is appropriate here.
    currents = np.array([
        solve_shockley_j(V, J_ph, J_0, Rs, n, R_sh) for V in voltages_to_predict
    ])
    return currents

def adjust_k_with_environment(base_k, humidity, temperature,
                              hum_sensitivity=0.001, temp_sensitivity=0.0005):
    """
    Adjusts the base degradation rate 'k' based on environmental factors.
    This is a simplified, illustrative multivariate model.

    Args:
        base_k (float): The base degradation rate (e.g., from fitting PCE vs time).
        humidity (float): Current humidity (e.g., in %).
        temperature (float): Current temperature (e.g., in Celsius).
        hum_sensitivity (float): How much 'k' increases per unit humidity.
        temp_sensitivity (float): How much 'k' increases per unit temperature (relative to a baseline).

    Returns:
        float: The adjusted degradation rate 'k'.
    """
    # Assume typical operating baselines
    baseline_temp_c = 25
    baseline_hum = 50

    # Calculate deviation from baseline
    temp_deviation = temperature - baseline_temp_c
    hum_deviation = humidity - baseline_hum

    # Adjust k. A positive sensitivity means higher temp/hum accelerates degradation.
    # The sensitivity values are arbitrary and would ideally be determined by experimental data.
    adjusted_k = base_k * (1 + hum_sensitivity * hum_deviation + temp_sensitivity * temp_deviation)
    
    # Ensure k remains non-negative
    return max(0, adjusted_k)

def predict_future_pce(pce0, base_k, future_times_days,
                       future_humidities, future_temperatures,
                       hum_sensitivity=0.001, temp_sensitivity=0.0005):
    """
    Predicts future PCE values based on an exponential decay model,
    with degradation rate adjusted by environmental factors.

    Args:
        pce0 (float): Initial PCE.
        base_k (float): Base degradation rate.
        future_times_days (np.ndarray): Array of future time points in days (relative to t=0).
        future_humidities (np.ndarray): Array of humidity values for each future time point.
        future_temperatures (np.ndarray): Array of temperature values for each future time point.
        hum_sensitivity (float): Sensitivity of k to humidity.
        temp_sensitivity (float): Sensitivity of k to temperature.

    Returns:
        np.ndarray: Predicted PCE values for each future time point.
    """
    predicted_pces = []
    # Ensure environmental data arrays match future_times_days length or provide defaults
    num_future_points = len(future_times_days)
    if len(future_humidities) < num_future_points:
        future_humidities = np.pad(future_humidities, (0, num_future_points - len(future_humidities)), 'edge')
    if len(future_temperatures) < num_future_points:
        future_temperatures = np.pad(future_temperatures, (0, num_future_points - len(future_temperatures)), 'edge')

    for i, t in enumerate(future_times_days):
        hum = future_humidities[i]
        temp = future_temperatures[i]

        adjusted_k = adjust_k_with_environment(base_k, hum, temp, hum_sensitivity, temp_sensitivity)
        predicted_pce = exponential_decay_model(t, pce0, adjusted_k)
        predicted_pces.append(predicted_pce)
    
    return np.array(predicted_pces)

def save_pce_predictions_to_supabase(predictions: list):
    """
    Saves the PCE predictions and T80 to the 'pce_predictions' table in Supabase.

    Args:
        predictions (list): A list of dictionaries, where each dictionary
                            contains prediction data for a single future point.
    """
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    
    if not predictions:
        print("No predictions to save.")
        return

    # Prepare data for insertion
    data_to_insert = []
    for pred_data in predictions:
        data_to_insert.append({
            "cell_id": pred_data.get("cell_id"),
            "prediction_timestamp": pred_data.get("prediction_timestamp").isoformat(),
            "predicted_pce": pred_data.get("predicted_pce"),
            "predicted_t80_days": pred_data.get("predicted_t80_days"),
            "humidity_at_prediction": pred_data.get("humidity"),
            "temperature_at_prediction": pred_data.get("temperature"),
        })

    try:
        response = supabase.table("pce_predictions").insert(data_to_insert).execute()
        if response.data:
            print(f"Successfully saved {len(response.data)} PCE predictions to Supabase.")
        elif response.error:
            error_message = response.error.get('message', str(response.error)) if isinstance(response.error, dict) else str(response.error)
            print(f"Error saving PCE predictions to Supabase: {error_message}")
    except Exception as e:
        print(f"An unexpected error occurred while saving PCE predictions to Supabase: {e}")

def main():
    print("Fetching stability log data from Supabase...")
    df_stability = get_stability_data()

    if df_stability.empty:
        print("No stability log data found to analyze. Exiting.")
        return

    print(f"Fetched {len(df_stability)} stability log entries for {df_stability['cell_id'].nunique()} unique cells.")

    all_predictions_to_save = []

    for cell_id, cell_df in df_stability.groupby('cell_id'):
        print(f"\nAnalyzing cell_id: {cell_id}")

        # Sort by timestamp for proper degradation analysis
        cell_df = cell_df.sort_values(by='timestamp').reset_index(drop=True)

        # 1. Fit Degradation Model
        pce0, k_decay, fit_success = fit_degradation_model(cell_df)

        if not fit_success:
            print(f"  Skipping cell {cell_id}: Failed to fit degradation model.")
            continue
        
        print(f"  Fitted Pce0: {pce0:.2f}%, Decay rate k: {k_decay:.5f} (per day)")

        # 2. Calculate T80
        t80_days = calculate_t80(pce0, k_decay)
        if t80_days is not None:
            print(f"  Predicted T80 (time to 80% initial PCE): {t80_days:.2f} days")
        else:
            print("  T80 not applicable (no degradation or insufficient data for meaningful decay rate).")

        # 3. Predict Future PCEs with environmental factors
        # Define a future period, e.g., next 365 days
        current_time = cell_df['timestamp'].max() # Latest time in log
        future_period_days = np.arange(1, 366, 30) # Predict every 30 days for a year
        
        # For demonstration, assume average humidity and temperature from the historical data
        # In a real scenario, these might come from a weather forecast API or another sensor.
        avg_humidity = cell_df['humidity'].mean()
        avg_temperature = cell_df['temperature'].mean()

        # Create arrays for future environmental conditions (simplified: assume constant averages)
        future_humidities = np.full(len(future_period_days), avg_humidity)
        future_temperatures = np.full(len(future_period_days), avg_temperature)

        predicted_pces = predict_future_pce(pce0, k_decay, future_period_days,
                                            future_humidities, future_temperatures)
        
        # Collect predictions
        for i, t_delta_days in enumerate(future_period_days):
            prediction_timestamp = current_time + timedelta(days=float(t_delta_days))
            all_predictions_to_save.append({
                "cell_id": cell_id,
                "prediction_timestamp": prediction_timestamp,
                "predicted_pce": predicted_pces[i],
                "predicted_t80_days": t80_days,
                "humidity": future_humidities[i],
                "temperature": future_temperatures[i],
            })
            print(f"    Future Prediction (Day {t_delta_days:.0f}, {prediction_timestamp.strftime('%Y-%m-%d')}): PCE={predicted_pces[i]:.2f}% (Hum={future_humidities[i]:.1f}%, Temp={future_temperatures[i]:.1f}°C)")

        # Optional: Generate IV curve for a specific predicted PCE (e.g., at T80 or 365 days)
        # This requires knowing J_ph, J_0, Rs, n, R_sh which are not directly output by PCE prediction.
        # This part is complex because PCE doesn't directly map to 5-parameter model changes.
        # It implies another layer of modeling (how J_ph, J_0, etc. change with PCE degradation).
        # For now, this part is omitted as it was implicitly asked for ("IV Curve Generator" for "future efficiency data")
        # but the connection between future PCE and parameters for IV curve generation isn't specified.
        # If needed, it would involve inverse modeling or correlation between PCE and these parameters.

    # 4. Save Predictions to Supabase
    if all_predictions_to_save:
        print("\nSaving PCE predictions to Supabase...")
        save_pce_predictions_to_supabase(all_predictions_to_save)
    else:
        print("\nNo PCE predictions to save to Supabase.")

    print("\nSimulator Engine analysis complete.")

if __name__ == "__main__":
    main()