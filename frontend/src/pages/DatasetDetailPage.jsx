import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { getDataset } from '../api/datasets'
import { Tabs, Spinner, Alert } from '../components/ui'
import { apiErrorMessage } from '../api/client'
import PreviewTab from './dataset/PreviewTab'
import PreprocessTab from './dataset/PreprocessTab'
import EdaTab from './dataset/EdaTab'
import TrainTab from './dataset/TrainTab'
import AnomalyTab from './dataset/AnomalyTab'

const TABS = [
  { key: 'preview', label: 'Preview' },
  { key: 'preprocess', label: 'Preprocess' },
  { key: 'eda', label: 'EDA' },
  { key: 'train', label: 'Train model' },
  { key: 'anomalies', label: 'Anomalies' },
]

export default function DatasetDetailPage() {
  const { id } = useParams()
  const datasetId = Number(id)
  const [dataset, setDataset] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState('preview')

  useEffect(() => {
    setLoading(true)
    getDataset(datasetId)
      .then(setDataset)
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [datasetId])

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <Spinner className="h-8 w-8" />
      </div>
    )
  }
  if (error) return <Alert>{error}</Alert>
  if (!dataset) return null

  return (
    <div className="space-y-6">
      <div>
        <Link to="/datasets" className="text-sm text-slate-500 flex items-center gap-1 mb-2 hover:text-slate-700">
          <ArrowLeft size={14} /> Datasets
        </Link>
        <h1 className="text-2xl font-semibold text-slate-900">
          {dataset.name} <span className="text-slate-400 font-normal">v{dataset.version}</span>
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          {dataset.rows_count} rows · {dataset.columns_count} columns · {dataset.file_type}
        </p>
      </div>

      <Tabs tabs={TABS} active={tab} onChange={setTab} />

      <div>
        {tab === 'preview' && <PreviewTab datasetId={datasetId} />}
        {tab === 'preprocess' && <PreprocessTab datasetId={datasetId} />}
        {tab === 'eda' && <EdaTab datasetId={datasetId} />}
        {tab === 'train' && <TrainTab datasetId={datasetId} />}
        {tab === 'anomalies' && <AnomalyTab datasetId={datasetId} />}
      </div>
    </div>
  )
}
