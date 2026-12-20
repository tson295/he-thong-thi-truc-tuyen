import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, fmt } from '../../api'
import { Loi, useTai } from '../../components/ui'

// UC06: trắc nghiệm hệ thống đã chấm khi SV nộp; giảng viên chấm câu tự luận
export default function ChamBai() {
  const ca = useTai(() => api('/cham-bai/ca-thi'))
  const [maCa, setMaCa] = useState(null)
  const bai = useTai(() => (maCa ? api(`/ca-thi/${maCa}/bai-can-cham`) : Promise.resolve(null)), [maCa])
  return (
    <>
      <h2>Chấm bài</h2>
      <Loi loi={ca.loi} />
      {ca.data?.length === 0 && <p className="mo">Không có bài nào chờ chấm tự luận.</p>}
      <div className="luoi-the">
        {ca.data?.map((c) => (
          <button key={c.maCa} className={`the the-ca nut-the ${maCa === c.maCa ? 'chon' : ''}`} onClick={() => setMaCa(c.maCa)}>
            <b>{c.maHP} · {c.tenHP}</b>
            <span className="mo">Ca {c.maCa} · {fmt.ngayGio(c.batDau)} {c.phong}</span>
            <span>{c.soBaiChoCham} bài chờ chấm</span>
          </button>
        ))}
      </div>
      {bai.data && (
        <table className="bang">
          <thead><tr><th>Sinh viên</th><th>Mã đề</th><th>Nộp lúc</th><th>Điểm trắc nghiệm</th><th>Câu chờ chấm</th><th></th></tr></thead>
          <tbody>
            {bai.data.map((b) => (
              <tr key={b.maBL}>
                <td>{b.maSV}</td><td>{b.maDe}</td><td>{fmt.ngayGio(b.nopLuc)}</td><td>{fmt.diem(b.diemTracNghiem)}</td>
                <td>{b.soCauChoCham}</td>
                <td><Link className="nut-chinh nho" to={`/cham-bai/bai/${b.maBL}`}>Chấm</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  )
}
