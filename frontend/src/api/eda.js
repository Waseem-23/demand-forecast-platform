import api from './client'

export function getSummary(datasetId) {
  return api.get(`/datasets/${datasetId}/eda/summary`).then((res) => res.data)
}

export function getCorrelation(datasetId) {
  return api.get(`/datasets/${datasetId}/eda/correlation`).then((res) => res.data)
}

export function getDistribution(datasetId, bins = 8) {
  return api
    .get(`/datasets/${datasetId}/eda/distribution`, { params: { bins } })
    .then((res) => res.data)
}

export function getTrends(datasetId, dateColumn) {
  return api
    .get(`/datasets/${datasetId}/eda/trends`, {
      params: dateColumn ? { date_column: dateColumn } : {},
    })
    .then((res) => res.data)
}
