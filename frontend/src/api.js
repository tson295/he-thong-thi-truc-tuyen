// Client REST: mọi lời gọi qua /api, kèm JWT. Lỗi nghiệp vụ trả {ma, thongDiep, chiTiet}.
export class ApiError extends Error {
  constructor(status, body) {
    super(body?.thongDiep || `Lỗi ${status}`)
    this.status = status
    this.ma = body?.ma
    this.chiTiet = body?.chiTiet
  }
}

export const token = {
  get: () => localStorage.getItem('token'),
  set: (t) => localStorage.setItem('token', t),
  clear: () => localStorage.removeItem('token'),
}

export async function api(path, { method = 'GET', body, headers = {}, raw = false } = {}) {
  const h = { ...headers }
  const t = token.get()
  if (t) h.Authorization = `Bearer ${t}`
  let payload = body
  if (body !== undefined && !(body instanceof FormData)) {
    h['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }
  const res = await fetch(`/api${path}`, { method, headers: h, body: payload })
  if (res.status === 401 && path !== '/auth/login') {
    token.clear()
    window.dispatchEvent(new Event('het-phien'))
  }
  if (raw) return res
  const text = await res.text()
  const data = text ? JSON.parse(text) : null
  if (!res.ok) throw new ApiError(res.status, data)
  return data
}

// Mỗi tab trình duyệt là một "thiết bị" (QT05: 1 phiên hoạt động / SV / ca)
export function sessionId() {
  let id = sessionStorage.getItem('sid')
  if (!id) {
    id = crypto.randomUUID()
    sessionStorage.setItem('sid', id)
  }
  return id
}

export const fmt = {
  gio: (d) => (d ? new Date(d).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }) : ''),
  ngayGio: (d) =>
    d ? new Date(d).toLocaleString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '',
  diem: (x) => (x === null || x === undefined ? '–' : Number(x).toLocaleString('vi-VN', { maximumFractionDigits: 2 })),
}

export const TRANG_THAI_BAI = {
  CHO_VAO_THI: 'Chờ vào thi', DANG_LAM: 'Đang làm', TAM_NGAT: 'Tạm ngắt', DA_NOP: 'Đã nộp', DA_CHAM: 'Đã chấm',
  DA_CONG_BO: 'Đã công bố', VANG_THI: 'Vắng thi', DINH_CHI: 'Đình chỉ', DANG_PHUC_KHAO: 'Đang phúc khảo',
}
export const TRANG_THAI_DE = { NHAP: 'Nháp', CHO_DUYET: 'Chờ duyệt', DA_DUYET: 'Đã duyệt' }
export const DO_KHO = { DE: 'Dễ', TB: 'Trung bình', KHO: 'Khó' }
export const VAI_TRO = { student: 'Sinh viên', lecturer: 'Giảng viên', proctor: 'Giám thị', officer: 'Cán bộ khảo thí', admin: 'Quản trị viên' }
