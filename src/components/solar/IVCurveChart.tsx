'use client';

import React, { useMemo, useState } from 'react';
import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    Legend,
} from 'recharts';
import { IVDataPoint } from '@/types/solar';
import { cn } from '@/lib/utils';

interface IVCurveChartProps {
    data: IVDataPoint[];
    className?: string;
}

export default function IVCurveChart({ data, className }: IVCurveChartProps) {
    const [invertQuadrant, setInvertQuadrant] = useState(true);

    const processedData = useMemo(() => {
        if (!invertQuadrant) return data;
        return data.map((point) => ({
            ...point,
            currentDensity: -point.currentDensity, // Flip sign for 4th to 1st quadrant
        }));
    }, [data, invertQuadrant]);

    return (
        <div className={cn("p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm", className)}>
            <div className="flex items-center justify-between mb-6">
                <h3 className="text-lg font-semibold text-slate-900 dark:text-white">I-V Curve Visualization</h3>
                <div className="flex items-center gap-3">
                    <label className="flex items-center cursor-pointer gap-2">
                        <input
                            type="checkbox"
                            checked={invertQuadrant}
                            onChange={(e) => setInvertQuadrant(e.target.checked)}
                            className="w-4 h-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-600"
                        />
                        <span className="text-sm font-medium text-slate-700 dark:text-slate-300">
                            Flip to 1st Quadrant
                        </span>
                    </label>
                </div>
            </div>

            <div className="h-[400px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={processedData} margin={{ top: 10, right: 30, left: 10, bottom: 20 }}>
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
                            label={{ value: 'Current Density (mA/cm²)', angle: -90, position: 'insideLeft', offset: 0 }}
                            stroke="#64748b"
                            fontSize={12}
                        />
                        <Tooltip
                            contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px', color: '#f8fafc' }}
                            itemStyle={{ color: '#818cf8' }}
                            formatter={(value: number) => [value.toFixed(4), 'J (mA/cm²)']}
                            labelFormatter={(label) => `V: ${label}V`}
                        />
                        <Legend verticalAlign="top" height={36} />
                        <Line
                            type="monotone"
                            dataKey="currentDensity"
                            name="Current Density"
                            stroke="#6366f1"
                            strokeWidth={2}
                            dot={false}
                            activeDot={{ r: 4 }}
                        />
                    </LineChart>
                </ResponsiveContainer>
            </div>
        </div>
    );
}
