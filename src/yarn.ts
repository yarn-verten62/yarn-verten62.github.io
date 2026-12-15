import { parseCsv } from '@/prices'
import type { Item, Picture, Section, YarnColor } from '@/types'

/** Раздел каталога для пряжи */
export const YARN_SECTION: Section = { slug: 'yarn', name: 'Пряжа', categories: [] }

interface YarnData {
  sheetId: string
  yarns: {
    id: string
    title: string
    /** Серия: у пряжи одной серии образцы цветов взаимозаменяемы */
    series: string
    source: string
    thumb: Picture | null
    gallery: Picture[]
    colors: YarnColor[]
  }[]
}

interface StockRow {
  yarn: string
  code: string
  left: number
  price: string
}

const norm = (s: string) => s.trim().toLowerCase().replace(/\s+/g, ' ')

function readStock(text: string): StockRow[] {
  const rows = parseCsv(text)
  const head = (rows.shift() ?? []).map(norm)
  const col = (name: string) => head.indexOf(name)
  const iName = col('наименование')
  const iCode = col('цвет')
  const iLeft = col('в наличии')
  const iPrice = col('цена')
  if (iName < 0 || iCode < 0 || iLeft < 0) throw new Error('в таблице нет нужных колонок')
  return rows
    .map((r) => ({
      yarn: norm(r[iName] ?? ''),
      code: (r[iCode] ?? '').trim(),
      left: Number((r[iLeft] ?? '').replace(/\s/g, '').replace(',', '.')) || 0,
      price: iPrice >= 0 ? (r[iPrice] ?? '').trim() : '',
    }))
    .filter((r) => r.yarn && r.code)
}

/** Остатки: сначала живая Google-таблица, если она не ответила — копия с последней синхронизации. */
async function loadStock(base: string, sheetId: string): Promise<StockRow[]> {
  try {
    const r = await fetch(`https://docs.google.com/spreadsheets/d/${sheetId}/export?format=csv`, {
      cache: 'no-store',
      signal: AbortSignal.timeout(8000),
    })
    if (!r.ok) throw new Error(`HTTP ${r.status}`)
    return readStock(await r.text())
  } catch {
    const r = await fetch(`${base}stock.csv`, { cache: 'no-cache' })
    if (!r.ok) throw new Error(`HTTP ${r.status}`)
    return readStock(await r.text())
  }
}

/** Пряжа из таблицы: все её цвета с остатком, включая закончившиеся. */
export async function loadYarn(base: string): Promise<Item[]> {
  const r = await fetch(`${base}yarn.json`)
  if (!r.ok) throw new Error(`HTTP ${r.status}`)
  const data = (await r.json()) as YarnData
  const stock = await loadStock(base, data.sheetId)

  // Нет образца у своей пряжи: берём у той же серии, затем у любой другой
  const borrow = (own: YarnData['yarns'][number], code: string) => {
    const others = data.yarns.filter((y) => y !== own)
    const order = [...others.filter((y) => y.series === own.series), ...others.filter((y) => y.series !== own.series)]
    for (const y of order) {
      const c = y.colors.find((x) => x.code === code && x.img)
      if (c) return c
    }
    return null
  }

  return data.yarns.flatMap<Item>((y) => {
    const rows = stock.filter((s) => s.yarn === norm(y.title))
    const seen = new Set<string>()
    const colors: YarnColor[] = []
    for (const s of rows) {
      if (seen.has(s.code)) continue
      seen.add(s.code)
      const own = y.colors.find((c) => c.code === s.code && c.img)
      const pic = own ?? borrow(y, s.code)
      colors.push({
        code: s.code,
        name: own?.name || pic?.name || y.colors.find((c) => c.code === s.code)?.name || '',
        img: pic?.img ?? null,
        thumb: pic?.thumb ?? null,
        left: Math.max(0, s.left),
      })
    }
    if (!colors.length) return []
    const price = rows.find((s) => s.price)?.price ?? null
    return [{
      id: y.id,
      type: 'yarn',
      section: YARN_SECTION.slug,
      category: null,
      title: y.title,
      price: null,
      priceNote: price,
      status: colors.some((c) => (c.left ?? 0) > 0) ? 'sale' : 'soldout',
      date: null,
      url: y.source,
      description: '',
      videos: [],
      thumb: y.thumb,
      gallery: y.gallery,
      colors,
    }]
  })
}
