'use client';

import React, { useEffect, useState, useCallback, useMemo } from 'react';
import { useParams } from 'next/navigation';
import { supabase } from '@/lib/supabase';
import { SolarCell, IVDataPoint, ResistanceData, StabilityPoint } from '@/types/solar';
import { calculateResistance, calculateHysteresis, generateFittedCurve } from '@/lib/analysis';
import IVCurveChart from '@/components/solar/IVCurveChart';
import CSVIngestor from '@/components/solar/CSVIngestor';
import ResistanceCard from '@/components/solar/ResistanceCard';
import VirtualSimulator from '@/components/solar/VirtualSimulator';
import StabilityChart from '@/components/solar/StabilityChart';
import { Loader2, Zap, Layout, Calendar, Search, Activity, Beaker, BarChart3 } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function SolarCellPage() {
    const { id } = useParams();
    const [activeTab, setActiveTab] = useState<'analysis' | 'simulation'>('analysis');
    const [cell, setCell] = useState<SolarCell | null>(null);
    const [ivData, setIvData] = useState<IVDataPoint[]>([]);
    const [loading, setLoading] = useState(true);

    // Sample Stability data (usually fetched from a dedicated history table)
    const stabilityHistory: StabilityPoint[] = [
        { hours: 0, pce: 18.2 },
        { hours: 100, pce: 18.0 },
        { hours: 250, pce: 17.5 },
        { hours: 500, pce: 16.8 },
    ];

    const fetchData = useCallback(async () => {
        if (!id) return;

        try {
            const { data: cellData, error: cellError } = await supabase
                .from('solar_cells')
                .select('*')
                .eq('id', id)
                .single();

            if (cellError) throw cellError;
            setCell(cellData);

            const { data: measurements, error: measurementsError } = await supabase
                .from('iv_measurements')
                .select('*')
                .eq('cell_id', id)
                .order('voltage_v', { ascending: true });

            if (measurementsError) throw measurementsError;

            const formattedData: IVDataPoint[] = measurements.map((m: any) => ({
                voltage: m.voltage_v,
                currentDensity: m.current_density_ma_cm2,
                scanDirection: m.scan_direction || 'forward',
            }));

            setIvData(formattedData);
        } catch (err) {
            console.error('Error fetching data:', err);
        } finally {
            setLoading(false);
        }
    }, [id]);

    useEffect(() => {
        fetchData();
    }, [fetchData]);

    const resistance = useMemo(() => calculateResistance(ivData), [ivData]);
    const hysteresis = useMemo(() => calculateHysteresis(ivData), [ivData]);
    const fittedCurve = useMemo(() => generateFittedCurve(ivData), [ivData]);

    if (loading) {
        return (
            <div className="flex items-center justify-center min-h-screen">
                <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
            </div>
        );
    }

    if (!cell) {
        return (
            <div className="flex items-center justify-center min-h-screen text-slate-500">
                Solar cell not found.
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-slate-50 dark:bg-slate-950 p-8">
            <div className="max-w-7xl mx-auto space-y-8">
                {/* Header Section */}
                <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
                    <div className="flex flex-wrap items-center justify-between gap-4">
                        <div>
                            <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
                                <Zap className="w-6 h-6 text-amber-500" />
                                {cell.name}
                            </h1>
                            <p className="text-slate-500 dark:text-slate-400 mt-1">Intelligent Photovoltaic Research Platform</p>
                        </div>
                        <div className="flex gap-4">
                            <div className="flex items-center gap-2 px-4 py-2 bg-slate-50 dark:bg-slate-800 rounded-lg">
                                <Layout className="w-4 h-4 text-slate-400" />
                                <span className="text-sm font-medium">{cell.active_area_cm2} cm²</span>
                            </div>
                            <div className="flex items-center gap-2 px-4 py-2 bg-slate-50 dark:bg-slate-800 rounded-lg">
                                <Calendar className="w-4 h-4 text-slate-400" />
                                <span className="text-sm font-medium">
                                    {new Date(cell.created_at).toLocaleDateString()}
                                </span>
                            </div>
                        </div>
                    </div>

                    <div className="flex gap-1 mt-8 p-1 bg-slate-100 dark:bg-slate-800 rounded-xl w-fit">
                        <button
                            onClick={() => setActiveTab('analysis')}
                            className={cn(
                                "flex items-center gap-2 px-6 py-2.5 rounded-lg text-sm font-semibold transition-all",
                                activeTab === 'analysis' ? "bg-white dark:bg-slate-700 text-indigo-600 shadow-sm" : "text-slate-500 hover:text-slate-700"
                            )}
                        >
                            <BarChart3 className="w-4 h-4" /> Device Analysis
                        </button>
                        <button
                            onClick={() => setActiveTab('simulation')}
                            className={cn(
                                "flex items-center gap-2 px-6 py-2.5 rounded-lg text-sm font-semibold transition-all",
                                activeTab === 'simulation' ? "bg-white dark:bg-slate-700 text-indigo-600 shadow-sm" : "text-slate-500 hover:text-slate-700"
                            )}
                        >
                            <Beaker className="w-4 h-4" /> Simulation & Prediction
                        </button>
                    </div>
                </div>

                {activeTab === 'analysis' ? (
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                        <div className="lg:col-span-2 space-y-8">
                            <IVCurveChart data={ivData} fittedData={fittedCurve} />
                            <ResistanceCard data={resistance} />
                        </div>

                        <div className="space-y-8">
                            <div className="p-6 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl text-white shadow-lg">
                                <h3 className="font-semibold flex items-center gap-2 mb-4">
                                    <Activity className="w-5 h-5" /> Hysteresis Insight
                                </h3>
                                <div className="space-y-4">
                                    <div>
                                        <div className="text-xs text-indigo-100 mb-1 uppercase tracking-wider font-bold">Hysteresis Index</div>
                                        <div className="text-3xl font-black">{(hysteresis.index * 100).toFixed(2)}%</div>
                                    </div>
                                    <div className="pt-4 border-t border-white/20 grid grid-cols-2 gap-4 text-xs font-medium">
                                        <div>
                                            <div className="text-indigo-200">Forward Area</div>
                                            <div>{hysteresis.forwardArea.toFixed(2)}</div>
                                        </div>
                                        <div>
                                            <div className="text-indigo-200">Backward Area</div>
                                            <div>{hysteresis.backwardArea.toFixed(2)}</div>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <CSVIngestor cellId={cell.id} activeArea={cell.active_area_cm2} onUploadComplete={fetchData} />

                            <div className="p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm">
                                <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                                    <Search className="w-5 h-5 text-indigo-500" /> Device Metadata
                                </h3>
                                <dl className="space-y-3">
                                    <div className="flex justify-between text-sm">
                                        <dt className="text-slate-500">Material</dt>
                                        <dd className="font-medium text-slate-900 dark:text-white">{cell.material || 'Perovskite'}</dd>
                                    </div>
                                    <div className="flex justify-between py-2 border-t border-slate-100 dark:border-slate-800 text-sm">
                                        <dt className="text-slate-500">Measurement Count</dt>
                                        <dd className="font-medium text-indigo-500">{ivData.length} pts</dd>
                                    </div>
                                </dl>
                            </div>
                        </div>
                    </div>
                ) : (
                    <div className="space-y-8">
                        <VirtualSimulator />
                        <StabilityChart history={stabilityHistory} />
                    </div>
                )}
            </div>
        </div>
    );
}
