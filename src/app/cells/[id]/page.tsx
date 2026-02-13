'use client';

import React, { useEffect, useState, useCallback } from 'react';
import { useParams } from 'next/navigation';
import { supabase } from '@/lib/supabase';
import { SolarCell, IVDataPoint } from '@/types/solar';
import IVCurveChart from '@/components/solar/IVCurveChart';
import CSVIngestor from '@/components/solar/CSVIngestor';
import { Loader2, Zap, Layout, Calendar, Info } from 'lucide-react';

export default function SolarCellPage() {
    const { id } = useParams();
    const [cell, setCell] = useState<SolarCell | null>(null);
    const [ivData, setIvData] = useState<IVDataPoint[]>([]);
    const [loading, setLoading] = useState(true);

    const fetchData = useCallback(async () => {
        if (!id) return;

        try {
            // 1. Fetch cell metadata
            const { data: cellData, error: cellError } = await supabase
                .from('solar_cells')
                .select('*')
                .eq('id', id)
                .single();

            if (cellError) throw cellError;
            setCell(cellData);

            // 2. Fetch I-V measurements
            const { data: measurements, error: measurementsError } = await supabase
                .from('iv_measurements')
                .select('*')
                .eq('cell_id', id)
                .order('voltage_v', { ascending: true });

            if (measurementsError) throw measurementsError;

            const formattedData: IVDataPoint[] = measurements.map((m: any) => ({
                voltage: m.voltage_v,
                currentDensity: m.current_density_ma_cm2,
                originalCurrentDensity: m.current_density_ma_cm2,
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
                <div className="flex items-center justify-between bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
                    <div>
                        <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
                            <Zap className="w-6 h-6 text-amber-500" />
                            {cell.name}
                        </h1>
                        <p className="text-slate-500 dark:text-slate-400 mt-1">Solar Cell Analysis Dashboard</p>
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

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    {/* Main Visualization */}
                    <div className="lg:col-span-2">
                        <IVCurveChart data={ivData} />
                    </div>

                    {/* Sidebar / Controls */}
                    <div className="space-y-8">
                        <CSVIngestor
                            cellId={cell.id}
                            activeArea={cell.active_area_cm2}
                            onUploadComplete={fetchData}
                        />

                        <div className="p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm">
                            <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
                                <Info className="w-5 h-5 text-indigo-500" />
                                Metadata
                            </h3>
                            <dl className="space-y-3">
                                <div className="flex justify-between">
                                    <dt className="text-sm text-slate-500">Material</dt>
                                    <dd className="text-sm font-medium text-slate-900 dark:text-white">{cell.material || 'Perovskite'}</dd>
                                </div>
                                <div className="flex justify-between py-2 border-t border-slate-100 dark:border-slate-800">
                                    <dt className="text-sm text-slate-500">Status</dt>
                                    <dd className="text-sm font-medium text-emerald-500">Measured</dd>
                                </div>
                                <div className="flex justify-between py-2 border-t border-slate-100 dark:border-slate-800">
                                    <dt className="text-sm text-slate-500">Data Points</dt>
                                    <dd className="text-sm font-medium text-indigo-500">{ivData.length}</dd>
                                </div>
                            </dl>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
