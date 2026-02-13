# Vercel Deployment Guide

To deploy the **Solar Cell Intelligence Platform** to Vercel, follow these steps:

## 1. Environment Variables
In the Vercel dashboard, add the following environment variables:
- `NEXT_PUBLIC_SUPABASE_URL`: Your Supabase Project URL.
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`: Your Supabase Anon Key.

## 2. Supabase Configuration
Ensure your Supabase database has the following tables:

### solar_cells
- `id`: uuid (primary key)
- `name`: text
- `material`: text
- `active_area_cm2`: numeric
- `created_at`: timestamptz

### iv_measurements
- `id`: uuid (primary key)
- `cell_id`: uuid (foreign key)
- `voltage_v`: numeric
- `current_a`: numeric
- `current_density_ma_cm2`: numeric
- `scan_direction`: text (default: 'forward')
- `measured_at`: timestamptz

## 3. Build Settings
- **Framework Preset**: Next.js
- **Build Command**: `next build`
- **Output Directory**: `.next`

## 4. Post-Deployment
Once deployed, you can access the dashboard. Use the "Add Cell" or CSV upload features to start characterizing your devices.
