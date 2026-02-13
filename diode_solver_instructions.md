To execute the `diode_solver.py` script, please follow these steps:

1.  **Install dependencies:** If you haven't already, install the necessary Python libraries. `scipy` is a new addition:
    ```bash
    pip install supabase-py pandas numpy scipy
    ```
2.  **Set environment variables:** The script requires your Supabase URL and anonymous key. Set them in your current shell session (these should be the same as for `solar_analyzer.py`):
    ```bash
    export NEXT_PUBLIC_SUPABASE_URL="https://nvzroosmbqenpzaqxqfb.supabase.co"
    export NEXT_PUBLIC_SUPABASE_ANON_KEY="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im52enJvb3NtYnFlbnB6YXF4cWZiIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc3MDk1OTY0MywiZXhwIjoyMDg2NTM1NjQzfQ.KDVTCkrZuNzMe7ncNlH0UoiGSA9Np9ZnmSs4CjxLy1A"
    ```
    (Note: For persistent setup, consider adding these to your `.bashrc`, `.zshrc`, or equivalent profile file).
3.  **Create `iv_fitting_results` Supabase Table:** You *must* create a new table named `iv_fitting_results` in your Supabase project with the following schema. This table will store the output of the fitting and hysteresis calculations:

    *   `id`: `uuid` (Primary Key, set as `is identity` and `default: gen_random_uuid()`)
    *   `created_at`: `timestamp with time zone` (set `default: now()`)
    *   `cell_id`: `text` (or `varchar` with an appropriate length)
    *   `J_ph`: `float8`
    *   `J_0`: `float8`
    *   `Rs`: `float8`
    *   `n`: `float8`
    *   `R_sh`: `float8`
    *   `HI`: `float8` (nullable)
    *   `fitting_error`: `float8`

    You can create this table using the Supabase Studio UI or by running a SQL command similar to this:
    ```sql
    create table public.iv_fitting_results (
      id uuid not null default gen_random_uuid(),
      created_at timestamp with time zone not null default now(),
      cell_id text null,
      J_ph float8 null,
      J_0 float8 null,
      Rs float8 null,
      n float8 null,
      R_sh float8 null,
      HI float8 null,
      fitting_error float8 null,
      constraint iv_fitting_results_pkey primary key (id)
    );
    ```

4.  **Run the script:**
    ```bash
    python diode_solver.py
    ```

The script will fetch data, perform the analysis (fitting and hysteresis calculation), and then save the results back into your `iv_fitting_results` table in Supabase. It will also print progress and summary messages to your terminal.

Let me know if you encounter any issues or have further questions!
