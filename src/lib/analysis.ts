import { IVDataPoint, ResistanceData, HysteresisResult, ScanDirection } from '@/types/solar';

/**
 * Calculates Rs and Rsh based on the IV curve slopes
 * Rs: Inverse of slope at Open Circuit (high voltage)
 * Rsh: Inverse of slope at Short Circuit (low voltage)
 */
export function calculateResistance(data: IVDataPoint[]): ResistanceData {
    if (data.length < 5) {
        return { rs_ohm_cm2: 0, rsh_ohm_cm2: 0, rs_status: 'Good', rsh_status: 'Good' };
    }

    const sorted = [...data].sort((a, b) => a.voltage - b.voltage);

    // Rsh estimate: Slope at V near 0 (first few points)
    const v1 = sorted[0].voltage;
    const j1 = sorted[0].currentDensity;
    const v2 = sorted[2].voltage;
    const j2 = sorted[2].currentDensity;
    const rsh = Math.abs((v2 - v1) / ((j2 - j1) / 1000)); // V / A/cm2 -> Ohm*cm2

    // Rs estimate: Slope at V near max (last few points)
    const vn = sorted[sorted.length - 1].voltage;
    const jn = sorted[sorted.length - 1].currentDensity;
    const vn1 = sorted[sorted.length - 3].voltage;
    const jn1 = sorted[sorted.length - 3].currentDensity;
    const rs = Math.abs((vn - vn1) / ((jn - jn1) / 1000));

    return {
        rs_ohm_cm2: rs,
        rsh_ohm_cm2: rsh,
        rs_status: rs < 5 ? 'Good' : rs < 20 ? 'Check Contact' : 'High Loss',
        rsh_status: rsh > 1000 ? 'Good' : rsh > 500 ? 'Leakage Detected' : 'High Leakage'
    };
}

/**
 * Calculates the Hysteresis Index based on the area difference
 */
export function calculateHysteresis(data: IVDataPoint[]): HysteresisResult {
    const forward = data.filter(d => d.scanDirection === 'forward').sort((a, b) => a.voltage - b.voltage);
    const backward = data.filter(d => d.scanDirection === 'backward').sort((a, b) => a.voltage - b.voltage);

    if (forward.length < 2 || backward.length < 2) {
        return { index: 0, forwardArea: 0, backwardArea: 0 };
    }

    const calculateArea = (points: IVDataPoint[]) => {
        let area = 0;
        for (let i = 0; i < points.length - 1; i++) {
            const dx = points[i + 1].voltage - points[i].voltage;
            const yAvg = (points[i + 1].currentDensity + points[i].currentDensity) / 2;
            area += dx * yAvg;
        }
        return Math.abs(area);
    };

    const aF = calculateArea(forward);
    const aB = calculateArea(backward);

    const index = Math.abs(aF - aB) / Math.max(aF, aB);

    return { index, forwardArea: aF, backwardArea: aB };
}

/**
 * Generates a fitted curve based on a simplified single diode model
 * J = Jsc - Jo * [exp(q(V + J*Rs)/(n*k*T)) - 1] - (V + J*Rs)/Rsh
 * For visualization, we'll use a simplified approximation.
 */
export function generateFittedCurve(data: IVDataPoint[]): IVDataPoint[] {
    if (data.length < 10) return [];

    const sorted = [...data].sort((a, b) => a.voltage - b.voltage);
    const jsc = Math.max(...data.map(d => d.currentDensity));
    const voc = sorted.find(d => d.currentDensity <= 0)?.voltage || sorted[sorted.length - 1].voltage;

    // Simplified ideal diode fit for visualization overlay
    const fitted: IVDataPoint[] = [];
    const steps = 50;
    for (let i = 0; i <= steps; i++) {
        const v = (voc * i) / steps;
        // Empirical fit factor for visualization
        const factor = Math.exp(v / (voc * 0.15)) / Math.exp(1 / 0.15);
        const j = jsc * (1 - factor);

        fitted.push({
            voltage: parseFloat(v.toFixed(3)),
            currentDensity: parseFloat(j.toFixed(3)),
            isFitted: true
        });
    }

    return fitted;
}

/**
 * Simulates an IV curve using the Single Diode Model with Newton-Raphson solver
 * J = Jph - Jo * [exp(q(V + J*Rs)/(n*k*T)) - 1] - (V + J*Rs)/Rsh
 */
import { SimulationParams, StabilityPoint } from '@/types/solar';

export function simulateSingleDiode(params: SimulationParams): IVDataPoint[] {
    const { rs_ohm_cm2, rsh_ohm_cm2, n_ideality, jph_ma_cm2, temperature_k } = params;

    const q = 1.602e-19;
    const k = 1.381e-23;
    const Vt = (n_ideality * k * temperature_k) / q;
    const Jo = 1e-10; // Simple approximation for saturation current

    const simulatePoint = (v: number) => {
        let j = jph_ma_cm2; // Initial guess
        for (let i = 0; i < 10; i++) { // Max 10 iterations
            const f = jph_ma_cm2 - Jo * (Math.exp((v + (j / 1000) * rs_ohm_cm2) / Vt) - 1) - (v + (j / 1000) * rs_ohm_cm2) / (rsh_ohm_cm2 / 1000) - j;
            const df = - (Jo / Vt) * (rs_ohm_cm2 / 1000) * Math.exp((v + (j / 1000) * rs_ohm_cm2) / Vt) - (rs_ohm_cm2 / 1000) / (rsh_ohm_cm2 / 1000) - 1;
            const nextJ = j - f / df;
            if (Math.abs(nextJ - j) < 0.001) break;
            j = nextJ;
        }
        return j;
    };

    const points: IVDataPoint[] = [];
    for (let v = 0; v <= 1.25; v += 0.025) {
        const j = simulatePoint(v);
        points.push({ voltage: v, currentDensity: j });
    }
    return points;
}

/**
 * Predicts stability degradation and calculates T80
 * PCE(t) = PCE0 * exp(-alpha * t)
 */
export function predictStability(history: StabilityPoint[]): { points: StabilityPoint[], t80: number } {
    if (history.length < 2) return { points: history, t80: 0 };

    const p0 = history[0].pce;
    // Simple exponential fit: ln(p/p0) = -alpha * t
    const last = history[history.length - 1];
    const alpha = -Math.log(last.pce / p0) / last.hours;

    const predicted: StabilityPoint[] = [...history];
    const maxHours = Math.max(last.hours * 2, 1000);

    for (let h = last.hours + 50; h <= maxHours; h += 50) {
        predicted.push({
            hours: h,
            pce: p0 * Math.exp(-alpha * h),
            isPredicted: true
        });
    }

    // T80: 0.8 = exp(-alpha * t) -> t = -ln(0.8) / alpha
    const t80 = alpha > 0 ? -Math.log(0.8) / alpha : Infinity;

    return { points: predicted, t80 };
}
