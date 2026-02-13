'use client';

import React from 'react';
import { ResistanceData } from '@/types/solar';
import { Activity, ShieldAlert, Zap, Settings } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ResistanceCardProps {
    data: ResistanceData;
    className?: string;
}

export default function ResistanceCard({ data, className }: ResistanceCardProps) {
    const rsColor = data.rs_status === 'Good' ? 'text-emerald-500' : data.rs_status === 'Check Contact' ? 'text-amber-500' : 'text-red-500';
    const rshColor = data.rsh_status === 'Good' ? 'text-emerald-500' : 'text-amber-500';

    return (
        <div className={cn("p-6 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm", className)}>
            <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-6 flex items-center gap-2">
                <Activity className="w-5 h-5 text-indigo-500" />
                Resistance Analysis
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Rs Card */}
                <div className="p-4 bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-100 dark:border-slate-800">
                    <div className="flex justify-between items-start mb-2">
                        <span className="text-sm font-medium text-slate-500 flex items-center gap-1">
                            <Zap className="w-3.5 h-3.5" /> Series Resistance (R<sub>s</sub>)
                        </span>
                        <span className={cn("text-[10px] font-bold px-1.5 py-0.5 rounded uppercase tracking-wider",
                            data.rs_status === 'Good' ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/30" : "bg-amber-100 text-amber-700 dark:bg-amber-950/30")}>
                            {data.rs_status}
                        </span>
                    </div>
                    <div className="flex items-baseline gap-1">
                        <span className="text-2xl font-bold text-slate-900 dark:text-white">
                            {data.rs_ohm_cm2.toFixed(2)}
                        </span>
                        <span className="text-sm text-slate-400">Ω·cm²</span>
                    </div>
                    <p className="text-[11px] text-slate-400 mt-2">Determines fill factor loss from contacts.</p>
                </div>

                {/* Rsh Card */}
                <div className="p-4 bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-100 dark:border-slate-800">
                    <div className="flex justify-between items-start mb-2">
                        <span className="text-sm font-medium text-slate-500 flex items-center gap-1">
                            <ShieldAlert className="w-3.5 h-3.5" /> Shunt Resistance (R<sub>sh</sub>)
                        </span>
                        <span className={cn("text-[10px] font-bold px-1.5 py-0.5 rounded uppercase tracking-wider",
                            data.rsh_status === 'Good' ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/30" : "bg-red-100 text-red-700 dark:bg-red-950/30")}>
                            {data.rsh_status}
                        </span>
                    </div>
                    <div className="flex items-baseline gap-1">
                        <span className="text-2xl font-bold text-slate-900 dark:text-white">
                            {(data.rsh_ohm_cm2 / 1000).toFixed(2)}
                        </span>
                        <span className="text-sm text-slate-400">kΩ·cm²</span>
                    </div>
                    <p className="text-[11px] text-slate-400 mt-2">Indicates leakage current paths in device.</p>
                </div>
            </div>
        </div>
    );
}
