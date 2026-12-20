// UC04 Làm bài thi — ExamRoomPage «boundary» [S19, S27, S28].
// Màn 2 Quy chế → màn 3 Làm bài → màn 4 Xác nhận nộp. Không có menu để tránh thoát nhầm.
import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { ApiError, TRANG_THAI_BAI, api, fmt, sessionId } from '../../api'
import { useAuth } from '../../auth'
import { Loi, Modal } from '../../components/ui'
import { moWebSocket } from '../../ws'

const TU_LUU_MS = 10000 // QT06: tự lưu mỗi 10 giây
const CHU = 'ABCDEFGH'

function dongHo(ms) {
  const s = Math.max(0, Math.floor(ms / 1000))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const ss = String(s % 60).padStart(2, '0')
  return h ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${String(m).padStart(2, '0')}:${ss}`
}

export default function PhongThi() {
  const { maCa } = useParams()
  const nav = useNavigate()
  const { nguoiDung } = useAuth()
  const sid = sessionId()
  const H = { 'X-Session-Id': sid }

  const [buoc, setBuoc] = useState('tai') // tai | quy-che | lam-bai | het-gio | da-nop | khoa
  const [phong, setPhong] = useState(null)
  const [daDoc, setDaDoc] = useState(false)
  const [loi, setLoi] = useState(null)
  const [bai, setBai] = useState(null)
  const [traLoi, setTraLoi] = useState({})
  const [danhDau, setDanhDau] = useState(new Set())
  const [cau, setCau] = useState(0)
  const [luu, setLuu] = useState({ tt: 'da-luu', luc: null }) // da-luu | dang-luu | mat-ket-noi
  const [hanNop, setHanNop] = useState(null)
  const [lech, setLech] = useState(0) // giờ máy chủ − giờ máy SV
  const [bayGio, setBayGio] = useState(Date.now())
  const [viPham, setViPham] = useState(0)
  const [canhCao, setCanhCao] = useState(null)
  const [xacNhanNop, setXacNhanNop] = useState(false)
  const [ketQua, setKetQua] = useState(null)
  const [lyDoKhoa, setLyDoKhoa] = useState('')

  const cho = useRef({}) // câu chờ gửi: maCH → noiDung (cũng lưu localStorage để chống mất khi rớt mạng, 4a)
  const dangGui = useRef(false)
  const buocRef = useRef(buoc)
  buocRef.current = buoc
  const keyNhap = bai ? `nhap:${bai.maBL}` : null
  const keyGiaoDien = bai ? `giao-dien:${bai.maBL}` : null // đánh dấu xem lại + câu đang xem, chỉ ở máy SV

  useEffect(() => {
    if (keyGiaoDien) localStorage.setItem(keyGiaoDien, JSON.stringify({ danhDau: [...danhDau], cau }))
  }, [keyGiaoDien, danhDau, cau])

  // ---- SSD 1: moPhongThi ----
  useEffect(() => {
    api(`/ca-thi/${maCa}/phong-thi`)
      .then((p) => {
        setPhong(p)
        setLech(new Date(p.serverTime).getTime() - Date.now())
        setBuoc(['DANG_LAM', 'TAM_NGAT', 'CHO_VAO_THI'].includes(p.trangThaiBaiLam) ? 'quy-che' : 'da-nop')
      })
      .catch((e) => { setLoi(e); setBuoc('loi') })
  }, [maCa])

  useEffect(() => {
    const t = setInterval(() => setBayGio(Date.now()), 500)
    return () => clearInterval(t)
  }, [])
  const gioMayChu = bayGio + lech

  const khoa = (lyDo) => { setLyDoKhoa(lyDo); setBuoc('khoa') }

  // ---- SSD 3: luuTraLoi (gửi theo thứ tự; mất mạng thì giữ trong localStorage) ----
  const guiCho = useCallback(async () => {
    if (!bai || dangGui.current) return
    const ds = Object.entries(cho.current)
    if (!ds.length) return
    dangGui.current = true
    let matMang = false // dừng vòng gửi tiếp (mất mạng, phiên khóa, hết giờ)
    setLuu((l) => ({ ...l, tt: 'dang-luu' }))
    try {
      for (const [maCH, noiDung] of ds) {
        try {
          const r = await api(`/bai-lam/${bai.maBL}/tra-loi/${maCH}`, { method: 'PUT', headers: H, body: { noiDung, clientTime: new Date().toISOString() } })
          if (cho.current[maCH] === noiDung) delete cho.current[maCH]
          setLuu({ tt: 'da-luu', luc: r.daLuuLuc })
        } catch (e) {
          if (!(e instanceof ApiError)) { matMang = true; setLuu((l) => ({ ...l, tt: 'mat-ket-noi' })); return } // rớt mạng
          if (e.ma === 'QT05') { matMang = true; khoa('Phiên làm bài đã bị khóa do bạn đăng nhập trên thiết bị khác.'); return }
          if (e.ma === 'HET_GIO' || e.ma === 'TRANG_THAI') { matMang = true; return }
          delete cho.current[maCH]
          setLoi(e)
        }
      }
      if (!Object.keys(cho.current).length) setLuu((l) => ({ ...l, tt: 'da-luu' }))
    } finally {
      localStorage.setItem(keyNhap, JSON.stringify(cho.current))
      dangGui.current = false
      // câu chọn trong lúc đang gửi: gửi tiếp ngay, không chờ kỳ 10 giây
      if (!matMang && buocRef.current === 'lam-bai' && Object.keys(cho.current).length) setTimeout(guiConLai.current, 200)
    }
  }, [bai]) // eslint-disable-line react-hooks/exhaustive-deps

  const guiConLai = useRef(() => {})
  guiConLai.current = guiCho

  useEffect(() => {
    if (buoc !== 'lam-bai') return
    const t = setInterval(guiCho, TU_LUU_MS)
    window.addEventListener('online', guiCho)
    return () => { clearInterval(t); window.removeEventListener('online', guiCho) }
  }, [buoc, guiCho])

  const ghi = (c, noiDung, guiNgay) => {
    if (buocRef.current !== 'lam-bai') return
    setTraLoi((t) => ({ ...t, [c.maCH]: noiDung }))
    cho.current[c.maCH] = noiDung
    localStorage.setItem(keyNhap, JSON.stringify(cho.current))
    if (guiNgay) guiCho() // chọn đáp án = lưu ngay
  }

  // ---- SSD 2: batDauLamBai ----
  const batDau = async () => {
    setLoi(null)
    try {
      const b = await api(`/ca-thi/${maCa}/bai-lam`, { method: 'POST', headers: H })
      const offline = JSON.parse(localStorage.getItem(`nhap:${b.maBL}`) || '{}')
      cho.current = offline
      setBai(b)
      setTraLoi({ ...b.traLoi, ...offline })
      const gd = JSON.parse(localStorage.getItem(`giao-dien:${b.maBL}`) || '{}')
      setDanhDau(new Set(gd.danhDau || []))
      setCau(Math.min(gd.cau || 0, b.de.length - 1))
      setHanNop(new Date(b.hanNop).getTime())
      setLech(new Date(b.serverTime).getTime() - Date.now())
      setViPham(b.soLanViPham)
      setBuoc('lam-bai')
      document.documentElement.requestFullscreen?.().catch(() => {})
    } catch (e) {
      if (e.ma === 'HET_GIO' && e.chiTiet) { setKetQua(e.chiTiet); setBuoc('da-nop'); return }
      setLoi(e)
    }
  }
  useEffect(() => { if (bai && Object.keys(cho.current).length) guiCho() }, [bai, guiCho])

  // ---- SSD 4: ghiSuKien — luồng độc lập với tự lưu (khung par) ----
  useEffect(() => {
    if (buoc !== 'lam-bai' || !bai) return
    const ghiSuKien = (loai) =>
      api(`/bai-lam/${bai.maBL}/su-kien`, { method: 'POST', headers: H, body: { loai } })
        .then((r) => setViPham(r.soLanViPham))
        .catch(() => {})
    const anTab = () => document.visibilityState === 'hidden' && ghiSuKien('ROI_TAB')
    const thoatFull = () => !document.fullscreenElement && ghiSuKien('THOAT_TOAN_MAN_HINH')
    document.addEventListener('visibilitychange', anTab)
    document.addEventListener('fullscreenchange', thoatFull)
    return () => {
      document.removeEventListener('visibilitychange', anTab)
      document.removeEventListener('fullscreenchange', thoatFull)
    }
  }, [buoc, bai]) // eslint-disable-line react-hooks/exhaustive-deps

  // ---- SSD 5: nopBai ----
  const nop = async () => {
    setXacNhanNop(false)
    await guiCho()
    try {
      const r = await api(`/bai-lam/${bai.maBL}/nop`, { method: 'POST', headers: H })
      localStorage.removeItem(keyNhap)
      localStorage.removeItem(keyGiaoDien)
      setKetQua(r)
      setBuoc('da-nop')
      document.fullscreenElement && document.exitFullscreen?.().catch(() => {})
    } catch (e) {
      if (e.ma === 'QT05') khoa('Phiên làm bài đã bị khóa do bạn đăng nhập trên thiết bị khác.')
      else setLoi(e)
    }
  }

  // ---- WebSocket: bị khóa phiên, cảnh cáo, cộng giờ, đình chỉ, đã nộp ----
  useEffect(() => {
    if (!bai) return
    return moWebSocket([`bai-lam:${bai.maBL}`], (event, data) => {
      if (event === 'phien.bi-khoa' && data.sessionId === sid) khoa('Phiên làm bài đã bị khóa do bạn đăng nhập trên thiết bị khác. Giám thị đã được báo.')
      if (event === 'canh-cao') setCanhCao(data.noiDung)
      if (event === 'cong-gio') { setHanNop(new Date(data.hanNop).getTime()); setCanhCao(`Giám thị cộng thêm giờ: ${data.lyDo}`) }
      if (event === 'dinh-chi') khoa(`Bài làm bị đình chỉ: ${data.lyDo}`)
      if (event === 'bai-lam.da-nop' && buocRef.current !== 'da-nop')
        api(`/bai-lam/${bai.maBL}/nop`, { method: 'POST', headers: H }).then((r) => { setKetQua(r); setBuoc('da-nop') }).catch(() => {})
    })
  }, [bai]) // eslint-disable-line react-hooks/exhaustive-deps

  // ---- hết giờ: khóa nhập, chờ máy chủ tự nộp (*a, QT06) ----
  const conLai = hanNop ? hanNop - gioMayChu : null
  useEffect(() => {
    if (buoc === 'lam-bai' && conLai !== null && conLai <= 0) {
      setBuoc('het-gio')
      guiCho()
      const t = setTimeout(() => // dự phòng nếu không nhận được WebSocket
        api(`/bai-lam/${bai.maBL}/nop`, { method: 'POST', headers: H }).then((r) => { setKetQua(r); setBuoc('da-nop') }).catch(() => {}), 8000)
      return () => clearTimeout(t)
    }
  }, [buoc, conLai]) // eslint-disable-line react-hooks/exhaustive-deps

  // ================= giao diện =================
  if (buoc === 'tai') return <div className="trang-giua">Đang mở phòng thi…</div>
  if (buoc === 'loi')
    return (
      <div className="trang-giua">
        <div className="the hep"><Loi loi={loi} /><button className="nut-phu" onClick={() => nav('/lich-thi')}>← Về lịch thi</button></div>
      </div>
    )
  if (buoc === 'khoa')
    return (
      <div className="trang-giua">
        <div className="the hep"><h2>Phiên làm bài đã dừng</h2><div className="alert alert-loi">{lyDoKhoa}</div>
          <button className="nut-phu" onClick={() => nav('/lich-thi')}>← Về lịch thi</button></div>
      </div>
    )
  if (buoc === 'da-nop')
    return (
      <div className="trang-giua">
        <div className="the hep the-ket-qua">
          <div className="dau-tich">✓</div>
          <h2>Đã nộp</h2>
          {ketQua ? (
            <p>Điểm trắc nghiệm <b>{fmt.diem(ketQua.diemTracNghiem)} / {fmt.diem(ketQua.tongDiemTracNghiem)}</b>
              <br /><small className="mo">Nộp lúc {fmt.ngayGio(ketQua.nopLuc)}. Điểm cuối có sau khi giảng viên chấm và khảo thí công bố.</small></p>
          ) : (
            <p className="mo">Bài làm: {TRANG_THAI_BAI[phong?.trangThaiBaiLam]}</p>
          )}
          <button className="nut-chinh" onClick={() => nav('/lich-thi')}>Về lịch thi</button>
        </div>
      </div>
    )

  if (buoc === 'quy-che') {
    const choBatDau = phong.coTheBatDau || gioMayChu >= new Date(phong.batDau).getTime()
    const tiepTuc = ['DANG_LAM', 'TAM_NGAT'].includes(phong.trangThaiBaiLam)
    return (
      <div className="trang-giua">
        <div className="the hep">
          <h2>Quy chế phòng thi</h2>
          <p><b>{phong.maHP} · {phong.tenHP}</b><br />
            <span className="mo">{fmt.ngayGio(phong.batDau)} – {fmt.gio(phong.ketThuc)} · {phong.thoiLuong} phút {phong.phong && `· ${phong.phong}`}</span></p>
          <ul className="quy-che">{phong.quyChe.map((q) => <li key={q}>{q}</li>)}</ul>
          <label className="chon"><input type="checkbox" checked={daDoc} onChange={(e) => setDaDoc(e.target.checked)} /> Tôi đã đọc quy chế</label>
          <Loi loi={loi} />
          <button className="nut-chinh rong" disabled={!daDoc || !choBatDau} onClick={batDau}>
            {tiepTuc ? 'Tiếp tục làm bài' : choBatDau ? 'Bắt đầu làm bài' : `Bắt đầu sau ${dongHo(new Date(phong.batDau).getTime() - gioMayChu)}`}
          </button>
          <button className="nut-phu rong" onClick={() => nav('/lich-thi')}>← Về lịch thi</button>
        </div>
      </div>
    )
  }

  // ---- màn 3: làm bài [S28] ----
  const de = bai.de
  const c = de[cau]
  const daLam = (x) => traLoi[x.maCH] !== undefined && traLoi[x.maCH] !== null && String(traLoi[x.maCH]).trim() !== ''
  const soDaLam = de.filter(daLam).length
  const chuaLam = de.filter((x) => !daLam(x)).map((x) => x.thuTu)
  const mauDongHo = conLai < 60000 ? 'do' : conLai < 300000 ? 'cam' : ''
  const khoaNhap = buoc !== 'lam-bai'

  return (
    <div className="phong-thi">
      {/* 1 Thanh trạng thái: không có menu */}
      <header className="pt-thanh">
        <div><b>{phong.maHP} · {phong.tenHP}</b> · Mã đề {bai.maDe}</div>
        <div className={`pt-dong-ho ${mauDongHo}`} title="Theo giờ máy chủ">⏱ {dongHo(conLai)}</div>{/* 2 */}
        <div className={`pt-luu ${luu.tt}`}>{/* 3 */}
          {luu.tt === 'da-luu' && `✓ Đã lưu ${luu.luc ? fmt.gio(luu.luc) : ''}`}
          {luu.tt === 'dang-luu' && 'Đang lưu…'}
          {luu.tt === 'mat-ket-noi' && 'Mất kết nối, đã lưu tạm trên máy'}
        </div>
        <div className="mo">{nguoiDung.hoTen} · {nguoiDung.maSV}</div>
      </header>

      {viPham > 0 && (/* 4 Cảnh báo rời màn hình */
        <div className={`alert ${viPham >= 3 ? 'alert-loi' : 'alert-canh-bao'}`}>
          {viPham >= 3 ? `Bạn đã rời màn hình thi ${viPham} lần. Giám thị đã được báo.`
            : `Bạn đã rời màn hình thi ${viPham}/3 lần. Lần thứ 3 sẽ được báo cho giám thị.`}
        </div>
      )}
      {canhCao && <div className="alert alert-canh-bao" onClick={() => setCanhCao(null)}>📣 {canhCao} <small>(bấm để ẩn)</small></div>}
      {buoc === 'het-gio' && <div className="alert alert-loi">Đã hết giờ. Hệ thống đang tự nộp phần đã lưu…</div>}
      <Loi loi={loi} />

      <div className="pt-than">
        <section className="pt-cau">
          <div className="pt-cau-dau">
            Câu {c.thuTu} / {de.length} · {fmt.diem(c.diem)} điểm · Chương {c.chuong}
            {danhDau.has(c.maCH) && <span className="nhan nhan-cam">Đánh dấu xem lại</span>}
          </div>
          <p className="pt-noi-dung">{c.noiDung}</p>
          {c.luaChon.length > 0 ? (/* 5 Đáp án: thẻ lớn, 1 chạm */
            <div className="pt-dap-an">
              {c.luaChon.map((lc, i) => (
                <button key={lc.maLC} disabled={khoaNhap}
                  className={`the-dap-an ${String(traLoi[c.maCH]) === String(lc.maLC) ? 'chon' : ''}`}
                  onClick={() => ghi(c, String(lc.maLC), true)}>
                  <b>{CHU[i]}.</b> {lc.noiDung}
                </button>
              ))}
            </div>
          ) : (
            <textarea className="pt-tu-luan" rows={10} disabled={khoaNhap} placeholder="Nhập bài làm…"
              value={traLoi[c.maCH] || ''} onChange={(e) => ghi(c, e.target.value, false)} />
          )}
          <div className="pt-dieu-huong">
            <button className="nut-phu" disabled={cau === 0} onClick={() => setCau(cau - 1)}>← Câu trước</button>
            <button className="nut-phu" onClick={() => setDanhDau((d) => { const n = new Set(d); n.has(c.maCH) ? n.delete(c.maCH) : n.add(c.maCH); return n })}>
              {danhDau.has(c.maCH) ? 'Bỏ đánh dấu' : 'Đánh dấu xem lại'}
            </button>
            <button className="nut-phu" disabled={cau === de.length - 1} onClick={() => setCau(cau + 1)}>Câu sau →</button>
          </div>
        </section>

        <aside className="pt-bang">{/* 6 Bảng câu */}
          <div className="pt-bang-dau">Danh sách câu <span className="mo">{soDaLam}/{de.length} đã trả lời</span></div>
          <div className="pt-o-luoi">
            {de.map((x, i) => (
              <button key={x.maCH} onClick={() => setCau(i)}
                className={`pt-o ${danhDau.has(x.maCH) ? 'danh-dau' : daLam(x) ? 'da-lam' : ''} ${i === cau ? 'hien-tai' : ''}`}>
                {x.thuTu}
              </button>
            ))}
          </div>
          <div className="pt-chu-thich"><span className="o da-lam" /> Đã làm <span className="o danh-dau" /> Đánh dấu <span className="o" /> Chưa làm</div>
          <button className="nut-chinh rong" disabled={khoaNhap} onClick={() => setXacNhanNop(true)}>Nộp bài</button>{/* 7 */}
        </aside>
      </div>

      {xacNhanNop && (/* màn 4 */
        <Modal tieuDe="Nộp bài?" onDong={() => setXacNhanNop(false)}
          nut={<><button className="nut-phu" onClick={() => setXacNhanNop(false)}>Quay lại</button>
            <button className="nut-chinh" onClick={nop}>Nộp bài</button></>}>
          {chuaLam.length ? <p>Còn {chuaLam.length} câu chưa trả lời: {chuaLam.join(', ')}.</p> : <p>Bạn đã trả lời tất cả các câu.</p>}
          <p>Sau khi nộp không sửa được.</p>
        </Modal>
      )}
    </div>
  )
}
