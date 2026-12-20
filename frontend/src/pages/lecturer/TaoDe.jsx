import { useState } from 'react'
import { Link } from 'react-router-dom'
import { DO_KHO, TRANG_THAI_DE, api, fmt } from '../../api'
import { Loi, MAU_TRANG_THAI, Nhan, ThongBao, useHanhDong, useTai } from '../../components/ui'
import ChonHocPhan from './ChonHocPhan'

const O_MAC_DINH = [
  { chuong: 1, doKho: 'DE', loai: 'TRAC_NGHIEM', soCau: 2, diemMoiCau: 0.5 },
  { chuong: 2, doKho: 'TB', loai: 'TRAC_NGHIEM', soCau: 2, diemMoiCau: 0.5 },
]

export function nhomTheoBo(ds) {
  const bo = {}
  for (const d of ds || []) (bo[d.maBo] ||= []).push(d)
  return Object.values(bo)
}

// UC02 Tạo đề thi: ma trận chương × độ khó → sinh, trộn mã đề («include» Sinh đề theo ma trận) → gửi duyệt
export default function TaoDe() {
  const [maHP, setMaHP] = useState('IT3120')
  const [ten, setTen] = useState('Đề thi cuối kỳ')
  const [soCau, setSoCau] = useState(4)
  const [soMaDe, setSoMaDe] = useState(2)
  const [thoiLuong, setThoiLuong] = useState(45)
  const [maTran, setMaTran] = useState(O_MAC_DINH)
  const ds = useTai(() => api('/de-thi?cuaToi=true'))
  const loai = useTai(() => api('/loai-cau-hoi'))
  const hd = useHanhDong()
  const tong = maTran.reduce((s, o) => s + Number(o.soCau || 0), 0)
  const sua = (i, k, v) => setMaTran(maTran.map((o, j) => (i === j ? { ...o, [k]: v } : o)))

  const sinh = async () => {
    const body = { maHP, ten, soCau: Number(soCau), soMaDe: Number(soMaDe), thoiLuongGoiY: Number(thoiLuong),
      maTran: maTran.map((o) => ({ ...o, chuong: Number(o.chuong), soCau: Number(o.soCau), diemMoiCau: o.diemMoiCau ? Number(o.diemMoiCau) : null })) }
    const r = await hd.chay(() => api('/de-thi/sinh', { method: 'POST', body }), (r) => `Đã sinh ${r.maDe.length} mã đề: ${r.maDe.join(', ')}`)
    if (r) ds.tai()
  }
  const thaoTac = async (url, method, tb) => { await hd.chay(() => api(url, { method }), tb); ds.tai() }

  return (
    <>
      <h2>Tạo đề thi</h2>
      <div className="the">
        <div className="hang">
          <label>Học phần<ChonHocPhan value={maHP} onChange={setMaHP} /></label>
          <label className="gian">Tên đề<input value={ten} onChange={(e) => setTen(e.target.value)} /></label>
          <label>Số câu<input type="number" min={1} value={soCau} onChange={(e) => setSoCau(e.target.value)} /></label>
          <label>Số mã đề<input type="number" min={1} max={10} value={soMaDe} onChange={(e) => setSoMaDe(e.target.value)} /></label>
          <label>Thời lượng gợi ý (phút)<input type="number" min={1} value={thoiLuong} onChange={(e) => setThoiLuong(e.target.value)} /></label>
        </div>
        <h4>Ma trận đề (chương × độ khó)</h4>
        <table className="bang gon">
          <thead><tr><th>Chương</th><th>Độ khó</th><th>Loại</th><th>Số câu</th><th>Điểm / câu</th><th></th></tr></thead>
          <tbody>
            {maTran.map((o, i) => (
              <tr key={i}>
                <td><input type="number" min={1} value={o.chuong} onChange={(e) => sua(i, 'chuong', e.target.value)} /></td>
                <td><select value={o.doKho} onChange={(e) => sua(i, 'doKho', e.target.value)}>
                  {Object.entries(DO_KHO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></td>
                <td><select value={o.loai} onChange={(e) => sua(i, 'loai', e.target.value)}>
                  {loai.data?.map((l) => <option key={l.loai} value={l.loai}>{l.tenHienThi}</option>)}</select></td>
                <td><input type="number" min={0} value={o.soCau} onChange={(e) => sua(i, 'soCau', e.target.value)} /></td>
                <td><input type="number" step="0.05" min={0} value={o.diemMoiCau ?? ''} placeholder="tự chia"
                  onChange={(e) => sua(i, 'diemMoiCau', e.target.value)} /></td>
                <td><button className="nut-phu nho" onClick={() => setMaTran(maTran.filter((_, j) => j !== i))}>Xóa</button></td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="hang">
          <button className="nut-phu nho" onClick={() => setMaTran([...maTran, { chuong: 1, doKho: 'DE', loai: 'TRAC_NGHIEM', soCau: 1, diemMoiCau: 0.5 }])}>+ Thêm ô</button>
          <span className={tong === Number(soCau) ? 'mo' : 'chu-do'}>Tổng số câu trong ma trận: {tong} / {soCau} (QT02)</span>
          <span className="gian" />
          <button className="nut-chinh" disabled={hd.dang} onClick={sinh}>Sinh và trộn mã đề</button>
        </div>
        <ThongBao>{hd.tb}</ThongBao>
        <Loi loi={hd.loi} />
      </div>

      <h3>Đề của tôi</h3>
      <table className="bang">
        <thead><tr><th>Tên</th><th>Học phần</th><th>Mã đề</th><th>Số câu</th><th>Trạng thái</th><th>Ngày tạo</th><th></th></tr></thead>
        <tbody>
          {nhomTheoBo(ds.data).map((bo) => {
            const d = bo[0]
            return (
              <tr key={d.maBo}>
                <td>{d.ten}{d.lyDoTraLai && <div className="nho-chu chu-do">Bị trả lại: {d.lyDoTraLai}</div>}</td>
                <td>{d.maHP}</td>
                <td>{bo.map((x) => <Link key={x.maDe} to={`/de-thi/${x.maDe}`} className="ma-de">{x.maDe}</Link>)}</td>
                <td>{d.soCau} câu · {fmt.diem(d.tongDiem)} đ</td>
                <td><Nhan mau={MAU_TRANG_THAI[d.trangThai]}>{TRANG_THAI_DE[d.trangThai]}</Nhan></td>
                <td>{fmt.ngayGio(d.ngayTao)}</td>
                <td className="nowrap">
                  {d.trangThai === 'NHAP' && <>
                    <button className="nut-chinh nho" onClick={() => thaoTac(`/de-thi/bo/${d.maBo}/gui-duyet`, 'POST', 'Đã gửi duyệt')}>Gửi duyệt</button>{' '}
                    <button className="nut-phu nho" onClick={() => thaoTac(`/de-thi/bo/${d.maBo}`, 'DELETE', 'Đã xóa bộ đề nháp')}>Xóa</button></>}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </>
  )
}
