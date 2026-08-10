import { useEffect, useState } from 'react'
import { previewDataset } from '../../api/datasets'
import { Card, Spinner, Alert, Badge } from '../../components/ui'
import { apiErrorMessage } from '../../api/client'

export default function PreviewTab({ datasetId }) {
  const [preview, setPreview] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    previewDataset(datasetId, 15)
      .then(setPreview)
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [datasetId])

  if (loading) {
    return (
      <div className="flex justify-center py-16">
        <Spinner className="h-8 w-8" />
      </div>
    )
  }
  if (error) return <Alert>{error}</Alert>
  if (!preview) return null

  const missingEntries = Object.entries(preview.missing_values_summary || {})

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-4 text-sm text-slate-600">
        <span>
          <strong className="text-slate-900">{preview.total_rows}</strong> rows
        </span>
        <span>
          <strong className="text-slate-900">{preview.total_columns}</strong> columns
        </span>
        <span>
          <strong className="text-slate-900">{preview.duplicate_rows_count}</strong> duplicate rows
        </span>
        {missingEntries.length > 0 && (
          <span className="flex items-center gap-1 flex-wrap">
            Missing values:
            {missingEntries.map(([col, count]) => (
              <Badge tone="amber" key={col}>
                {col}: {count}
              </Badge>
            ))}
          </span>
        )}
      </div>

      <Card className="overflow-x-auto">
        <table className="text-sm w-full">
          <thead>
            <tr className="text-left text-slate-500 border-b border-slate-200">
              {preview.columns.map((col) => (
                <th key={col} className="px-4 py-2.5 font-medium whitespace-nowrap">
                  {col}
                  <span className="block text-xs font-normal text-slate-400">
                    {preview.dtypes[col]}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {preview.preview_rows.map((row, i) => (
              <tr key={i} className="border-b border-slate-100">
                {preview.columns.map((col) => (
                  <td key={col} className="px-4 py-2 whitespace-nowrap text-slate-700">
                    {String(row[col])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  )
}
