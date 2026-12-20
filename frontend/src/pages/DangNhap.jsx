import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import { Loi } from '../components/ui'

const MAU = [['20235001', 'Sinh viên'], ['gv01', 'Giảng viên'], ['tbm01', 'Trưởng bộ môn'], ['giamthi01', 'Giám thị'],
  ['khaothi', 'Cán bộ khảo thí'], ['admin', 'Quản trị viên']]

export default function DangNhap() {
  const { dangNhap } = useAuth()
  const nav = useNavigate()
  const [ten, setTen] = useState('')
  const [mk, setMk] = useState('')
  const [loi, setLoi] = useState(null)
  const gui = async (e) => {
    e.preventDefault()
    try {
      await dangNhap(ten, mk)
      nav('/')
    } catch (er) {
      setLoi(er)
    }
  }
  return (
    <div className="trang-dang-nhap">
      <form className="the the-dang-nhap" onSubmit={gui}>
        <h1>Hệ thống quản lý thi trực tuyến</h1>
        <p className="mo">Đăng nhập để tiếp tục</p>
        <label>Tên đăng nhập<input value={ten} onChange={(e) => setTen(e.target.value)} autoFocus required /></label>
        <label>Mật khẩu<input type="password" value={mk} onChange={(e) => setMk(e.target.value)} required /></label>
        <Loi loi={loi} />
        <button className="nut-chinh rong">Đăng nhập</button>
        <div className="tai-khoan-mau">
          <small>Tài khoản demo (mật khẩu 123456):</small>
          <div>
            {MAU.map(([t, v]) => (
              <button type="button" key={t} className="nut-phu nho" onClick={() => { setTen(t); setMk('123456') }}>{v}</button>
            ))}
          </div>
        </div>
      </form>
    </div>
  )
}
