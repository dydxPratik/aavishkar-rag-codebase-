import React from 'react';
import { Handle, Position, NodeProps } from '@xyflow/react';
import { motion } from 'framer-motion';
import {
  CheckCircle2,
  Clock,
  Cpu,
  Database,
  FileCode2,
  FileSearch,
  FileText,
  Filter,
  GitMerge,
  Loader2,
  MinusCircle,
  ScanText,
  ShieldCheck,
  Sparkles,
  SplitSquareVertical,
  UploadCloud,
  XCircle,
} from 'lucide-react';
import { StageStatus } from '../types';

export interface PipelineNodeData extends Record<string, unknown> {
  stageId: string;
  label: string;
  subtitle: string;
  pipelineType: 'ingestion' | 'query';
  status: StageStatus;
  durationMs: number | null;
  message: string;
  badgeText: string | null;
  selected: boolean;
  targetPos?: Position;
  sourcePos?: Position;
}

const STAGE_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  file_upload: UploadCloud,
  file_validation: ShieldCheck,
  document_parser: FileText,
  ocr_extraction: ScanText,
  recursive_chunking: SplitSquareVertical,
  embedding_generation: Cpu,
  vector_db_indexing: Database,
  bm25_indexing: FileCode2,
  query_input: FileSearch,
  tabular_sql: Database,
  query_embedding: Cpu,
  dense_retrieval: Database,
  bm25_retrieval: Filter,
  rrf_fusion: GitMerge,
  cross_encoder_rerank: Sparkles,
  context_assembly: FileCode2,
  llm_generation: Sparkles,
  citation_verification: ShieldCheck,
};

function statusStyles(status: StageStatus, selected: boolean) {
  const ring = selected ? 'ring-2 ring-[#a8c7fa]/85' : '';
  switch (status) {
    case 'running':
      return {
        card: `border-[#a8c7fa]/80 bg-[#22252a] shadow-[0_0_24px_-6px_rgba(168,199,250,0.4)] ${ring}`,
        badge: 'bg-[#a8c7fa]/15 text-[#a8c7fa] border-[#a8c7fa]/30',
        dot: 'text-[#a8c7fa]',
        label: 'Running',
      };
    case 'completed':
      return {
        card: `border-emerald-400/35 bg-[#1e1f20] hover:border-emerald-400/65 ${ring}`,
        badge: 'bg-emerald-500/12 text-emerald-300 border-emerald-400/25',
        dot: 'text-emerald-400',
        label: 'Completed',
      };
    case 'failed':
      return {
        card: `border-rose-400/60 bg-rose-950/25 ${ring}`,
        badge: 'bg-rose-500/15 text-rose-300 border-rose-400/30',
        dot: 'text-rose-400',
        label: 'Failed',
      };
    case 'skipped':
      return {
        card: `border-dashed border-white/[0.08] bg-[#18191b]/70 opacity-60 ${ring}`,
        badge: 'bg-white/[0.04] text-[#8e918f] border-white/[0.08]',
        dot: 'text-[#8e918f]',
        label: 'Skipped',
      };
    case 'waiting':
      return {
        card: `border-dashed border-white/[0.14] bg-[#1e1f20]/80 ${ring}`,
        badge: 'bg-amber-500/10 text-amber-300/90 border-amber-400/20',
        dot: 'text-amber-300/80',
        label: 'Waiting',
      };
    default:
      return {
        card: `border-white/[0.08] bg-[#1e1f20] hover:border-white/[0.18] hover:bg-[#242628] ${ring}`,
        badge: 'bg-white/[0.05] text-[#8e918f] border-white/[0.08]',
        dot: 'text-[#8e918f]',
        label: 'Idle',
      };
  }
}

export const PipelineNode: React.FC<NodeProps> = ({ data }) => {
  const d = data as unknown as PipelineNodeData;
  const Icon = STAGE_ICONS[d.stageId] || Cpu;
  const st = statusStyles(d.status, d.selected);
  const targetPosition = d.targetPos || Position.Left;
  const sourcePosition = d.sourcePos || Position.Right;

  return (
    <motion.div
      initial={{ opacity: 0.92, scale: 0.98 }}
      animate={{
        opacity: d.status === 'skipped' ? 0.58 : 1,
        scale: d.status === 'running' ? 1.02 : 1,
      }}
      transition={{ duration: 0.18 }}
      className={`relative w-[204px] rounded-2xl border px-3 py-2 transition-colors cursor-pointer select-none shadow-sm ${st.card}`}
    >
      <Handle
        type="target"
        position={targetPosition}
        className="!w-2 !h-2 !bg-[#5f6368] !border-0"
      />

      {d.status === 'running' && (
        <motion.div
          className="pointer-events-none absolute -inset-[1px] rounded-2xl border-2 border-[#a8c7fa]/75"
          animate={{ opacity: [0.3, 0.95, 0.3] }}
          transition={{ duration: 1.3, repeat: Infinity, ease: 'easeInOut' }}
        />
      )}

      {/* Header Row */}
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-[#282a2c] border border-white/[0.06]">
            <Icon className={`h-3.5 w-3.5 ${st.dot}`} />
          </div>
          <div className="min-w-0">
            <div className="truncate text-xs font-medium text-[#e3e3e3]">
              {d.label}
            </div>
            <div className="truncate text-[10px] font-mono text-[#8e918f]">
              {d.subtitle}
            </div>
          </div>
        </div>

        {/* Status Icon */}
        <div className="shrink-0 pt-0.5">
          {d.status === 'running' && <Loader2 className="h-3.5 w-3.5 animate-spin text-[#a8c7fa]" />}
          {d.status === 'completed' && <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />}
          {d.status === 'failed' && <XCircle className="h-3.5 w-3.5 text-rose-400" />}
          {d.status === 'skipped' && <MinusCircle className="h-3.5 w-3.5 text-[#8e918f]" />}
          {d.status === 'waiting' && <Clock className="h-3.5 w-3.5 text-amber-300/80" />}
        </div>
      </div>

      {/* Footer Status & Telemetry */}
      <div className="mt-1.5 flex items-center justify-between gap-1.5 pt-1.5 border-t border-white/[0.06]">
        <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-medium ${st.badge}`}>
          {st.label}
        </span>

        <div className="flex items-center gap-1 font-mono text-[10px] text-[#8e918f] truncate">
          {d.badgeText && (
            <span className="truncate rounded-md bg-[#282a2c] px-1.5 py-0.5 text-[#c4c7c5]">
              {d.badgeText}
            </span>
          )}
          {d.durationMs !== null && d.status !== 'skipped' && (
            <span className="shrink-0 tabular-nums font-medium text-[#c4c7c5]">
              {d.durationMs >= 1000 ? `${(d.durationMs / 1000).toFixed(2)}s` : `${Math.round(d.durationMs)}ms`}
            </span>
          )}
        </div>
      </div>

      <Handle
        type="source"
        position={sourcePosition}
        className="!w-2 !h-2 !bg-[#5f6368] !border-0"
      />
    </motion.div>
  );
};
