import { Link } from 'react-router-dom'
import { api, fmt } from '../../api'
import { Loi, useTai } from '../../components/ui'

const TT_CA = { CHUA_MO: 'Chưa mở', DANG_THI: 'Đang thi', DA_KET_THUC: 'Đã kết thúc' }

export default function CaCuaToi() {
  const { data, loi } = useTai(() => api('/giam-thi/ca-thi'))
  return (
    <>
      <h2>Ca thi được phân công</h2>
      <Loi loi={loi} />
      <div className="luoi-the">
        {data?.map((c) => (
          <Link key={c.maCa} className="the the-ca nut-the" to={`/giam-sat/${c.maCa}`}>
            <b>{c.maHP} · {c.tenHP}</b>
            <span className="mo">Ca {c.maCa} · {fmt.ngayGio(c.batDau)} · {c.thoiLuong} phút · {c.phong}</span>
            <span>{TT_CA[c.trangThai]} · {c.soSinhVien} SV</span>
          </Link>
        ))}
      </div>
      {data?.length === 0 && <p className="mo">Chưa được phân công ca nào.</p>}
    </>
  )
}
