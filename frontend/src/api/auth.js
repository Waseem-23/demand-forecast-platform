import api from './client'

export function login(email, password) {
  const form = new URLSearchParams()
  form.set('username', email)
  form.set('password', password)
  return api
    .post('/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    .then((res) => res.data)
}

export function register({ full_name, email, password, role }) {
  return api
    .post('/auth/register', { full_name, email, password, role })
    .then((res) => res.data)
}

export function getMe() {
  return api.get('/auth/me').then((res) => res.data)
}
