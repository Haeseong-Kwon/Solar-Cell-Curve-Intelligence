
const q = 1.602e-19;
const k = 1.381e-23;
const Jo = 1e-10;

function simulateSingleDiode(params) {
    const { rs_ohm_cm2, rsh_ohm_cm2, n_ideality, jph_ma_cm2, temperature_k } = params;
    const Vt = (n_ideality * k * temperature_k) / q;

    const simulatePoint = (v) => {
        let j = jph_ma_cm2;
        for (let i = 0; i < 10; i++) {
            const f = jph_ma_cm2 - Jo * (Math.exp((v + (j / 1000) * rs_ohm_cm2) / Vt) - 1) - (v + (j / 1000) * rs_ohm_cm2) / (rsh_ohm_cm2 / 1000) - j;
            const df = - (Jo / Vt) * (rs_ohm_cm2 / 1000) * Math.exp((v + (j / 1000) * rs_ohm_cm2) / Vt) - (rs_ohm_cm2 / 1000) / (rsh_ohm_cm2 / 1000) - 1;
            const nextJ = j - f / df;
            if (isNaN(nextJ)) return j;
            if (Math.abs(nextJ - j) < 0.001) break;
            j = nextJ;
        }
        return j;
    };

    const points = [];
    for (let v = 0; v <= 1.25; v += 0.2) {
        const j = simulatePoint(v);
        points.push({ voltage: v, currentDensity: j });
    }
    return points;
}

const params = {
    rs_ohm_cm2: 1.5,
    rsh_ohm_cm2: 1500,
    n_ideality: 1.5,
    jph_ma_cm2: 22,
    temperature_k: 298.15
};

console.log(JSON.stringify(simulateSingleDiode(params), null, 2));
