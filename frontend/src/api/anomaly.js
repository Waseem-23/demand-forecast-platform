import api from './client'

export function detectAnomalies(datasetId, payload) {
  return api.post(`/datasets/${datasetId}/detect-anomalies`, payload).then((res) => res.data)
}

export function listAnomalyRuns(datasetId) {
  return api.get(`/datasets/${datasetId}/anomalies`).then((res) => res.data)
}

export function getAnomalyRun(anomalyId) {
  return api.get(`/anomalies/${anomalyId}`).then((res) => res.data)
}

export function deleteAnomalyRun(anomalyId) {
  return api.delete(`/anomalies/${anomalyId}`).then((res) => res.data)
}
