import React from 'react'
import { Cpu, Clock } from 'lucide-react'

export default function ProgressPanel({ job, uploadProgress }) {
  const isUploading = uploadProgress !== null && uploadProgress < 100
  const progress = isUploading ? uploadProgress : (job?.progress ?? 0)
  const stage = isUploading ? `Uploading… ${uploadProgress}%` : (job?.stage ?? 'Initializing')
  const status = job?.status ?? 'uploading'

  const statusColor = {
    queued: 'var(--text-secondary)',
    processing: 'var(--accent)',
    completed: 'var(--accent-ok)',
    failed: 'var(--accent-warn)',
    uploading: 'var(--accent)',
  }[status] ?? 'var(--accent)'

  return (
    <div style={{
      padding: '2rem',
      background: 'var(--bg-card)',
      border: '1px solid var(--border)',
      borderRadius: '12px',
    }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '1.5rem' }}>
        <Cpu size={18} color="var(--accent)" />
        <span style={{ fontWeight: 700, fontSize: '0.95rem', letterSpacing: '0.06em', textTransform: 'uppercase' }}>
          Processing Pipeline
        </span>
        <span style={{
          marginLeft: 'auto',
          fontFamily: 'var(--font-mono)',
          fontSize: '0.75rem',
          color: statusColor,
          textTransform: 'uppercase',
          letterSpacing: '0.08em',
        }}>
          ● {status}
        </span>
      </div>

      {/* Progress bar */}
      <div style={{
        height: 6, borderRadius: 3,
        background: 'var(--bg-surface)',
        overflow: 'hidden',
        marginBottom: '0.75rem',
      }}>
        <div style={{
          height: '100%',
          width: `${progress}%`,
          background: status === 'failed'
            ? 'var(--accent-warn)'
            : `linear-gradient(90deg, var(--accent), var(--accent-ok))`,
          borderRadius: 3,
          transition: 'width 0.4s ease',
          boxShadow: '0 0 8px var(--accent)',
        }} />
      </div>

      {/* Stage + percent */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <p style={{
          fontFamily: 'var(--font-mono)',
          fontSize: '0.8rem',
          color: 'var(--text-secondary)',
        }}>
          {stage}
        </p>
        <p style={{
          fontFamily: 'var(--font-mono)',
          fontSize: '0.8rem',
          color: 'var(--accent)',
          fontWeight: 700,
        }}>
          {progress}%
        </p>
      </div>

      {/* Frame counter */}
      {job?.frames_processed && job?.total_frames && (
        <p style={{
          marginTop: '0.5rem',
          fontFamily: 'var(--font-mono)',
          fontSize: '0.75rem',
          color: 'var(--text-muted)',
        }}>
          Frames: {job.frames_processed.toLocaleString()} / {job.total_frames.toLocaleString()}
        </p>
      )}

      {/* Error */}
      {job?.error && (
        <p style={{
          marginTop: '1rem',
          color: 'var(--accent-warn)',
          fontFamily: 'var(--font-mono)',
          fontSize: '0.82rem',
          background: 'rgba(255,107,53,0.08)',
          padding: '0.6rem 0.8rem',
          borderRadius: '6px',
          border: '1px solid rgba(255,107,53,0.3)',
        }}>
          Error: {job.error}
        </p>
      )}
    </div>
  )
}
