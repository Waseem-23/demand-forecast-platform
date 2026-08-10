import { useEffect, useState } from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
} from 'recharts'
import { getSummary, getCorrelation, getDistribution, getTrends } from '../../api/eda'
import { Card, Spinner, Alert, Select, Tabs } from '../../components/ui'
import { apiErrorMessage } from '../../api/client'

const SUB_TABS = [
  { key: 'summary', label: 'Summary' },
  { key: 'correlation', label: 'Correlation' },
  { key: 'distribution', label: 'Distribution' },
  { key: 'trends', label: 'Trends' },
]

function corrColor(value) {
  const v = Math.max(-1, Math.min(1, value))
  if (v >= 0) return `rgba(79, 70, 229, ${v})`
  return `rgba(220, 38, 38, ${-v})`
}

export default function EdaTab({ datasetId }) {
  const [sub, setSub] = useState('summary')
  const [summary, setSummary] = useState(null)
  const [correlation, setCorrelation] = useState(null)
  const [distribution, setDistribution] = useState(null)
  const [trends, setTrends] = useState(null)
  const [selectedColumn, setSelectedColumn] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    setError('')
    Promise.all([
      getSummary(datasetId),
      getCorrelation(datasetId).catch(() => null),
      getDistribution(datasetId),
      getTrends(datasetId).catch(() => null),
    ])
      .then(([s, c, d, t]) => {
        setSummary(s)
        setCorrelation(c)
        setDistribution(d)
        setTrends(t)
        if (d?.distributions?.length) setSelectedColumn(d.distributions[0].column)
      })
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
  if (!summary) return null

  const activeDist = distribution?.distributions.find((d) => d.column === selectedColumn)

  return (
    <div className="space-y-5">
      <Tabs tabs={SUB_TABS} active={sub} onChange={setSub} />

      {sub === 'summary' && (
        <Card className="overflow-x-auto">
          <table className="text-sm w-full">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-200">
                <th className="px-4 py-2.5 font-medium">Column</th>
                <th className="px-4 py-2.5 font-medium">Type</th>
                <th className="px-4 py-2.5 font-medium">Missing</th>
                <th className="px-4 py-2.5 font-medium">Mean</th>
                <th className="px-4 py-2.5 font-medium">Std</th>
                <th className="px-4 py-2.5 font-medium">Min</th>
                <th className="px-4 py-2.5 font-medium">Max</th>
                <th className="px-4 py-2.5 font-medium">Unique</th>
                <th className="px-4 py-2.5 font-medium">Top value</th>
              </tr>
            </thead>
            <tbody>
              {summary.column_stats.map((c) => (
                <tr key={c.column} className="border-b border-slate-100">
                  <td className="px-4 py-2 font-medium text-slate-800">{c.column}</td>
                  <td className="px-4 py-2 text-slate-500">{c.dtype}</td>
                  <td className="px-4 py-2 text-slate-600">{c.missing}</td>
                  <td className="px-4 py-2 text-slate-600">{c.mean ?? '—'}</td>
                  <td className="px-4 py-2 text-slate-600">{c.std ?? '—'}</td>
                  <td className="px-4 py-2 text-slate-600">{c.min ?? '—'}</td>
                  <td className="px-4 py-2 text-slate-600">{c.max ?? '—'}</td>
                  <td className="px-4 py-2 text-slate-600">{c.unique_values ?? '—'}</td>
                  <td className="px-4 py-2 text-slate-600">{c.top_value ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {sub === 'correlation' && (
        <Card className="p-5 overflow-x-auto">
          {!correlation || correlation.columns.length < 2 ? (
            <p className="text-sm text-slate-500">
              Need at least 2 numeric columns to compute correlation.
            </p>
          ) : (
            <>
              <table className="text-xs border-collapse">
                <thead>
                  <tr>
                    <th className="px-2 py-1" />
                    {correlation.columns.map((c) => (
                      <th key={c} className="px-2 py-1 font-medium text-slate-600 whitespace-nowrap">
                        {c}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {correlation.columns.map((rowCol) => (
                    <tr key={rowCol}>
                      <td className="px-2 py-1 font-medium text-slate-600 whitespace-nowrap">
                        {rowCol}
                      </td>
                      {correlation.columns.map((colCol) => {
                        const v = correlation.matrix[rowCol]?.[colCol] ?? 0
                        return (
                          <td
                            key={colCol}
                            className="px-2 py-1 text-center text-white"
                            style={{ backgroundColor: corrColor(v) }}
                          >
                            {v.toFixed(2)}
                          </td>
                        )
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>

              {correlation.strongest_pairs?.length > 0 && (
                <div className="mt-5">
                  <p className="text-sm font-medium text-slate-800 mb-2">Strongest relationships</p>
                  <ul className="text-sm text-slate-600 space-y-1">
                    {correlation.strongest_pairs.map((p, i) => (
                      <li key={i}>
                        {p.column_a} ↔ {p.column_b}:{' '}
                        <span className="font-medium">{p.correlation.toFixed(3)}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}
        </Card>
      )}

      {sub === 'distribution' && (
        <Card className="p-5">
          {distribution?.distributions?.length ? (
            <>
              <div className="max-w-xs mb-4">
                <Select
                  label="Column"
                  value={selectedColumn}
                  onChange={(e) => setSelectedColumn(e.target.value)}
                >
                  {distribution.distributions.map((d) => (
                    <option key={d.column} value={d.column}>
                      {d.column} ({d.type})
                    </option>
                  ))}
                </Select>
              </div>
              {activeDist && (
                <ResponsiveContainer width="100%" height={320}>
                  <BarChart data={activeDist.buckets}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="range" tick={{ fontSize: 11 }} interval={0} angle={-20} textAnchor="end" height={60} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </>
          ) : (
            <p className="text-sm text-slate-500">No columns available for distribution analysis.</p>
          )}
        </Card>
      )}

      {sub === 'trends' && (
        <Card className="p-5 space-y-6">
          {!trends || trends.trends.length === 0 ? (
            <p className="text-sm text-slate-500">
              No date column detected for trend analysis.
            </p>
          ) : (
            trends.trends.map((series) => (
              <div key={series.metric_column}>
                <p className="text-sm font-medium text-slate-800 mb-2">{series.metric_column}</p>
                <ResponsiveContainer width="100%" height={260}>
                  <LineChart data={series.points}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="value" stroke="#4f46e5" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ))
          )}

          {trends?.seasonal_patterns?.map((p, i) => (
            <div key={i}>
              <p className="text-sm font-medium text-slate-800 mb-2">
                {p.metric_column} by {p.group_by.replace('_', ' ')}
              </p>
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={p.points}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#059669" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ))}
        </Card>
      )}
    </div>
  )
}
