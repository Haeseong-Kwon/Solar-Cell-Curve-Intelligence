'use client';

import React, { useState, useCallback } from 'react';
import Papa from 'papaparse';
import { supabase } from '@/lib/supabase';
import { Upload, FileText, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

interface CSVIngestorProps {
    cellId: string;
    activeArea: number;
    onUploadComplete?: () => void;
}

export default function CSVIngestor({ cellId, activeArea, onUploadComplete }: CSVIngestorProps) {
    const [isUploading, setIsUploading] = useState(false);
    const [status, setStatus] = useState<{ type: 'idle' | 'success' | 'error'; message?: string }>({ type: 'idle' });

    const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;

        setIsUploading(true);
        setStatus({ type: 'idle' });

        Papa.parse(file, {
            header: true,
            skipEmptyLines: true,
            dynamicTyping: true,
            complete: async (results) => {
                try {
                    // Expected CSV format: Voltage(V), Current(A)
                    // We'll map them to the database schema
                    const measurements = results.data.map((row: any) => {
                        const voltage = row['Voltage(V)'] || row['voltage'] || row['V'];
                        const current = row['Current(A)'] || row['current'] || row['I'];
                        const direction = row['ScanDirection'] || row['direction'] || 'forward';

                        return {
                            cell_id: cellId,
                            voltage_v: voltage,
                            current_a: current,
                            current_density_ma_cm2: (current / activeArea) * 1000,
                            scan_direction: direction.toLowerCase().includes('back') ? 'backward' : 'forward',
                        };
                    }).filter(m => typeof m.voltage_v === 'number' && typeof m.current_a === 'number');

                    if (measurements.length === 0) {
                        throw new Error('No valid data found in CSV. Required columns: Voltage(V), Current(A)');
                    }

                    const { error } = await supabase
                        .from('iv_measurements')
                        .insert(measurements);

                    if (error) throw error;

                    setStatus({ type: 'success', message: `Successfully uploaded ${measurements.length} points.` });
                    if (onUploadComplete) onUploadComplete();
                } catch (err: any) {
                    console.error('Upload error:', err);
                    setStatus({ type: 'error', message: err.message || 'Failed to upload measurements.' });
                } finally {
                    setIsUploading(false);
                }
            },
            error: (err) => {
                console.error('CSV Parse error:', err);
                setStatus({ type: 'error', message: 'Failed to parse CSV file.' });
                setIsUploading(false);
            }
        });
    };

    return (
        <div className="p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-4">Bulk measurement Ingestor</h3>

            <div className={cn(
                "relative group border-2 border-dashed rounded-lg p-8 transition-colors text-center",
                isUploading ? "border-indigo-300 bg-indigo-50/50" : "border-slate-200 hover:border-indigo-400 dark:border-slate-800 dark:hover:border-indigo-500"
            )}>
                <input
                    type="file"
                    accept=".csv"
                    onChange={handleFileUpload}
                    disabled={isUploading}
                    className="absolute inset-0 w-full h-full opacity-0 cursor-pointer disabled:cursor-not-allowed"
                />

                <div className="flex flex-col items-center">
                    {isUploading ? (
                        <Loader2 className="w-10 h-10 text-indigo-500 animate-spin mb-3" />
                    ) : (
                        <Upload className="w-10 h-10 text-slate-400 group-hover:text-indigo-500 mb-3 transition-colors" />
                    )}

                    <div className="text-slate-600 dark:text-slate-400 mb-1">
                        <span className="font-semibold text-slate-900 dark:text-white">Click to upload</span> or drag and drop
                    </div>
                    <p className="text-xs text-slate-500">CSV files with Voltage(V) and Current(A) columns</p>
                </div>
            </div>

            {status.type !== 'idle' && (
                <div className={cn(
                    "mt-4 p-3 rounded-lg flex items-center gap-3",
                    status.type === 'success' ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/30 dark:text-emerald-400" : "bg-red-50 text-red-700 dark:bg-red-950/30 dark:text-red-400"
                )}>
                    {status.type === 'success' ? <CheckCircle2 className="w-5 h-5" /> : <AlertCircle className="w-5 h-5" />}
                    <span className="text-sm font-medium">{status.message}</span>
                </div>
            )}
        </div>
    );
}
