'use client';

import React, { useMemo, useState } from 'react';
import {
    ComposedChart,
    Line,
    Scatter,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    Legend,
    Cell
} from 'recharts';
import { IVDataPoint } from '@/types/solar';
import { cn } from '@/lib/utils';

interface IVCurveChartProps {
    data: IVDataPoint[];
    fittedData?: IVDataPoint[];
    className?: string;
}

export default function IVCurveChart({ data, fittedData = [], className }: IVCurveChartProps) {
    const [invertQuadrant, setInvertQuadrant] = useState(true);
    const [showFitted, setShowFitted] = useState(true);

    const processPoints = (points: IVDataPoint[]) => {
        return points.map((point) => ({
            ...point,
            currentDensity: invertQuadrant ? -point.currentDensity : point.currentDensity,
        }));
    };

    const forwardData = useMemo(() => processPoints(data.filter(d => d.scanDirection === 'forward' || !d.scanDirection)), [data, invertQuadrant]);
    const backwardData = useMemo(() => processPoints(data.filter(d => d.scanDirection === 'backward')), [data, invertQuadrant]);
    const processedFitted = useMemo(() => processPoints(fittedData), [fittedData, invertQuadrant]);

    return (
        <div className={cn("p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm", className)}>
            <div className="flex flex-wrap items-center justify-between mb-6 gap-4">
                <div>
                    <h3 className="text-lg font-semibold text-slate-900 dark:text-white">I-V Characteristics</h3>
                    <p className="text-xs text-slate-500 mt-1">Measured data vs theoretical diode model</p>
                </div>
                <div className="flex items-center gap-6">
                    <label className="flex items-center cursor-pointer gap-2">
                        <input
                            type="checkbox"
                            checked={invertQuadrant}
                            onChange={(e) => setInvertQuadrant(e.target.checked)}
                            className="w-4 h-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-600"
                        />
                        <span className="text-sm font-medium text-slate-700 dark:text-slate-300">Flip to 1st Quad</span>
                    </label>
                    <label className="flex items-center cursor-pointer gap-2">
                        <input
                            type="checkbox"
                            checked={showFitted}
                            onChange={(e) => setShowFitted(e.target.checked)}
                            className="w-4 h-4 rounded border-slate-300 text-emerald-600 focus:ring-emerald-600"
                        />
                        <span className="text-sm font-medium text-slate-700 dark:text-slate-300">Show Fit</span>
                    </label>
                </div>
            </div>

            <div className="h-[400px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart margin={{ top: 10, right: 30, left: 10, bottom: 20 }}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                        <XAxis
                            dataKey="voltage"
                            type="number"
                            domain={['auto', 'auto']}
                            label={{ value: 'Voltage (V)', position: 'bottom', offset: 0 }}
                            stroke="#64748b"
                            fontSize={12}
                        />
                        <YAxis
                            label={{ value: 'J (mA/cm²)', angle: -90, position: 'insideLeft', offset: 0 }}
                            stroke="#64748b"
                            fontSize={12}
                            domain={['auto', 'auto']}
                        />
                        <Tooltip
                            contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px', color: '#f8fafc' }}
                            itemStyle={{ color: '#818cf8' }}
                            formatter={(value: number | string | (number | string)[]) => [
                                typeof value === 'number' ? value.toFixed(4) : value,
                                'J (mA/cm²)'
                            ]}
                            labelFormatter={(label) => `V: ${label}V`}
                        />
                        <Legend verticalAlign="top" height={36} />

                        {showFitted && (
                            <Line
                                data={processedFitted}
                                type="monotone"
                                dataKey="currentDensity"
                                name="Diode Model (Fit)"
                                stroke="#10b981"
                                strokeWidth={2}
                                dot={false}
                                strokeDasharray="5 5"
                            />
                        )}

                        <Scatter
                            data={forwardData}
                            dataKey="currentDensity"
                            name={backwardData.length > 0 ? "Measured (Forward)" : "Measured"}
                            fill="#6366f1"
                            line={false}
                            shape="circle"
                        />

                        {backwardData.length > 0 && (
                            <Scatter
                                data={backwardData}
                                dataKey="currentDensity"
                                name="Measured (Backward)"
                                fill="#f43f5e"
                                line={false}
                                shape="cross"
                            />
                        )}
                    </ComposedChart>
                </ResponsiveContainer>
            </div>
        </div>
    );
}
