import { useState, useRef } from 'react'
import { apiClient } from '../../api/client'
import { useAnalysisStore } from '../../store/analysisStore'

export function ImageUploader() {
  const [isUploading, setIsUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const setLatexInput = useAnalysisStore(s => s.setLatexInput)

  const handleUpload = async () => {
    const file = fileRef.current?.files?.[0]
    if (!file) return

    setIsUploading(true)
    setError(null)

    try {
      const form = new FormData()
      form.append('file', file)
      const r = await apiClient.post('/api/analysis/parse-image', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 60_000,
      })
      // If endpoint returns raw latex string
      if (r.data.latex) {
        setLatexInput(r.data.latex)
      }
      // Backward compat: if endpoint returns phases dict
      else if (r.data.phases) {
        const phases = r.data.phases as Record<string, string>
        const latex = Object.entries(phases)
          .filter(([, v]) => v)
          .map(([k, v]) => `\\textbf{${k}}\n${v}`)
          .join('\n\n')
        setLatexInput(latex)
      }
    } catch (err: any) {
      setError(err.message || '图片解析失败')
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <div className="mb-4 border border-gray-700 rounded-lg p-4">
      <p className="text-xs text-gray-400 mb-2">上传公式图片，自动识别各阶段 LaTeX</p>
      <input
        ref={fileRef}
        type="file"
        accept="image/png,image/jpeg,image/webp"
        className="text-sm text-gray-400 file:mr-3 file:py-1.5 file:px-3 file:rounded file:border-0 file:text-sm file:font-medium file:bg-indigo-600 file:text-white hover:file:bg-indigo-500"
      />
      <button
        onClick={handleUpload}
        disabled={isUploading}
        className="ml-2 px-3 py-1.5 text-sm rounded bg-gray-800 text-gray-300 hover:text-white transition disabled:opacity-50"
      >
        {isUploading ? '解析中...' : '解析'}
      </button>
      {error && <p className="text-xs text-red-400 mt-2">{error}</p>}
    </div>
  )
}
