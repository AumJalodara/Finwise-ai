import React, { useState } from 'react';
import { Upload, FileSpreadsheet, FileText, CheckCircle2, AlertTriangle, X, Download, ArrowRight, RefreshCw } from 'lucide-react';
import { api } from '@/services/api';
import { formatINR } from '@/utils/indianLocalization';

interface ParsedRow {
  row_number: number;
  is_valid: boolean;
  date?: string;
  type?: 'INCOME' | 'EXPENSE';
  amount?: number;
  merchant?: string;
  category_name?: string;
  category_id?: string;
  payment_method?: string;
  notes?: string;
  error_message?: string;
}

interface ImportPreviewData {
  total_rows: number;
  valid_rows_count: number;
  invalid_rows_count: number;
  total_income: number;
  total_expense: number;
  rows: ParsedRow[];
}

interface TransactionImportModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export const TransactionImportModal: React.FC<TransactionImportModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
}) => {
  const [step, setStep] = useState<1 | 2>(1); // Step 1: Select File, Step 2: Preview & Confirm
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [parsing, setParsing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [previewData, setPreviewData] = useState<ImportPreviewData | null>(null);

  if (!isOpen) return null;

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      validateAndSetFile(file);
    }
  };

  const validateAndSetFile = (file: File) => {
    setErrorMessage(null);
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (ext !== 'csv' && ext !== 'xlsx') {
      setErrorMessage('Unsupported file type. Only .csv and .xlsx files are supported.');
      setSelectedFile(null);
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setErrorMessage('File size exceeds maximum allowed limit of 5MB.');
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  };

  const handleDownloadSampleCSV = () => {
    const csvContent =
      'date,type,amount,merchant,category,payment_method,notes\n' +
      '2026-08-01,INCOME,85000,Tech Corp,Salary,Net Banking,Monthly salary\n' +
      '2026-08-02,EXPENSE,24000,Landlord,Rent,Net Banking,August rent\n' +
      '2026-08-03,EXPENSE,650,Swiggy,Food & Dining,UPI,Dinner order\n' +
      '2026-08-04,EXPENSE,3200,D-Mart,Groceries,PhonePe,Monthly groceries\n' +
      '2026-08-05,EXPENSE,499,Netflix,Entertainment,Credit Card,Subscription\n';

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', 'finwise_sample_transactions.csv');
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleUploadPreview = async () => {
    if (!selectedFile) return;
    setParsing(true);
    setErrorMessage(null);

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const res = await api.post('/transactions/import/preview', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      if (res.data.success) {
        setPreviewData(res.data.data);
        setStep(2);
      }
    } catch (err: any) {
      console.error('Failed to parse import file:', err);
      setErrorMessage(err.response?.data?.message || 'Failed to parse import file.');
    } finally {
      setParsing(false);
    }
  };

  const handleConfirmImport = async () => {
    if (!previewData || previewData.valid_rows_count === 0) return;
    setConfirming(true);
    setErrorMessage(null);

    const validPayloads = previewData.rows
      .filter((r) => r.is_valid && r.date && r.type && r.amount)
      .map((r) => ({
        category_id: r.category_id || null,
        type: r.type,
        amount: r.amount,
        merchant: r.merchant || 'Imported Transaction',
        payment_method: r.payment_method || 'UPI',
        date: r.date,
        notes: r.notes || 'Imported from file',
      }));

    try {
      const res = await api.post('/transactions/import/confirm', {
        transactions: validPayloads,
      });

      if (res.data.success) {
        onSuccess();
        handleClose();
      }
    } catch (err: any) {
      console.error('Failed to confirm import:', err);
      setErrorMessage(err.response?.data?.message || 'Failed to import transactions.');
    } finally {
      setConfirming(false);
    }
  };

  const handleClose = () => {
    setStep(1);
    setSelectedFile(null);
    setPreviewData(null);
    setErrorMessage(null);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-md flex items-center justify-center p-4">
      <div className="glass-card max-w-3xl w-full p-6 sm:p-8 rounded-2xl border border-white/10 space-y-6 animate-in fade-in zoom-in duration-200 max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-white/10 pb-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-[#7C5CFF]/20 text-[#7C5CFF] rounded-xl">
              <FileSpreadsheet className="w-6 h-6" />
            </div>
            <div>
              <h3 className="font-bold text-white text-xl">Import Transactions</h3>
              <p className="text-xs text-slate-400">
                {step === 1 ? 'Step 1: Upload CSV or Excel file' : 'Step 2: Preview & Validate Data'}
              </p>
            </div>
          </div>
          <button onClick={handleClose} className="text-slate-400 hover:text-white p-1">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Global Error Banner */}
        {errorMessage && (
          <div className="p-4 rounded-xl bg-[#EF4444]/10 border border-[#EF4444]/30 text-[#EF4444] text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        {/* STEP 1: SELECT FILE */}
        {step === 1 && (
          <div className="space-y-6">
            {/* Drag & Drop Area */}
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
              className="border-2 border-dashed border-white/20 hover:border-[#7C5CFF]/60 rounded-2xl p-8 text-center transition-colors bg-[#0F1117]/50 space-y-4"
            >
              <div className="w-14 h-14 bg-white/5 rounded-2xl flex items-center justify-center mx-auto text-[#7C5CFF]">
                <Upload className="w-7 h-7" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-semibold text-white">Drag & drop your file here, or browse</p>
                <p className="text-xs text-slate-400">Supports .csv and .xlsx files (Max size: 5MB)</p>
              </div>

              <input
                type="file"
                id="file-upload-input"
                accept=".csv, .xlsx"
                onChange={handleFileChange}
                className="hidden"
              />

              <label
                htmlFor="file-upload-input"
                className="inline-flex items-center gap-2 px-4 py-2 bg-white/10 hover:bg-white/15 text-white font-medium text-xs rounded-xl cursor-pointer transition-colors"
              >
                Browse Files
              </label>

              {selectedFile && (
                <div className="mt-4 p-3 bg-[#7C5CFF]/15 border border-[#7C5CFF]/30 rounded-xl inline-flex items-center gap-3 text-xs text-white">
                  <FileText className="w-4 h-4 text-[#7C5CFF]" />
                  <span className="font-semibold">{selectedFile.name}</span>
                  <span className="text-slate-400">({(selectedFile.size / 1024).toFixed(1)} KB)</span>
                </div>
              )}
            </div>

            {/* Sample File Download Button */}
            <div className="flex items-center justify-between pt-2">
              <button
                type="button"
                onClick={handleDownloadSampleCSV}
                className="text-xs text-[#7C5CFF] hover:underline flex items-center gap-1.5 font-medium"
              >
                <Download className="w-3.5 h-3.5" /> Download Sample CSV Template
              </button>

              <div className="flex items-center gap-3">
                <button
                  onClick={handleClose}
                  className="px-4 py-2 rounded-xl text-xs font-medium text-slate-400 hover:text-white bg-white/5"
                >
                  Cancel
                </button>
                <button
                  disabled={!selectedFile || parsing}
                  onClick={handleUploadPreview}
                  className="px-5 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] disabled:opacity-50 text-white font-medium rounded-xl text-xs transition-all shadow-lg shadow-[#7C5CFF]/20 flex items-center gap-2"
                >
                  {parsing ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" /> Parsing File...
                    </>
                  ) : (
                    <>
                      Preview & Validate <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* STEP 2: PREVIEW & CONFIRM */}
        {step === 2 && previewData && (
          <div className="space-y-6">
            {/* Summary Stat Pills */}
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              <div className="bg-[#0F1117] p-3 rounded-xl border border-white/5">
                <p className="text-[10px] text-slate-400 font-semibold uppercase">Total Rows</p>
                <p className="text-lg font-bold text-white mt-0.5">{previewData.total_rows}</p>
              </div>
              <div className="bg-[#10B981]/10 p-3 rounded-xl border border-[#10B981]/20">
                <p className="text-[10px] text-[#10B981] font-semibold uppercase">Valid Rows</p>
                <p className="text-lg font-bold text-[#10B981] mt-0.5">{previewData.valid_rows_count}</p>
              </div>
              <div className="bg-[#EF4444]/10 p-3 rounded-xl border border-[#EF4444]/20">
                <p className="text-[10px] text-[#EF4444] font-semibold uppercase">Invalid Rows</p>
                <p className="text-lg font-bold text-[#EF4444] mt-0.5">{previewData.invalid_rows_count}</p>
              </div>
              <div className="bg-[#0F1117] p-3 rounded-xl border border-white/5">
                <p className="text-[10px] text-[#10B981] font-semibold uppercase">Income</p>
                <p className="text-sm font-bold text-[#10B981] mt-0.5">{formatINR(previewData.total_income)}</p>
              </div>
              <div className="bg-[#0F1117] p-3 rounded-xl border border-white/5">
                <p className="text-[10px] text-[#EF4444] font-semibold uppercase">Expense</p>
                <p className="text-sm font-bold text-[#EF4444] mt-0.5">{formatINR(previewData.total_expense)}</p>
              </div>
            </div>

            {/* Preview Table */}
            <div className="border border-white/10 rounded-xl overflow-hidden bg-[#0F1117]">
              <div className="max-h-64 overflow-y-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-white/5 text-slate-400 font-semibold sticky top-0 backdrop-blur-md">
                    <tr>
                      <th className="py-2.5 px-3">#</th>
                      <th className="py-2.5 px-3">Date</th>
                      <th className="py-2.5 px-3">Type</th>
                      <th className="py-2.5 px-3">Amount</th>
                      <th className="py-2.5 px-3">Merchant</th>
                      <th className="py-2.5 px-3">Category</th>
                      <th className="py-2.5 px-3">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {previewData.rows.map((row) => (
                      <tr key={row.row_number} className="hover:bg-white/[0.02]">
                        <td className="py-2 px-3 text-slate-500">{row.row_number}</td>
                        <td className="py-2 px-3 text-slate-300">{row.date || '-'}</td>
                        <td className="py-2 px-3">
                          <span
                            className={`font-semibold ${
                              row.type === 'INCOME' ? 'text-[#10B981]' : 'text-[#EF4444]'
                            }`}
                          >
                            {row.type || '-'}
                          </span>
                        </td>
                        <td className="py-2 px-3 font-semibold text-white">
                          {row.amount ? formatINR(row.amount) : '-'}
                        </td>
                        <td className="py-2 px-3 text-slate-300">{row.merchant || '-'}</td>
                        <td className="py-2 px-3 text-slate-400">{row.category_name || '-'}</td>
                        <td className="py-2 px-3">
                          {row.is_valid ? (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30 flex items-center gap-1 w-fit">
                              <CheckCircle2 className="w-3 h-3" /> Valid
                            </span>
                          ) : (
                            <span
                              className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-[#EF4444]/15 text-[#EF4444] border border-[#EF4444]/30 flex items-center gap-1 w-fit cursor-help"
                              title={row.error_message}
                            >
                              <AlertTriangle className="w-3 h-3" /> {row.error_message || 'Invalid'}
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Action Bar */}
            <div className="flex items-center justify-between pt-2">
              <button
                type="button"
                onClick={() => setStep(1)}
                className="px-4 py-2 rounded-xl text-xs font-medium text-slate-400 hover:text-white bg-white/5"
              >
                Back to File Selection
              </button>

              <div className="flex items-center gap-3">
                <button
                  onClick={handleClose}
                  className="px-4 py-2 rounded-xl text-xs font-medium text-slate-400 hover:text-white bg-white/5"
                >
                  Cancel
                </button>
                <button
                  disabled={previewData.valid_rows_count === 0 || confirming}
                  onClick={handleConfirmImport}
                  className="px-5 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] disabled:opacity-50 text-white font-medium rounded-xl text-xs transition-all shadow-lg shadow-[#7C5CFF]/20 flex items-center gap-2"
                >
                  {confirming ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" /> Importing...
                    </>
                  ) : (
                    <>
                      <CheckCircle2 className="w-4 h-4" /> Confirm & Import {previewData.valid_rows_count} Valid Row(s)
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
