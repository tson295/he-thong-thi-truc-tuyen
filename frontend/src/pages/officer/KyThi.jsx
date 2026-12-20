import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, fmt } from '../../api'
import { Loi, Nhan, ThongBao, useHanhDong, useTai } from '../../components/ui'
import ChonHocPhan from '../lecturer/ChonHocPhan'

const TT_CA = { CHUA_MO: 'Chưa mở', DANG_THI: 'Đang thi', DA_KET_THUC: 'Đã kết thúc' }

// UC03: tạo kỳ thi → tạo ca (giờ, thời lượng)
export default function KyThi() {
  const ky = useTai(() => api('/ky-thi'))
  const [maKy, setMaKy] = useState(null)
  const chonKy = maKy ?? ky.data?.[0]?.maKy
  const ca = useTai(() => (chonKy ? api(`/ky-thi/${chonKy}/ca-thi`) : Promise.resolve([])), [chonKy])
  const [moi, setMoi] = useState({ tenKy: '', hocKy: '2026.1' })
  const [caMoi, setCaMoi] = useState({ maHP: 'IT3120', batDau: '', thoiLuong: 45, phong: '' })
  const hd = useHanhDong()
  const taoKy = async () => {
    const r = await hd.chay(() => api('/ky-thi', { method: 'POST', body: moi }), 'Đã tạo kỳ thi')
    if (r) { setMoi({ tenKy: '', hocKy: moi.hocKy }); ky.tai(); setMaKy(r.maKy) }
  }
  const taoCa = async () => {
    const body = { ...caMoi, thoiLuong: Number(caMoi.thoiLuong), batDau: caMoi.batDau ? new Date(caMoi.batDau).toISOString() : null }
    const r = await hd.chay(() => api(`/ky-thi/${chonKy}/ca-thi`, { method: 'POST', body }), 'Đã tạo ca thi')
    if (r) ca.tai()
  }
  return (
    <>
      <h2>Kỳ thi & ca thi</h2>
      <ThongBao>{hd.tb}</ThongBao>
      <Loi loi={hd.loi || ky.loi} />
      <div className="hai-cot">
        <div className="the">
          <h3>Kỳ thi</h3>
          <ul className="danh-sach-chon">
            {ky.data?.map((k) => (
              <li key={k.maKy}><button className={k.maKy === chonKy ? 'chon' : ''} onClick={() => setMaKy(k.maKy)}>{k.tenKy} <small>({k.hocKy})</small></button></li>
            ))}
          </ul>
          <div className="hang">
            <input placeholder="Tên kỳ thi" value={moi.tenKy} onChange={(e) => setMoi({ ...moi, tenKy: e.target.value })} />
            <input placeholder="Học kỳ" value={moi.hocKy} onChange={(e) => setMoi({ ...moi, hocKy: e.target.value })} style={{ width: 90 }} />
            <button className="nut-chinh" disabled={!moi.tenKy} onClick={taoKy}>Tạo</button>
          </div>
        </div>
        <div className="the gian">
          <h3>Ca thi</h3>
          <table className="bang">
            <thead><tr><th>Ca</th><th>Học phần</th><th>Bắt đầu</th><th>Phút</th><th>Phòng</th><th>Trạng thái</th><th></th></tr></thead>
            <tbody>
              {ca.data?.map((c) => (
                <tr key={c.maCa}>
                  <td>{c.maCa}</td><td>{c.maHP}</td><td>{fmt.ngayGio(c.batDau)}</td><td>{c.thoiLuong}</td><td>{c.phong}</td>
                  <td>{TT_CA[c.trangThai]} {c.daCongBoLich ? <Nhan mau="xanh">Đã công bố lịch</Nhan> : <Nhan>Chưa công bố</Nhan>}
                    {c.daCongBoDiem && <Nhan mau="xanh-dam">Đã công bố điểm</Nhan>}</td>
                  <td className="nowrap"><Link className="nut-phu nho" to={`/ca-thi/${c.maCa}`}>Chi tiết</Link>{' '}
                    <Link className="nut-phu nho" to={`/ca-thi/${c.maCa}/bang-diem`}>Bảng điểm</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
          <h4>Tạo ca mới</h4>
          <div className="hang">
            <ChonHocPhan value={caMoi.maHP} onChange={(v) => setCaMoi({ ...caMoi, maHP: v })} />
            <input type="datetime-local" value={caMoi.batDau} onChange={(e) => setCaMoi({ ...caMoi, batDau: e.target.value })} />
            <input type="number" min={1} value={caMoi.thoiLuong} onChange={(e) => setCaMoi({ ...caMoi, thoiLuong: e.target.value })} style={{ width: 80 }} title="Thời lượng (phút)" />
            <input placeholder="Phòng" value={caMoi.phong} onChange={(e) => setCaMoi({ ...caMoi, phong: e.target.value })} style={{ width: 90 }} />
            <button className="nut-chinh" disabled={!chonKy || !caMoi.batDau} onClick={taoCa}>Tạo ca</button>
          </div>
        </div>
      </div>
    </>
  )
}
