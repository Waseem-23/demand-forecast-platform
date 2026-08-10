import api from './client'

export function trainModels(datasetId, payload) {
  return api.post(`/datasets/${datasetId}/train`, payload).then((res) => res.data)
}

export function listModels(datasetId) {
  return api
    .get('/models', { params: datasetId ? { dataset_id: datasetId } : {} })
    .then((res) => res.data)
}

export function getModel(modelId) {
  return api.get(`/models/${modelId}`).then((res) => res.data)
}

export function deleteModel(modelId) {
  return api.delete(`/models/${modelId}`).then((res) => res.data)
}

export function predict(modelId, features) {
  return api.post(`/models/${modelId}/predict`, { features }).then((res) => res.data)
}
