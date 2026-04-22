import React from 'react'
import { Download, Car, Truck, Bus, Bike, Activity, Clock, Film } from 'lucide-react'
import { getReportUrl, getVideoUrl } from '../utils/api'

const TYPE_ICONS = { car: Car, truck: Truck, bus: Bus, motorcycle: Bike }

function StatCard({ label, value, accent, sub }) {
  return (
    <div style={{
      flex: 1,
      minWidth: 160,
      padding: '1.25rem 1.5rem',
      background: 'var(--bg-surface)',
      border: '1px solid var(--border)',
      borderRadius: '10px',
      borderTop: `2px solid ${accent ?? 'var(--accent)'}`,
    }}>
      <p style={{
        fontFamily: 'var(--font-mono)',
        fontSize: '0.72rem',
        color: 'var(--text-secondary)',
        textTransform: 'uppercase',
        letterSpacing: '0.1em',
        marginBottom: '0.5rem',
      }}>
        {label}
      </p>
      <p style={{
        fontFamily: 'var(--font-mono)',
        fontSize: '2rem',
        fontWeight: 700,
        color: accent ?? 'var(--accent)',
        lineHeight: 1,
      }}>
        {value}
      </p>
      {sub && (
        <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.3rem' }}>{sub}</p>
      )}
    </div>
  )
}

function TypeBadge({ type, count }) {
  const Icon = TYPE_ICONS[type] ?? Car
  const colors = {
    car: '#00E5FF', truck: '#FF6B35', bus: '#818CF8', motorcycle: '#FACC15'
  }
  const color = colors[type] ?? '#00E5FF'

  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: '0.6rem',
      padding: '0.6rem 1rem',
      background: 'var(--bg-surface)',
      border: `1px solid ${color}33`,
      borderRadius: '8px',
      flex: 1, minWidth: 130,
    }}>
      <Icon size={18} color={color} />
      <span style={{ textTransform: 'capitalize', fontWeight: 600, color: 'var(--text-primary)' }}>
        {type}s
      </span>
      <span style={{
        marginLeft: 'auto',
        fontFamily: 'var(--font-mono)',
        fontWeight: 700,
        color,
      }}>
        {count}
      </span>
    </div>
  )
}

export default function ResultsPanel({ job }) {
  const s = job.summary
  const videoUrl = getVideoUrl(job.job_id)
  const reportUrl = getReportUrl(job.job_id)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>

      {/* Headline stats */}
      <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
        <StatCard
          label="Unique Vehicles"
          value={s.unique_vehicles}
          accent="var(--accent-ok)"
        />
        <StatCard
          label="Processing Time"
          value={`${s.processing_duration_seconds}s`}
          accent="var(--accent)"
          sub={`${s.frames_processed} frames @ ${s.fps?.toFixed(1)} fps`}
        />
        <StatCard
          label="Vehicle Types"
          value={Object.keys(s.vehicle_breakdown).length}
          accent="#818CF8"
        />
      </div>

      {/* Type breakdown */}
      {Object.keys(s.vehicle_breakdown).length > 0 && (
        <div>
          <p style={{
            fontFamily: 'var(--font-mono)', fontSize: '0.72rem',
            color: 'var(--text-secondary)', textTransform: 'uppercase',
            letterSpacing: '0.1em', marginBottom: '0.75rem',
          }}>
            Vehicle Breakdown
          </p>
          <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
            {Object.entries(s.vehicle_breakdown).map(([type, count]) => (
              <TypeBadge key={type} type={type} count={count} />
            ))}
          </div>
        </div>
      )}

      {/* Processed video */}
      <div style={{
        background: 'var(--bg-surface)',
        border: '1px solid var(--border)',
        borderRadius: '10px',
        overflow: 'hidden',
      }}>
        <div style={{
          display: 'flex', alignItems: 'center', gap: '0.5rem',
          padding: '0.75rem 1rem',
          borderBottom: '1px solid var(--border)',
        }}>
          <Film size={16} color="var(--accent)" />
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            Analyzed Output
          </span>
        </div>
        <video
          src={videoUrl}
          controls
          style={{ width: '100%', display: 'block', maxHeight: 480 }}
        />
      </div>

      {/* Download report */}
      <a
        href={reportUrl}
        download
        style={{
          display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.6rem',
          padding: '1rem',
          background: 'var(--accent)',
          color: '#000',
          fontWeight: 700,
          fontSize: '0.95rem',
          letterSpacing: '0.06em',
          borderRadius: '8px',
          textDecoration: 'none',
          transition: 'opacity 0.15s',
        }}
        onMouseEnter={e => e.currentTarget.style.opacity = '0.85'}
        onMouseLeave={e => e.currentTarget.style.opacity = '1'}
      >
        <Download size={18} />
        DOWNLOAD EXCEL REPORT
      </a>
    </div>
  )
}
