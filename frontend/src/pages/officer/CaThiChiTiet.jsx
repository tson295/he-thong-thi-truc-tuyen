import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, fmt } from '../../api'
import { Loi, Nhan, ThongBao, useHanhDong, useTai } from '../../components/ui'

// UC03: gán mã đề "Đã duyệt", giám thị → nhập DS SV từ hệ thống đào tạo → kiểm tra trùng lịch → công bố lịch
export default function CaThiChiTiet() {
  const { maCa } = useParams()
  const ca = useTai(() => api(`/ca-thi/${maCa}`), [maCa])
  const deDuyet = useTai(() => (ca.data ? api(`/de-thi?maHP=${ca.data.maHP}`) : Promise.resolve([])), [ca.data?.maHP])
  const giamThi = useTai(() => api('/giam-thi'))
  const [chonDe, setChonDe] = useState([])
  const [chonGt, setChonGt] = useState('')
  const [dsSV, setDsSV] = useState('')
  const [trung, setTrung] = useState(null)
  const [gio, setGio] = useState(null)
  const hd = useHanhDong()
  const c = ca.data
  if (!c) return <Loi loi={ca.loi} />
  const daBatDau = new Date(c.batDau) <= new Date()
  const chay = async (fn, tb) => { const r = await hd.chay(fn, tb); ca.tai(); return r }
  const ketQuaSV = (r) => { setTrung(r); return `Đã thêm ${r.daThem.length} SV` }

  return (
    <>
      <Link className="nut-phu nho" to="/ky-thi">← Kỳ thi</Link>
      <div className="dau-trang">
        <h2>Ca {c.maCa} · {c.maHP} · {fmt.ngayGio(c.batDau)} · {c.thoiLuong} phút · {c.phong}</h2>
        {c.daCongBoLich ? <Nhan mau="xanh">Đã công bố lịch</Nhan>
          : <button className="nut-chinh" disabled={daBatDau} onClick={() => chay(() => api(`/ca-thi/${maCa}/cong-bo-lich`, { method: 'POST' }), 'Đã công bố lịch, email đã gửi SV và giám thị')}>Công bố lịch</button>}
      </div>
      {daBatDau && <div className="alert alert-canh-bao">Ca đã bắt đầu: đề và danh sách bị khóa (QT01).</div>}
      <ThongBao>{hd.tb}</ThongBao>
      <Loi loi={hd.loi} />
      {trung && (trung.trungLich.length > 0 || trung.khongCoTaiKhoan.length > 0) && (
        <div className="alert alert-canh-bao">
          {trung.trungLich.length > 0 && <div><b>QT03 — không thêm vì trùng lịch:</b> {trung.trungLich.map((t) => `${t.maSV} (ca ${t.maCaTrung}, ${fmt.ngayGio(t.batDau)})`).join('; ')}</div>}
          {trung.khongCoTaiKhoan.length > 0 && <div><b>Chưa có tài khoản:</b> {trung.khongCoTaiKhoan.join(', ')}</div>}
        </div>
      )}
      <div className="hai-cot">
        <div className="the">
          <h3>Thời gian</h3>
          <div className="hang">
            <input type="datetime-local" disabled={daBatDau} value={gio ?? ''} onChange={(e) => setGio(e.target.value)} />
            <button className="nut-phu" disabled={!gio} onClick={() => chay(() => api(`/ca-thi/${maCa}`, { method: 'PATCH', body: { batDau: new Date(gio).toISOString() } }), 'Đã đổi giờ ca thi')}>Đổi giờ</button>
          </div>
          <h3>Mã đề ({c.deThi.length})</h3>
          <ul>{c.deThi.map((d) => <li key={d.maDe}>Mã đề {d.maDe} · {d.ten} {!daBatDau && <button className="nut-phu nho" onClick={() => chay(() => api(`/ca-thi/${maCa}/de-thi/${d.maDe}`, { method: 'DELETE' }), 'Đã gỡ đề')}>Gỡ</button>}</li>)}</ul>
          <div className="hang">
            <select multiple size={4} value={chonDe} onChange={(e) => setChonDe([...e.target.selectedOptions].map((o) => Number(o.value)))}>
              {deDuyet.data?.filter((d) => !c.deThi.some((x) => x.maDe === d.maDe)).map((d) => <option key={d.maDe} value={d.maDe}>Mã đề {d.maDe} · {d.ten}</option>)}
            </select>
            <button className="nut-phu" disabled={!chonDe.length} onClick={() => chay(() => api(`/ca-thi/${maCa}/de-thi`, { method: 'POST', body: { dsMaDe: chonDe } }), 'Đã gán đề')}>Gán đề đã duyệt</button>
          </div>
          <h3>Giám thị</h3>
          <ul>{c.giamThi.map((g) => <li key={g.maGV}>{g.hoTen} ({g.maGV}) <button className="nut-phu nho" onClick={() => chay(() => api(`/ca-thi/${maCa}/giam-thi/${g.maGV}`, { method: 'DELETE' }))}>Bỏ</button></li>)}</ul>
          <div className="hang">
            <select value={chonGt} onChange={(e) => setChonGt(e.target.value)}>
              <option value="">Chọn giám thị…</option>
              {giamThi.data?.map((g) => <option key={g.maGV} value={g.maGV}>{g.hoTen}</option>)}
            </select>
            <button className="nut-phu" disabled={!chonGt} onClick={() => chay(() => api(`/ca-thi/${maCa}/giam-thi`, { method: 'POST', body: { dsMaGV: [chonGt] } }), 'Đã phân công')}>Phân công</button>
          </div>
        </div>
        <div className="the gian">
          <div className="dau-trang">
            <h3>Sinh viên ({c.sinhVien.length})</h3>
            <button className="nut-chinh" disabled={daBatDau} onClick={() => chay(() => api(`/ca-thi/${maCa}/sinh-vien/import`, { method: 'POST' }), ketQuaSV)}>Nhập từ hệ thống đào tạo</button>
          </div>
          <div className="hang">
            <input className="gian" placeholder="Thêm mã SV, cách nhau bởi dấu phẩy" value={dsSV} onChange={(e) => setDsSV(e.target.value)} />
            <button className="nut-phu" disabled={!dsSV.trim() || daBatDau}
              onClick={() => chay(() => api(`/ca-thi/${maCa}/sinh-vien`, { method: 'POST', body: { dsMaSV: dsSV.split(/[,\s]+/).filter(Boolean) } }), ketQuaSV).then(() => setDsSV(''))}>Thêm</button>
          </div>
          <table className="bang gon">
            <thead><tr><th>Mã SV</th><th>Họ tên</th><th>Lớp</th><th></th></tr></thead>
            <tbody>{c.sinhVien.map((s) => (
              <tr key={s.maSV}><td>{s.maSV}</td><td>{s.hoTen}</td><td>{s.lop}</td>
                <td>{!daBatDau && <button className="nut-phu nho" onClick={() => chay(() => api(`/ca-thi/${maCa}/sinh-vien/${s.maSV}`, { method: 'DELETE' }))}>Xóa</button>}</td></tr>
            ))}</tbody>
          </table>
        </div>
      </div>
    </>
  )
}
