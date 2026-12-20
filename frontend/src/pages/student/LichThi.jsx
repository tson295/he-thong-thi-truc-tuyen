import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { TRANG_THAI_BAI, api, fmt } from '../../api'
import { Loi, MAU_TRANG_THAI, Nhan, useTai } from '../../components/ui'

// Màn 1 storyboard [S27]: Lịch thi của tôi → "Vào phòng thi" (≤ 3 thao tác, NFR05)
export default function LichThi() {
  const { data, loi, tai } = useTai(() => api('/sinh-vien/lich-thi'))
  const [, setTick] = useState(0)
  useEffect(() => {
    const t = setInterval(() => { setTick((x) => x + 1); tai() }, 30000)
    return () => clearInterval(t)
  }, []) // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <>
      <h2>Lịch thi của tôi</h2>
      <Loi loi={loi} />
      {data?.length === 0 && <p className="mo">Chưa có ca thi nào được công bố.</p>}
      <div className="luoi-the">
        {data?.map((ca) => (
          <div className="the the-ca" key={ca.maCa}>
            <div className="the-ca-dau">
              <b>{ca.maHP} · {ca.tenHP}</b>
              <Nhan mau={MAU_TRANG_THAI[ca.trangThaiBaiLam]}>{TRANG_THAI_BAI[ca.trangThaiBaiLam]}</Nhan>
            </div>
            <div className="mo">
              {fmt.ngayGio(ca.batDau)} · {ca.thoiLuong} phút {ca.phong && `· ${ca.phong}`}
            </div>
            {ca.coTheVao ? (
              <Link className="nut-chinh" to={`/phong-thi/${ca.maCa}`}>Vào phòng thi</Link>
            ) : ca.trangThaiBaiLam === 'CHO_VAO_THI' ? (
              <button className="nut-phu" disabled>
                {new Date(ca.moLuc) > new Date() ? `Chưa mở (mở lúc ${fmt.gio(ca.moLuc)})` : 'Đã đóng cửa phòng thi'}
              </button>
            ) : null}
          </div>
        ))}
      </div>
    </>
  )
}
