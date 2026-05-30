import { useAnalysisStore } from '../../store/analysisStore'

export function ToolCallViewer() {
  const { toolCalls, isRunning, statusMessage } = useAnalysisStore()

  if (toolCalls.length === 0 && !isRunning) return null

  return (
    <div className="border border-gray-700 rounded-lg overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700">
        <span className="text-xs font-medium text-gray-300">MCP 工具调用</span>
        {isRunning && statusMessage && (
          <span className="text-xs text-indigo-400 animate-pulse">{statusMessage}</span>
        )}
      </div>

      <div className="max-h-96 overflow-y-auto bg-gray-950">
        {toolCalls.map((tc, i) => (
          <div key={i} className="border-b border-gray-800 last:border-b-0">
            {/* Tool call header */}
            <div className="px-4 py-2 flex items-center gap-2">
              <span className="text-indigo-400 text-xs font-mono font-bold">{tc.tool_name}</span>
              <span className="text-gray-600 text-xs">
                {JSON.stringify(tc.arguments)}
              </span>
            </div>
            {/* Tool result */}
            {tc.result && (
              <div className="px-4 py-2 bg-gray-900/50 border-t border-gray-800">
                <pre className="text-xs text-gray-400 whitespace-pre-wrap font-mono overflow-x-auto">
                  {tc.result}
                </pre>
              </div>
            )}
          </div>
        ))}

        {isRunning && toolCalls.length === 0 && (
          <div className="px-4 py-6 text-center text-xs text-gray-500">
            等待 Claude 调用 MCP 工具...
          </div>
        )}
      </div>
    </div>
  )
}
