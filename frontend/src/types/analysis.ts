/** @deprecated Use raw LaTeX input instead */
export interface PhaseInput {
  setup: string
  keygen: string
  encrypt: string
  decrypt: string
}

export interface ExtractedPhase {
  number: number | null
  name: string
  formula_count: number
}

export interface PhaseTiming {
  phase_number: number | null
  phase_name: string
  timing: TimingData
}

export interface TimingData {
  operations: Record<string, { count: number; total_ms: number; avg_ms: number }>
  total_ms: number
  last_operation_ms: number
}

export interface ToolCallEvent {
  tool_name: string
  arguments: Record<string, any>
}

export interface ToolResultEvent {
  tool_name: string
  result: string
}

export type WSMessage =
  | { event: 'status'; data: { step: string; message: string; phase_index?: number; phase_total?: number } }
  | { event: 'phases_extracted'; data: { title: string | null; phases: ExtractedPhase[] } }
  | { event: 'phase_timing'; data: PhaseTiming }
  | { event: 'tool_call'; data: ToolCallEvent }
  | { event: 'tool_result'; data: ToolResultEvent }
  | { event: 'analysis_text'; data: { text: string } }
  | { event: 'error'; data: { message: string } }
  | { event: 'done'; data: { session_id: string } }
