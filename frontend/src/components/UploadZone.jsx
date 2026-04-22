import React, { useCallback, useState } from 'react'
import { Upload, Film } from 'lucide-react'

const ACCEPTED = ['.mp4', '.avi', '.mov', '.mkv']

export default function UploadZone({ onFile, disabled }) {
  const [drag, setDrag] = useState(false)
  const [error, setError] = useState(null)

  const validate = (file) => {
    if (!file) return 'No file selected.'
    const ext = '.' + file.name.split('.').pop().toLowerCase()
    if (!ACCEPTED.includes(ext)) return `Unsupported format. Accepted: ${ACCEPTED.join(', ')}`
    if (file.size > 2 * 1024 * 1024 * 1024) return 'File exceeds 2 GB limit.'
    return null
  }

  const handle = useCallback((file) => {
    const err = validate(file)
    if (err) { setError(err); return }
    setError(null)
    onFile(file)
  }, [onFile])

  const onDrop = (e) => {
    e.preventDefault(); setDrag(false)
    handle(e.dataTransfer.files[0])
  }

  return (
    <div style={{ width: '100%' }}>
      <label
        htmlFor="video-upload"
        onDragOver={e => { e.preventDefault(); setDrag(true) }}
        onDragLeave={() => setDrag(false)}
        onDrop={onDrop}
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '1.2rem',
          padding: '3.5rem 2rem',
          border: `2px dashed ${drag ? 'var(--accent)' : 'var(--border-glow)'}`,
          borderRadius: '12px',
          background: drag ? 'var(--accent-dim)' : 'var(--bg-surface)',
          cursor: disabled ? 'not-allowed' : 'pointer',
          opacity: disabled ? 0.5 : 1,
          transition: 'all 0.2s ease',
          userSelect: 'none',
        }}
      >
        <div style={{
          width: 72, height: 72, borderRadius: '50%',
          background: 'var(--accent-dim)',
          border: '1px solid var(--accent)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <Film size={30} color="var(--accent)" />
        </div>

        <div style={{ textAlign: 'center' }}>
          <p style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '0.4rem' }}>
            Drop your drone video here
          </p>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
            or click to browse &nbsp;·&nbsp; {ACCEPTED.join(' ')}
          </p>
        </div>

        <div style={{
          display: 'flex', alignItems: 'center', gap: '0.5rem',
          padding: '0.55rem 1.4rem',
          borderRadius: '6px',
          background: 'var(--accent)',
          color: '#000',
          fontWeight: 700,
          fontSize: '0.9rem',
          letterSpacing: '0.04em',
        }}>
          <Upload size={16} /> SELECT FILE
        </div>
      </label>

      <input
        id="video-upload"
        type="file"
        accept={ACCEPTED.join(',')}
        style={{ display: 'none' }}
        disabled={disabled}
        onChange={e => handle(e.target.files[0])}
      />

      {error && (
        <p style={{
          marginTop: '0.75rem',
          color: 'var(--accent-warn)',
          fontFamily: 'var(--font-mono)',
          fontSize: '0.82rem',
        }}>
          ⚠ {error}
        </p>
      )}
    </div>
  )
}
