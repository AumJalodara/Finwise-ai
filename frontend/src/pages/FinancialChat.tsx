import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User as UserIcon, Sparkles, AlertCircle, RefreshCw, MessageSquare } from 'lucide-react';
import { sendFinancialChatMessage } from '@/services/api';
import { ChatMessage } from '@/types';

const INITIAL_SUGGESTED_QUESTIONS = [
  'How much did I spend this month?',
  'What is my biggest expense category?',
  'How much money did I save?',
  'Am I exceeding any budgets?',
  'How are my financial goals progressing?',
];

export const FinancialChat: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [suggestedQuestions, setSuggestedQuestions] = useState<string[]>(INITIAL_SUGGESTED_QUESTIONS);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView?.({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSend = async (messageToSend?: string) => {
    const text = (messageToSend || input).trim();
    if (!text || loading) return;

    if (text.length > 500) {
      setError('Message exceeds maximum length of 500 characters.');
      return;
    }

    setError(null);
    if (!messageToSend) {
      setInput('');
    }

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const response = await sendFinancialChatMessage(text);
      const assistantMsg: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: response.answer,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        intent: response.intent,
        data: response.data,
        suggested_questions: response.suggested_questions,
      };

      setMessages((prev) => [...prev, assistantMsg]);
      if (response.suggested_questions && response.suggested_questions.length > 0) {
        setSuggestedQuestions(response.suggested_questions);
      }
    } catch (err: any) {
      console.error('Failed to send financial chat message:', err);
      setError('Something went wrong while analyzing your financial data. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6 p-4 sm:p-6 flex flex-col h-[calc(100vh-6rem)]">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-white/5 pb-4 shrink-0">
        <div className="flex items-center gap-3">
          <div className="p-3 rounded-2xl bg-[#7C5CFF]/20 text-[#7C5CFF]">
            <Bot className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">FinWise AI Assistant</h1>
            <p className="text-xs text-slate-400">Deterministic real-time financial Q&A and advisor</p>
          </div>
        </div>
        {messages.length > 0 && (
          <button
            onClick={() => {
              setMessages([]);
              setSuggestedQuestions(INITIAL_SUGGESTED_QUESTIONS);
              setError(null);
            }}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white/5 hover:bg-white/10 text-xs font-medium text-slate-300 transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Clear Chat
          </button>
        )}
      </div>

      {/* Main Chat Body */}
      <div className="flex-1 overflow-y-auto space-y-4 pr-1 scrollbar-thin">
        {/* Onboarding / Empty State */}
        {messages.length === 0 && (
          <div className="glass-card p-8 rounded-3xl space-y-6 my-auto text-center border border-white/5">
            <div className="w-16 h-16 rounded-3xl bg-[#7C5CFF]/20 text-[#7C5CFF] flex items-center justify-center mx-auto shadow-lg shadow-[#7C5CFF]/10">
              <Sparkles className="w-8 h-8" />
            </div>
            <div className="max-w-md mx-auto space-y-2">
              <h2 className="text-xl font-bold text-white">Ask FinWise AI about your finances</h2>
              <p className="text-sm text-slate-300">
                Ask questions about your monthly spending, category breakdown, budget utilization, savings rate, or goal progress.
              </p>
            </div>

            {/* Suggested Question Chips */}
            <div className="pt-2">
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Try asking:</p>
              <div className="flex flex-wrap justify-center gap-2 max-w-2xl mx-auto">
                {suggestedQuestions.map((q, idx) => (
                  <button
                    key={idx}
                    onClick={() => handleSend(q)}
                    className="px-3.5 py-2 rounded-xl bg-white/5 hover:bg-[#7C5CFF]/20 hover:border-[#7C5CFF]/40 border border-white/10 text-xs font-medium text-slate-200 transition-all flex items-center gap-2 text-left"
                  >
                    <MessageSquare className="w-3.5 h-3.5 text-[#7C5CFF] shrink-0" />
                    <span>{q}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Message Bubble Feed */}
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex items-start gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}
          >
            <div
              className={`w-9 h-9 rounded-2xl flex items-center justify-center shrink-0 shadow-md ${
                msg.role === 'user'
                  ? 'bg-[#7C5CFF] text-white'
                  : 'bg-[#0F1117] border border-white/10 text-[#10B981]'
              }`}
            >
              {msg.role === 'user' ? <UserIcon className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
            </div>

            <div
              className={`max-w-2xl p-4 rounded-2xl space-y-2 text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-[#7C5CFF] text-white rounded-tr-none'
                  : 'glass-card border border-white/10 text-slate-200 rounded-tl-none'
              }`}
            >
              <div className="whitespace-pre-wrap">{msg.content}</div>
              <div
                className={`text-[10px] ${
                  msg.role === 'user' ? 'text-white/70 text-right' : 'text-slate-400'
                }`}
              >
                {msg.timestamp}
              </div>
            </div>
          </div>
        ))}

        {/* Loading Indicator */}
        {loading && (
          <div className="flex items-start gap-3">
            <div className="w-9 h-9 rounded-2xl bg-[#0F1117] border border-white/10 text-[#10B981] flex items-center justify-center shrink-0">
              <Bot className="w-5 h-5 animate-pulse" />
            </div>
            <div className="glass-card p-4 rounded-2xl rounded-tl-none border border-white/10 flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-[#7C5CFF] animate-bounce" />
              <div className="w-2 h-2 rounded-full bg-[#7C5CFF] animate-bounce [animation-delay:0.2s]" />
              <div className="w-2 h-2 rounded-full bg-[#7C5CFF] animate-bounce [animation-delay:0.4s]" />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-3 rounded-xl bg-[#EF4444]/15 border border-[#EF4444]/30 text-[#EF4444] text-xs flex items-center gap-2 shrink-0">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Suggested Questions Bar (when active chat) */}
      {messages.length > 0 && suggestedQuestions.length > 0 && (
        <div className="flex items-center gap-2 overflow-x-auto pb-1 shrink-0 scrollbar-none">
          <span className="text-[11px] font-semibold text-slate-400 shrink-0">Suggested:</span>
          {suggestedQuestions.map((q, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(q)}
              disabled={loading}
              className="px-3 py-1 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-xs font-medium text-slate-300 transition-colors whitespace-nowrap shrink-0 disabled:opacity-50"
            >
              {q}
            </button>
          ))}
        </div>
      )}

      {/* Input Box */}
      <div className="glass-card p-2 rounded-2xl border border-white/10 flex items-center gap-2 shrink-0">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyPress}
          placeholder="Ask a question about your spending, budgets, savings..."
          maxLength={500}
          disabled={loading}
          className="flex-1 bg-transparent px-4 py-2.5 text-sm text-white placeholder-slate-400 focus:outline-none disabled:opacity-50"
        />
        <button
          onClick={() => handleSend()}
          disabled={!input.trim() || loading}
          className="p-3 rounded-xl bg-[#7C5CFF] hover:bg-[#6b47ff] text-white disabled:opacity-50 disabled:hover:bg-[#7C5CFF] transition-all shadow-md shadow-[#7C5CFF]/20 shrink-0"
        >
          <Send className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
