import { useEffect, useState } from 'react'
import {
  ComposedChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  CartesianGrid,
} from 'recharts'
import { createForecast, listForecasts } from '../../api/forecast'
import { Card, Button, Select, Input, Alert, Spinner } from '../../components/ui'
import { apiErrorMessage } from '../../api/client'

export default function ForecastTab({ model }) {
  const [horizonDays, setHorizonDays] = useState(30)
  const [dateColumn, setDateColumn] = useState('')
  const [filterPairs, setFilterPairs] = useState([{ key: '', value: '' }])

  const [result, setResult] = useState(null)
  const [pastForecasts, setPastForecasts] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingList, setLoadingList] = useState(true)

  useEffect(() => {
    listForecasts(model.id)
      .then(setPastForecasts)
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoadingList(false))
  }, [model.id])

  function updatePair(index, field, value) {
    setFilterPairs((prev) => {
      const copy = [...prev]
      copy[index] = { ...copy[index], [field]: value }
      return copy
    })
  }

  function addPair() {
    setFilterPairs((prev) => [...prev, { key: '', value: '' }])
  }

  function removePair(index) {
    setFilterPairs((prev) => prev.filter((_, i) => i !== index))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setResult(null)
    setLoading(true)
    try {
      const filters = {}
      filterPairs.forEach(({ key, value }) => {
        if (key.trim() && value.trim()) filters[key.trim()] = value.trim()
      })
      const res = await createForecast(model.id, {
        horizon_days: Number(horizonDays),
        date_column: dateColumn.trim() || null,
        filters: Object.keys(filters).length ? filters : null,
      })
      setResult(res)
      setPastForecasts((prev) => [
        { id: res.id, model_id: res.model_id, horizon_days: res.horizon_days, created_at: res.created_at },
        ...prev,
      ])
    } catch (err) {
      setError(apiErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  const chartData = result
    ? [
        ...result.historical.map((h) => ({ date: h.date, actual: h.actual_value })),
        ...result.forecast.map((f) => ({
          date: f.date,
          predicted: f.predicted_value,
          lower: f.lower_bound,
          upper: f.upper_bound,
        })),
      ]
    : []

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <Card className="p-5 space-y-4">
            <Select
              label="Horizon"
              value={horizonDays}
              onChange={(e) => setHorizonDays(e.target.value)}
            >
              <option value={7}>7 days</option>
              <option value={30}>30 days</option>
              <option value={90}>90 days</option>
            </Select>

            <Input
              label="Date column (optional)"
              placeholder="auto-detected if left blank"
              value={dateColumn}
              onChange={(e) => setDateColumn(e.target.value)}
            />

            <div>
              <p className="text-sm font-medium text-slate-700 mb-2">
                Filters <span className="text-slate-400 font-normal">(optional, e.g. product = Product A)</span>
              </p>
              <div className="space-y-2">
                {filterPairs.map((pair, i) => (
                  <div key={i} className="flex gap-2">
                    <input
                      className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      placeholder="column"
                      value={pair.key}
                      onChange={(e) => updatePair(i, 'key', e.target.value)}
                    />
                    <input
                      className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      placeholder="value"
                      value={pair.value}
                      onChange={(e) => updatePair(i, 'value', e.target.value)}
                    />
                    <button
                      type="button"
                      onClick={() => removePair(i)}
                      className="px-2 text-slate-400 hover:text-red-600"
                    >
                      ✕
                    </button>
                  </div>
                ))}
                <button
                  type="button"
                  onClick={addPair}
                  className="text-xs text-indigo-600 font-medium"
                >
                  + Add filter
                </button>
              </div>
            </div>
          </Card>

          {error && <Alert>{error}</Alert>}

          <Button type="submit" disabled={loading} className="w-full">
            {loading ? 'Forecasting…' : 'Generate forecast'}
          </Button>
        </form>

        <Card className="p-5">
          {loadingList ? (
            <Spinner />
          ) : (
            <>
              <p className="text-sm font-medium text-slate-800 mb-3">Past forecasts</p>
              {pastForecasts.length === 0 ? (
                <p className="text-sm text-slate-500">No forecasts generated yet.</p>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {pastForecasts.map((f) => (
                    <li key={f.id} className="py-2 flex items-center justify-between text-sm">
                      <span className="text-slate-700">{f.horizon_days}-day forecast</span>
                      <span className="text-slate-400 text-xs">
                        {new Date(f.created_at).toLocaleString()}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}
        </Card>
      </div>

      {result && (
        <Card className="p-5">
          <p className="text-sm font-medium text-slate-800 mb-4">
            {result.horizon_days}-day forecast for {result.target_column}
          </p>
          <ResponsiveContainer width="100%" height={360}>
            <ComposedChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="actual" name="Actual" stroke="#0f172a" dot={false} strokeWidth={2} />
              <Line type="monotone" dataKey="predicted" name="Forecast" stroke="#4f46e5" dot={false} strokeWidth={2} />
              <Line type="monotone" dataKey="upper" name="Upper bound" stroke="#a5b4fc" dot={false} strokeDasharray="4 4" />
              <Line type="monotone" dataKey="lower" name="Lower bound" stroke="#a5b4fc" dot={false} strokeDasharray="4 4" />
            </ComposedChart>
          </ResponsiveContainer>
        </Card>
      )}
    </div>
  )
}
