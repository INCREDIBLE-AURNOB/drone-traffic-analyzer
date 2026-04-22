import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const uploadVideo = (file, onProgress) =>
  api.post('/upload', (() => {
    const fd = new FormData()
    fd.append('file', file)
    return fd
  })(), {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: e => onProgress && onProgress(Math.round((e.loaded * 100) / e.total)),
  })

export const getJobStatus = (jobId) => api.get(`/job/${jobId}/status`)

export const subscribeToJob = (jobId, onUpdate, onDone) => {
  const es = new EventSource(`/api/job/${jobId}/stream`)
  es.onmessage = (e) => {
    const data = JSON.parse(e.data)
    onUpdate(data)
    if (data.status === 'completed' || data.status === 'failed') {
      es.close()
      onDone(data)
    }
  }
  es.onerror = () => es.close()
  return () => es.close()
}

export const getReportUrl = (jobId) => `/api/job/${jobId}/report`
export const getVideoUrl  = (jobId) => `/api/job/${jobId}/video`
