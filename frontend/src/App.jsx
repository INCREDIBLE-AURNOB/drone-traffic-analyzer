import React, { useState, useCallback, useEffect } from 'react'
import { Activity, Radar } from 'lucide-react'
import UploadZone from './components/UploadZone.jsx'
import ProgressPanel from './components/ProgressPanel.jsx'
import ResultsPanel from './components/ResultsPanel.jsx'
import { uploadVideo, subscribeToJob } from './utils/api.js'

// App states: idle | uploading | processing | completed | failed
export default function App() {
  const [appState, setAppState]         = useState('idle')
  const [uploadProgress, setUploadProgress] = useState(null)
  const [job, setJob]                   = useState(null)
  const [jobId, setJobId]               = useState(null)

  // Subscribe to SSE once we have a jobId
  useEffect(() => {
    if (!jobId) return
    const unsub = subscribeToJob(
      jobId,
      (data) => setJob(data),
      (data) => {
        setJob(data)
        setAppState(data.status === 'completed' ? 'completed' : 'failed')
      }
    )
    return unsub
  }, [jobId])

  const handleFile = useCallback(async (file) => {
    setAppState('uploading')
    setUploadProgress(0)
    setJob(null)

    try {
      const { data } = await uploadVideo(file, setUploadProgress)
      setJobId(data.job_id)
      setJob({ job_id: data.job_id, status: 'queued', progress: 0, stage: 'Queued' })
      setAppState('processing')
      setUploadProgress(null)
    } catch (err) {
      const msg = err.response?.data?.detail ?? err.message
      setJob({ status: 'failed', error: msg })
      setAppState('failed')
      setUploadProgress(null)
    }
  }, [])

  const handleReset = () => {
    setAppState('idle')
    setUploadProgress(null)
    setJob(null)
    setJobId(null)
  }

  const showProgress = ['uploading', 'processing', 'failed'].includes(appState) && appState !== 'completed'
  const showResults  = appState === 'completed' && job?.summary

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>

      {/* ── Header ──────────────────────────────────────────────────────── */}
      <header style={{
        padding: '1.25rem 2rem',
        borderBottom: '1px solid var(--border)',
        display: 'flex',
        alignItems: 'center',
        gap: '0.75rem',
        backdropFilter: 'blur(12px)',
        background: 'rgba(8,11,18,0.8)',
        position: 'sticky', top: 0, zIndex: 10,
      }}>
        <div style={{
          width: 36, height: 36, borderRadius: '8px',
          background: 'var(--accent-dim)',
          border: '1px solid var(--accent)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <Radar size={18} color="var(--accent)" />
        </div>
        <div>
          <span style={{
            fontFamily: 'var(--font-display)',
            fontWeight: 800,
            fontSize: '1rem',
            letterSpacing: '0.12em',
            textTransform: 'uppercase',
            color: 'var(--text-primary)',
          }}>
            ANTS
          </span>
          <span style={{
            marginLeft: '0.5rem',
            fontFamily: 'var(--font-mono)',
            fontSize: '0.72rem',
            color: 'var(--text-muted)',
            letterSpacing: '0.08em',
          }}>
            / DRONE TRAFFIC ANALYZER
          </span>
        </div>

        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
          <span style={{
            width: 7, height: 7, borderRadius: '50%',
            background: appState === 'processing' ? 'var(--accent)' : 'var(--accent-ok)',
            boxShadow: `0 0 6px ${appState === 'processing' ? 'var(--accent)' : 'var(--accent-ok)'}`,
            animation: appState === 'processing' ? 'pulse 1.4s infinite' : 'none',
            display: 'inline-block',
          }} />
          <span style={{
            fontFamily: 'var(--font-mono)',
            fontSize: '0.7rem',
            color: 'var(--text-secondary)',
            textTransform: 'uppercase',
            letterSpacing: '0.08em',
          }}>
            {appState === 'processing' ? 'Processing' : 'System Ready'}
          </span>
        </div>
      </header>

      {/* ── Main ───────────────────────────────────────────────────────── */}
      <main style={{
        flex: 1,
        maxWidth: 900,
        width: '100%',
        margin: '0 auto',
        padding: '3rem 1.5rem',
        display: 'flex',
        flexDirection: 'column',
        gap: '2rem',
      }}>

        {/* Hero title — only on idle */}
        {appState === 'idle' && (
          <div style={{ textAlign: 'center', marginBottom: '1rem' }}>
            <div style={{
              display: 'inline-flex', alignItems: 'center', gap: '0.5rem',
              padding: '0.3rem 0.9rem',
              background: 'var(--accent-dim)',
              border: '1px solid rgba(0,229,255,0.25)',
              borderRadius: '100px',
              marginBottom: '1.5rem',
            }}>
              <Activity size={12} color="var(--accent)" />
              <span style={{
                fontFamily: 'var(--font-mono)',
                fontSize: '0.7rem',
                color: 'var(--accent)',
                letterSpacing: '0.12em',
                textTransform: 'uppercase',
              }}>
                Computer Vision Pipeline
              </span>
            </div>

            <h1 style={{
              fontFamily: 'var(--font-display)',
              fontSize: 'clamp(2rem, 5vw, 3.2rem)',
              fontWeight: 800,
              lineHeight: 1.1,
              letterSpacing: '-0.02em',
              color: 'var(--text-primary)',
              marginBottom: '1rem',
            }}>
              Smart Drone{' '}
              <span style={{
                color: 'var(--accent)',
                textShadow: '0 0 24px rgba(0,229,255,0.4)',
              }}>
                Traffic Analyzer
              </span>
            </h1>

            <p style={{
              color: 'var(--text-secondary)',
              fontSize: '1rem',
              maxWidth: 520,
              margin: '0 auto',
              lineHeight: 1.7,
            }}>
              Upload aerial drone footage. YOLOv8 detects and tracks every vehicle.
              Get a full report with counts, types, and timestamps.
            </p>
          </div>
        )}

        {/* Upload zone — visible when idle or after failure to allow retry */}
        {(appState === 'idle' || appState === 'failed') && (
          <div>
            {appState === 'failed' && (
              <div style={{
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                marginBottom: '1rem',
              }}>
                <p style={{
                  fontFamily: 'var(--font-mono)', fontSize: '0.82rem',
                  color: 'var(--accent-warn)',
                }}>
                  Processing failed. Try another video.
                </p>
                <button onClick={handleReset} style={ghostBtn}>
                  ← Start over
                </button>
              </div>
            )}
            <UploadZone onFile={handleFile} disabled={false} />
          </div>
        )}

        {/* Progress panel */}
        {(appState === 'uploading' || appState === 'processing') && (
          <ProgressPanel job={job} uploadProgress={uploadProgress} />
        )}

        {/* Results */}
        {showResults && (
          <div>
            <div style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              marginBottom: '1.5rem',
            }}>
              <h2 style={{
                fontFamily: 'var(--font-display)',
                fontWeight: 700, fontSize: '1.1rem',
                letterSpacing: '0.05em', textTransform: 'uppercase',
                color: 'var(--accent-ok)',
              }}>
                ✓ Analysis Complete
              </h2>
              <button onClick={handleReset} style={ghostBtn}>
                ← Analyze another
              </button>
            </div>
            <ResultsPanel job={job} />
          </div>
        )}
      </main>

      {/* ── Footer ─────────────────────────────────────────────────────── */}
      <footer style={{
        padding: '1rem 2rem',
        borderTop: '1px solid var(--border)',
        textAlign: 'center',
      }}>
        <p style={{
          fontFamily: 'var(--font-mono)',
          fontSize: '0.7rem',
          color: 'var(--text-muted)',
          letterSpacing: '0.08em',
        }}>
          ANTS · Automated Drone Analytics · YOLOv8 + IoU Tracker
        </p>
      </footer>

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.3; }
        }
      `}</style>
    </div>
  )
}

const ghostBtn = {
  background: 'transparent',
  border: '1px solid var(--border-glow)',
  color: 'var(--text-secondary)',
  borderRadius: '6px',
  padding: '0.4rem 0.9rem',
  fontSize: '0.8rem',
  fontFamily: 'var(--font-mono)',
  cursor: 'pointer',
  letterSpacing: '0.04em',
  transition: 'border-color 0.15s, color 0.15s',
}
