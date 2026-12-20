import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { TRANG_THAI_BAI, api, fmt } from '../../api'
import { Loi, MAU_TRANG_THAI, Nhan, ThongBao, useHanhDong, useTai } from '../../components/ui'

// Chấm một bài (UC06) và xử lý phúc khảo (UC07). Đáp án chỉ hiện cho giảng viên (NFR02).
export default function ChamMotBai() {
  const { maBL } = useParams()
  const nav = useNavigate()
  const { data: b, loi, tai } = useTai(() => api(`/bai-lam/${maBL}/chi-tiet`), [maBL])
  const [diem, setDiem] = useState({})
  const [phanHoi, setPhanHoi] = useState('')
  const [diemMoi, setDiemMoi] = useState('')
  const hd = useHanhDong()
  if (!b) return <Loi loi={loi} />
  const choPhepCham = ['DA_NOP', 'DANG_PHUC_KHAO'].includes(b.trangThai)
  const chamCau = async (c) => {
    const v = diem[c.maCH] ?? {}
    await hd.chay(() => api(`/tra-loi/${c.maTL}/diem`, { method: 'PUT', body: { diem: Number(v.diem ?? c.diem), nhanXet: v.nhanXet ?? c.nhanXet } }),
      `Đã lưu điểm câu ${c.thuTu}`)
    tai()
  }
  const guiDiem = async () => { await hd.chay(() => api(`/bai-lam/${maBL}/gui-diem`, { method: 'POST' }), (r) => `Đã chấm xong: ${fmt.diem(r.diem)} điểm`); tai() }
  const xuLy = async () => {
    await hd.chay(() => api(`/phuc-khao/${b.phucKhao.maPK}/xu-ly`, { method: 'POST', body: { phanHoi, diemMoi: diemMoi === '' ? null : Number(diemMoi) } }),
      (r) => `Đã xử lý phúc khảo: ${fmt.diem(r.diemCu)} → ${fmt.diem(r.diemMoi)}`)
    tai()
  }
  return (
    <>
      <button className="nut-phu nho" onClick={() => nav(-1)}>← Quay lại</button>
      <h2>Bài làm {b.maBL} · SV {b.maSV} · Mã đề {b.maDe}</h2>
      <p><Nhan mau={MAU_TRANG_THAI[b.trangThai]}>{TRANG_THAI_BAI[b.trangThai]}</Nhan>
        {' '}Trắc nghiệm {fmt.diem(b.diemTracNghiem)} · Tự luận {fmt.diem(b.diemTuLuan)} · Điểm cuối <b>{fmt.diem(b.diem)}</b></p>
      {b.phucKhao && <div className="alert alert-canh-bao">Đơn phúc khảo ({b.phucKhao.trangThai === 'CHO_XU_LY' ? 'chờ xử lý' : 'đã xử lý'}): {b.phucKhao.lyDo}</div>}
      <ThongBao>{hd.tb}</ThongBao>
      <Loi loi={hd.loi} />
      <ol className="xem-de">
        {b.cauHoi.map((c) => (
          <li key={c.maCH}>
            <div>{c.noiDung} <span className="mo nho-chu">({fmt.diem(c.diemToiDa)} đ)</span></div>
            {c.tuCham ? (
              <ol type="A">
                {c.luaChon.map((l) => (
                  <li key={l.maLC} className={`${l.laDapAn ? 'dap-an-dung' : ''} ${String(l.maLC) === c.traLoi ? 'sv-chon' : ''}`}>
                    {l.noiDung}{String(l.maLC) === c.traLoi && ' ← SV chọn'}
                  </li>))}
                <div className="nho-chu">Điểm: {fmt.diem(c.diem)}</div>
              </ol>
            ) : (
              <div className="cham-tu-luan">
                <div className="bai-viet">{c.traLoi || <i className="mo">(bỏ trống)</i>}</div>
                <div className="hang">
                  <label>Điểm (≤ {fmt.diem(c.diemToiDa)})
                    <input type="number" step="0.25" min={0} max={c.diemToiDa} disabled={!choPhepCham || !c.maTL}
                      value={diem[c.maCH]?.diem ?? c.diem ?? ''} onChange={(e) => setDiem({ ...diem, [c.maCH]: { ...diem[c.maCH], diem: e.target.value } })} /></label>
                  <label className="gian">Nhận xét
                    <input disabled={!choPhepCham || !c.maTL} value={diem[c.maCH]?.nhanXet ?? c.nhanXet ?? ''}
                      onChange={(e) => setDiem({ ...diem, [c.maCH]: { ...diem[c.maCH], nhanXet: e.target.value } })} /></label>
                  {choPhepCham && c.maTL && <button className="nut-phu" onClick={() => chamCau(c)}>Lưu điểm câu</button>}
                </div>
              </div>
            )}
          </li>
        ))}
      </ol>
      {b.trangThai === 'DA_NOP' && <button className="nut-chinh" onClick={guiDiem}>Gửi điểm (tính điểm cuối)</button>}
      {b.trangThai === 'DANG_PHUC_KHAO' && b.phucKhao?.trangThai === 'CHO_XU_LY' && (
        <div className="the">
          <h3>Xử lý phúc khảo</h3>
          <p className="mo">Sửa điểm câu tự luận ở trên rồi để trống "Điểm mới" để hệ thống tính lại, hoặc nhập điểm mới trực tiếp.</p>
          <div className="hang">
            <label className="gian">Phản hồi<input value={phanHoi} onChange={(e) => setPhanHoi(e.target.value)} /></label>
            <label>Điểm mới (tùy chọn)<input type="number" step="0.25" min={0} max={10} value={diemMoi} onChange={(e) => setDiemMoi(e.target.value)} /></label>
            <button className="nut-chinh" disabled={!phanHoi.trim()} onClick={xuLy}>Cập nhật điểm</button>
          </div>
        </div>
      )}
    </>
  )
}
