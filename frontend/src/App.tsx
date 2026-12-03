import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Compass,
  Database,
  FileText,
  Loader2,
  Maximize2,
  Minimize2,
  PanelLeft,
  RefreshCw,
  Send,
  Shield,
  ShieldAlert,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  Upload,
  Workflow,
  X,
} from 'lucide-react';
import {
  fetchDocuments,
  fetchHealth,
  startIngestionRun,
  startQueryRun,
  subscribeToRunStream,
  updateRuntimeSettings,
} from './api';
import {
  DocumentItem,
  HealthResponse,
  PipelineEvent,
  PipelineType,
  RAGResponse,
  RetrievedChunk,
  RunRecord,
} from './types';
import { PipelineCanvas } from './components/PipelineCanvas';
import { StageInspector } from './components/StageInspector';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content?: string;
  response?: RAGResponse;
  chunks?: RetrievedChunk[];
  durationMs?: number | null;
  error?: string;
}

const SAMPLE_QUERIES = [
  'What are the ad-revenue split percentages and payout thresholds for Partner vs Affiliate creators under POL-MON-004?',
  'How many creators are in each tier in mwi_enterprise.db, and what was Q3 2026 revenue in FIN-RPT-2026Q3? (Tier 3+)',
  'What triggered the HDFC Corporate Bank AML & velocity fraud alert and what is the breach escalation SLA in PLB-SEC-009? (Tier 4)',
  'What is Media Wave Interactive’s cryptocurrency staking yield and NYSE stock ticker?',
];

const CLEARANCE_OPTIONS = [
  { value: 4, short: 'Tier 4 · Restricted', detail: 'Security / SRE / Exec' },
  { value: 3, short: 'Tier 3 · Confidential', detail: 'Finance / Legal / T&S' },
  { value: 2, short: 'Tier 2 · Internal', detail: 'All MWI Staff' },
];

