'use client';

import React, { useMemo } from 'react';
import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    Legend,
    ReferenceLine
} from 'recharts';
import { StabilityPoint } from '@/types/solar';
import { predictStability } from '@/lib/analysis';
import { TrendingDown, Clock, ShieldCheck } from 'lucide-react';
import { cn } from '@/lib/utils';

interface StabilityChartProps {
    history: StabilityPoint[];
    className?: string;
}

export default function StabilityChart({ history, className }: StabilityChartProps) {
    const { points, t80 } = useMemo(() => predictStability(history), [history]);

    return (
        <div className={cn("p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm", className)}>
            <div className="flex flex-wrap items-center justify-between mb-8 gap-4">
                <div>
                    <h3 className="text-lg font-semibold text-slate-900 dark:text-white flex items-center gap-2">
                        <TrendingDown className="w-5 h-5 text-rose-500" />
                        Stability & Degradation Prediction
                    </h3>
                    <p className="text-xs text-slate-500 mt-1">Experimental PCE tracking vs AI-predicted decay</p>
                </div>

                <div className="bg-emerald-50 dark:bg-emerald-950/30 px-4 py-2 rounded-lg border border-emerald-100 dark:border-emerald-800/50">
                    <div className="text-[10px] text-emerald-600 dark:text-emerald-400 uppercase tracking-widest font-bold mb-0.5">T80 Estimate</div>
                    <div className="flex items-baseline gap-1">
                        <span className="text-xl font-bold text-emerald-700 dark:text-emerald-300">
                            {t80 === Infinity ? '∞' : Math.round(t80)}
                        </span>
                        <span className="text-xs text-emerald-600 dark:text-emerald-500 font-medium">hours</span>
                    </div>
                </div>
            </div>

            <div className="h-[300px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={points} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                        <XAxis
                            dataKey="hours"
                            label={{ value: 'Time (hours)', position: 'insideBottomRight', offset: -10, fontSize: 10 }}
                            fontSize={11}
                            stroke="#94a3b8"
                        />
                        <YAxis
                            domain={['auto', 'auto']}
                            label={{ value: 'PCE (%)', angle: -90, position: 'insideLeft', fontSize: 10 }}
                            fontSize={11}
                            stroke="#94a3b8"
                        />
                        <Tooltip
                            contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px', color: '#f8fafc' }}
                            itemStyle={{ color: '#818cf8' }}
                            formatter={(value: number | string | (number | string)[]) => [
                                typeof value === 'number' ? value.toFixed(2) + '%' : value,
                                'PCE'
                            ]}
                        />
                        <Legend verticalAlign="top" height={36} />

                        <Line
                            type="monotone"
                            dataKey="pce"
                            name="Measured PCE"
                            stroke="#6366f1"
                            strokeWidth={3}
                            dot={{ r: 4, fill: '#6366f1', strokeWidth: 2, stroke: '#fff' }}
                            data={points.filter(p => !p.isPredicted)}
                        />

                        <Line
                            type="monotone"
                            dataKey="pce"
                            name="Predicted Decay"
                            stroke="#94a3b8"
                            strokeWidth={2}
                            strokeDasharray="5 5"
                            dot={false}
                            data={points}
                        />

                        <ReferenceLine y={history[0]?.pce * 0.8} stroke="#f43f5e" strokeDasharray="3 3" label={{ value: '80% Mark', position: 'right', fill: '#f43f5e', fontSize: 10 }} />
                    </LineChart>
                </ResponsiveContainer>
            </div>

            <div className="mt-6 flex gap-4">
                <div className="flex-1 p-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg flex items-center gap-3">
                    <Clock className="w-4 h-4 text-slate-400" />
                    <div className="text-xs">
                        <span className="text-slate-500 block">Tested Duration</span>
                        <span className="font-bold text-slate-900 dark:text-white">{history[history.length - 1]?.hours}h</span>
                    </div>
                </div>
                <div className="flex-1 p-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg flex items-center gap-3">
                    <ShieldCheck className="w-4 h-4 text-slate-400" />
                    <div className="text-xs">
                        <span className="text-slate-500 block">Relative Stability</span>
                        <span className="font-bold text-emerald-500">
                            {((history[history.length - 1]?.pce / history[0]?.pce) * 100).toFixed(1)}%
                        </span>
                    </div>
                </div>
            </div>
        </div>
    );
}
