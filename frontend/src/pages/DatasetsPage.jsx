import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { UploadCloud, Trash2 } from 'lucide-react'
import { listDatasets, uploadDataset, deleteDataset } from '../api/datasets'
import { Card, Button, Alert, Spinner, EmptyState } from '../components/ui'
import { apiErrorMessage } from '../api/client'

export default function DatasetsPage() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const fileInput = useRef(null)

  function refresh() {
    setLoading(true)
    listDatasets(1, 50)
      .then(setData)
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoading(false))
  }

  useEffect(refresh, [])

  async function handleFileChange(e) {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    setError('')
    try {
      await uploadDataset(file)
      refresh()
    } catch (err) {
      setError(apiErrorMessage(err))
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  async function handleDelete(id) {
    if (!confirm('Delete this dataset? This cannot be undone.')) return
    try {
      await deleteDataset(id)
      refresh()
    } catch (err) {
      setError(apiErrorMessage(err))
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Datasets</h1>
          <p className="text-sm text-slate-500 mt-1">Upload CSV or Excel files to get started.</p>
        </div>
        <div>
          <input
            ref={fileInput}
            type="file"
            accept=".csv,.xlsx,.xls"
            className="hidden"
            onChange={handleFileChange}
          />
          <Button onClick={() => fileInput.current?.click()} disabled={uploading}>
            <span className="flex items-center gap-2">
              <UploadCloud size={16} />
              {uploading ? 'Uploading…' : 'Upload dataset'}
            </span>
          </Button>
        </div>
      </div>

      {error && <Alert>{error}</Alert>}

      <Card>
        {loading ? (
          <div className="flex justify-center py-16">
            <Spinner className="h-8 w-8" />
          </div>
        ) : data.items.length === 0 ? (
          <EmptyState
            title="No datasets yet"
            subtitle="Upload a CSV or Excel file to start exploring your data."
          />
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-200">
                <th className="px-5 py-3 font-medium">Name</th>
                <th className="px-5 py-3 font-medium">Version</th>
                <th className="px-5 py-3 font-medium">Rows</th>
                <th className="px-5 py-3 font-medium">Columns</th>
                <th className="px-5 py-3 font-medium">Uploaded</th>
                <th className="px-5 py-3 font-medium" />
              </tr>
            </thead>
            <tbody>
              {data.items.map((d) => (
                <tr key={d.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-5 py-3">
                    <Link to={`/datasets/${d.id}`} className="font-medium text-indigo-600">
                      {d.name}
                    </Link>
                  </td>
                  <td className="px-5 py-3 text-slate-600">v{d.version}</td>
                  <td className="px-5 py-3 text-slate-600">{d.rows_count}</td>
                  <td className="px-5 py-3 text-slate-600">{d.columns_count}</td>
                  <td className="px-5 py-3 text-slate-500">
                    {new Date(d.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3 text-right">
                    <button
                      onClick={() => handleDelete(d.id)}
                      className="text-slate-400 hover:text-red-600"
                      title="Delete dataset"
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
