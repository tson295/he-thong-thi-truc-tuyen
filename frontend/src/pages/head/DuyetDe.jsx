import { useState } from 'react'
import { api, fmt } from '../../api'
import { Loi, Modal, ThongBao, useHanhDong, useTai } from '../../components/ui'
import { nhomTheoBo } from '../lecturer/TaoDe'
import { NoiDungDe } from '../lecturer/XemDe'

// UC08 Duyệt đề thi (Trưởng bộ môn): xem từng mã đề → duyệt hoặc trả lại kèm lý do
export default function DuyetDe() {
  const ds = useTai(() => api('/de-thi?trangThai=CHO_DUYET'))
  const [xem, setXem] = useState(null)
  const [traLai, setTraLai] = useState(null)
  const [lyDo, setLyDo] = useState('')
  const hd = useHanhDong()
  const moXem = async (maDe) => setXem(await api(`/de-thi/${maDe}`))
  const duyet = async (maBo) => { await hd.chay(() => api(`/de-thi/bo/${maBo}/duyet`, { method: 'POST' }), 'Đã duyệt bộ đề'); ds.tai() }
  const guiTraLai = async () => {
    const r = await hd.chay(() => api(`/de-thi/bo/${traLai}/tra-lai`, { method: 'POST', body: { lyDo } }), 'Đã trả lại bộ đề')
    if (r) { setTraLai(null); setLyDo(''); ds.tai() }
  }
  return (
    <>
      <h2>Duyệt đề thi</h2>
      <ThongBao>{hd.tb}</ThongBao>
      {!traLai && <Loi loi={hd.loi} />}
      <table className="bang">
        <thead><tr><th>Tên</th><th>Học phần</th><th>Người tạo</th><th>Mã đề</th><th>Ngày tạo</th><th></th></tr></thead>
        <tbody>
          {nhomTheoBo(ds.data).map((bo) => (
            <tr key={bo[0].maBo}>
              <td>{bo[0].ten}</td><td>{bo[0].maHP}</td><td>{bo[0].maGVTao}</td>
              <td>{bo.map((d) => <button key={d.maDe} className="nut-phu nho" onClick={() => moXem(d.maDe)}>{d.maDe}</button>)}</td>
              <td>{fmt.ngayGio(bo[0].ngayTao)}</td>
              <td className="nowrap">
                <button className="nut-chinh nho" onClick={() => duyet(bo[0].maBo)}>Duyệt</button>{' '}
                <button className="nut-phu nho" onClick={() => setTraLai(bo[0].maBo)}>Trả lại</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {ds.data?.length === 0 && <p className="mo">Không có đề chờ duyệt.</p>}
      {xem && (
        <Modal tieuDe={`Mã đề ${xem.maDe} · ${xem.ten}`} onDong={() => setXem(null)} nut={<button className="nut-phu" onClick={() => setXem(null)}>Đóng</button>}>
          <NoiDungDe de={xem} />
        </Modal>
      )}
      {traLai && (
        <Modal tieuDe="Trả lại bộ đề" onDong={() => setTraLai(null)}
          nut={<><button className="nut-phu" onClick={() => setTraLai(null)}>Hủy</button><button className="nut-chinh" onClick={guiTraLai}>Trả lại</button></>}>
          <label>Lý do (bắt buộc)<textarea rows={3} value={lyDo} onChange={(e) => setLyDo(e.target.value)} /></label>
          <Loi loi={hd.loi} />
        </Modal>
      )}
    </>
  )
}
