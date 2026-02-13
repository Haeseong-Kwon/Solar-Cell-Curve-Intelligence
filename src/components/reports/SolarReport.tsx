'use client';

import React, { useState } from 'react';
import jsPDF from 'jspdf';
import 'jspdf-autotable';
import html2canvas from 'html2canvas';

// Augment jsPDF with autoTable type for TypeScript
declare module 'jspdf' {
    interface jsPDF {
        autoTable: (options: any) => jsPDF;
    }
}

import { FileDown, Loader2, CheckCircle } from 'lucide-react';
import { cn } from '@/lib/utils';

interface SolarReportProps {
    cellId: string;
    cellName: string;
    metrics: {
        label: string;
        value: string | number;
        unit: string;
    }[];
    elementId?: string; // The ID of the container to capture
}

export default function SolarReport({ cellName, metrics, elementId = 'dashboard-content' }: SolarReportProps) {
    const [isGenerating, setIsGenerating] = useState(false);
    const [downloaded, setDownloaded] = useState(false);

    const generatePDF = async () => {
        const element = document.getElementById(elementId);
        if (!element) return;

        setIsGenerating(true);
        setDownloaded(false);

        try {
            const canvas = await html2canvas(element, {
                scale: 2,
                useCORS: true,
                logging: false,
                backgroundColor: '#f8fafc'
            });

            const imgData = canvas.toDataURL('image/png');
            const pdf = new jsPDF({
                orientation: 'portrait',
                unit: 'mm',
                format: 'a4'
            });

            const imgProps = pdf.getImageProperties(imgData);
            const pdfWidth = pdf.internal.pageSize.getWidth();
            const pdfHeight = (imgProps.height * pdfWidth) / imgProps.width;

            // Add Title & Date
            pdf.setFontSize(20);
            pdf.setTextColor(30, 41, 59);
            pdf.text('Solar Cell Characterization Report', 15, 20);

            pdf.setFontSize(10);
            pdf.setTextColor(100, 116, 139);
            pdf.text(`Device: ${cellName}`, 15, 28);
            pdf.text(`Report Generated: ${new Date().toLocaleString()}`, 15, 33);

            // Add Summary Table
            pdf.autoTable({
                startY: 40,
                head: [['Metric', 'Value']],
                body: metrics.map(m => [m.label, `${m.value} ${m.unit}`]),
                theme: 'striped',
                headStyles: { fillStyle: [99, 102, 241] }
            });

            // Add Dashboard Components
            const finalY = (pdf as any).lastAutoTable.finalY || 40;
            pdf.addImage(imgData, 'PNG', 10, finalY + 10, pdfWidth - 20, pdfHeight - 20);

            pdf.save(`SolarReport_${cellName.replace(/\s+/g, '_')}.pdf`);
            setDownloaded(true);
            setTimeout(() => setDownloaded(false), 3000);
        } catch (error) {
            console.error('PDF Generation failed:', error);
        } finally {
            setIsGenerating(false);
        }
    };

    return (
        <button
            onClick={generatePDF}
            disabled={isGenerating}
            className={cn(
                "flex items-center gap-2 px-6 py-3 rounded-xl font-bold transition-all shadow-lg",
                downloaded
                    ? "bg-emerald-500 text-white"
                    : "bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white hover:bg-slate-50 dark:hover:bg-slate-800"
            )}
        >
            {isGenerating ? (
                <Loader2 className="w-5 h-5 animate-spin" />
            ) : downloaded ? (
                <CheckCircle className="w-5 h-5" />
            ) : (
                <FileDown className="w-5 h-5 text-indigo-500" />
            )}
            {isGenerating ? 'Synthesizing Report...' : downloaded ? 'Report Saved' : 'Export Research PDF'}
        </button>
    );
}
