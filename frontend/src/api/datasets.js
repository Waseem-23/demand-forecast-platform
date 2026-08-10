import api from './client'

export function uploadDataset(file) {
  const form = new FormData()
  form.append('file', file)
  return api
    .post('/datasets/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    .then((res) => res.data)
}

export function listDatasets(page = 1, pageSize = 10) {
  return api
    .get('/datasets', { params: { page, page_size: pageSize } })
    .then((res) => res.data)
}

export function getDataset(id) {
  return api.get(`/datasets/${id}`).then((res) => res.data)
}

export function previewDataset(id, rows = 10) {
  return api.get(`/datasets/${id}/preview`, { params: { rows } }).then((res) => res.data)
}

export function deleteDataset(id) {
  return api.delete(`/datasets/${id}`).then((res) => res.data)
}
