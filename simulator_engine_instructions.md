To execute the `simulator_engine.py` script, please follow these steps:

1.  **Install dependencies:** If you haven't already, install the necessary Python libraries. `scipy` is required:
    ```bash
    pip install supabase-py pandas numpy scipy
    ```
2.  **Set environment variables:** The script requires your Supabase URL and anonymous key. Set them in your current shell session (these should be the same as for `solar_analyzer.py` and `diode_solver.py`):
    ```bash
    export NEXT_PUBLIC_SUPABASE_URL="https://nvzroosmbqenpzaqxqfb.supabase.co"
    export NEXT_PUBLIC_SUPABASE_ANON_KEY="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im52enJvb3NtYnFlbnB6YXF4cWZiIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc3MDk1OTY0MywiZXhwIjoyMDg2NTM1NjQzfQ.KDVTCkrZuNzMe7ncNlH0UoiGSA9Np9ZZnmSs4CjxLy1A"
    ```
    (Note: For persistent setup, consider adding these to your `.bashrc`, `.zshrc`, or equivalent profile file).
3.  **Create `pce_predictions` Supabase Table:** You *must* create a new table named `pce_predictions` in your Supabase project with the following schema. This table will store the predicted PCE values and T80:

    *   `id`: `uuid` (Primary Key, set as `is identity` and `default: gen_random_uuid()`)
    *   `created_at`: `timestamp with time zone` (set `default: now()`)
    *   `cell_id`: `text` (or `varchar` with an appropriate length)
    *   `prediction_timestamp`: `timestamp with time zone`
    *   `predicted_pce`: `float8`
    *   `predicted_t80_days`: `float8` (nullable, as T80 might not be applicable for all cells)
    *   `humidity_at_prediction`: `float8` (nullable)
    *   `temperature_at_prediction`: `float8` (nullable)

    You can create this table using the Supabase Studio UI or by running a SQL command similar to this:
    ```sql
    create table public.pce_predictions (
      id uuid not null default gen_random_uuid(),
      created_at timestamp with time zone not null default now(),
      cell_id text null,
      prediction_timestamp timestamp with time zone null,
      predicted_pce float8 null,
      predicted_t80_days float8 null,
      humidity_at_prediction float8 null,
      temperature_at_prediction float8 null,
      constraint pce_predictions_pkey primary key (id)
    );
    ```

4.  **Run the script:**
    ```bash
    python simulator_engine.py
    ```

The script will fetch stability data, perform the degradation analysis and PCE predictions, and then save the results back into your `pce_predictions` table in Supabase. It will also print progress and summary messages to your terminal.

Let me know if you encounter any issues or have further questions!
