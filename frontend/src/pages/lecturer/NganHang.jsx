import { useRef, useState } from 'react'
import { DO_KHO, api } from '../../api'
import { useAuth } from '../../auth'
import { Loi, Modal, Nhan, ThongBao, useHanhDong, useTai } from '../../components/ui'
import ChonHocPhan from './ChonHocPhan'

const RONG = { noiDung: '', loai: 'TRAC_NGHIEM', chuong: 1, doKho: 'DE', luaChon: [{ noiDung: '', laDapAn: false }, { noiDung: '', laDapAn: false }, { noiDung: '', laDapAn: false }, { noiDung: '', laDapAn: false }] }

// UC01 Quản lý ngân hàng câu hỏi
export default function NganHang() {
  const { nguoiDung } = useAuth()
  const [maHP, setMaHP] = useState('IT3120')
  const [loc, setLoc] = useState({ chuong: '', doKho: '', loai: '' })
  const [tab, setTab] = useState('cau-hoi')
  const q = new URLSearchParams(Object.entries(loc).filter(([, v]) => v)).toString()
  const ds = useTai(() => api(`/hoc-phan/${maHP}/cau-hoi?${q}`), [maHP, q])
  const tk = useTai(() => (tab === 'thong-ke' ? api(`/hoc-phan/${maHP}/thong-ke-cau-hoi`) : Promise.resolve(null)), [maHP, tab])
  const loai = useTai(() => api('/loai-cau-hoi'))
  const [form, setForm] = useState(null)
  const hd = useHanhDong()
  const file = useRef()

  const luu = async (boQua = false) => {
    const body = { ...form, chuong: Number(form.chuong), boQuaCanhBaoTrung: boQua,
      luaChon: form.loai === 'TRAC_NGHIEM' ? form.luaChon.filter((l) => l.noiDung.trim()) : [] }
    const r = await hd.chay(() => api(form.maCH ? `/cau-hoi/${form.maCH}` : `/hoc-phan/${maHP}/cau-hoi`,
      { method: form.maCH ? 'PUT' : 'POST', body }), 'Đã lưu câu hỏi')
    if (r) { setForm(null); ds.tai() }
  }
  const an = async (c) => { await hd.chay(() => api(`/cau-hoi/${c.maCH}`, { method: 'DELETE' }), 'Đã ẩn câu hỏi'); ds.tai() }
  const nhap = async (e) => {
    const fd = new FormData()
    fd.append('file', e.target.files[0])
    await hd.chay(() => api(`/hoc-phan/${maHP}/cau-hoi/import`, { method: 'POST', body: fd }), (r) => `Đã nhập ${r.soCauDaNhap} câu`)
    e.target.value = ''
    ds.tai()
  }
  const taiMau = async () => {
    const r = await api('/cau-hoi/file-mau', { raw: true })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(await r.blob())
    a.download = 'mau-cau-hoi.xlsx'
    a.click()
  }

  return (
    <>
      <div className="dau-trang">
        <h2>Ngân hàng câu hỏi</h2>
        <ChonHocPhan value={maHP} onChange={setMaHP} />
      </div>
      <div className="tab">
        <button className={tab === 'cau-hoi' ? 'chon' : ''} onClick={() => setTab('cau-hoi')}>Câu hỏi</button>
        <button className={tab === 'thong-ke' ? 'chon' : ''} onClick={() => setTab('thong-ke')}>Thống kê độ khó</button>
      </div>
      <ThongBao>{hd.tb}</ThongBao>
      {!form && <Loi loi={hd.loi} />}
      {tab === 'cau-hoi' ? (
        <>
          <div className="thanh-loc">
            <select value={loc.chuong} onChange={(e) => setLoc({ ...loc, chuong: e.target.value })}>
              <option value="">Mọi chương</option>{[1, 2, 3, 4, 5, 6].map((c) => <option key={c} value={c}>Chương {c}</option>)}
            </select>
            <select value={loc.doKho} onChange={(e) => setLoc({ ...loc, doKho: e.target.value })}>
              <option value="">Mọi độ khó</option>{Object.entries(DO_KHO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <select value={loc.loai} onChange={(e) => setLoc({ ...loc, loai: e.target.value })}>
              <option value="">Mọi loại</option>{loai.data?.map((l) => <option key={l.loai} value={l.loai}>{l.tenHienThi}</option>)}
            </select>
            <span className="gian" />
            <button className="nut-phu" onClick={taiMau}>Tải file mẫu</button>
            <button className="nut-phu" onClick={() => file.current.click()}>Nhập từ Excel</button>
            <input ref={file} type="file" accept=".xlsx" hidden onChange={nhap} />
            <button className="nut-chinh" onClick={() => setForm(structuredClone(RONG))}>+ Thêm câu hỏi</button>
          </div>
          <Loi loi={ds.loi} />
          <table className="bang">
            <thead><tr><th>#</th><th>Nội dung</th><th>Loại</th><th>Chương</th><th>Độ khó</th><th></th></tr></thead>
            <tbody>
              {ds.data?.map((c) => (
                <tr key={c.maCH}>
                  <td>{c.maCH}</td>
                  <td>{c.noiDung}
                    {c.luaChon.length > 0 && <div className="nho-chu mo">Đáp án: {c.luaChon.find((l) => l.laDapAn)?.noiDung}</div>}</td>
                  <td>{c.tenLoai}</td><td>{c.chuong}</td><td>{DO_KHO[c.doKho]}</td>
                  <td className="nowrap">
                    {c.maGV === nguoiDung.maGV && <>
                      <button className="nut-phu nho" onClick={() => setForm({ ...c, luaChon: c.luaChon.map((l) => ({ ...l })) })}>Sửa</button>{' '}
                      <button className="nut-phu nho" onClick={() => an(c)}>Ẩn</button></>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mo nho-chu">{ds.data?.length ?? 0} câu</p>
        </>
      ) : (
        <>
          <p className="mo">Tỷ lệ trả lời đúng theo câu trên các bài đã chấm — để chỉnh độ khó (PP8).</p>
          <table className="bang">
            <thead><tr><th>Câu</th><th>Chương</th><th>Độ khó gắn</th><th>Lượt làm</th><th>Tỷ lệ đúng</th><th>Nhận xét</th></tr></thead>
            <tbody>
              {tk.data?.map((r) => (
                <tr key={r.maCH}>
                  <td>{r.noiDung}</td><td>{r.chuong}</td><td>{DO_KHO[r.doKho]}</td><td>{r.soLuot}</td>
                  <td>{Math.round(r.tyLeDung * 100)}%</td>
                  <td><Nhan mau={r.nhanXet === 'Phù hợp' ? 'xanh' : 'cam'}>{r.nhanXet}</Nhan></td>
                </tr>
              ))}
            </tbody>
          </table>
          {tk.data?.length === 0 && <p className="mo">Chưa có dữ liệu chấm.</p>}
        </>
      )}

      {form && (
        <Modal tieuDe={form.maCH ? `Sửa câu ${form.maCH}` : 'Thêm câu hỏi'} onDong={() => setForm(null)}
          nut={<>
            <button className="nut-phu" onClick={() => setForm(null)}>Hủy</button>
            {hd.loi?.ma === 'TRUNG_NOI_DUNG' && <button className="nut-phu" onClick={() => luu(true)}>Vẫn lưu</button>}
            <button className="nut-chinh" disabled={hd.dang} onClick={() => luu(false)}>Lưu</button></>}>
          <label>Nội dung<textarea rows={3} value={form.noiDung} onChange={(e) => setForm({ ...form, noiDung: e.target.value })} /></label>
          <div className="hang">
            <label>Loại<select value={form.loai} onChange={(e) => setForm({ ...form, loai: e.target.value })}>
              {loai.data?.map((l) => <option key={l.loai} value={l.loai}>{l.tenHienThi}</option>)}</select></label>
            <label>Chương<input type="number" min={1} value={form.chuong} onChange={(e) => setForm({ ...form, chuong: e.target.value })} /></label>
            <label>Độ khó<select value={form.doKho} onChange={(e) => setForm({ ...form, doKho: e.target.value })}>
              {Object.entries(DO_KHO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          </div>
          {form.loai === 'TRAC_NGHIEM' && (
            <fieldset><legend>Lựa chọn (chọn đáp án đúng)</legend>
              {form.luaChon.map((l, i) => (
                <div className="hang lua-chon" key={i}>
                  <input type="radio" name="dung" checked={l.laDapAn}
                    onChange={() => setForm({ ...form, luaChon: form.luaChon.map((x, j) => ({ ...x, laDapAn: i === j })) })} />
                  <input placeholder={`Lựa chọn ${'ABCDEFGH'[i]}`} value={l.noiDung}
                    onChange={(e) => setForm({ ...form, luaChon: form.luaChon.map((x, j) => (i === j ? { ...x, noiDung: e.target.value } : x)) })} />
                </div>
              ))}
              <button className="nut-phu nho" onClick={() => setForm({ ...form, luaChon: [...form.luaChon, { noiDung: '', laDapAn: false }] })}>+ Lựa chọn</button>
            </fieldset>
          )}
          <Loi loi={hd.loi} />
        </Modal>
      )}
    </>
  )
}
