import { Link, useParams } from 'react-router-dom'
import { TRANG_THAI_BAI, api, fmt } from '../../api'
import { Loi, MAU_TRANG_THAI, Nhan, ThongBao, useHanhDong, useTai } from '../../components/ui'

// UC09: bảng điểm tổng hợp → công bố → đẩy điểm sang hệ thống đào tạo → email báo SV đã có kết quả
export default function BangDiem() {
  const { maCa } = useParams()
  const { data: d, loi, tai } = useTai(() => api(`/ca-thi/${maCa}/bang-diem`), [maCa])
  const hd = useHanhDong()
  const congBo = async () => { await hd.chay(() => api(`/ca-thi/${maCa}/cong-bo`, { method: 'POST' }), (r) => `Đã công bố ${r.soBaiCongBo} bài, đã đẩy điểm sang hệ thống đào tạo`); tai() }
  return (
    <>
      <Link className="nut-phu nho" to="/ky-thi">← Kỳ thi</Link>
      <div className="dau-trang">
        <h2>Bảng điểm ca {maCa}</h2>
        {d?.daCongBo ? <Nhan mau="xanh-dam">Đã công bố {fmt.ngayGio(d.ngayCongBo)}</Nhan>
          : <button className="nut-chinh" onClick={congBo}>Công bố kết quả</button>}
      </div>
      {d && !d.daCongBo && !d.coTheCongBo && <p className="mo">Chưa công bố được: ca chưa kết thúc hoặc còn bài chưa chấm.</p>}
      <ThongBao>{hd.tb}</ThongBao>
      <Loi loi={hd.loi || loi} />
      <table className="bang">
        <thead><tr><th>Mã SV</th><th>Họ tên</th><th>Mã đề</th><th>Trắc nghiệm</th><th>Tự luận</th><th>Điểm</th><th>Vi phạm</th><th>Trạng thái</th></tr></thead>
        <tbody>
          {d?.bangDiem.map((b) => (
            <tr key={b.maBL}>
              <td>{b.maSV}</td><td>{b.hoTen}</td><td>{b.maDe ?? ''}</td><td>{fmt.diem(b.diemTracNghiem)}</td><td>{fmt.diem(b.diemTuLuan)}</td>
              <td><b>{fmt.diem(b.diem)}</b></td><td>{b.soLanViPham}</td>
              <td><Nhan mau={MAU_TRANG_THAI[b.trangThai]}>{TRANG_THAI_BAI[b.trangThai]}</Nhan></td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}
