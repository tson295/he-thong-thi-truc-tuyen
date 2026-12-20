import { useNavigate, useParams } from 'react-router-dom'
import { DO_KHO, TRANG_THAI_DE, api, fmt } from '../../api'
import { Loi, MAU_TRANG_THAI, Nhan, useTai } from '../../components/ui'

export function NoiDungDe({ de }) {
  return (
    <ol className="xem-de">
      {de.cauHoi.map((c) => (
        <li key={c.maCH}>
          <div>{c.noiDung} <span className="mo nho-chu">({fmt.diem(c.diem)} đ · chương {c.chuong} · {DO_KHO[c.doKho]})</span></div>
          {c.luaChon.length > 0 && (
            <ol type="A">{c.luaChon.map((l) => <li key={l.maLC} className={l.laDapAn ? 'dap-an-dung' : ''}>{l.noiDung}</li>)}</ol>
          )}
        </li>
      ))}
    </ol>
  )
}

// Xem trước mã đề (có đáp án — chỉ giảng viên)
export default function XemDe() {
  const { maDe } = useParams()
  const nav = useNavigate()
  const { data: de, loi } = useTai(() => api(`/de-thi/${maDe}`), [maDe])
  return (
    <>
      <button className="nut-phu nho" onClick={() => nav(-1)}>← Quay lại</button>
      <Loi loi={loi} />
      {de && <>
        <h2>Mã đề {de.maDe} · {de.ten}</h2>
        <p><Nhan mau={MAU_TRANG_THAI[de.trangThai]}>{TRANG_THAI_DE[de.trangThai]}</Nhan> {de.maHP} · {de.soCau} câu · {fmt.diem(de.tongDiem)} điểm</p>
        <NoiDungDe de={de} />
      </>}
    </>
  )
}
