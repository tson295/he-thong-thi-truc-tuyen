import { useEffect, useState } from 'react'
import { ApiError } from '../api'

export function useTai(fn, deps = []) {
  const [data, setData] = useState(null)
  const [loi, setLoi] = useState(null)
  const [dangTai, setDangTai] = useState(true)
  const tai = async () => {
    setDangTai(true)
    try {
      setData(await fn())
      setLoi(null)
    } catch (e) {
      setLoi(e)
    } finally {
      setDangTai(false)
    }
  }
  useEffect(() => {
    tai()
  }, deps) // eslint-disable-line react-hooks/exhaustive-deps
  return { data, loi, dangTai, tai, setData }
}

export function Loi({ loi }) {
  if (!loi) return null
  const chiTiet = loi instanceof ApiError && Array.isArray(loi.chiTiet) ? loi.chiTiet : null
  return (
    <div className="alert alert-loi">
      {loi.ma && <b>{loi.ma}: </b>}
      {loi.message}
      {chiTiet && (
        <ul>
          {chiTiet.map((c, i) => (
            <li key={i}>{typeof c === 'object' ? Object.entries(c).map(([k, v]) => `${k}: ${v}`).join(' · ') : String(c)}</li>
          ))}
        </ul>
      )}
    </div>
  )
}

export function ThongBao({ children, loai = 'ok' }) {
  return children ? <div className={`alert alert-${loai}`}>{children}</div> : null
}

export function Modal({ tieuDe, children, onDong, nut }) {
  return (
    <div className="modal-nen" onClick={onDong}>
      <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
        <h3>{tieuDe}</h3>
        <div className="modal-noi-dung">{children}</div>
        <div className="modal-nut">{nut}</div>
      </div>
    </div>
  )
}

export function Nhan({ children, mau = 'xam' }) {
  return <span className={`nhan nhan-${mau}`}>{children}</span>
}

export const MAU_TRANG_THAI = {
  DANG_LAM: 'xanh', TAM_NGAT: 'cam', DA_NOP: 'lam', DA_CHAM: 'lam', DA_CONG_BO: 'xanh-dam', VANG_THI: 'xam',
  DINH_CHI: 'do', DANG_PHUC_KHAO: 'cam', CHO_VAO_THI: 'xam', NHAP: 'xam', CHO_DUYET: 'cam', DA_DUYET: 'xanh',
}

export function useHanhDong() {
  const [loi, setLoi] = useState(null)
  const [tb, setTb] = useState(null)
  const [dang, setDang] = useState(false)
  const chay = async (fn, thanhCong) => {
    setDang(true)
    setLoi(null)
    setTb(null)
    try {
      const r = await fn()
      if (thanhCong) setTb(typeof thanhCong === 'function' ? thanhCong(r) : thanhCong)
      return r
    } catch (e) {
      setLoi(e)
    } finally {
      setDang(false)
    }
  }
  return { loi, tb, dang, chay, setLoi, setTb }
}
