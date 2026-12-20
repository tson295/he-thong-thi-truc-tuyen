import { useState } from 'react'
import { VAI_TRO, api } from '../../api'
import { useAuth } from '../../auth'
import { Loi, Modal, Nhan, ThongBao, useHanhDong, useTai } from '../../components/ui'

const RONG = { tenDangNhap: '', matKhau: '', vaiTro: 'student', hoTen: '', email: '', maSV: '', lop: '', maGV: '', boMon: '', laTruongBoMon: false }

// UC10 Quản lý tài khoản: tạo → gán vai trò, cờ trưởng bộ môn → khóa / mở khóa
export default function TaiKhoan() {
  const { nguoiDung } = useAuth()
  const [loc, setLoc] = useState({ vaiTro: '', trangThai: '' })
  const q = new URLSearchParams(Object.entries(loc).filter(([, v]) => v)).toString()
  const ds = useTai(() => api(`/admin/nguoi-dung?${q}`), [q])
  const [form, setForm] = useState(null)
  const hd = useHanhDong()
  const sua = async (nd, body, tb) => { await hd.chay(() => api(`/admin/nguoi-dung/${nd.maND}`, { method: 'PATCH', body }), tb); ds.tai() }
  const tao = async () => {
    const body = Object.fromEntries(Object.entries(form).filter(([, v]) => v !== ''))
    const r = await hd.chay(() => api('/admin/nguoi-dung', { method: 'POST', body }), 'Đã tạo tài khoản')
    if (r) { setForm(null); ds.tai() }
  }
  const laToi = (nd) => String(nd.maND) === String(nguoiDung.sub)  // không tự bỏ quyền admin, không tự khóa
  return (
    <>
      <div className="dau-trang">
        <h2>Tài khoản</h2>
        <button className="nut-chinh" onClick={() => setForm({ ...RONG })}>+ Tạo tài khoản</button>
      </div>
      <div className="thanh-loc">
        <select value={loc.vaiTro} onChange={(e) => setLoc({ ...loc, vaiTro: e.target.value })}>
          <option value="">Mọi vai trò</option>{Object.entries(VAI_TRO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <select value={loc.trangThai} onChange={(e) => setLoc({ ...loc, trangThai: e.target.value })}>
          <option value="">Mọi trạng thái</option><option value="HOAT_DONG">Hoạt động</option><option value="KHOA">Đã khóa</option>
        </select>
      </div>
      <ThongBao>{hd.tb}</ThongBao>
      {!form && <Loi loi={hd.loi} />}
      <table className="bang">
        <thead><tr><th>Tên đăng nhập</th><th>Họ tên</th><th>Vai trò</th><th>Mã</th><th>Trưởng bộ môn</th><th>Trạng thái</th><th></th></tr></thead>
        <tbody>
          {ds.data?.map((nd) => (
            <tr key={nd.maND}>
              <td>{nd.tenDangNhap}</td><td>{nd.hoTen}<div className="nho-chu mo">{nd.email}</div></td>
              <td>
                {['lecturer', 'proctor'].includes(nd.vaiTro) || ['officer', 'admin'].includes(nd.vaiTro) ? (
                  <select value={nd.vaiTro} disabled={laToi(nd)} onChange={(e) => sua(nd, { vaiTro: e.target.value }, 'Đã đổi vai trò')}>
                    {(['lecturer', 'proctor'].includes(nd.vaiTro) ? ['lecturer', 'proctor'] : ['officer', 'admin']).map((v) => <option key={v} value={v}>{VAI_TRO[v]}</option>)}
                  </select>
                ) : VAI_TRO[nd.vaiTro]}
              </td>
              <td>{nd.maSV || nd.maGV}</td>
              <td>{nd.vaiTro === 'lecturer' && <input type="checkbox" checked={nd.laTruongBoMon}
                onChange={(e) => sua(nd, { laTruongBoMon: e.target.checked }, 'Đã cập nhật cờ trưởng bộ môn')} />}</td>
              <td><Nhan mau={nd.trangThai === 'KHOA' ? 'do' : 'xanh'}>{nd.trangThai === 'KHOA' ? 'Đã khóa' : 'Hoạt động'}</Nhan></td>
              <td>{nd.trangThai === 'KHOA'
                ? <button className="nut-phu nho" onClick={() => sua(nd, { trangThai: 'HOAT_DONG' }, `Đã mở khóa ${nd.tenDangNhap}`)}>Mở khóa</button>
                : !laToi(nd) && <button className="nut-nguy nho" onClick={() => sua(nd, { trangThai: 'KHOA' }, `Đã khóa ${nd.tenDangNhap}`)}>Khóa</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {form && (
        <Modal tieuDe="Tạo tài khoản" onDong={() => setForm(null)}
          nut={<><button className="nut-phu" onClick={() => setForm(null)}>Hủy</button><button className="nut-chinh" disabled={hd.dang} onClick={tao}>Tạo</button></>}>
          <div className="hang">
            <label>Tên đăng nhập<input value={form.tenDangNhap} onChange={(e) => setForm({ ...form, tenDangNhap: e.target.value })} /></label>
            <label>Mật khẩu<input type="password" value={form.matKhau} onChange={(e) => setForm({ ...form, matKhau: e.target.value })} /></label>
          </div>
          <div className="hang">
            <label>Họ tên<input value={form.hoTen} onChange={(e) => setForm({ ...form, hoTen: e.target.value })} /></label>
            <label>Email<input value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
          </div>
          <label>Vai trò<select value={form.vaiTro} onChange={(e) => setForm({ ...form, vaiTro: e.target.value })}>
            {Object.entries(VAI_TRO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          {form.vaiTro === 'student' && <div className="hang">
            <label>Mã SV<input value={form.maSV} onChange={(e) => setForm({ ...form, maSV: e.target.value })} /></label>
            <label>Lớp<input value={form.lop} onChange={(e) => setForm({ ...form, lop: e.target.value })} /></label></div>}
          {['lecturer', 'proctor'].includes(form.vaiTro) && <div className="hang">
            <label>Mã cán bộ<input value={form.maGV} onChange={(e) => setForm({ ...form, maGV: e.target.value })} /></label>
            <label>Bộ môn<input value={form.boMon} onChange={(e) => setForm({ ...form, boMon: e.target.value })} /></label>
            {form.vaiTro === 'lecturer' && <label className="chon"><input type="checkbox" checked={form.laTruongBoMon} onChange={(e) => setForm({ ...form, laTruongBoMon: e.target.checked })} /> Trưởng bộ môn</label>}</div>}
          <Loi loi={hd.loi} />
        </Modal>
      )}
    </>
  )
}