export const App: React.FC = () => {
  const [darkMode] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState<boolean>(() =>
    typeof window !== 'undefined' ? window.innerWidth >= 1024 : true
  );
  const [rbacMenuOpen, setRbacMenuOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [showFilesList, setShowFilesList] = useState(false);

  // RAG configuration & sidebar state (backend config.py remains single source of truth)
  const [pendingFiles, setPendingFiles] = useState<File[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>('openai/gpt-oss-120b');
  const [responseLanguage, setResponseLanguage] = useState<string>('Auto (Match Query)');
  const [embeddingProfile, setEmbeddingProfile] = useState<string>('english');
  const [userClearance, setUserClearance] = useState<number>(4);
  const [topN, setTopN] = useState<number>(7);
  const [showDebug, setShowDebug] = useState<boolean>(true);
  const [statusBanner, setStatusBanner] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Live Visualizer state
  const [activeRun, setActiveRun] = useState<RunRecord | null>(null);
  const [visualizerPipeline, setVisualizerPipeline] = useState<PipelineType>('query');
  const [visualizerExpanded, setVisualizerExpanded] = useState<boolean>(false);
  const [visualizerVisible, setVisualizerVisible] = useState<boolean>(true);
  const [selectedStageId, setSelectedStageId] = useState<string | null>(null);

  // Chat state
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [promptInput, setPromptInput] = useState<string>('');
  const [openDebugIds, setOpenDebugIds] = useState<Record<string, boolean>>({});

  const unsubRef = useRef<(() => void) | null>(null);
  const chatEndRef = useRef<HTMLDivElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const rbacMenuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
  }, [darkMode]);

  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      if (rbacMenuRef.current && !rbacMenuRef.current.contains(e.target as Node)) {
        setRbacMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, []);

  const settingsAppliedRef = useRef(false);

  const refreshStats = useCallback(async () => {
    try {
      const [h, d] = await Promise.all([fetchHealth(), fetchDocuments()]);
      setHealth(h);
      setDocuments(d.documents);
      // Initialize controls from backend config once (config.py is the single source of truth)
      if (!settingsAppliedRef.current && h.settings) {
        settingsAppliedRef.current = true;
        if (h.settings.default_groq_model) setSelectedModel(h.settings.default_groq_model);
        if (h.settings.response_language) setResponseLanguage(h.settings.response_language);
        if (h.settings.embedding_profile) setEmbeddingProfile(h.settings.embedding_profile);
        if (h.settings.user_clearance) setUserClearance(h.settings.user_clearance);
        if (h.settings.rerank_top_n) setTopN(Math.min(10, Math.max(3, h.settings.rerank_top_n)));
      }
    } catch {
      // ignore transient startup poll error
    }
  }, []);

  useEffect(() => {
    refreshStats();
  }, [refreshStats]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, [messages]);

  useEffect(() => {
    return () => {
      unsubRef.current?.();
    };
  }, []);

  // Auto-resize composer textarea smoothly
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 144)}px`;
  }, [promptInput]);

  const isRunning = activeRun?.status === 'running';

  const attachStream = useCallback(
    (runId: string, onDone?: (finalRun: RunRecord) => void) => {
      unsubRef.current?.();
      unsubRef.current = subscribeToRunStream(runId, {
        onSnapshot: (snap) => {
          setActiveRun(snap);
        },
        onStageEvent: (ev: PipelineEvent) => {
          setActiveRun((prev) => {
            if (!prev || prev.run_id !== ev.run_id) return prev;
            const nextStages = { ...prev.stages };
            if (nextStages[ev.stage]) {
              nextStages[ev.stage] = {
                ...nextStages[ev.stage],
                status: ev.status,
                message: ev.message,
                duration_ms: ev.duration_ms ?? nextStages[ev.stage].duration_ms,
                metadata: { ...nextStages[ev.stage].metadata, ...ev.metadata },
              };
            }
            return {
              ...prev,
              stages: nextStages,
              events: [...prev.events, ev],
            };
          });
        },
        onComplete: (finalRun) => {
          setActiveRun(finalRun);
          refreshStats();
          onDone?.(finalRun);
        },
      });
    },
    [refreshStats]
  );

  const handleSaveAndReindex = async () => {
    if (isRunning) return;
    setStatusBanner(null);
    setSelectedStageId(null);
    setVisualizerVisible(true);
    setVisualizerPipeline('ingestion');

    try {
      const filesToSend = [...pendingFiles];
      const { run_id, run } = await startIngestionRun(filesToSend, true);
      setPendingFiles([]);
      if (fileInputRef.current) fileInputRef.current.value = '';
      setActiveRun(run);

      attachStream(run_id, (finalRun) => {
        if (finalRun.status === 'completed') {
          const totalChunks = finalRun.result?.total_chunks_indexed ?? 0;
          setStatusBanner({
            type: 'success',
            text:
              filesToSend.length > 0
                ? `Saved ${filesToSend.length} file(s) and indexed ${totalChunks} chunks.`
                : `Re-indexed knowledge base (${totalChunks} chunks).`,
          });
        } else {
          setStatusBanner({
            type: 'error',
            text: finalRun.error || 'Ingestion failed.',
          });
        }
      });
    } catch (err: any) {
      setStatusBanner({ type: 'error', text: err?.message || 'Failed to start indexing.' });
    }
  };

  const executeQuery = async (queryText: string) => {
    const trimmed = queryText.trim();
    if (!trimmed || isRunning) return;

    setPromptInput('');
    setSelectedStageId(null);
    setVisualizerVisible(true);
    setVisualizerPipeline('query');

    const priorHistory = messages
      .slice(-4)
      .map((m) => ({
        role: m.role,
        content: m.role === 'user' ? m.content || '' : m.response?.answer || '',
      }))
      .filter((m) => m.content.trim().length > 0);

    const userMsgId = `u_${Date.now()}`;
    setMessages((prev) => [...prev, { id: userMsgId, role: 'user', content: trimmed }]);

    try {
      const { run_id, run } = await startQueryRun({
        query: trimmed,
        model: selectedModel,
        response_language: responseLanguage,
        embedding_profile: embeddingProfile,
        user_clearance: userClearance,
        top_n: topN,
        chat_history: priorHistory.length > 0 ? priorHistory : undefined,
      });
      setActiveRun(run);

      attachStream(run_id, (finalRun) => {
        const asstId = `a_${Date.now()}`;
        if (finalRun.status === 'completed' && finalRun.result?.response) {
          setMessages((prev) => [
            ...prev,
            {
              id: asstId,
              role: 'assistant',
              response: finalRun.result.response,
              chunks: finalRun.result.chunks || [],
              durationMs: finalRun.total_duration_ms,
            },
          ]);
        } else {
          setMessages((prev) => [
            ...prev,
            {
              id: asstId,
              role: 'assistant',
              error: finalRun.error || 'RAG pipeline error while processing query.',
            },
          ]);
        }
      });
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `a_${Date.now()}`,
          role: 'assistant',
          error: err?.message || 'Failed to execute query.',
        },
      ]);
    }
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    executeQuery(promptInput);
  };

  const handleComposerKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      executeQuery(promptInput);
    }
  };

  const clearanceBadgeStyle =
    userClearance === 4
      ? 'border-rose-400/25 bg-rose-500/10 text-rose-200 hover:bg-rose-500/15'
      : userClearance === 3
      ? 'border-amber-400/25 bg-amber-500/10 text-amber-200 hover:bg-amber-500/15'
      : 'border-emerald-400/25 bg-emerald-500/10 text-emerald-200 hover:bg-emerald-500/15';

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#131314] text-[#e3e3e3]">
      {/* Mobile Backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/55 backdrop-blur-[1px] lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* ---------------- MINIMAL GEMINI-INSPIRED LEFT NAVIGATION ---------------- */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex flex-col bg-[#1e1f20] border-r border-white/[0.06] transition-all duration-200 ease-out lg:static lg:z-auto ${
          sidebarOpen
            ? 'w-[276px] translate-x-0'
            : '-translate-x-full lg:translate-x-0 lg:w-[68px]'
        }`}
      >
        {/* Top Rail Toggle Row */}
        <div className="flex h-14 shrink-0 items-center justify-between px-3.5">
          <button
            type="button"
            onClick={() => setSidebarOpen((v) => !v)}
            className="flex h-10 w-10 items-center justify-center rounded-full text-[#c4c7c5] hover:bg-[#282a2c] hover:text-[#e3e3e3] transition"
            title={sidebarOpen ? 'Collapse navigation' : 'Expand navigation'}
          >
            <PanelLeft className="h-5 w-5" />
          </button>

          {sidebarOpen && (
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              className="flex h-8 w-8 items-center justify-center rounded-full text-[#8e918f] hover:bg-[#282a2c] hover:text-[#e3e3e3] lg:hidden"
              title="Close navigation"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        {/* Hidden Multipart File Input (always mounted so ref stays active) */}
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.md,.txt,.csv,.xlsx,.xlsm,.png,.jpg,.jpeg,.webp"
          onChange={(e) => {
            if (e.target.files) {
              setPendingFiles(Array.from(e.target.files));
            }
          }}
          className="hidden"
        />

        {sidebarOpen ? (
          /* Expanded Minimal Navigation */
          <div className="flex flex-1 flex-col justify-between overflow-y-auto px-3 pb-4 pt-1 space-y-5">
            <div className="space-y-5">
              {/* Clear Chat History (Gemini Primary Pill Action) */}
              <button
                type="button"
                onClick={() => setMessages([])}
                disabled={messages.length === 0}
                className="flex w-full items-center gap-2.5 rounded-full bg-[#282a2c] px-4 py-2.5 text-[13px] font-medium text-[#e3e3e3] hover:bg-[#333537] disabled:opacity-50 disabled:hover:bg-[#282a2c] transition"
              >
                <Trash2 className="h-4 w-4 text-[#a8c7fa]" />
                <span>Clear Chat History</span>
              </button>

              {/* Knowledge Base Section */}
              <section className="space-y-2.5">
                <div className="flex items-center justify-between px-2">
                  <span className="text-[11px] font-medium uppercase tracking-wider text-[#8e918f]">
                    Knowledge Base
                  </span>
                  <span className="font-mono text-[11px] text-[#8e918f]">
                    {health?.source_files ?? documents.length} files · {health?.chroma_chunks ?? '—'} chunks
                  </span>
                </div>

                {/* Upload Trigger */}
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="flex w-full items-center gap-3 rounded-2xl border border-dashed border-white/[0.12] bg-[#131314]/45 px-3.5 py-2.5 text-left hover:border-[#a8c7fa]/45 hover:bg-[#282a2c]/55 transition"
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#282a2c] text-[#a8c7fa]">
                    <Upload className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <div className="truncate text-xs font-medium text-[#e3e3e3]">
                      Upload Company Files
                    </div>
                    <div className="truncate text-[10px] text-[#8e918f]">
                      PDF, MD, TXT, CSV, XLSX, Images
                    </div>
                  </div>
                </button>

                {pendingFiles.length > 0 && (
                  <div className="rounded-xl border border-[#a8c7fa]/25 bg-[#a8c7fa]/10 px-3 py-2 text-[11px] text-[#d3e3fd]">
                    <div className="font-medium">{pendingFiles.length} file(s) staged:</div>
                    <div className="mt-0.5 truncate text-[#a8c7fa]">
                      {pendingFiles.map((f) => f.name).join(', ')}
                    </div>
                  </div>
                )}

                {/* Save & Re-Index Knowledge Base */}
                <button
                  type="button"
                  onClick={handleSaveAndReindex}
                  disabled={isRunning}
                  className="flex w-full items-center justify-center gap-2 rounded-full bg-[#a8c7fa] px-4 py-2.5 text-xs font-semibold text-[#062e6f] hover:bg-[#bdd6fc] disabled:opacity-50 transition shadow-sm"
                >
                  <RefreshCw
                    className={`h-3.5 w-3.5 ${
                      isRunning && activeRun?.pipeline_type === 'ingestion' ? 'animate-spin' : ''
                    }`}
                  />
                  <span>Save &amp; Re-Index Knowledge Base</span>
                </button>

                {statusBanner && (
                  <div
                    className={`rounded-xl border px-3 py-2 text-[11px] leading-relaxed ${
                      statusBanner.type === 'success'
                        ? 'border-emerald-400/25 bg-emerald-500/10 text-emerald-200'
                        : 'border-rose-400/25 bg-rose-500/10 text-rose-200'
                    }`}
                  >
                    {statusBanner.text}
                  </div>
                )}
              </section>

              {/* Expandable Indexed Files */}
              <section className="space-y-1">
                <button
                  type="button"
                  onClick={() => setShowFilesList((v) => !v)}
                  className="flex w-full items-center justify-between rounded-full px-3 py-2 text-xs font-medium text-[#c4c7c5] hover:bg-[#282a2c] hover:text-[#e3e3e3] transition"
                >
                  <span className="flex items-center gap-2.5">
                    <FileText className="h-4 w-4 text-[#8e918f]" />
                    <span>Indexed Files</span>
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="rounded-full bg-[#282a2c] px-2 py-0.5 font-mono text-[10px] text-[#c4c7c5]">
                      {documents.length}
                    </span>
                    {showFilesList ? (
                      <ChevronDown className="h-3.5 w-3.5 text-[#8e918f]" />
                    ) : (
                      <ChevronRight className="h-3.5 w-3.5 text-[#8e918f]" />
                    )}
                  </span>
                </button>

                {showFilesList && (
                  <div className="mt-1 max-h-48 space-y-1 overflow-y-auto rounded-2xl bg-[#131314]/60 p-2.5 border border-white/[0.05]">
                    {documents.length === 0 ? (
                      <div className="px-1.5 py-1 text-[11px] text-[#8e918f]">
                        No indexed files found in ./data.
                      </div>
                    ) : (
                      documents.map((doc) => (
                        <div
                          key={doc.name}
                          className="flex items-center justify-between gap-2 rounded-lg px-2 py-1 text-[11px] text-[#c4c7c5] hover:bg-[#282a2c]/70 transition"
                        >
                          <span className="truncate font-mono" title={doc.name}>
                            {doc.name}
                          </span>
                          <span className="shrink-0 font-mono text-[10px] text-[#8e918f]">
                            {(doc.size_bytes / 1024).toFixed(1)} KB
                          </span>
                        </div>
                      ))
                    )}
                  </div>
                )}
              </section>
            </div>

            {/* Bottom Retrieval Controls (Top-N & Debug Toggle) */}
            <div className="space-y-3.5 border-t border-white/[0.06] pt-4">
              <div className="px-2 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="flex items-center gap-2 font-medium text-[#c4c7c5]">
                    <SlidersHorizontal className="h-3.5 w-3.5 text-[#8e918f]" />
                    Top-N Reranked Chunks
                  </span>
                  <span className="rounded-full bg-[#282a2c] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#a8c7fa]">
                    {topN}
                  </span>
                </div>
                <input
                  type="range"
                  min={3}
                  max={10}
                  value={topN}
                  onChange={(e) => setTopN(Number(e.target.value))}
                  className="h-1.5 w-full cursor-pointer appearance-none rounded-full bg-[#333537] accent-[#a8c7fa]"
                />
              </div>

              <button
                type="button"
                role="switch"
                aria-checked={showDebug}
                onClick={() => setShowDebug((v) => !v)}
                className="flex w-full items-center justify-between rounded-2xl px-2.5 py-2 text-xs font-medium text-[#c4c7c5] hover:bg-[#282a2c] hover:text-[#e3e3e3] transition"
              >
                <span className="flex items-center gap-2">
                  <Database className="h-3.5 w-3.5 text-[#8e918f]" />
                  <span>Sources &amp; Retrieval Debug</span>
                </span>
                <span
                  className={`relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors ${
                    showDebug ? 'bg-[#a8c7fa]' : 'bg-[#333537]'
                  }`}
                >
                  <span
                    className={`inline-block h-3.5 w-3.5 transform rounded-full transition-transform ${
                      showDebug ? 'translate-x-4 bg-[#062e6f]' : 'translate-x-1 bg-[#c4c7c5]'
                    }`}
                  />
                </span>
              </button>
            </div>
          </div>
        ) : (
          /* Collapsed Desktop Icon Rail */
          <div className="hidden lg:flex flex-1 flex-col items-center justify-between py-2">
            <div className="flex flex-col items-center gap-2.5">
              <button
                type="button"
                onClick={() => setMessages([])}
                disabled={messages.length === 0}
                title="Clear Chat History"
                className="flex h-10 w-10 items-center justify-center rounded-full bg-[#282a2c] text-[#a8c7fa] hover:bg-[#333537] disabled:opacity-45 transition"
              >
                <Trash2 className="h-4 w-4" />
              </button>

              <button
                type="button"
                onClick={() => {
                  setSidebarOpen(true);
                  fileInputRef.current?.click();
                }}
                title="Upload Company Files"
                className="flex h-10 w-10 items-center justify-center rounded-full text-[#c4c7c5] hover:bg-[#282a2c] hover:text-[#e3e3e3] transition"
              >
                <Upload className="h-4 w-4" />
              </button>

              <button
                type="button"
                onClick={handleSaveAndReindex}
                disabled={isRunning}
                title="Save & Re-Index Knowledge Base"
                className="flex h-10 w-10 items-center justify-center rounded-full text-[#a8c7fa] hover:bg-[#282a2c] disabled:opacity-45 transition"
              >
                <RefreshCw
                  className={`h-4 w-4 ${
                    isRunning && activeRun?.pipeline_type === 'ingestion' ? 'animate-spin' : ''
                  }`}
                />
              </button>

              <button
                type="button"
                onClick={() => {
                  setSidebarOpen(true);
                  setShowFilesList(true);
                }}
                title={`Indexed Files (${documents.length})`}
                className="flex h-10 w-10 items-center justify-center rounded-full text-[#c4c7c5] hover:bg-[#282a2c] hover:text-[#e3e3e3] transition"
              >
                <FileText className="h-4 w-4" />
              </button>
            </div>

            <div className="flex flex-col items-center gap-2 pb-2">
              <button
                type="button"
                onClick={() => setShowDebug((v) => !v)}
                title={`Sources & Retrieval Debug: ${showDebug ? 'On' : 'Off'}`}
                className={`flex h-10 w-10 items-center justify-center rounded-full transition ${
                  showDebug
                    ? 'bg-[#a8c7fa]/15 text-[#a8c7fa]'
                    : 'text-[#8e918f] hover:bg-[#282a2c] hover:text-[#e3e3e3]'
                }`}
              >
                <Database className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </aside>

      {/* ---------------- MAIN COLUMN ---------------- */}
      <div className="flex flex-1 flex-col min-w-0 overflow-hidden bg-[#131314]">
        {/* Top Navigation Bar */}
        <header className="flex h-14 shrink-0 items-center justify-between gap-2 px-3 sm:px-4 md:px-6">
          <div className="flex items-center gap-2 sm:gap-2.5 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen((v) => !v)}
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-[#c4c7c5] hover:bg-[#282a2c] hover:text-[#e3e3e3] lg:hidden transition"
              title="Toggle navigation"
            >
              <PanelLeft className="h-5 w-5" />
            </button>

            <div className="flex items-center gap-2 sm:gap-2.5 min-w-0">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#1e1f20] border border-white/[0.08] text-[#a8c7fa]">
                <Compass className="h-4 w-4" />
              </div>
              <div className="flex items-center gap-2 min-w-0">
                <span className="whitespace-nowrap text-[16px] sm:text-[17px] font-medium tracking-tight text-[#e3e3e3]">
                  RAGQuest
                </span>
                <span className="hidden md:inline-flex items-center whitespace-nowrap rounded-full bg-[#1e1f20] border border-white/[0.06] px-2.5 py-0.5 text-[11px] font-medium text-[#8e918f]">
                  {health?.storage_backend === 's3vectors' ? 'AWS S3 Vectors' : 'Hybrid RAG'}
                </span>
              </div>
            </div>
          </div>

          {/* Right Controls: RBAC Clearance Indicator + Visualizer Toggle */}
          <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
            <div ref={rbacMenuRef} className="relative">
              <button
                type="button"
                onClick={() => setRbacMenuOpen((v) => !v)}
                className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 sm:px-3 py-1.5 text-xs font-medium transition ${clearanceBadgeStyle}`}
                title="Active RBAC Clearance Tier (click to switch)"
              >
                <Shield className="h-3.5 w-3.5 shrink-0" />
                <span className="sm:hidden">Tier {userClearance}</span>
                <span className="hidden sm:inline">
                  RBAC: Tier {userClearance} (
                  {userClearance === 4
                    ? 'Restricted'
                    : userClearance === 3
                    ? 'Confidential'
                    : 'Internal'}
                  )
                </span>
                <ChevronDown className="h-3 w-3 shrink-0 opacity-75" />
              </button>

              {rbacMenuOpen && (
                <div className="absolute right-0 mt-2 w-64 rounded-2xl border border-white/[0.08] bg-[#1e1f20] p-1.5 shadow-2xl z-50">
                  <div className="px-3 py-1.5 text-[10px] font-medium uppercase tracking-wider text-[#8e918f]">
                    User Clearance (RBAC)
                  </div>
                  {CLEARANCE_OPTIONS.map((opt) => {
                    const active = userClearance === opt.value;
                    return (
                      <button
                        key={opt.value}
                        type="button"
                        onClick={() => {
                          setUserClearance(opt.value);
                          updateRuntimeSettings({ user_clearance: opt.value }).catch(() => {});
                          setRbacMenuOpen(false);
                        }}
                        className={`flex w-full items-center justify-between rounded-xl px-3 py-2 text-left text-xs transition ${
                          active
                            ? 'bg-[#a8c7fa]/15 text-[#e3e3e3]'
                            : 'text-[#c4c7c5] hover:bg-[#282a2c] hover:text-[#e3e3e3]'
                        }`}
                      >
                        <div>
                          <div className="font-medium">{opt.short}</div>
                          <div className="text-[11px] text-[#8e918f]">{opt.detail}</div>
                        </div>
                        {active && <CheckCircle2 className="h-4 w-4 text-[#a8c7fa] shrink-0" />}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => setVisualizerVisible((v) => !v)}
              className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 sm:px-3.5 py-1.5 text-xs font-medium transition ${
                visualizerVisible
                  ? 'border-[#a8c7fa]/35 bg-[#a8c7fa]/12 text-[#a8c7fa] hover:bg-[#a8c7fa]/20'
                  : 'border-white/[0.08] bg-[#1e1f20] text-[#c4c7c5] hover:bg-[#282a2c] hover:text-[#e3e3e3]'
              }`}
            >
              <Workflow className="h-3.5 w-3.5 shrink-0" />
              <span className="sm:hidden">{visualizerVisible ? 'Flow On' : 'Flow'}</span>
              <span className="hidden sm:inline">{visualizerVisible ? 'Visualizer On' : 'Show Visualizer'}</span>
            </button>
          </div>
        </header>

        {/* ---------------- EXPANDABLE PIPELINE VISUALIZATION PANEL ---------------- */}
        {visualizerVisible && (
          <div className="shrink-0 px-3 sm:px-4 md:px-6 pb-2">
            <section
              className={`relative flex flex-col overflow-hidden rounded-2xl border border-white/[0.08] bg-[#18191b] shadow-[0_8px_28px_rgba(0,0,0,0.3)] transition-all duration-200 ${
                visualizerExpanded ? 'h-[58vh]' : 'h-[215px]'
              }`}
            >
              {/* Clean Panel Header */}
              <div className="flex min-h-9 shrink-0 items-center justify-between gap-2 border-b border-white/[0.06] bg-[#1e1f20]/90 px-3 py-1 text-[11px]">
                <div className="flex items-center gap-2 sm:gap-2.5 min-w-0">
                  <div className="flex shrink-0 rounded-full bg-[#131314] p-0.5 border border-white/[0.06]">
                    <button
                      type="button"
                      onClick={() => {
                        setVisualizerPipeline('query');
                        setSelectedStageId(null);
                      }}
                      className={`whitespace-nowrap rounded-full px-2.5 py-0.5 font-medium transition ${
                        visualizerPipeline === 'query'
                          ? 'bg-[#282a2c] text-[#e3e3e3] shadow-sm'
                          : 'text-[#8e918f] hover:text-[#c4c7c5]'
                      }`}
                    >
                      Query Pipeline
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setVisualizerPipeline('ingestion');
                        setSelectedStageId(null);
                      }}
                      className={`whitespace-nowrap rounded-full px-2.5 py-0.5 font-medium transition ${
                        visualizerPipeline === 'ingestion'
                          ? 'bg-[#282a2c] text-[#e3e3e3] shadow-sm'
                          : 'text-[#8e918f] hover:text-[#c4c7c5]'
                      }`}
                    >
                      Ingestion Pipeline
                    </button>
                  </div>

                  {activeRun && activeRun.pipeline_type === visualizerPipeline && (
                    <span className="flex items-center gap-1.5 truncate font-mono text-[11px] text-[#c4c7c5]">
                      {activeRun.status === 'running' ? (
                        <>
                          <Loader2 className="h-3 w-3 shrink-0 animate-spin text-[#a8c7fa]" />
                          <span className="truncate text-[#a8c7fa] font-medium">Running live…</span>
                        </>
                      ) : activeRun.status === 'completed' ? (
                        <>
                          <CheckCircle2 className="h-3 w-3 shrink-0 text-emerald-400" />
                          <span className="truncate">
                            <span className="hidden sm:inline">Completed in </span>
                            {activeRun.total_duration_ms
                              ? `${(activeRun.total_duration_ms / 1000).toFixed(2)}s`
                              : '—'}
                          </span>
                        </>
                      ) : (
                        <span className="text-rose-400">Failed</span>
                      )}
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <span className="hidden md:inline text-[11px] text-[#8e918f]">
                    Click any stage node to inspect
                  </span>
                  <button
                    type="button"
                    onClick={() => setVisualizerExpanded((v) => !v)}
                    className="inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-white/[0.08] bg-[#282a2c] px-2.5 py-0.5 text-[11px] font-medium text-[#c4c7c5] hover:bg-[#333537] hover:text-[#e3e3e3] transition"
                    title={visualizerExpanded ? 'Compact Visualizer' : 'Expand Visualizer'}
                  >
                    {visualizerExpanded ? (
                      <>
                        <Minimize2 className="h-3 w-3" />
                        <span>Compact</span>
                      </>
                    ) : (
                      <>
                        <Maximize2 className="h-3 w-3" />
                        <span>Expand</span>
                      </>
                    )}
                  </button>
                </div>
              </div>

              {/* React Flow Canvas + Slide-Over Stage Inspector */}
              <div className="relative flex-1 min-h-0">
                <PipelineCanvas
                  key={`${visualizerPipeline}-${visualizerExpanded ? 'exp' : 'cmp'}-${health?.storage_backend ?? 'local'}`}
                  activeRun={activeRun}
                  pipeline={visualizerPipeline}
                  selectedStageId={selectedStageId}
                  onSelectStage={(sid) =>
                    setSelectedStageId((prev) => (prev === sid ? null : sid))
                  }
                  darkMode={darkMode}
                  isS3Vectors={health?.storage_backend === 's3vectors'}
                />

                {selectedStageId && (
                  <div className="absolute right-0 top-0 bottom-0 z-20 w-[370px] max-w-full border-l border-white/[0.08] shadow-2xl">
                    <StageInspector
                      stageId={selectedStageId}
                      activeRun={activeRun}
                      onClose={() => setSelectedStageId(null)}
                      isS3Vectors={health?.storage_backend === 's3vectors'}
                    />
                  </div>
                )}
              </div>
            </section>
          </div>
        )}

        {/* ---------------- GEMINI-INSPIRED CONVERSATION AREA ---------------- */}
        <main className="flex-1 overflow-y-auto px-4 md:px-8 py-6">
          {messages.length === 0 ? (
            <div className="mx-auto flex min-h-full max-w-[820px] flex-col justify-center py-6">
              <div className="mb-8 space-y-2">
                <div className="inline-flex items-center gap-2 rounded-full bg-[#1e1f20] border border-white/[0.06] px-3 py-1 text-xs font-medium text-[#a8c7fa]">
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>Grounded Enterprise Knowledge Assistant</span>
                </div>
                <h1 className="text-3xl md:text-4xl font-medium tracking-tight text-[#e3e3e3]">
                  <span className="bg-gradient-to-r from-[#a8c7fa] via-[#c58af9] to-[#a8c7fa] bg-clip-text text-transparent">
                    Ask anything
                  </span>{' '}
                  about your knowledge base
                </h1>
                <p className="text-sm md:text-[15px] text-[#8e918f] max-w-2xl">
                  Every response is retrieved via hybrid search, reranked for precision, and verified verbatim against your indexed documents.
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {SAMPLE_QUERIES.map((sq, idx) => (
                  <button
                    key={idx}
                    type="button"
                    disabled={isRunning}
                    onClick={() => executeQuery(sq)}
                    className="group flex flex-col justify-between rounded-2xl border border-white/[0.06] bg-[#1e1f20] p-4 text-left text-[13px] leading-relaxed text-[#c4c7c5] hover:bg-[#282a2c] hover:border-white/[0.12] hover:text-[#e3e3e3] disabled:opacity-50 transition"
                  >
                    <span>{sq}</span>
                    <span className="mt-3 inline-flex items-center gap-1 text-[11px] font-medium text-[#8e918f] group-hover:text-[#a8c7fa] transition">
                      <Sparkles className="h-3 w-3" />
                      Ask query
                    </span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto max-w-[820px] space-y-8 pb-4">
              {messages.map((msg, mIdx) => (
                <div
                  key={msg.id}
                  ref={mIdx === messages.length - 1 ? chatEndRef : undefined}
                >
                  {msg.role === 'user' ? (
                    /* User Bubble — Gemini Right-Aligned Capsule */
                    <div className="flex justify-end">
                      <div className="max-w-[82%] rounded-[24px] rounded-tr-[6px] bg-[#282a2c] px-5 py-3.5 text-[15px] leading-relaxed text-[#e3e3e3] shadow-sm">
                        <p className="whitespace-pre-wrap">{msg.content}</p>
                      </div>
                    </div>
                  ) : (
                    /* Assistant Response — Clean Spacious Gemini Turn */
                    <div className="flex items-start gap-4">
                      <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#1e1f20] border border-white/[0.08] text-[#a8c7fa]">
                        <Sparkles className="h-4 w-4" />
                      </div>

                      <div className="flex-1 min-w-0 space-y-4">
                        {msg.error ? (
                          <div className="rounded-2xl border border-rose-400/25 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
                            {msg.error}
                          </div>
                        ) : msg.response ? (
                          <>
                            {/* Grounding Status Indicator */}
                            <div className="flex flex-wrap items-center gap-2 text-xs">
                              {msg.response.is_supported ? (
                                msg.response.confidence === 'high' ? (
                                  <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/25 bg-emerald-500/10 px-3 py-1 font-medium text-emerald-300">
                                    <CheckCircle2 className="h-3.5 w-3.5" />
                                    Grounded in Company Documents · HIGH
                                  </span>
                                ) : (
                                  <span className="inline-flex items-center gap-1.5 rounded-full border border-[#a8c7fa]/30 bg-[#a8c7fa]/10 px-3 py-1 font-medium text-[#a8c7fa]">
                                    <CheckCircle2 className="h-3.5 w-3.5" />
                                    Partially Grounded · MEDIUM
                                  </span>
                                )
                              ) : (
                                <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-400/30 bg-amber-500/10 px-3 py-1 font-medium text-amber-300">
                                  <ShieldAlert className="h-3.5 w-3.5" />
                                  Not Found in Company Documents (Strict Abstention) · LOW
                                </span>
                              )}

                              {msg.durationMs && (
                                <span className="rounded-full bg-[#1e1f20] px-2.5 py-0.5 font-mono text-[11px] text-[#8e918f]">
                                  {(msg.durationMs / 1000).toFixed(2)}s
                                </span>
                              )}
                            </div>

                            {/* Readable Answer Body */}
                            <div className="whitespace-pre-wrap text-[15px] leading-[1.78] tracking-[-0.005em] text-[#e3e3e3]">
                              {msg.response.answer}
                            </div>

                            {/* Verified Citations */}
                            {msg.response.citations && msg.response.citations.length > 0 && (
                              <div className="rounded-2xl border border-white/[0.07] bg-[#1e1f20]/85 p-4 space-y-2.5">
                                <div className="flex items-center gap-1.5 text-xs font-medium text-[#c4c7c5]">
                                  <FileText className="h-3.5 w-3.5 text-[#a8c7fa]" />
                                  <span>Verified Citations ({msg.response.citations.length})</span>
                                </div>
                                <div className="space-y-2">
                                  {msg.response.citations.map((cit, cIdx) => (
                                    <div
                                      key={cIdx}
                                      className="rounded-xl bg-[#131314]/65 border border-white/[0.05] px-3 py-2 text-xs leading-relaxed text-[#c4c7c5]"
                                    >
                                      <span className="inline-block rounded-md bg-[#a8c7fa]/12 px-2 py-0.5 font-mono text-[11px] font-medium text-[#a8c7fa] mr-2">
                                        {cit.source_file}
                                      </span>
                                      <span className="italic text-[#c4c7c5]">"{cit.quote}"</span>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}

                            {/* Collapsible Sources & Retrieval Debug */}
                            {showDebug && msg.chunks && (
                              <div className="rounded-2xl border border-white/[0.07] bg-[#1a1b1c] overflow-hidden">
                                <button
                                  type="button"
                                  onClick={() =>
                                    setOpenDebugIds((prev) => ({
                                      ...prev,
                                      [msg.id]: !prev[msg.id],
                                    }))
                                  }
                                  className="flex w-full items-center justify-between px-4 py-2.5 text-xs font-medium text-[#c4c7c5] hover:bg-[#282a2c]/60 hover:text-[#e3e3e3] transition"
                                >
                                  <span className="flex items-center gap-2">
                                    <Database className="h-3.5 w-3.5 text-[#8e918f]" />
                                    <span>
                                      Sources &amp; Retrieval Debug ({msg.chunks.length} reranked chunks)
                                    </span>
                                  </span>
                                  {openDebugIds[msg.id] ? (
                                    <ChevronDown className="h-4 w-4 text-[#8e918f]" />
                                  ) : (
                                    <ChevronRight className="h-4 w-4 text-[#8e918f]" />
                                  )}
                                </button>

                                {openDebugIds[msg.id] && (
                                  <div className="divide-y divide-white/[0.06] border-t border-white/[0.06] px-4 py-3 space-y-3 text-xs">
                                    {msg.chunks.map((ch, rIdx) => (
                                      <div key={ch.chunk_id} className="pt-3 first:pt-0 space-y-1.5">
                                        <div className="flex flex-wrap items-center gap-1.5 font-medium text-[#e3e3e3]">
                                          <span className="rounded-md bg-[#282a2c] px-1.5 py-0.5 font-mono text-[11px] text-[#a8c7fa]">
                                            Rank #{rIdx + 1}
                                          </span>
                                          <span className="font-mono text-[#e3e3e3]">
                                            {ch.source_file}
                                          </span>
                                          <span className="font-mono text-[#8e918f]">
                                            ({ch.page_or_section})
                                          </span>
                                        </div>
                                        <div className="font-mono text-[11px] text-[#8e918f]">
                                          FlashRank: {ch.rerank_score.toFixed(4)} · RRF:{' '}
                                          {ch.rrf_score.toFixed(6)} · Dense Rank:{' '}
                                          {ch.dense_rank ?? '—'} · BM25 Rank: {ch.bm25_rank ?? '—'}
                                        </div>
                                        <pre className="whitespace-pre-wrap rounded-xl bg-[#131314] border border-white/[0.05] p-3 font-mono text-[11px] leading-relaxed text-[#c4c7c5]">
                                          {ch.text}
                                        </pre>
                                      </div>
                                    ))}
                                  </div>
                                )}
                              </div>
                            )}
                          </>
                        ) : null}
                      </div>
                    </div>
                  )}
                </div>
              ))}

              {isRunning && activeRun?.pipeline_type === 'query' && (
                <div className="flex items-center gap-4">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#1e1f20] border border-[#a8c7fa]/30 text-[#a8c7fa]">
                    <Loader2 className="h-4 w-4 animate-spin" />
                  </div>
                  <div className="text-sm text-[#c4c7c5]">
                    Retrieving hybrid context and generating grounded answer…
                  </div>
                </div>
              )}
            </div>
          )}
        </main>

        {/* ---------------- GEMINI ROUNDED MESSAGE COMPOSER ---------------- */}
        <footer className="shrink-0 bg-[#131314] px-4 md:px-8 pb-4 pt-2">
          <form onSubmit={handleFormSubmit} className="mx-auto max-w-[820px]">
            <div className="flex items-end gap-3 rounded-[28px] border border-white/[0.08] bg-[#1e1f20] px-5 py-2.5 shadow-[0_8px_30px_rgba(0,0,0,0.35)] focus-within:border-[#a8c7fa]/40 focus-within:bg-[#242628] transition-all">
              <textarea
                ref={textareaRef}
                rows={1}
                value={promptInput}
                onChange={(e) => setPromptInput(e.target.value)}
                onKeyDown={handleComposerKeyDown}
                disabled={isRunning}
                placeholder="Ask anything about your knowledge base..."
                className="max-h-36 flex-1 resize-none bg-transparent py-1.5 text-[15px] leading-relaxed text-[#e3e3e3] placeholder:text-[#8e918f] focus:outline-none disabled:opacity-60"
              />
              <button
                type="submit"
                disabled={isRunning || !promptInput.trim()}
                className="inline-flex h-10 shrink-0 items-center gap-1.5 rounded-full bg-[#a8c7fa] px-4 text-sm font-semibold text-[#062e6f] hover:bg-[#bdd6fc] disabled:bg-[#282a2c] disabled:text-[#8e918f] transition"
              >
                {isRunning && activeRun?.pipeline_type === 'query' ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
                <span>Ask</span>
              </button>
            </div>
            <div className="mt-2 text-center text-[11px] text-[#8e918f]">
              RAGQuest grounds answers in your indexed documents with verbatim quote verification.
            </div>
          </form>
        </footer>
      </div>
    </div>
  );
};
