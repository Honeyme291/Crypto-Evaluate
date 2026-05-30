import { useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { useAnalysisStore } from '../../store/analysisStore'

interface TimingOps {
  operations: Record<string, { count: number; total_ms: number; avg_ms: number }>
  total_ms: number
  last_operation_ms: number
}

function PhaseTimingChart({ timing }: { timing: TimingOps }) {
  const chartData = Object.entries(timing.operations || {}).map(([name, data]) => ({
    name: name.replace(/_/g, ' '),
    total_ms: Math.round(data.total_ms * 1000) / 1000,
    avg_ms: Math.round(data.avg_ms * 1000) / 1000,
    count: data.count,
  }))

  if (chartData.length === 0) return null

  return (
    <div className="space-y-3 mt-3">
      <div className="grid grid-cols-3 gap-2">
        {chartData.slice(0, 6).map(item => (
          <div key={item.name} className="bg-gray-800 rounded-lg p-2 text-center">
            <p className="text-xs text-gray-400 truncate">{item.name}</p>
            <p className="text-sm font-bold text-indigo-300">{item.total_ms.toFixed(3)}</p>
            <p className="text-xs text-gray-500">ms ({item.count}x)</p>
          </div>
        ))}
      </div>
      <ResponsiveContainer width="100%" height={180}>
        <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#9ca3af' }} />
          <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} unit=" ms" />
          <Tooltip
            contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 6 }}
            labelStyle={{ color: '#e5e7eb' }}
            formatter={(val: number) => [`${val.toFixed(4)} ms`, '耗时']}
          />
          <Bar dataKey="total_ms" fill="#6366f1" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

function PhaseTimingAccordion({
  phaseNumber,
  phaseName,
  timing,
}: {
  phaseNumber: number | null
  phaseName: string
  timing: TimingOps
}) {
  const [open, setOpen] = useState(true)
  const label = phaseNumber != null ? `(${phaseNumber}) ${phaseName}` : phaseName
  const totalMs = timing.total_ms ?? 0

  return (
    <div className="border border-gray-700 rounded-lg overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between px-4 py-3 hover:bg-gray-800/50 transition"
      >
        <div className="flex items-center gap-2">
          <span className="text-indigo-400 text-xs">{open ? '▼' : '▶'}</span>
          <span className="text-sm text-gray-200 font-medium">{label}</span>
        </div>
        <span className="text-xs text-indigo-300 font-mono">{totalMs.toFixed(3)} ms</span>
      </button>
      {open && (
        <div className="px-4 pb-4">
          <PhaseTimingChart timing={timing} />
        </div>
      )}
    </div>
  )
}

export function TimingResult() {
  const { phaseTimings, extractedPhases, error } = useAnalysisStore()

  if (error) {
    return (
      <div className="border border-red-800 rounded-lg p-4 bg-red-950/30">
        <p className="text-xs font-bold text-red-400 mb-2">错误</p>
        <pre className="text-xs text-red-300 whitespace-pre-wrap">{error}</pre>
      </div>
    )
  }

  const timingEntries = Object.values(phaseTimings)
  if (timingEntries.length === 0) return null

  // Calculate total across all phases
  const grandTotal = timingEntries.reduce((sum, t) => sum + (t.timing?.total_ms ?? 0), 0)

  // Use extracted phases order if available, otherwise use timing keys
  const orderedPhases = extractedPhases.length > 0
    ? extractedPhases
        .map(p => ({
          number: p.number,
          name: p.name,
          timing: phaseTimings[p.name]?.timing,
        }))
        .filter(p => p.timing)
    : timingEntries.map(t => ({
        number: t.phase_number,
        name: t.phase_name,
        timing: t.timing,
      }))

  return (
    <div className="border border-gray-700 rounded-lg p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-gray-200">各阶段计时结果</h3>
        <span className="text-xs text-gray-500">总计: {grandTotal.toFixed(3)} ms</span>
      </div>

      {orderedPhases.map((p, i) => (
        <PhaseTimingAccordion
          key={p.name ?? i}
          phaseNumber={p.number}
          phaseName={p.name}
          timing={p.timing!}
        />
      ))}
    </div>
  )
}
