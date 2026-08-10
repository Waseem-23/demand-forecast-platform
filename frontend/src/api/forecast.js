import api from './client'

export function createForecast(modelId, payload) {
  return api.post(`/models/${modelId}/forecast`, payload).then((res) => res.data)
}

export function listForecasts(modelId) {
  return api
    .get('/forecasts', { params: modelId ? { model_id: modelId } : {} })
    .then((res) => res.data)
}

export function getForecast(forecastId) {
  return api.get(`/forecasts/${forecastId}`).then((res) => res.data)
}

export function deleteForecast(forecastId) {
  return api.delete(`/forecasts/${forecastId}`).then((res) => res.data)
}
