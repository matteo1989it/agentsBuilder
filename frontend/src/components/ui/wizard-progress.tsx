import React from 'react'

export const WizardProgress: React.FC<{ current: number; total: number }> = ({ current, total }) => {
  const segments = Array.from({ length: total })
  return (
    <div aria-label="wizard-progress" style={{ display: 'flex', gap: 4, width: '240px' }}>
      {segments.map((_, idx) => (
        <div key={idx} style={{
          flex: 1,
          height: 6,
          borderRadius: 999,
          background: idx <= current ? '#2563eb' : '#e5e7eb',
          transition: 'background-color 0.2s ease'
        }} />
      ))}
    </div>
  )
}

export default WizardProgress
