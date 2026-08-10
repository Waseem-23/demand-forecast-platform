import { useState } from 'react'
import { Link } from 'react-router-dom'
import { preprocessDataset } from '../../api/preprocessing'
import { Card, Button, Select, Input, Alert } from '../../components/ui'
import { apiErrorMessage } from '../../api/client'

function parseColumns(text) {
  const trimmed = text.trim()
  if (!trimmed) return null
  return trimmed.split(',').map((c) => c.trim()).filter(Boolean)
}

export default function PreprocessTab({ datasetId }) {
  const [missing, setMissing] = useState({ enabled: true, strategy: 'mean', columns: '' })
  const [outliers, setOutliers] = useState({ enabled: false, method: 'iqr', action: 'flag', columns: '' })
  const [encoding, setEncoding] = useState({ enabled: false, strategy: 'label', columns: '' })
  const [scaling, setScaling] = useState({ enabled: false, strategy: 'standard', columns: '' })
  const [dropColumns, setDropColumns] = useState('')

  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setResult(null)
    setLoading(true)
    try {
      const payload = {
        missing_values: {
          enabled: missing.enabled,
          strategy: missing.strategy,
          columns: parseColumns(missing.columns),
        },
        outliers: {
          enabled: outliers.enabled,
          method: outliers.method,
          action: outliers.action,
          columns: parseColumns(outliers.columns),
        },
        encoding: {
          enabled: encoding.enabled,
          strategy: encoding.strategy,
          columns: parseColumns(encoding.columns),
        },
        scaling: {
          enabled: scaling.enabled,
          strategy: scaling.strategy,
          columns: parseColumns(scaling.columns),
        },
        feature_selection: {
          enabled: dropColumns.trim().length > 0,
          drop_columns: parseColumns(dropColumns),
        },
      }
      const res = await preprocessDataset(datasetId, payload)
      setResult(res)
    } catch (err) {
      setError(apiErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <form onSubmit={handleSubmit} className="space-y-5">
        <Card className="p-5 space-y-3">
          <label className="flex items-center gap-2 text-sm font-medium text-slate-800">
            <input
              type="checkbox"
              checked={missing.enabled}
              onChange={(e) => setMissing((m) => ({ ...m, enabled: e.target.checked }))}
            />
            Handle missing values
          </label>
          {missing.enabled && (
            <div className="grid grid-cols-2 gap-3 pl-6">
              <Select
                label="Strategy"
                value={missing.strategy}
                onChange={(e) => setMissing((m) => ({ ...m, strategy: e.target.value }))}
              >
                <option value="mean">Mean</option>
                <option value="median">Median</option>
                <option value="mode">Mode</option>
                <option value="drop_rows">Drop rows</option>
                <option value="fill_zero">Fill with 0</option>
              </Select>
              <Input
                label="Columns (optional)"
                placeholder="all numeric"
                value={missing.columns}
                onChange={(e) => setMissing((m) => ({ ...m, columns: e.target.value }))}
              />
            </div>
          )}
        </Card>

        <Card className="p-5 space-y-3">
          <label className="flex items-center gap-2 text-sm font-medium text-slate-800">
            <input
              type="checkbox"
              checked={outliers.enabled}
              onChange={(e) => setOutliers((o) => ({ ...o, enabled: e.target.checked }))}
            />
            Detect outliers
          </label>
          {outliers.enabled && (
            <div className="grid grid-cols-2 gap-3 pl-6">
              <Select
                label="Method"
                value={outliers.method}
                onChange={(e) => setOutliers((o) => ({ ...o, method: e.target.value }))}
              >
                <option value="iqr">IQR</option>
                <option value="zscore">Z-score</option>
              </Select>
              <Select
                label="Action"
                value={outliers.action}
                onChange={(e) => setOutliers((o) => ({ ...o, action: e.target.value }))}
              >
                <option value="flag">Flag only</option>
                <option value="remove">Remove rows</option>
              </Select>
              <Input
                label="Columns (optional)"
                placeholder="all numeric"
                className="col-span-2"
                value={outliers.columns}
                onChange={(e) => setOutliers((o) => ({ ...o, columns: e.target.value }))}
              />
            </div>
          )}
        </Card>

        <Card className="p-5 space-y-3">
          <label className="flex items-center gap-2 text-sm font-medium text-slate-800">
            <input
              type="checkbox"
              checked={encoding.enabled}
              onChange={(e) => setEncoding((o) => ({ ...o, enabled: e.target.checked }))}
            />
            Encode categorical columns
          </label>
          {encoding.enabled && (
            <div className="grid grid-cols-2 gap-3 pl-6">
              <Select
                label="Strategy"
                value={encoding.strategy}
                onChange={(e) => setEncoding((o) => ({ ...o, strategy: e.target.value }))}
              >
                <option value="label">Label encoding</option>
                <option value="onehot">One-hot encoding</option>
              </Select>
              <Input
                label="Columns (optional)"
                placeholder="all categorical"
                value={encoding.columns}
                onChange={(e) => setEncoding((o) => ({ ...o, columns: e.target.value }))}
              />
            </div>
          )}
        </Card>

        <Card className="p-5 space-y-3">
          <label className="flex items-center gap-2 text-sm font-medium text-slate-800">
            <input
              type="checkbox"
              checked={scaling.enabled}
              onChange={(e) => setScaling((o) => ({ ...o, enabled: e.target.checked }))}
            />
            Scale numeric columns
          </label>
          {scaling.enabled && (
            <div className="grid grid-cols-2 gap-3 pl-6">
              <Select
                label="Strategy"
                value={scaling.strategy}
                onChange={(e) => setScaling((o) => ({ ...o, strategy: e.target.value }))}
              >
                <option value="standard">Standard (z-score)</option>
                <option value="minmax">Min-max</option>
              </Select>
              <Input
                label="Columns (optional)"
                placeholder="all numeric"
                value={scaling.columns}
                onChange={(e) => setScaling((o) => ({ ...o, columns: e.target.value }))}
              />
            </div>
          )}
        </Card>

        <Card className="p-5 space-y-3">
          <Input
            label="Drop columns (optional, comma separated)"
            placeholder="e.g. notes, internal_id"
            value={dropColumns}
            onChange={(e) => setDropColumns(e.target.value)}
          />
        </Card>

        {error && <Alert>{error}</Alert>}

        <Button type="submit" disabled={loading} className="w-full">
          {loading ? 'Processing…' : 'Run preprocessing'}
        </Button>
      </form>

      <div>
        {result ? (
          <Card className="p-5 space-y-3">
            <Alert tone="green">
              Created new dataset version{' '}
              <Link to={`/datasets/${result.new_dataset_id}`} className="font-semibold underline">
                #{result.new_dataset_id} (v{result.version})
              </Link>
            </Alert>
            <div className="text-sm text-slate-600 space-y-1">
              <p>
                Rows: {result.rows_before} → {result.rows_after}
              </p>
              <p>
                Columns: {result.columns_before.length} → {result.columns_after.length}
              </p>
            </div>
            <div>
              <p className="text-sm font-medium text-slate-800 mb-1">Steps applied</p>
              <ul className="text-sm text-slate-600 list-disc list-inside">
                {result.steps_applied.map((s, i) => (
                  <li key={i}>{s}</li>
                ))}
              </ul>
            </div>
            {Object.keys(result.outliers_detected || {}).length > 0 && (
              <div>
                <p className="text-sm font-medium text-slate-800 mb-1">Outliers detected</p>
                <ul className="text-sm text-slate-600">
                  {Object.entries(result.outliers_detected).map(([col, count]) => (
                    <li key={col}>
                      {col}: {count}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </Card>
        ) : (
          <Card className="p-5 text-sm text-slate-500">
            Configure the steps you want and run preprocessing. A new dataset version will be
            created — your original data is never modified.
          </Card>
        )}
      </div>
    </div>
  )
}
