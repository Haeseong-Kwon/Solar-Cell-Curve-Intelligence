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

def get_supabase_client():
    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)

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

def get_pce_predictions():
    """Fetches data from 'pce_predictions' table.
    Filters to get the latest prediction for each cell_id.
    """
    supabase = get_supabase_client()
    response = supabase.table("pce_predictions").select("*").execute()
    if response.data:
        df = pd.DataFrame(response.data)
        df['cell_id'] = df['cell_id'].astype(str) # Ensure cell_id is string for merging
        df['prediction_timestamp'] = pd.to_datetime(df['prediction_timestamp'])
        
        # Get the latest prediction for each cell_id
        latest_predictions = df.loc[df.groupby('cell_id')['prediction_timestamp'].idxmax()]
        return latest_predictions
    else:
        print("No data found in 'pce_predictions' table.")
        return pd.DataFrame()

def main():
    print("Fetching IV fitting results...")
    df_fitting = get_fitting_results()

    print("Fetching PCE predictions...")
    df_predictions = get_pce_predictions()

    if df_fitting.empty and df_predictions.empty:
        print("No data available from either table. Exiting.")
        return

    # Join the dataframes on cell_id
    # Use an outer join to keep all cell_ids even if they don't have both fitting and prediction data
    combined_df = pd.merge(df_fitting, df_predictions, on='cell_id', how='outer', suffixes=('_fit', '_pred'))

    if combined_df.empty:
        print("No combined data available. Exiting.")
        return

    print(f"Successfully combined data for {len(combined_df)} unique cells.")
    
    # Generate and print summary reports
    summary_reports = generate_summary_report(combined_df)
    for report in summary_reports:
        print(report)

if __name__ == "__main__":
    main()

def generate_summary_report(combined_df: pd.DataFrame):
    """
    Generates a human-readable summary report of the physical health state for each cell.
    """
    reports = []
    if combined_df.empty:
        return ["No data to generate summary reports."]

    for index, row in combined_df.iterrows():
        cell_id = row['cell_id']
        report = f"--- Cell ID: {cell_id} ---\n"
        
        # Diode Fitting Results
        report += "IV Fitting Parameters:\n"
        J_ph = row.get('J_ph')
        J_0 = row.get('J_0')
        Rs = row.get('Rs')
        n = row.get('n')
        R_sh = row.get('R_sh')
        fitting_error = row.get('fitting_error')

        if pd.notna(J_ph): report += f"  Photocurrent (Jph): {J_ph:.2e} A/cm^2\n"
        if pd.notna(J_0): report += f"  Saturation Current (J0): {J_0:.2e} A/cm^2\n"
        
        if pd.notna(Rs):
            report += f"  Series Resistance (Rs): {Rs:.3f} Ohm.cm^2 - "
            if Rs > 1.0: report += "Potentially high (suggests contact issues or resistive losses).\n"
            elif Rs < 0.1: report += "Very low (good contacts).\n"
            else: report += "Acceptable.\n"
        else: report += "  Series Resistance (Rs): N/A\n"

        if pd.notna(R_sh):
            report += f"  Shunt Resistance (Rsh): {R_sh:.1f} Ohm.cm^2 - "
            if R_sh < 1000: report += "Low (indicates significant leakage current or defects).\n"
            elif R_sh > 10000: report += "High (good, low leakage).\n"
            else: report += "Acceptable.\n"
        else: report += "  Shunt Resistance (Rsh): N/A\n"

        if pd.notna(n):
            report += f"  Ideality Factor (n): {n:.2f} - "
            if n < 1.0 or n > 2.0: report += "Non-ideal (suggests complex recombination mechanisms or other effects).\n"
            elif n >= 1.0 and n <= 1.2: report += "Close to ideal diode behavior.\n"
            else: report += "Acceptable.\n"
        else: report += "  Ideality Factor (n): N/A\n"

        if pd.notna(fitting_error): report += f"  Fitting Error (RMSE): {fitting_error:.2e}\n"
        else: report += "  Fitting Error: N/A\n"

        # PCE Prediction Results
        report += "\nPCE Prediction & Stability:\n"
        predicted_pce = row.get('predicted_pce')
        predicted_t80_days = row.get('predicted_t80_days')
        HI = row.get('HI')
        prediction_timestamp = row.get('prediction_timestamp')

        if pd.notna(predicted_pce): report += f"  Latest Predicted PCE: {predicted_pce:.2f}%\n"
        else: report += "  Latest Predicted PCE: N/A\n"

        if pd.notna(predicted_t80_days):
            report += f"  Predicted T80 Lifetime: {predicted_t80_days:.2f} days - "
            if predicted_t80_days < 100: report += "Short predicted lifespan (poor stability).\n"
            elif predicted_t80_days > 1000: report += "Long predicted lifespan (good stability).\n"
            else: report += "Moderate predicted lifespan.\n"
        else: report += "  Predicted T80 Lifetime: N/A (Insufficient data for degradation model).\n"

        if pd.notna(HI):
            report += f"  Hysteresis Index (HI): {HI:.2f}% - "
            if HI > 5.0: report += "High (significant hysteresis, may affect performance or stability).\n"
            elif HI < 1.0: report += "Low (good, stable operation).\n"
            else: report += "Moderate.\n"
        else: report += "  Hysteresis Index (HI): N/A (No sweep data for hysteresis calculation).\n"
        
        if pd.notna(prediction_timestamp):
            report += f"  Prediction made for: {prediction_timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
        else: report += "  Prediction made for: N/A\n"


        reports.append(report)
    return reports

if __name__ == "__main__":
    main()
