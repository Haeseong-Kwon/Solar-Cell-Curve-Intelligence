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
import ComparisonView from '@/components/solar/ComparisonView';
import SolarReport from '@/components/reports/SolarReport';
import { Loader2, Zap, Layout, Calendar, Search, Activity, Beaker, BarChart3, Layers } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function SolarCellPage() {
    const { id } = useParams();
    const [activeTab, setActiveTab] = useState<'analysis' | 'simulation' | 'comparison'>('analysis');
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

    const performanceMetrics = useMemo(() => [
        { label: 'PCE (Efficiency)', value: 18.2, unit: '%' },
        { label: 'Voc (Open-Circuit Voltage)', value: 1.12, unit: 'V' },
        { label: 'Jsc (Current Density)', value: 22.4, unit: 'mA/cm²' },
        { label: 'Fill Factor', value: 72.5, unit: '%' },
        { label: 'Series Resistance', value: resistance.rs_ohm_cm2.toFixed(2), unit: 'Ω·cm²' },
        { label: 'Shunt Resistance', value: (resistance.rsh_ohm_cm2 / 1000).toFixed(2), unit: 'kΩ·cm²' },
    ], [resistance]);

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
        <div className="min-h-screen bg-slate-50 dark:bg-slate-950 p-8 pb-20">
            <div id="dashboard-content" className="max-w-7xl mx-auto space-y-8">
                {/* Header Section */}
                <div className="bg-white/80 dark:bg-slate-900/80 backdrop-blur-xl p-6 rounded-2xl border border-white/20 dark:border-slate-800/20 shadow-xl">
                    <div className="flex flex-wrap items-center justify-between gap-4">
                        <div>
                            <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
                                <Zap className="w-6 h-6 text-amber-500" />
                                {cell.name}
                            </h1>
                            <p className="text-slate-500 dark:text-slate-400 mt-1 italic">Intelligent Photovoltaic Analytics Dashboard</p>
                        </div>
                        <SolarReport
                            cellId={cell.id}
                            cellName={cell.name}
                            metrics={performanceMetrics}
                        />
                    </div>

                    <div className="flex flex-wrap gap-1 mt-8 p-1 bg-slate-100/50 dark:bg-slate-800/50 rounded-xl w-fit border border-slate-200/50 dark:border-slate-700/50">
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
                            <Beaker className="w-4 h-4" /> Virtual Simulator
                        </button>
                        <button
                            onClick={() => setActiveTab('comparison')}
                            className={cn(
                                "flex items-center gap-2 px-6 py-2.5 rounded-lg text-sm font-semibold transition-all",
                                activeTab === 'comparison' ? "bg-white dark:bg-slate-700 text-indigo-600 shadow-sm" : "text-slate-500 hover:text-slate-700"
                            )}
                        >
                            <Layers className="w-4 h-4" /> Comparison Mode
                        </button>
                    </div>
                </div>

                {activeTab === 'analysis' && (
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                        <div className="lg:col-span-2 space-y-8">
                            <div className="bg-white/50 dark:bg-slate-900/50 p-1 rounded-2xl border border-white/20 dark:border-slate-800/20 shadow-lg">
                                <IVCurveChart data={ivData} fittedData={fittedCurve} />
                            </div>
                            <ResistanceCard data={resistance} />
                        </div>

                        <div className="space-y-8">
                            <div className="p-6 bg-gradient-to-br from-indigo-600/90 to-purple-700/90 backdrop-blur-md rounded-xl text-white shadow-xl border border-white/10">
                                <h3 className="font-semibold flex items-center gap-2 mb-4">
                                    <Activity className="w-5 h-5" /> Hysteresis Insight
                                </h3>
                                <div className="space-y-4">
                                    <div className="p-4 bg-white/10 rounded-lg">
                                        <div className="text-[10px] text-white/60 mb-1 uppercase tracking-widest font-bold">Instability Index</div>
                                        <div className="text-3xl font-black">{(hysteresis.index * 100).toFixed(2)}%</div>
                                    </div>
                                    <div className="pt-4 grid grid-cols-2 gap-4 text-xs font-medium">
                                        <div className="p-2 bg-white/5 rounded-md">
                                            <div className="text-white/40 mb-1 leading-none">Forward Area</div>
                                            <div className="text-lg">{hysteresis.forwardArea.toFixed(2)}</div>
                                        </div>
                                        <div className="p-2 bg-white/5 rounded-md">
                                            <div className="text-white/40 mb-1 leading-none">Backward Area</div>
                                            <div className="text-lg">{hysteresis.backwardArea.toFixed(2)}</div>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <CSVIngestor cellId={cell.id} activeArea={cell.active_area_cm2} onUploadComplete={fetchData} />

                            <div className="p-6 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md rounded-xl border border-white/20 dark:border-slate-800/20 shadow-lg">
                                <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                                    <Search className="w-5 h-5 text-indigo-500" /> Device Metadata
                                </h3>
                                <dl className="space-y-3">
                                    <div className="flex justify-between text-sm py-1">
                                        <dt className="text-slate-500">Material System</dt>
                                        <dd className="font-semibold text-slate-900 dark:text-white">{cell.material || 'Perovskite/Si Tandem'}</dd>
                                    </div>
                                    <div className="flex justify-between py-2 border-t border-slate-100 dark:border-slate-800 text-sm">
                                        <dt className="text-slate-500">Batch Record</dt>
                                        <dd className="font-mono text-indigo-500">{cell.id.slice(0, 8)}</dd>
                                    </div>
                                </dl>
                            </div>
                        </div>
                    </div>
                )}

                {activeTab === 'simulation' && (
                    <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
                        <VirtualSimulator />
                        <StabilityChart history={stabilityHistory} />
                    </div>
                )}

                {activeTab === 'comparison' && (
                    <div className="animate-in fade-in slide-in-from-bottom-4 duration-500">
                        <ComparisonView />
                    </div>
                )}
            </div>
        </div>
    );
}
