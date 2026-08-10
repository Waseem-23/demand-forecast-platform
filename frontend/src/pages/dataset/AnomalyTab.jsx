import { useEffect, useState } from 'react'
import { getSummary } from '../../api/eda'
import { detectAnomalies, listAnomalyRuns } from '../../api/anomaly'
import { Card, Button, Select, Input, Alert, Spinner, Badge } from '../../components/ui'
import { apiErrorMessage } from '../../api/client'

export default function AnomalyTab({ datasetId }) {
  const [numericColumns, setNumericColumns] = useState([])
  const [selectedColumns, setSelectedColumns] = useState([])
  const [method, setMethod] = useState('isolation_forest')
  const [contamination, setContamination] = useState(0.05)
  const [threshold, setThreshold] = useState(3)

  const [result, setResult] = useState(null)
  const [pastRuns, setPastRuns] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingColumns, setLoadingColumns] = useState(true)

  useEffect(() => {
    Promise.all([getSummary(datasetId), listAnomalyRuns(datasetId)])
      .then(([s, runs]) => {
        setNumericColumns(s.numeric_columns)
        setPastRuns(runs)
      })
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoadingColumns(false))
  }, [datasetId])

  function toggleColumn(col) {
    setSelectedColumns((prev) =>
      prev.includes(col) ? prev.filter((c) => c !== col) : [...prev, col]
    )
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setResult(null)
    setLoading(true)
    try {
      const res = await detectAnomalies(datasetId, {
        columns: selectedColumns.length ? selectedColumns : null,
        method,
        contamination: Number(contamination),
        threshold: Number(threshold),
      })
      setResult(res)
      setPastRuns((prev) => [
        {
          id: res.id,
          dataset_id: res.dataset_id,
          method: res.method,
          columns_used: res.columns_used,
          anomalies_count: res.anomalies_count,
          created_at: res.created_at,
        },
        ...prev,
      ])
    } catch (err) {
      setError(apiErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  if (loadingColumns) {
    return (
      <div className="flex justify-center py-16">
        <Spinner className="h-8 w-8" />
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <form onSubmit={handleSubmit} className="space-y-5">
        <Card className="p-5 space-y-4">
          <div>
            <p className="text-sm font-medium text-slate-700 mb-2">
              Columns <span className="text-slate-400 font-normal">(none = use all numeric)</span>
            </p>
            <div className="max-h-40 overflow-y-auto border border-slate-200 rounded-lg p-3 space-y-1.5">
              {numericColumns.length === 0 && (
                <p className="text-sm text-slate-500">No numeric columns in this dataset.</p>
              )}
              {numericColumns.map((c) => (
                <label key={c} className="flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={selectedColumns.includes(c)}
                    onChange={() => toggleColumn(c)}
                  />
                  {c}
                </label>
              ))}
            </div>
          </div>

          <Select label="Method" value={method} onChange={(e) => setMethod(e.target.value)}>
            <option value="isolation_forest">Isolation Forest</option>
            <option value="zscore">Z-score</option>
            <option value="iqr">IQR</option>
          </Select>

          {method === 'isolation_forest' && (
            <Input
              label="Contamination"
              type="number"
              min="0.01"
              max="0.49"
              step="0.01"
              value={contamination}
              onChange={(e) => setContamination(e.target.value)}
            />
          )}
          {method === 'zscore' && (
            <Input
              label="Threshold (std devs)"
              type="number"
              min="0.5"
              step="0.5"
              value={threshold}
              onChange={(e) => setThreshold(e.target.value)}
            />
          )}
        </Card>

        {error && <Alert>{error}</Alert>}

        <Button type="submit" disabled={loading} className="w-full">
          {loading ? 'Detecting…' : 'Run anomaly detection'}
        </Button>
      </form>

      <div className="space-y-4">
        {result && (
          <Card className="p-5">
            <p className="text-sm text-slate-600 mb-3">
              Found <strong className="text-slate-900">{result.anomalies_count}</strong> anomalies
              out of {result.total_rows} rows using{' '}
              <Badge tone="indigo">{result.method}</Badge>
            </p>
            {result.anomalies.length > 0 && (
              <div className="overflow-x-auto max-h-80 overflow-y-auto">
                <table className="text-xs w-full">
                  <thead>
                    <tr className="text-left text-slate-500 border-b border-slate-200 sticky top-0 bg-white">
                      <th className="py-2 pr-3 font-medium">Row</th>
                      <th className="py-2 pr-3 font-medium">Score</th>
                      {result.columns_used.map((c) => (
                        <th key={c} className="py-2 pr-3 font-medium">
                          {c}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.anomalies.map((a) => (
                      <tr key={a.row_index} className="border-b border-slate-100">
                        <td className="py-1.5 pr-3 text-slate-600">{a.row_index}</td>
                        <td className="py-1.5 pr-3 font-medium text-red-600">
                          {a.anomaly_score.toFixed(3)}
                        </td>
                        {result.columns_used.map((c) => (
                          <td key={c} className="py-1.5 pr-3 text-slate-700">
                            {String(a.values[c])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        )}

        <Card className="p-5">
          <p className="text-sm font-medium text-slate-800 mb-3">Past runs</p>
          {pastRuns.length === 0 ? (
            <p className="text-sm text-slate-500">No anomaly detection runs yet.</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {pastRuns.map((r) => (
                <li key={r.id} className="py-2 flex items-center justify-between text-sm">
                  <span className="text-slate-700">
                    <Badge tone="indigo">{r.method}</Badge>{' '}
                    {r.anomalies_count} anomalies
                  </span>
                  <span className="text-slate-400 text-xs">
                    {new Date(r.created_at).toLocaleString()}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  )
}
