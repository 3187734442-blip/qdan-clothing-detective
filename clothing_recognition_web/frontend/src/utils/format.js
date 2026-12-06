export const modeLabels = {
  resnet18: '基础 CNN',
  mobilenetv3_distill: '蒸馏模型',
  alexnet: 'AlexNet',
  resnet34: 'ResNet34',
  ensemble: '集成预测',
  teacher: '基础 CNN',
  student: '蒸馏模型',
}

export function modeLabel(mode) {
  return modeLabels[mode] || mode || '未知模式'
}

export function formatConfidence(value, digits = 1) {
  const number = Number(value)
  if (!Number.isFinite(number)) return '--'
  return `${(Math.max(0, Math.min(1, number)) * 100).toFixed(digits)}%`
}

export function formatDateTime(value) {
  if (!value) return '暂无记录'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '时间未知'
  return new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date)
}

export function formatFileSize(bytes) {
  const size = Number(bytes)
  if (!Number.isFinite(size) || size < 0) return ''
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / 1024 / 1024).toFixed(1)} MB`
}

export function confidenceLevel(value) {
  const score = Number(value)
  if (score >= 0.9) return 'high'
  if (score >= 0.7) return 'medium'
  return 'low'
}
