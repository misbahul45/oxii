'use client'

export default function Error() {
  return (
    <div className="p-6">
      <p className="text-red-600">Failed to load orchestrator</p>
      <button onClick={() => window.history.back()}>
        Go Back
      </button>
    </div>
  )
}
