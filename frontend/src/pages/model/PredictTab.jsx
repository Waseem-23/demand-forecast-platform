import { useState } from 'react'
import { predict } from '../../api/ml'
import { Card, Button, Input, Alert } from '../../components/ui'
import { apiErrorMessage } from '../../api/client'

function coerceValue(raw) {
  const trimmed = raw.trim()
  if (trimmed === '') return trimmed
  const asNumber = Number(trimmed)
  return Number.isFinite(asNumber) && trimmed !== '' ? asNumber : trimmed
}

export default function PredictTab({ model }) {
  const featureNames = model.feature_importance ? Object.keys(model.feature_importance) : []
  const [values, setValues] = useState(() =>
    Object.fromEntries(featureNames.map((f) => [f, '']))
  )
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setResult(null)
    setLoading(true)
    try {
      const features = Object.fromEntries(
        Object.entries(values).map(([k, v]) => [k, coerceValue(v)])
      )
      const res = await predict(model.id, features)
      setResult(res)
    } catch (err) {
      setError(apiErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  if (featureNames.length === 0) {
    return (
      <Alert tone="amber">
        This model has no recorded feature importance, so its feature list can't be determined.
        Retrain to enable predictions.
      </Alert>
    )
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Card className="p-5 space-y-3">
          <p className="text-xs text-slate-500">
            For categorical fields, use the same text values from the original dataset (e.g.
            "Product A"). Numeric fields accept numbers.
          </p>
          {featureNames.map((f) => (
            <Input
              key={f}
              label={f}
              required
              value={values[f]}
              onChange={(e) => setValues((v) => ({ ...v, [f]: e.target.value }))}
            />
          ))}
        </Card>

        {error && <Alert>{error}</Alert>}

        <Button type="submit" disabled={loading} className="w-full">
          {loading ? 'Predicting…' : 'Predict'}
        </Button>
      </form>

      <div>
        {result ? (
          <Card className="p-6 flex flex-col items-center justify-center text-center">
            <p className="text-sm text-slate-500">Predicted value</p>
            <p className="text-4xl font-semibold text-indigo-600 mt-2">{result.prediction}</p>
            <p className="text-xs text-slate-400 mt-2">via {result.algorithm}</p>
          </Card>
        ) : (
          <Card className="p-5 text-sm text-slate-500">
            Fill in the feature values and predict to see the model's output here.
          </Card>
        )}
      </div>
    </div>
  )
}
