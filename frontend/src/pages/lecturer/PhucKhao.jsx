import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, fmt } from '../../api'
import { Loi, Nhan, useTai } from '../../components/ui'

// UC07 phía giảng viên: đơn cần xử lý (KPI ≤ 5 ngày làm việc)
export default function PhucKhao() {
  const [tt, setTt] = useState('CHO_XU_LY')
  const { data, loi } = useTai(() => api(`/phuc-khao${tt ? `?trangThai=${tt}` : ''}`), [tt])
  return (
    <>
      <div className="dau-trang">
        <h2>Phúc khảo</h2>
        <select value={tt} onChange={(e) => setTt(e.target.value)}>
          <option value="CHO_XU_LY">Chờ xử lý</option><option value="DA_XU_LY">Đã xử lý</option><option value="">Tất cả</option>
        </select>
      </div>
      <Loi loi={loi} />
      <table className="bang">
        <thead><tr><th>SV</th><th>Học phần</th><th>Lý do</th><th>Gửi lúc</th><th>Điểm cũ → mới</th><th>Trạng thái</th><th></th></tr></thead>
        <tbody>
          {data?.map((p) => (
            <tr key={p.maPK}>
              <td>{p.maSV}</td><td>{p.maHP} · ca {p.maCa}</td><td>{p.lyDo}</td><td>{fmt.ngayGio(p.guiLuc)}</td>
              <td>{fmt.diem(p.diemCu)} → {fmt.diem(p.diemMoi)}</td>
              <td><Nhan mau={p.trangThai === 'CHO_XU_LY' ? 'cam' : 'xanh'}>{p.trangThai === 'CHO_XU_LY' ? 'Chờ xử lý' : 'Đã xử lý'}</Nhan></td>
              <td><Link className="nut-chinh nho" to={`/cham-bai/bai/${p.maBL}`}>{p.trangThai === 'CHO_XU_LY' ? 'Chấm lại' : 'Xem'}</Link></td>
            </tr>
          ))}
        </tbody>
      </table>
      {data?.length === 0 && <p className="mo">Không có đơn.</p>}
    </>
  )
}
