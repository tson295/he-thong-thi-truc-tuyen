import { useState } from 'react'
import { TRANG_THAI_BAI, api, fmt } from '../../api'
import { Loi, MAU_TRANG_THAI, Modal, Nhan, ThongBao, useHanhDong, useTai } from '../../components/ui'

// Kết quả các bài đã công bố; UC07 gửi phúc khảo trong 3 ngày, mỗi bài 1 lần (QT08)
export default function KetQua() {
  const { data, loi, tai } = useTai(() => api('/sinh-vien/ket-qua'))
  const [bai, setBai] = useState(null)
  const [lyDo, setLyDo] = useState('')
  const hd = useHanhDong()
  const gui = async () => {
    const r = await hd.chay(() => api(`/bai-lam/${bai.maBL}/phuc-khao`, { method: 'POST', body: { lyDo } }), 'Đã gửi đơn phúc khảo')
    if (r) {
      setBai(null)
      setLyDo('')
      tai()
    }
  }
  return (
    <>
      <h2>Kết quả thi</h2>
      <Loi loi={loi} />
      <ThongBao>{hd.tb}</ThongBao>
      <table className="bang">
        <thead>
          <tr><th>Học phần</th><th>Ngày thi</th><th>Trắc nghiệm</th><th>Tự luận</th><th>Điểm (thang 10)</th><th>Trạng thái</th><th>Phúc khảo</th></tr>
        </thead>
        <tbody>
          {data?.map((k) => (
            <tr key={k.maBL}>
              <td>{k.maHP} · {k.tenHP}</td>
              <td>{fmt.ngayGio(k.batDau)}</td>
              <td>{fmt.diem(k.diemTracNghiem)}</td>
              <td>{fmt.diem(k.diemTuLuan)}</td>
              <td><b>{fmt.diem(k.diem)}</b></td>
              <td><Nhan mau={MAU_TRANG_THAI[k.trangThai]}>{TRANG_THAI_BAI[k.trangThai]}</Nhan></td>
              <td>
                {k.phucKhao ? (
                  <div className="nho-chu">
                    {k.phucKhao.trangThai === 'DA_XU_LY'
                      ? <>Đã xử lý: {fmt.diem(k.phucKhao.diemCu)} → <b>{fmt.diem(k.phucKhao.diemMoi)}</b><br />{k.phucKhao.phanHoi}</>
                      : 'Đang chờ giảng viên xử lý'}
                  </div>
                ) : k.coThePhucKhao ? (
                  <button className="nut-phu nho" onClick={() => setBai(k)}>Gửi phúc khảo</button>
                ) : (
                  <span className="mo nho-chu">Hết hạn ({fmt.ngayGio(k.hanPhucKhao)})</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {data?.length === 0 && <p className="mo">Chưa có kết quả nào được công bố.</p>}
      {bai && (
        <Modal tieuDe={`Phúc khảo ${bai.maHP}`} onDong={() => setBai(null)}
          nut={<><button className="nut-phu" onClick={() => setBai(null)}>Hủy</button>
            <button className="nut-chinh" disabled={!lyDo.trim() || hd.dang} onClick={gui}>Gửi đơn</button></>}>
          <p>Hạn gửi: {fmt.ngayGio(bai.hanPhucKhao)}. Mỗi bài chỉ phúc khảo 1 lần.</p>
          <label>Lý do<textarea rows={4} value={lyDo} onChange={(e) => setLyDo(e.target.value)} /></label>
          <Loi loi={hd.loi} />
        </Modal>
      )}
    </>
  )
}
