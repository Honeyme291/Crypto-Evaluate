import { ToolCallViewer } from './ToolCallViewer'
import { TimingResult } from './TimingResult'
import { useAnalysisStore } from '../../store/analysisStore'

function PhaseProgressBar() {
  const { extractedPhases, currentPhaseIndex, phaseTotal, isRunning } = useAnalysisStore()

  if (extractedPhases.length === 0) return null

  return (
    <div className="border border-gray-700 rounded-lg p-3">
      <div className="flex items-center gap-1 overflow-x-auto">
        {extractedPhases.map((phase, i) => {
          const isActive = isRunning && i === currentPhaseIndex
          const isDone = i < currentPhaseIndex || !isRunning
          const label = phase.number != null ? `(${phase.number})` : `${i + 1}.`

          return (
            <div
              key={i}
              className={`flex items-center gap-1 px-2 py-1 rounded text-xs whitespace-nowrap transition ${
                isActive
                  ? 'bg-indigo-600 text-white'
                  : isDone && currentPhaseIndex >= 0
                  ? 'bg-indigo-900/50 text-indigo-300'
                  : 'bg-gray-800 text-gray-500'
              }`}
            >
              <span className="font-mono">{label}</span>
              <span className="max-w-[80px] truncate">{phase.name}</span>
            </div>
          )
        })}
      </div>
      {isRunning && phaseTotal > 0 && (
        <div className="mt-2 text-xs text-gray-500">
          进度: {currentPhaseIndex + 1} / {phaseTotal}
        </div>
      )}
    </div>
  )
}

export function OutputPanel() {
  const { analysisText, toolCalls, isRunning, extractedPhases, statusMessage } = useAnalysisStore()

  const hasContent = analysisText || toolCalls.length > 0 || isRunning || extractedPhases.length > 0

  if (!hasContent) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <p className="text-gray-500 text-sm">在左侧粘贴密码学方案的 LaTeX 代码</p>
          <p className="text-gray-600 text-xs mt-1">点击"开始分析"后，系统将自动识别阶段并通过 MCP 工具执行</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Status message */}
      {statusMessage && (
        <div className="flex items-center gap-2 text-sm text-indigo-300">
          {isRunning && (
            <span className="inline-block w-2 h-2 bg-indigo-400 rounded-full animate-pulse" />
          )}
          <span>{statusMessage}</span>
        </div>
      )}

      {/* Phase progress */}
      <PhaseProgressBar />

      {/* Analysis text from LLM */}
      {analysisText && (
        <div className="border border-gray-700 rounded-lg p-4">
          <h3 className="text-xs font-medium text-gray-400 mb-2">分析说明</h3>
          <div className="text-sm text-gray-300 whitespace-pre-wrap leading-relaxed">
            {analysisText}
          </div>
        </div>
      )}

      {/* Tool calls */}
      <ToolCallViewer />

      {/* Per-phase timing results */}
      <TimingResult />
    </div>
  )
}
