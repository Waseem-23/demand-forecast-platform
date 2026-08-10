import api from './client'

export function getDashboardSummary() {
  return api.get('/dashboard/summary').then((res) => res.data)
}

export function getActivityFeed(page = 1, pageSize = 20) {
  return api
    .get('/dashboard/activity', { params: { page, page_size: pageSize } })
    .then((res) => res.data)
}
