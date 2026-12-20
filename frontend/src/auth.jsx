import { createContext, useContext, useEffect, useState } from 'react'
import { api, token } from './api'

const AuthCtx = createContext(null)

export function AuthProvider({ children }) {
  const [nguoiDung, setNguoiDung] = useState(() => JSON.parse(localStorage.getItem('nguoiDung') || 'null'))

  useEffect(() => {
    const het = () => setNguoiDung(null)
    window.addEventListener('het-phien', het)
    return () => window.removeEventListener('het-phien', het)
  }, [])

  const dangNhap = async (tenDangNhap, matKhau) => {
    const r = await api('/auth/login', { method: 'POST', body: { tenDangNhap, matKhau } })
    token.set(r.token)
    localStorage.setItem('nguoiDung', JSON.stringify(r.nguoiDung))
    setNguoiDung(r.nguoiDung)
    return r.nguoiDung
  }
  const dangXuat = () => {
    token.clear()
    localStorage.removeItem('nguoiDung')
    setNguoiDung(null)
  }
  return <AuthCtx.Provider value={{ nguoiDung, dangNhap, dangXuat }}>{children}</AuthCtx.Provider>
}

export const useAuth = () => useContext(AuthCtx)
