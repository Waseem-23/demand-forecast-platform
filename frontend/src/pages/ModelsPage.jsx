import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Trash2 } from 'lucide-react'
import { listModels, deleteModel } from '../api/ml'
import { Card, Alert, Spinner, EmptyState, Badge } from '../components/ui'
import { apiErrorMessage } from '../api/client'

export default function ModelsPage() {
  const [models, setModels] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  function refresh() {
    setLoading(true)
    listModels()
      .then(setModels)
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoading(false))
  }

  useEffect(refresh, [])

  async function handleDelete(id) {
    if (!confirm('Delete this model? Any forecasts made from it will remain but the model file will be removed.')) return
    try {
      await deleteModel(id)
      refresh()
    } catch (err) {
      setError(apiErrorMessage(err))
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Models</h1>
        <p className="text-sm text-slate-500 mt-1">
          Trained models across all your datasets.
        </p>
      </div>

      {error && <Alert>{error}</Alert>}

      <Card>
        {loading ? (
          <div className="flex justify-center py-16">
            <Spinner className="h-8 w-8" />
          </div>
        ) : models.length === 0 ? (
          <EmptyState
            title="No models yet"
            subtitle="Train a model from a dataset's 'Train model' tab."
          />
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-200">
                <th className="px-5 py-3 font-medium">Name</th>
                <th className="px-5 py-3 font-medium">Algorithm</th>
                <th className="px-5 py-3 font-medium">R²</th>
                <th className="px-5 py-3 font-medium">RMSE</th>
                <th className="px-5 py-3 font-medium">Trained</th>
                <th className="px-5 py-3 font-medium" />
              </tr>
            </thead>
            <tbody>
              {models.map((m) => (
                <tr key={m.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-5 py-3">
                    <Link to={`/models/${m.id}`} className="font-medium text-indigo-600">
                      {m.name}
                    </Link>
                    {m.is_best_model && (
                      <Badge tone="green" className="ml-2">
                        best
                      </Badge>
                    )}
                  </td>
                  <td className="px-5 py-3 text-slate-600">{m.algorithm}</td>
                  <td className="px-5 py-3 text-slate-600">
                    {m.r2_score != null ? m.r2_score.toFixed(3) : '—'}
                  </td>
                  <td className="px-5 py-3 text-slate-600">
                    {m.rmse != null ? m.rmse.toFixed(3) : '—'}
                  </td>
                  <td className="px-5 py-3 text-slate-500">
                    {new Date(m.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3 text-right">
                    <button
                      onClick={() => handleDelete(m.id)}
                      className="text-slate-400 hover:text-red-600"
                      title="Delete model"
                    >
                      <Trash2 size={16} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  )
}
