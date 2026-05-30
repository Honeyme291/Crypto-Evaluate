import { useState } from 'react'
import { ImageUploader } from './ImageUploader'
import { useAnalysisStore } from '../../store/analysisStore'
import { useSessionStore } from '../../store/sessionStore'

export function PhaseInputPanel() {
  const [inputMode, setInputMode] = useState<'latex' | 'image'>('latex')
  const {
    latexInput, setLatexInput,
    extractedPhases, extractionTitle,
    startAnalysis, isRunning,
  } = useAnalysisStore()
  const activeSessionId = useSessionStore(s => s.activeSessionId)
  const createSession = useSessionStore(s => s.createSession)

  return (
    <div className="flex flex-col h-full">
      <div className="flex gap-2 mb-4">
        <button
          onClick={() => setInputMode('latex')}
          className={`px-4 py-1.5 rounded text-sm font-medium transition ${
            inputMode === 'latex'
              ? 'bg-indigo-600 text-white'
              : 'bg-gray-800 text-gray-400 hover:text-gray-200'
          }`}
        >
          LaTeX 方案输入
        </button>
        <button
          onClick={() => setInputMode('image')}
          className={`px-4 py-1.5 rounded text-sm font-medium transition ${
            inputMode === 'image'
              ? 'bg-indigo-600 text-white'
              : 'bg-gray-800 text-gray-400 hover:text-gray-200'
          }`}
        >
          图片上传解析
        </button>
      </div>

      {inputMode === 'image' && <ImageUploader />}

      <div className="flex-1 flex flex-col gap-4 overflow-y-auto">
        {/* Single LaTeX textarea */}
        <div className="border border-gray-700 rounded-lg p-4">
          <label className="text-xs font-bold text-indigo-400 uppercase tracking-widest mb-2 block">
            粘贴密码学方案 LaTeX 代码
          </label>
          <textarea
            value={latexInput}
            onChange={e => setLatexInput(e.target.value)}
            placeholder={`粘贴完整 LaTeX 代码，系统将自动识别各阶段...\n\n示例格式：\n\\textbf{(1) Global Setup.}\n公式... $\\mathbb{G}=\\langle q, G, G_T, g, e\\rangle$\n\n\\textbf{(2) Key Generation.}\n公式...`}
            className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 font-mono resize-none focus:border-indigo-500 focus:outline-none"
            rows={18}
            spellCheck={false}
          />
        </div>

        {/* Extracted phases preview */}
        {extractedPhases.length > 0 && (
          <div className="border border-indigo-800 bg-indigo-950/30 rounded-lg p-4">
            <h3 className="text-xs font-bold text-indigo-400 mb-2">
              识别到的阶段
              {extractionTitle && <span className="text-gray-500 ml-2">({extractionTitle})</span>}
            </h3>
            <div className="space-y-1.5">
              {extractedPhases.map((p, i) => (
                <div key={i} className="flex items-center gap-2 text-sm">
                  <span className="text-indigo-300 font-mono w-8 text-right">
                    {p.number != null ? `(${p.number})` : `${i + 1}.`}
                  </span>
                  <span className="text-gray-300">{p.name}</span>
                  <span className="text-gray-600 text-xs">
                    {p.formula_count > 0 ? `${p.formula_count} 个公式` : ''}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {!activeSessionId ? (
        <button
          onClick={() => createSession()}
          className="mt-4 w-full py-3 rounded-lg font-semibold text-sm bg-indigo-600 hover:bg-indigo-500 text-white transition"
        >
          + 新建会话后开始分析
        </button>
      ) : (
        <button
          onClick={startAnalysis}
          disabled={isRunning || !latexInput.trim()}
          className={`mt-4 w-full py-3 rounded-lg font-semibold text-sm transition ${
            isRunning || !latexInput.trim()
              ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
              : 'bg-indigo-600 hover:bg-indigo-500 text-white'
          }`}
        >
          {isRunning ? '分析中...' : '开始分析'}
        </button>
      )}
    </div>
  )
}
