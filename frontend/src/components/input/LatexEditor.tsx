import { useEffect, useRef } from 'react'
import katex from 'katex'

interface Props {
  value: string
  onChange: (val: string) => void
  placeholder?: string
}

export function LatexEditor({ value, onChange, placeholder }: Props) {
  const previewRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (previewRef.current && value.trim()) {
      try {
        katex.render(value, previewRef.current, { throwOnError: false, displayMode: true })
      } catch {
        previewRef.current.textContent = ''
      }
    } else if (previewRef.current) {
      previewRef.current.textContent = ''
    }
  }, [value])

  return (
    <div className="space-y-2">
      <textarea
        value={value}
        onChange={e => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 font-mono resize-none focus:border-indigo-500 focus:outline-none"
        rows={3}
      />
      {value.trim() && (
        <div
          ref={previewRef}
          className="bg-gray-900/50 rounded px-3 py-2 text-gray-300 overflow-x-auto text-sm"
        />
      )}
    </div>
  )
}
