This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

# Solar Cell Intelligence Platform

An advanced laboratory characterization suite for next-generation photovoltaics.

## 🔬 Physics & Engineering Logic

### 1. Diode Characterization
The platform utilizes the **Single Diode Model** to extract device physics from I-V measurements:
$$J = J_{ph} - J_0 \left[ \exp\left( \frac{q(V + J R_s)}{n k T} \right) - 1 \right] - \frac{V + J R_s}{R_{sh}}$$
- **Series Resistance ($R_s$)**: Extracted from the slope near $V_{oc}$.
- **Shunt Resistance ($R_{sh}$)**: Calculated from the slope near $J_{sc}$ to detect leakage.
- **Ideality Factor ($n$)**: Determines the recombination mechanisms within the junction.

### 2. AI-Powered Predictive Analytics
- **Degradation Modeling**: Uses exponential decay fitting to predict the T80 lifetime (time to 80% efficiency).
- **Hysteresis Analysis**: Quantifies charging effects and ion migration in perovskite cells by calculating the integral area difference between bi-directional scans.

## 🚀 Key Features

- **Virtual Simulator**: Physics-based digital twin for prototype exploration.
- **Bi-directional Scan Support**: Full characterization of hysteresis effects.
- **Professional PDF Reporting**: Automated synthesis of research-grade reports.
- **Multi-Cell Comparison**: Overlay analysis for benchmark evaluation.

## 🛠 Tech Stack
- **Framework**: Next.js 14, TypeScript
- **Styling**: Tailwind CSS (Glassmorphism Design System)
- **Database**: Supabase (PostgreSQL + Real-time)
- **Visualization**: Recharts, jspdf, html2canvas

## 📦 Deployment Guide

1. Clone the repository.
2. Setup Supabase project and apply `schema.sql`.
3. Configure `.env.local` with `NEXT_PUBLIC_SUPABASE_URL` and `ANON_KEY`.
4. Run `npm install && npm run dev`.
5. Deploy to Vercel with one click.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
