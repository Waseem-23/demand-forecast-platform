import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Database, BrainCircuit, TrendingUp, ShieldAlert } from 'lucide-react'
import { getDashboardSummary, getActivityFeed } from '../api/dashboard'
import { Card, Spinner, Alert, Badge } from '../components/ui'
import { apiErrorMessage } from '../api/client'

function StatCard({ icon: Icon, label, value, to }) {
  const content = (
    <Card className="p-5 flex items-center gap-4 hover:border-indigo-300 transition-colors">
      <div className="h-10 w-10 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center">
        <Icon size={20} />
      </div>
      <div>
        <p className="text-2xl font-semibold text-slate-900">{value}</p>
        <p className="text-sm text-slate-500">{label}</p>
      </div>
    </Card>
  )
  return to ? <Link to={to}>{content}</Link> : content
}

export default function DashboardPage() {
  const [summary, setSummary] = useState(null)
  const [activity, setActivity] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([getDashboardSummary(), getActivityFeed(1, 10)])
      .then(([s, a]) => {
        setSummary(s)
        setActivity(a)
      })
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <Spinner className="h-8 w-8" />
      </div>
    )
  }

  if (error) return <Alert>{error}</Alert>

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Dashboard</h1>
        <p className="text-sm text-slate-500 mt-1">Overview of your datasets, models, and activity.</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={Database} label="Datasets" value={summary.total_datasets} to="/datasets" />
        <StatCard icon={BrainCircuit} label="Trained models" value={summary.total_models} to="/models" />
        <StatCard icon={TrendingUp} label="Forecasts" value={summary.total_forecasts} />
        <StatCard icon={ShieldAlert} label="Anomaly runs" value={summary.total_anomaly_runs} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Recent datasets</h2>
          {summary.recent_datasets.length === 0 ? (
            <p className="text-sm text-slate-500">No datasets yet.</p>
          ) : (
            <ul className="space-y-3">
              {summary.recent_datasets.map((d) => (
                <li key={d.id}>
                  <Link
                    to={`/datasets/${d.id}`}
                    className="flex items-center justify-between text-sm hover:text-indigo-600"
                  >
                    <span className="font-medium text-slate-800">
                      {d.name} <span className="text-slate-400">v{d.version}</span>
                    </span>
                    <span className="text-slate-500">{d.rows_count} rows</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card className="p-5">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Recent models</h2>
          {summary.recent_models.length === 0 ? (
            <p className="text-sm text-slate-500">No models trained yet.</p>
          ) : (
            <ul className="space-y-3">
              {summary.recent_models.map((m) => (
                <li key={m.id}>
                  <Link
                    to={`/models/${m.id}`}
                    className="flex items-center justify-between text-sm hover:text-indigo-600"
                  >
                    <span className="font-medium text-slate-800">
                      {m.name}{' '}
                      {m.is_best_model && (
                        <Badge tone="green" className="ml-1">
                          best
                        </Badge>
                      )}
                    </span>
                    <span className="text-slate-500">
                      {m.r2_score != null ? `R² ${m.r2_score.toFixed(3)}` : '—'}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="text-sm font-semibold text-slate-900 mb-4">Recent activity</h2>
        {activity.items.length === 0 ? (
          <p className="text-sm text-slate-500">No activity yet.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {activity.items.map((item) => (
              <li key={item.id} className="py-2.5 flex items-center justify-between text-sm">
                <span className="text-slate-700">{item.action}</span>
                <span className="text-slate-400 text-xs">
                  {new Date(item.created_at).toLocaleString()}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  )
}
