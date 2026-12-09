import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export default function TrendChart({ data, title, dataKey, color = '#0e9b95', emptyText = 'No recorded data for this period.' }) {
  if (!data?.length) {
    return <section className="chart-panel"><header><span>30 day view</span><h3>{title}</h3></header><div className="chart-empty">{emptyText}</div></section>
  }

  return (
    <section className="chart-panel">
      <header><span>30 day view</span><h3>{title}</h3></header>
      <div className="chart-wrap">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 12, right: 8, left: -20, bottom: 0 }}>
            <CartesianGrid stroke="#edf2f1" vertical={false} />
            <XAxis dataKey="check_in_date" tick={{ fill: '#91a0ad', fontSize: 11 }} tickFormatter={(value) => value ? value.slice(5) : ''} />
            <YAxis domain={[0, 10]} tick={{ fill: '#91a0ad', fontSize: 11 }} />
            <Tooltip />
            <Line type="monotone" dataKey={dataKey} stroke={color} strokeWidth={3} dot={{ r: 3, fill: color }} activeDot={{ r: 5 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
}
