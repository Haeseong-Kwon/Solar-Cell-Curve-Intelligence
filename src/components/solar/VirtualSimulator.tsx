'use client';

import React, { useState, useMemo } from 'react';
import { SimulationParams, IVDataPoint } from '@/types/solar';
import { simulateSingleDiode } from '@/lib/analysis';
import IVCurveChart from './IVCurveChart';
import { Sliders, Save, RefreshCcw } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function VirtualSimulator() {
    const [params, setParams] = useState<SimulationParams>({
        rs_ohm_cm2: 1.5,
        rsh_ohm_cm2: 1500,
        n_ideality: 1.5,
        jph_ma_cm2: 22,
        temperature_k: 298.15
    });

    const simulatedData = useMemo(() => simulateSingleDiode(params), [params]);

    const handleSliderChange = (key: keyof SimulationParams, value: number) => {
        setParams(prev => ({ ...prev, [key]: value }));
    };

    return (
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
            {/* Control Panel */}
            <div className="p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm space-y-6">
                <div className="flex items-center justify-between">
                    <h3 className="text-lg font-semibold text-slate-900 dark:text-white flex items-center gap-2">
                        <Sliders className="w-5 h-5 text-indigo-500" />
                        Device Parameters
                    </h3>
                    <button
                        onClick={() => setParams({ rs_ohm_cm2: 1.5, rsh_ohm_cm2: 1500, n_ideality: 1.5, jph_ma_cm2: 22, temperature_k: 298.15 })}
                        className="p-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-lg transition-colors"
                    >
                        <RefreshCcw className="w-4 h-4 text-slate-400" />
                    </button>
                </div>

                <div className="space-y-4">
                    <ParameterSlider
                        label="Series Resistance (Rs)"
                        unit="Ω·cm²"
                        min={0} max={20} step={0.1}
                        value={params.rs_ohm_cm2}
                        onChange={(v) => handleSliderChange('rs_ohm_cm2', v)}
                    />
                    <ParameterSlider
                        label="Shunt Resistance (Rsh)"
                        unit="Ω·cm²"
                        min={100} max={5000} step={100}
                        value={params.rsh_ohm_cm2}
                        onChange={(v) => handleSliderChange('rsh_ohm_cm2', v)}
                    />
                    <ParameterSlider
                        label="Ideality Factor (n)"
                        unit=""
                        min={1} max={4} step={0.1}
                        value={params.n_ideality}
                        onChange={(v) => handleSliderChange('n_ideality', v)}
                    />
                    <ParameterSlider
                        label="Photo-current (Jph)"
                        unit="mA/cm²"
                        min={5} max={40} step={0.5}
                        value={params.jph_ma_cm2}
                        onChange={(v) => handleSliderChange('jph_ma_cm2', v)}
                    />
                </div>

                <button className="w-full flex items-center justify-center gap-2 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg font-medium transition-all shadow-md shadow-indigo-200 dark:shadow-none">
                    <Save className="w-4 h-4" />
                    Save as Draft Profile
                </button>
            </div>

            {/* Real-time Visualization */}
            <div className="xl:col-span-2">
                <IVCurveChart data={simulatedData} className="h-full" />
            </div>
        </div>
    );
}

interface ParameterSliderProps {
    label: string;
    unit: string;
    min: number;
    max: number;
    step: number;
    value: number;
    onChange: (v: number) => void;
}

function ParameterSlider({ label, unit, min, max, step, value, onChange }: ParameterSliderProps) {
    return (
        <div className="space-y-2">
            <div className="flex justify-between text-sm">
                <span className="text-slate-500 font-medium">{label}</span>
                <span className="text-slate-900 dark:text-white font-mono">
                    {value}{unit}
                </span>
            </div>
            <input
                type="range"
                min={min} max={max} step={step}
                value={value}
                onChange={(e) => onChange(parseFloat(e.target.value))}
                className="w-full h-1.5 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer accent-indigo-500"
            />
        </div>
    );
}
