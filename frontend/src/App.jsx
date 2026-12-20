import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { VAI_TRO } from './api'
import { useAuth } from './auth'
import DangNhap from './pages/DangNhap'
import LichThi from './pages/student/LichThi'
import PhongThi from './pages/student/PhongThi'
import KetQua from './pages/student/KetQua'
import NganHang from './pages/lecturer/NganHang'
import TaoDe from './pages/lecturer/TaoDe'
import XemDe from './pages/lecturer/XemDe'
import ChamBai from './pages/lecturer/ChamBai'
import ChamMotBai from './pages/lecturer/ChamMotBai'
import PhucKhao from './pages/lecturer/PhucKhao'
import DuyetDe from './pages/head/DuyetDe'
import CaCuaToi from './pages/proctor/CaCuaToi'
import GiamSat from './pages/proctor/GiamSat'
import KyThi from './pages/officer/KyThi'
import CaThiChiTiet from './pages/officer/CaThiChiTiet'
import BangDiem from './pages/officer/BangDiem'
import TaiKhoan from './pages/admin/TaiKhoan'

const MENU = {
  student: [['/lich-thi', 'Lịch thi'], ['/ket-qua', 'Kết quả & phúc khảo']],
  lecturer: [['/ngan-hang', 'Ngân hàng câu hỏi'], ['/de-thi', 'Đề thi'], ['/cham-bai', 'Chấm bài'], ['/phuc-khao', 'Phúc khảo']],
  proctor: [['/giam-sat', 'Ca thi của tôi']],
  officer: [['/ky-thi', 'Kỳ thi & ca thi']],
  admin: [['/tai-khoan', 'Tài khoản']],
}
const TRANG_CHU = { student: '/lich-thi', lecturer: '/ngan-hang', proctor: '/giam-sat', officer: '/ky-thi', admin: '/tai-khoan' }

function Khung({ children }) {
  const { nguoiDung, dangXuat } = useAuth()
  const menu = [...MENU[nguoiDung.vaiTro]]
  if (nguoiDung.laTruongBoMon) menu.splice(2, 0, ['/duyet-de', 'Duyệt đề'])
  return (
    <div className="khung">
      <header className="thanh-tren">
        <div className="logo">Thi trực tuyến</div>
        <nav>
          {menu.map(([to, ten]) => (
            <NavLink key={to} to={to}>{ten}</NavLink>
          ))}
        </nav>
        <div className="nguoi-dung">
          <span>{nguoiDung.hoTen}</span>
          <small>{nguoiDung.laTruongBoMon ? 'Trưởng bộ môn' : VAI_TRO[nguoiDung.vaiTro]}</small>
          <button className="nut-phu nho" onClick={dangXuat}>Đăng xuất</button>
        </div>
      </header>
      <main className="noi-dung">{children}</main>
    </div>
  )
}

function Can({ vaiTro, truongBoMon, children }) {
  const { nguoiDung } = useAuth()
  if (!nguoiDung) return <Navigate to="/dang-nhap" replace />
  if (nguoiDung.vaiTro !== vaiTro || (truongBoMon && !nguoiDung.laTruongBoMon)) return <Navigate to="/" replace />
  return children
}

export default function App() {
  const { nguoiDung } = useAuth()
  const loc = useLocation()
  if (!nguoiDung && loc.pathname !== '/dang-nhap') return <Navigate to="/dang-nhap" replace />
  // Phòng thi toàn màn hình, không có menu để tránh thoát nhầm [S28]
  if (loc.pathname.startsWith('/phong-thi/'))
    return (
      <Routes>
        <Route path="/phong-thi/:maCa" element={<Can vaiTro="student"><PhongThi /></Can>} />
      </Routes>
    )
  if (loc.pathname === '/dang-nhap') return <DangNhap />
  return (
    <Khung>
      <Routes>
        <Route path="/" element={<Navigate to={TRANG_CHU[nguoiDung.vaiTro]} replace />} />
        <Route path="/lich-thi" element={<Can vaiTro="student"><LichThi /></Can>} />
        <Route path="/ket-qua" element={<Can vaiTro="student"><KetQua /></Can>} />
        <Route path="/ngan-hang" element={<Can vaiTro="lecturer"><NganHang /></Can>} />
        <Route path="/de-thi" element={<Can vaiTro="lecturer"><TaoDe /></Can>} />
        <Route path="/de-thi/:maDe" element={<Can vaiTro="lecturer"><XemDe /></Can>} />
        <Route path="/cham-bai" element={<Can vaiTro="lecturer"><ChamBai /></Can>} />
        <Route path="/cham-bai/bai/:maBL" element={<Can vaiTro="lecturer"><ChamMotBai /></Can>} />
        <Route path="/phuc-khao" element={<Can vaiTro="lecturer"><PhucKhao /></Can>} />
        <Route path="/duyet-de" element={<Can vaiTro="lecturer" truongBoMon><DuyetDe /></Can>} />
        <Route path="/giam-sat" element={<Can vaiTro="proctor"><CaCuaToi /></Can>} />
        <Route path="/giam-sat/:maCa" element={<Can vaiTro="proctor"><GiamSat /></Can>} />
        <Route path="/ky-thi" element={<Can vaiTro="officer"><KyThi /></Can>} />
        <Route path="/ca-thi/:maCa" element={<Can vaiTro="officer"><CaThiChiTiet /></Can>} />
        <Route path="/ca-thi/:maCa/bang-diem" element={<Can vaiTro="officer"><BangDiem /></Can>} />
        <Route path="/tai-khoan" element={<Can vaiTro="admin"><TaiKhoan /></Can>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Khung>
  )
}
