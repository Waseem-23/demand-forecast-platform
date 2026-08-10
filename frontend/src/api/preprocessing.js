import api from './client'

export function preprocessDataset(id, config) {
  return api.post(`/datasets/${id}/preprocess`, config).then((res) => res.data)
}
