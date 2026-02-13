'use client';

import React, { useState, useEffect, useMemo } from 'react';
import { supabase } from '@/lib/supabase';
import { SolarCell, IVDataPoint } from '@/types/solar';
import { ComposedChart, Line, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { Layers, Check, X, ArrowUpRight, ArrowDownRight } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function ComparisonView() {
    const [cells, setCells] = useState<SolarCell[]>([]);
    const [selectedIds, setSelectedIds] = useState<string[]>([]);
    const [comparisonData, setComparisonData] = useState<Record<string, IVDataPoint[]>>({});
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        async function fetchCells() {
            const { data } = await supabase.from('solar_cells').select('*');
            if (data) setCells(data);
            setLoading(false);
        }
        fetchCells();
    }, []);

    const toggleCell = async (id: string) => {
        if (selectedIds.includes(id)) {
            setSelectedIds(prev => prev.filter(i => i !== id));
            const newData = { ...comparisonData };
            delete newData[id];
            setComparisonData(newData);
        } else {
            setSelectedIds(prev => [...prev, id]);
            const { data } = await supabase
                .from('iv_measurements')
                .select('*')
                .eq('cell_id', id)
                .order('voltage_v', { ascending: true });

            if (data) {
                setComparisonData(prev => ({
                    ...prev,
                    [id]: data.map((m: any) => ({
                        voltage: m.voltage_v,
                        currentDensity: -m.current_density_ma_cm2, // Default to 1st quad for comparison
                    }))
                }));
            }
        }
    };

    const colors = ['#6366f1', '#f43f5e', '#10b981', '#f59e0b', '#8b5cf6'];

    return (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            {/* Selection Sidebar */}
            <div className="lg:col-span-1 p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
                <h3 className="text-lg font-semibold flex items-center gap-2">
                    <Layers className="w-5 h-5 text-indigo-500" />
                    Select Devices
                </h3>
                <div className="space-y-2">
                    {cells.map(cell => (
                        <button
                            key={cell.id}
                            onClick={() => toggleCell(cell.id)}
                            className={cn(
                                "w-full flex items-center justify-between p-3 rounded-lg border text-sm transition-all",
                                selectedIds.includes(cell.id)
                                    ? "border-indigo-500 bg-indigo-50 dark:bg-indigo-950/30 text-indigo-700 dark:text-indigo-300"
                                    : "border-slate-100 dark:border-slate-800 hover:border-slate-300"
                            )}
                        >
                            <span className="truncate">{cell.name}</span>
                            {selectedIds.includes(cell.id) ? <Check className="w-4 h-4" /> : <div className="w-4 h-4" />}
                        </button>
                    ))}
                </div>
            </div>

            {/* Overlay Chart */}
            <div className="lg:col-span-3 p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm min-h-[500px]">
                <h3 className="text-lg font-semibold mb-6">Overlay Analysis</h3>
                {selectedIds.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-[400px] text-slate-400">
                        <Layers className="w-12 h-12 mb-4 opacity-20" />
                        <p>Select devices from the sidebar to compare</p>
                    </div>
                ) : (
                    <div className="h-[400px] w-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart margin={{ top: 10, right: 30, left: 10, bottom: 20 }}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                                <XAxis
                                    dataKey="voltage"
                                    type="number"
                                    domain={['auto', 'auto']}
                                    label={{ value: 'Voltage (V)', position: 'bottom', offset: 0, fontSize: 10 }}
                                    fontSize={11}
                                    stroke="#94a3b8"
                                />
                                <YAxis
                                    label={{ value: 'J (mA/cm²)', angle: -90, position: 'insideLeft', offset: 0, fontSize: 10 }}
                                    fontSize={11}
                                    stroke="#94a3b8"
                                />
                                <Tooltip
                                    contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px', color: '#f8fafc' }}
                                    itemStyle={{ fontSize: '12px' }}
                                />
                                <Legend verticalAlign="top" height={36} />

                                {selectedIds.map((id, idx) => (
                                    <Line
                                        key={id}
                                        data={comparisonData[id] || []}
                                        type="monotone"
                                        dataKey="currentDensity"
                                        name={cells.find(c => c.id === id)?.name}
                                        stroke={colors[idx % colors.length]}
                                        strokeWidth={2}
                                        dot={false}
                                    />
                                ))}
                            </ComposedChart>
                        </ResponsiveContainer>
                    </div>
                )}
            </div>
        </div>
    );
}
