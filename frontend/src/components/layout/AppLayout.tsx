import { Sidebar } from './Sidebar'
import { PhaseInputPanel } from '../input/PhaseInputPanel'
import { OutputPanel } from '../output/OutputPanel'

export function AppLayout() {
  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar />
      <main className="flex-1 flex overflow-hidden">
        {/* Left: Input */}
        <div className="w-[420px] min-w-[360px] border-r border-gray-800 overflow-y-auto p-6">
          <PhaseInputPanel />
        </div>
        {/* Right: Output */}
        <div className="flex-1 overflow-y-auto p-6">
          <OutputPanel />
        </div>
      </main>
    </div>
  )
}
