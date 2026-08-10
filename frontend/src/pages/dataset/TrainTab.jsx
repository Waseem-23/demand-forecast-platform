import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getSummary } from '../../api/eda'
import { trainModels } from '../../api/ml'
import { Card, Button, Select, Input, Alert, Spinner, Badge } from '../../components/ui'
import { apiErrorMessage } from '../../api/client'

const ALGORITHMS = [
  { key: 'linear_regression', label: 'Linear Regression' },
  { key: 'random_forest', label: 'Random Forest' },
  { key: 'xgboost', label: 'XGBoost' },
  { key: 'lightgbm', label: 'LightGBM' },
  { key: 'decision_tree', label: 'Decision Tree' },
  { key: 'gradient_boosting', label: 'Gradient Boosting' },
]

export default function TrainTab({ datasetId }) {
  const [columns, setColumns] = useState([])
  const [loadingColumns, setLoadingColumns] = useState(true)

  const [targetColumn, setTargetColumn] = useState('')
  const [featureColumns, setFeatureColumns] = useState([])
  const [algorithms, setAlgorithms] = useState(ALGORITHMS.map((a) => a.key))
  const [testSize, setTestSize] = useState(0.2)
  const [tuneHyperparameters, setTuneHyperparameters] = useState(false)

  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    getSummary(datasetId)
      .then((s) => {
        const all = [...s.numeric_columns, ...s.categorical_columns, ...s.datetime_columns]
        setColumns(all)
        if (s.numeric_columns.length) setTargetColumn(s.numeric_columns[s.numeric_columns.length - 1])
      })
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoadingColumns(false))
  }, [datasetId])

  function toggleFeature(col) {
    setFeatureColumns((prev) =>
      prev.includes(col) ? prev.filter((c) => c !== col) : [...prev, col]
    )
  }

  function toggleAlgorithm(key) {
    setAlgorithms((prev) => (prev.includes(key) ? prev.filter((a) => a !== key) : [...prev, key]))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setResult(null)
    if (!targetColumn) {
      setError('Choose a target column')
      return
    }
    if (algorithms.length === 0) {
      setError('Choose at least one algorithm')
      return
    }
    setLoading(true)
    try {
      const res = await trainModels(datasetId, {
        target_column: targetColumn,
        feature_columns: featureColumns.length ? featureColumns : null,
        algorithms,
        test_size: Number(testSize),
        tune_hyperparameters: tuneHyperparameters,
      })
      setResult(res)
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

  const featureCandidates = columns.filter((c) => c !== targetColumn)

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <form onSubmit={handleSubmit} className="space-y-5">
        <Card className="p-5 space-y-4">
          <Select
            label="Target column"
            value={targetColumn}
            onChange={(e) => setTargetColumn(e.target.value)}
          >
            <option value="" disabled>
              Select a column
            </option>
            {columns.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </Select>

          <div>
            <p className="text-sm font-medium text-slate-700 mb-2">
              Feature columns <span className="text-slate-400 font-normal">(none = use all others)</span>
            </p>
            <div className="max-h-40 overflow-y-auto border border-slate-200 rounded-lg p-3 space-y-1.5">
              {featureCandidates.map((c) => (
                <label key={c} className="flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={featureColumns.includes(c)}
                    onChange={() => toggleFeature(c)}
                  />
                  {c}
                </label>
              ))}
            </div>
          </div>

          <div>
            <p className="text-sm font-medium text-slate-700 mb-2">Algorithms</p>
            <div className="grid grid-cols-2 gap-1.5">
              {ALGORITHMS.map((a) => (
                <label key={a.key} className="flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={algorithms.includes(a.key)}
                    onChange={() => toggleAlgorithm(a.key)}
                  />
                  {a.label}
                </label>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 items-end">
            <Input
              label="Test size"
              type="number"
              min="0.1"
              max="0.5"
              step="0.05"
              value={testSize}
              onChange={(e) => setTestSize(e.target.value)}
            />
            <label className="flex items-center gap-2 text-sm text-slate-700 pb-2">
              <input
                type="checkbox"
                checked={tuneHyperparameters}
                onChange={(e) => setTuneHyperparameters(e.target.checked)}
              />
              Tune hyperparameters
            </label>
          </div>
        </Card>

        {error && <Alert>{error}</Alert>}

        <Button type="submit" disabled={loading} className="w-full">
          {loading ? 'Training… this can take a moment' : 'Train models'}
        </Button>
      </form>

      <div>
        {result ? (
          <Card className="p-5 space-y-4">
            <p className="text-sm text-slate-600">
              Trained on {result.train_rows} rows, tested on {result.test_rows} rows.
            </p>
            <div className="overflow-x-auto">
              <table className="text-sm w-full">
                <thead>
                  <tr className="text-left text-slate-500 border-b border-slate-200">
                    <th className="py-2 pr-3 font-medium">Algorithm</th>
                    <th className="py-2 pr-3 font-medium">R²</th>
                    <th className="py-2 pr-3 font-medium">RMSE</th>
                    <th className="py-2 pr-3 font-medium">MAE</th>
                  </tr>
                </thead>
                <tbody>
                  {result.models.map((m) => (
                    <tr key={m.algorithm} className="border-b border-slate-100">
                      <td className="py-2 pr-3 font-medium text-slate-800">
                        {m.algorithm}
                        {m.algorithm === result.best_model && (
                          <Badge tone="green" className="ml-2">
                            best
                          </Badge>
                        )}
                      </td>
                      <td className="py-2 pr-3 text-slate-600">{m.r2_score.toFixed(3)}</td>
                      <td className="py-2 pr-3 text-slate-600">{m.rmse.toFixed(3)}</td>
                      <td className="py-2 pr-3 text-slate-600">{m.mae.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Link to={`/models/${result.best_model_id}`}>
              <Button className="w-full">View best model</Button>
            </Link>
          </Card>
        ) : (
          <Card className="p-5 text-sm text-slate-500">
            Pick a target column and run training. Each selected algorithm is trained and
            compared automatically — the best one (by R²) is highlighted.
          </Card>
        )}
      </div>
    </div>
  )
}
