import { api } from '../../api'
import { useTai } from '../../components/ui'

export default function ChonHocPhan({ value, onChange }) {
  const { data } = useTai(() => api('/hoc-phan'))
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)}>
      {data?.map((h) => <option key={h.maHP} value={h.maHP}>{h.maHP} · {h.tenHP}</option>)}
    </select>
  )
}
