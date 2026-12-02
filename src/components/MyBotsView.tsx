import { apiService, apiErrorMessage } from '../services/apiService';
import { BotAvatar } from './BotAvatar';
import React, { useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import {
  Plus, Search, Copy, Trash2, Eye, EyeOff, Edit3, Play, Square, X, AlertTriangle,
} from 'lucide-react';
import { BotItem, BotStatus } from '../types';

interface MyBotsViewProps {
  bots: BotItem[];
  onToggleStatus: (botId: string) => void;
  onMoveToRecycleBin: (botId: string) => void;
  onCreateBot: (newBot: Partial<BotItem>) => void | Promise<void>;
  searchQuery: string;
  onOpenEditor: (bot: BotItem) => void;
  onUpdateBot: (updated: BotItem) => void;
}

export const MyBotsView: React.FC<MyBotsViewProps> = ({
  bots, onToggleStatus, onMoveToRecycleBin, onCreateBot, searchQuery, onOpenEditor, onUpdateBot,
}) => {
  const [localSearch, setLocalSearch] = useState('');
  const [filterStatus, setFilterStatus] = useState('All');
  const [revealedIds, setRevealedIds] = useState<Record<string, boolean>>({});
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newBotToken, setNewBotToken] = useState('');
  const [createError, setCreateError] = useState('');
  const [isCreating, setIsCreating] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [confirmModal, setConfirmModal] = useState<null | {
    title: string; message: string; actionLabel: string; isDanger: boolean; onConfirm: () => void;
  }>(null);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 2400);
  };

  const handleCopy = (text: string, label: string) => {
    navigator.clipboard.writeText(String(text || ''));
    showToast('Copied ' + label);
  };

  const effectiveSearch = (searchQuery || localSearch).toLowerCase();
  const activeBots = (bots || []).filter((b) => !b.inRecycleBin);
  const filteredBots = activeBots.filter((b) => {
    const q = effectiveSearch;
    const matchesSearch =
      !q ||
      (b.name || '').toLowerCase().includes(q) ||
      (b.username || '').toLowerCase().includes(q) ||
      String(b.id || '').includes(q) ||
      String(b.botNumericId || '').includes(q);
    const matchesStatus =
      filterStatus === 'All' || (b.status || '').toLowerCase() === filterStatus.toLowerCase();
    return matchesSearch && matchesStatus;
  });

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newBotToken.trim() || isCreating) return;
    const tokenClean = newBotToken.trim().replace(/\s+/g, '');
    setCreateError('');
    setIsCreating(true);
    try {
      await onCreateBot({ token: tokenClean });
      setNewBotToken('');
      setShowCreateModal(false);
      showToast('Bot connected successfully');
    } catch (err: any) {
      setCreateError(apiErrorMessage(err, err?.message || 'Could not add this bot'));
    } finally {
      setIsCreating(false);
    }
  };

  const getStatusBadge = (status: BotStatus | string) => {
    const s = String(status || '').toLowerCase();
    if (s === 'working')
      return (
        <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800 flex items-center gap-1">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" /> Working
        </span>
      );
    if (s === 'stopped')
      return (
        <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300 border border-amber-300 dark:border-amber-800 flex items-center gap-1">
          <span className="w-1.5 h-1.5 rounded-full bg-amber-500" /> Stopped
        </span>
      );
    return (
      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">{status}</span>
    );
  };

  return (
    <div className="flex-1 overflow-auto p-4 md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white">My Bots</h1>
        <button type="button" onClick={() => setShowCreateModal(true)} className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold">
          <Plus className="w-4 h-4" /> Add Bot
        </button>
      </div>

      <div className="flex flex-wrap gap-2 mb-4">
        <div className="relative flex-1 min-w-[180px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input value={localSearch} onChange={(e) => setLocalSearch(e.target.value)} placeholder="Search by name, username, bot id" className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" />
        </div>
        {['All', 'Working', 'Stopped'].map((s) => (
          <button key={s} type="button" onClick={() => setFilterStatus(s)} className={`px-3 py-2 rounded-xl text-xs font-bold border ${filterStatus.toLowerCase() === s.toLowerCase() ? 'bg-blue-600 text-white border-blue-600' : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'}`}>{s}</button>
        ))}
      </div>

      <div className="text-xs text-slate-500 mb-3">BOTS DIRECTORY ({filteredBots.length})</div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredBots.map((bot) => {
          const isIdRevealed = !!revealedIds[bot.id];
          const displayId = String(bot.id || bot.botNumericId || '');
          return (
            <motion.div key={bot.id} layout className="rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-4 shadow-sm">
              <div className="flex items-start gap-3 mb-3">
                <BotAvatar
                  src={bot.photoUrl}
                  alt={bot.name}
                  className="w-10 h-10 rounded-full shadow-xs shrink-0 border border-slate-200 dark:border-slate-700"
                  iconClassName="w-5 h-5"
                />
                <div className="min-w-0 flex-1">
                  <div className="font-bold text-slate-900 dark:text-white truncate">{bot.name}</div>
                  <div className="text-xs text-slate-500 truncate">@{String(bot.username || '').replace(/^@/, '')}</div>
                </div>
                {getStatusBadge(bot.status)}
              </div>

              <div className="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/60 dark:border-slate-700/50 text-[11px] mb-3">
                <div className="flex items-center gap-1.5 font-mono text-slate-500 dark:text-slate-400">
                  <span>ID</span>
                  <span>{isIdRevealed ? displayId : '••••' + displayId.slice(-4)}</span>
                  <button type="button" onClick={() => setRevealedIds((p) => ({ ...p, [bot.id]: !p[bot.id] }))} className="text-slate-400 hover:text-slate-600" title={isIdRevealed ? 'Hide ID' : 'Reveal ID'}>
                    {isIdRevealed ? <EyeOff className="w-3 h-3" /> : <Eye className="w-3 h-3" />}
                  </button>
                  {isIdRevealed && (
                    <button type="button" onClick={() => handleCopy(displayId, 'Bot ID')} className="text-slate-400 hover:text-slate-600">
                      <Copy className="w-3 h-3" />
                    </button>
                  )}
                </div>
                <div className="font-semibold text-slate-600 dark:text-slate-300">
                  {bot.activeUsers || 0} <span className="text-[10px] font-normal text-slate-400">users</span>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button type="button" onClick={() => onOpenEditor(bot)} className="flex-1 px-3 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold flex items-center justify-center gap-1">
                  <Edit3 className="w-3.5 h-3.5" /> Edit
                </button>
                <button type="button" onClick={() => setConfirmModal({ title: (bot.status === 'working' ? 'Stop ' : 'Start ') + bot.name + '?', message: 'Confirm this action.', actionLabel: bot.status === 'working' ? 'Stop' : 'Start', isDanger: bot.status === 'working', onConfirm: () => { onToggleStatus(bot.id); setConfirmModal(null); } })} className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300" title={bot.status === 'working' ? 'Stop' : 'Start'}>
                  {bot.status === 'working' ? <Square className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                </button>
                <button type="button" onClick={() => setConfirmModal({ title: 'Delete ' + bot.name + '?', message: 'Move to Recycle Bin.', actionLabel: 'Delete', isDanger: true, onConfirm: () => { onMoveToRecycleBin(bot.id); setConfirmModal(null); } })} className="p-2 rounded-xl border border-red-200 dark:border-red-900 text-red-500" title="Delete">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </motion.div>
          );
        })}
      </div>

      {filteredBots.length === 0 && (
        <div className="text-center text-slate-500 py-16">No bots found. Click Add Bot to create one.</div>
      )}

      <AnimatePresence>
        {showCreateModal && (
          <motion.div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <div className="w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 p-5 shadow-xl">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-bold text-lg">Add Bot</h2>
                <button type="button" onClick={() => setShowCreateModal(false)}><X className="w-5 h-5" /></button>
              </div>
              <form onSubmit={handleCreateSubmit} className="space-y-3">
                <input value={newBotToken} onChange={(e) => setNewBotToken(e.target.value)} placeholder="Bot token from @BotFather" className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" required />
                {createError && <div className="text-xs text-red-500">{createError}</div>}
                <button type="submit" disabled={isCreating} className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold disabled:opacity-60">{isCreating ? 'Connecting…' : 'Create Bot'}</button>
              </form>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {confirmModal && (
          <motion.div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <div className="w-full max-w-sm rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 p-5 shadow-xl">
              <div className="flex items-start gap-3 mb-4">
                <AlertTriangle className={`w-5 h-5 shrink-0 ${confirmModal.isDanger ? 'text-red-500' : 'text-amber-500'}`} />
                <div>
                  <div className="font-bold">{confirmModal.title}</div>
                  <div className="text-sm text-slate-500 mt-1">{confirmModal.message}</div>
                </div>
              </div>
              <div className="flex gap-2 justify-end">
                <button type="button" onClick={() => setConfirmModal(null)} className="px-3 py-2 rounded-xl border text-sm">Cancel</button>
                <button type="button" onClick={confirmModal.onConfirm} className={`px-3 py-2 rounded-xl text-sm font-bold text-white ${confirmModal.isDanger ? 'bg-red-600' : 'bg-blue-600'}`}>{confirmModal.actionLabel}</button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {toastMessage && (
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50 px-4 py-2 rounded-full bg-slate-900 text-white text-sm shadow-lg">{toastMessage}</motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
