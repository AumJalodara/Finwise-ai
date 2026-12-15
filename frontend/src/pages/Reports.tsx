import React, { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText, PieChart as PieChartIcon } from 'lucide-react';
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from 'recharts';
import { api } from '@/services/api';
import { MonthlyReportResponse } from '@/types';
import { formatINR } from '@/utils/indianLocalization';

export const Reports: React.FC = () => {
  const [report, setReport] = useState<MonthlyReportResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchReport = async () => {
    try {
      const res = await api.get('/reports/monthly');
      if (res.data.success) {
        setReport(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load report', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReport();
  }, []);

  const [downloadError, setDownloadError] = useState('');
  const downloadFile = async (url: string, filename: string) => {
    setDownloadError('');
    try {
      const { data } = await api.get<Blob>(url, { responseType: 'blob' });
      if (!data.size || /html|json/i.test(data.type)) throw new Error('Invalid report');
      const link = document.createElement('a');
      link.href = URL.createObjectURL(data);
      link.download = filename;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    } catch {
      setDownloadError('Download failed. Check your connection and try again.');
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Financial Reports & Exports</h2>
          <p className="text-sm text-slate-400">Generate statements and export data in PDF, Excel, and CSV formats.</p>
        </div>

        {/* Download Buttons */}
        <div className="flex items-center gap-3">
          <button
            onClick={() => downloadFile('/reports/export/csv', 'FinWise_Transactions.csv')}
            className="px-3.5 py-2 bg-white/10 hover:bg-white/15 text-white font-medium rounded-xl text-xs flex items-center gap-2"
          >
            <Download className="w-4 h-4" /> CSV
          </button>
          <button
            onClick={() => downloadFile('/reports/export/excel', 'FinWise_Report.xlsx')}
            className="px-3.5 py-2 bg-[#10B981]/20 border border-[#10B981]/30 hover:bg-[#10B981]/30 text-[#10B981] font-medium rounded-xl text-xs flex items-center gap-2"
          >
            <FileSpreadsheet className="w-4 h-4" /> Excel (.xlsx)
          </button>
          <button
            onClick={() => downloadFile('/reports/export/pdf', 'FinWise_Statement.pdf')}
            className="px-3.5 py-2 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-medium rounded-xl text-xs flex items-center gap-2 shadow-lg shadow-[#7C5CFF]/20"
          >
            <FileText className="w-4 h-4" /> PDF Statement
          </button>
        </div>
      </div>

      {downloadError && <p role="alert" className="text-red-300">{downloadError}</p>}
      {/* Summary Stat Banner */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <div className="glass-card p-6 rounded-2xl">
          <p className="text-xs text-slate-400 font-semibold uppercase">Total Monthly Income</p>
          <h3 className="text-2xl font-bold text-[#10B981] mt-2">{formatINR(report?.total_income || 0)}</h3>
        </div>
        <div className="glass-card p-6 rounded-2xl">
          <p className="text-xs text-slate-400 font-semibold uppercase">Total Monthly Expense</p>
          <h3 className="text-2xl font-bold text-[#EF4444] mt-2">{formatINR(report?.total_expense || 0)}</h3>
        </div>
        <div className="glass-card p-6 rounded-2xl">
          <p className="text-xs text-slate-400 font-semibold uppercase">Net Savings</p>
          <h3 className="text-2xl font-bold text-white mt-2">{formatINR(report?.net_savings || 0)}</h3>
        </div>
      </div>

      {/* Category Expense Distribution Pie Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card p-6 rounded-2xl space-y-4">
          <h3 className="font-bold text-white text-lg">Category Expense Breakdown</h3>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={report?.category_breakdown || []}
                  dataKey="total_amount"
                  nameKey="category_name"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={(entry: any) => entry.category_name}
                >
                  {report?.category_breakdown?.map((entry: any, index: number) => (
                    <Cell key={`cell-${index}`} fill={entry.color || '#7C5CFF'} />
                  ))}
                </Pie>
                <Tooltip formatter={(val: any) => formatINR(val)} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Detailed Breakdown List */}
        <div className="glass-card p-6 rounded-2xl space-y-4">
          <h3 className="font-bold text-white text-lg">Detailed Category Report</h3>
          <div className="divide-y divide-white/5 overflow-y-auto max-h-72">
            {report?.category_breakdown?.map((item: any, idx: number) => (

              <div key={idx} className="py-3 flex items-center justify-between text-sm">
                <div className="flex items-center gap-3">
                  <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color || '#7C5CFF' }}></div>
                  <span className="text-slate-200 font-medium">{item.category_name}</span>
                </div>
                <div className="text-right">
                  <p className="font-bold text-white">{formatINR(item.total_amount)}</p>
                  <p className="text-xs text-slate-400">{item.percentage}% of total</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
