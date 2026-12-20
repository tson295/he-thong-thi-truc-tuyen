import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import { TRANG_THAI_BAI, api, fmt } from '../../api'
import { Loi, MAU_TRANG_THAI, Modal, Nhan, ThongBao, useHanhDong, useTai } from '../../components/ui'
import { moWebSocket } from '../../ws'

const LOAI_VP = { ROI_TAB: 'rời tab', THOAT_TOAN_MAN_HINH: 'thoát toàn màn hình', DA_PHIEN: 'đăng nhập thiết bị khác' }

// UC05 Giám sát ca thi — ProctorPage «boundary»: danh sách phiên cập nhật tức thì, cảnh báo nổi
export default function GiamSat() {
  const { maCa } = useParams()
  const ds = useTai(() => api(`/ca-thi/${maCa}/phien`), [maCa])
  const [canhBao, setCanhBao] = useState([])
  const [online, setOnline] = useState(false)
  const [chon, setChon] = useState(null) // {phien, loai: 'cong-gio' | 'dinh-chi' | 'canh-cao' | 'su-kien'}
  const [form, setForm] = useState({ phut: 5, lyDo: '' })
  const [suKien, setSuKien] = useState(null)
  const [buocDinhChi, setBuocDinhChi] = useState(1)
  const hd = useHanhDong()
  const hen = useRef()

  useEffect(() => moWebSocket([`ca:${maCa}:giam-thi`], (event, data) => {
    if (event === 'vi-pham.canh-bao')
      setCanhBao((c) => [{ id: Date.now() + Math.random(), ...data }, ...c].slice(0, 8))
    clearTimeout(hen.current)
    hen.current = setTimeout(() => ds.tai(), 300) // gom nhiều sự kiện thành một lần tải
  }, setOnline), [maCa]) // eslint-disable-line react-hooks/exhaustive-deps

  const dong = () => { setChon(null); setBuocDinhChi(1); setForm({ phut: 5, lyDo: '' }); hd.setLoi(null) }
  const moSuKien = async (p) => { setChon({ phien: p, loai: 'su-kien' }); setSuKien(await api(`/bai-lam/${p.maBL}/su-kien`)) }
  const thucHien = async () => {
    const { phien: p, loai } = chon
    let r
    if (loai === 'canh-cao') r = await hd.chay(() => api(`/bai-lam/${p.maBL}/canh-cao`, { method: 'POST', body: form.lyDo ? { noiDung: form.lyDo } : {} }), `Đã gửi cảnh cáo tới ${p.hoTen}`)
    if (loai === 'cong-gio') r = await hd.chay(() => api(`/bai-lam/${p.maBL}/cong-gio`, { method: 'POST', body: { phut: Number(form.phut), lyDo: form.lyDo } }), (x) => `Đã cộng giờ, hạn nộp mới ${fmt.gio(x.hanNop)}`)
    if (loai === 'dinh-chi') {
      if (buocDinhChi === 1) { // bước 1: máy chủ trả yêu cầu xác nhận
        r = await hd.chay(() => api(`/bai-lam/${p.maBL}/dinh-chi`, { method: 'POST', body: { lyDo: form.lyDo } }))
        if (r?.canXacNhan) setBuocDinhChi(2)
        return
      }
      r = await hd.chay(() => api(`/bai-lam/${p.maBL}/dinh-chi?xacNhan=true`, { method: 'POST', body: { lyDo: form.lyDo } }), `Đã đình chỉ ${p.hoTen}`)
    }
    if (r) { dong(); ds.tai() }
  }

  const d = ds.data
  const dem = (tt) => d?.phien.filter((p) => tt.includes(p.trangThai)).length ?? 0
  return (
    <>
      <div className="dau-trang">
        <h2>Giám sát ca {maCa} {d && `· ${d.ca.maHP} · ${fmt.ngayGio(d.ca.batDau)} · ${d.ca.phong}`}</h2>
        <Nhan mau={online ? 'xanh' : 'do'}>{online ? '● Cập nhật trực tiếp' : '○ Mất kết nối'}</Nhan>
      </div>
      {d && (
        <div className="thong-ke-nhanh">
          <div><b>{dem(['DANG_LAM'])}</b>Đang làm</div><div><b>{dem(['TAM_NGAT'])}</b>Tạm ngắt</div>
          <div><b>{dem(['DA_NOP', 'DA_CHAM'])}</b>Đã nộp</div><div><b>{dem(['CHO_VAO_THI'])}</b>Chưa vào</div>
          <div><b>{dem(['VANG_THI', 'DINH_CHI'])}</b>Vắng / đình chỉ</div>
        </div>
      )}
      <div className="canh-bao-noi">
        {canhBao.map((c) => (
          <div key={c.id} className="alert alert-loi" onClick={() => setCanhBao(canhBao.filter((x) => x.id !== c.id))}>
            ⚠ SV {c.maSV}: {LOAI_VP[c.loai] || c.loai} — {c.soLanViPham} lần vi phạm
          </div>
        ))}
      </div>
      <ThongBao>{hd.tb}</ThongBao>
      <Loi loi={ds.loi} />
      <table className="bang">
        <thead><tr><th>Sinh viên</th><th>Trạng thái</th><th>Kết nối</th><th>Mã đề</th><th>Đã lưu lúc</th><th>Vi phạm</th><th>Hạn nộp</th><th></th></tr></thead>
        <tbody>
          {d?.phien.map((p) => {
            const dangThi = ['DANG_LAM', 'TAM_NGAT'].includes(p.trangThai)
            return (
              <tr key={p.maSV} className={p.soLanViPham >= 3 ? 'hang-canh-bao' : ''}>
                <td>{p.hoTen}<div className="nho-chu mo">{p.maSV} · {p.lop}</div></td>
                <td><Nhan mau={MAU_TRANG_THAI[p.trangThai]}>{TRANG_THAI_BAI[p.trangThai]}</Nhan></td>
                <td>{dangThi ? (p.dangKetNoi ? '🟢' : '🔴') : ''}</td>
                <td>{p.maDe ?? ''}</td>
                <td>{fmt.gio(p.daLuuLuc)}</td>
                <td>{p.soLanViPham > 0 ? <button className="nut-phu nho" onClick={() => moSuKien(p)}>{p.soLanViPham}</button> : 0}</td>
                <td>{fmt.gio(p.hanNop)}{p.congGioPhut > 0 && <span className="nho-chu"> (+{p.congGioPhut}′)</span>}</td>
                <td className="nowrap">
                  {dangThi && <>
                    <button className="nut-phu nho" onClick={() => setChon({ phien: p, loai: 'canh-cao' })}>Cảnh cáo</button>{' '}
                    <button className="nut-phu nho" onClick={() => setChon({ phien: p, loai: 'cong-gio' })}>Cộng giờ</button>{' '}
                    <button className="nut-nguy nho" onClick={() => setChon({ phien: p, loai: 'dinh-chi' })}>Đình chỉ</button></>}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>

      {chon && chon.loai === 'su-kien' && (
        <Modal tieuDe={`Sự kiện của ${chon.phien.hoTen}`} onDong={dong} nut={<button className="nut-phu" onClick={dong}>Đóng</button>}>
          <ul>{suKien?.map((s) => <li key={s.maSK}>{fmt.ngayGio(s.thoiDiem)} — {LOAI_VP[s.loai] || s.loai} {s.ghiChu && `(${s.ghiChu})`}</li>)}</ul>
        </Modal>
      )}
      {chon && chon.loai !== 'su-kien' && (
        <Modal tieuDe={{ 'canh-cao': 'Cảnh cáo', 'cong-gio': 'Cộng giờ', 'dinh-chi': 'Đình chỉ' }[chon.loai] + ` · ${chon.phien.hoTen}`} onDong={dong}
          nut={<><button className="nut-phu" onClick={dong}>Hủy</button>
            <button className={chon.loai === 'dinh-chi' ? 'nut-nguy' : 'nut-chinh'} disabled={hd.dang || (chon.loai !== 'canh-cao' && !form.lyDo.trim())} onClick={thucHien}>
              {chon.loai === 'dinh-chi' ? (buocDinhChi === 1 ? 'Tiếp tục' : 'Xác nhận đình chỉ') : 'Gửi'}</button></>}>
          {chon.loai === 'cong-gio' && <>
            <p className="mo">Chỉ khi có lỗi kỹ thuật. Tổng tối đa 15 phút / bài (đã cộng {chon.phien.congGioPhut} phút).</p>
            <label>Số phút<input type="number" min={1} max={15} value={form.phut} onChange={(e) => setForm({ ...form, phut: e.target.value })} /></label></>}
          {buocDinhChi === 2 && <div className="alert alert-loi">Bài làm sẽ bị khóa và không được chấm. Xác nhận lần nữa để đình chỉ.</div>}
          <label>{chon.loai === 'canh-cao' ? 'Nội dung (tùy chọn)' : 'Lý do'}
            <textarea rows={2} value={form.lyDo} onChange={(e) => setForm({ ...form, lyDo: e.target.value })} /></label>
          <Loi loi={hd.loi} />
        </Modal>
      )}
    </>
  )
}
