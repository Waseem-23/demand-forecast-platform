import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { getModel } from '../api/ml'
import { Card, Spinner, Alert, Badge, Tabs } from '../components/ui'
import { apiErrorMessage } from '../api/client'
import PredictTab from './model/PredictTab'
import ForecastTab from './model/ForecastTab'

const TABS = [
  { key: 'predict', label: 'Predict' },
  { key: 'forecast', label: 'Forecast' },
]

function Metric({ label, value }) {
  return (
    <div>
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-lg font-semibold text-slate-900">{value ?? '—'}</p>
    </div>
  )
}

export default function ModelDetailPage() {
  const { id } = useParams()
  const modelId = Number(id)
  const [model, setModel] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState('predict')

  useEffect(() => {
    setLoading(true)
    getModel(modelId)
      .then(setModel)
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [modelId])

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <Spinner className="h-8 w-8" />
      </div>
    )
  }
  if (error) return <Alert>{error}</Alert>
  if (!model) return null

  return (
    <div className="space-y-6">
      <div>
        <Link to="/models" className="text-sm text-slate-500 flex items-center gap-1 mb-2 hover:text-slate-700">
          <ArrowLeft size={14} /> Models
        </Link>
        <h1 className="text-2xl font-semibold text-slate-900 flex items-center gap-2">
          {model.name}
          {model.is_best_model && <Badge tone="green">best</Badge>}
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          {model.algorithm} · predicting <span className="font-medium">{model.target_column}</span>
        </p>
      </div>

      <Card className="p-5 grid grid-cols-2 sm:grid-cols-4 gap-6">
        <Metric label="R² score" value={model.r2_score?.toFixed(3)} />
        <Metric label="RMSE" value={model.rmse?.toFixed(3)} />
        <Metric label="MAE" value={model.mae?.toFixed(3)} />
        <Metric label="Training time" value={model.training_time_seconds ? `${model.training_time_seconds}s` : null} />
      </Card>

      <Tabs tabs={TABS} active={tab} onChange={setTab} />

      <div>
        {tab === 'predict' && <PredictTab model={model} />}
        {tab === 'forecast' && <ForecastTab model={model} />}
      </div>
    </div>
  )
}
