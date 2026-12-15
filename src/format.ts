import type { Item } from './types'

const money = new Map<string, Intl.NumberFormat>()

export function hasPrice(item: Item): boolean {
  if (item.hidePrice) return false
  if (item.priceNote) return true
  return item.status === 'free' || (item.status !== 'example' && !!item.price)
}

export function formatPrice(item: Item): string {
  if (item.priceNote) return item.priceNote
  if (item.status === 'free') return 'Бесплатно'
  if (item.status === 'example' || !item.price) return 'Пример работы'
  const { amount, currency } = item.price
  let f = money.get(currency)
  if (!f) {
    f = new Intl.NumberFormat('ru-RU', {
      style: 'currency',
      currency,
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
    })
    money.set(currency, f)
  }
  return f.format(amount)
}

export const TYPE_LABEL: Record<Item['type'], string> = {
  product: 'Модель',
  lesson: 'Мастер-класс',
  book: 'Печатная книга',
  ebook: 'Электронная книга',
  onlinelesson: 'Онлайн-курс',
  yarn: 'Пряжа',
}

export function excerpt(text: string, max = 140): string {
  const flat = text.replace(/\s+/g, ' ').trim()
  if (flat.length <= max) return flat
  return flat.slice(0, flat.lastIndexOf(' ', max)).replace(/[,.;:!—–-]+$/, '') + '…'
}

export function colorsLabel(n: number): string {
  const m10 = n % 10, m100 = n % 100
  const word = m10 === 1 && m100 !== 11 ? 'цвет' : m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14) ? 'цвета' : 'цветов'
  return `${n} ${word}`
}

/** Цвета пряжи в наличии */
export function inStock(item: Item): number {
  return item.colors?.filter((c) => (c.left ?? 0) > 0).length ?? 0
}

export function assetUrl(src: string): string {
  return `${import.meta.env.BASE_URL}${src}`
}
