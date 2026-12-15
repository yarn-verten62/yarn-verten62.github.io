import { parseCsv } from '@/prices'
import type { Item, Picture, Section, YarnColor } from '@/types'

/** Раздел каталога для пряжи */
export const YARN_SECTION: Section = { slug: 'yarn', name: 'Пряжа', categories: [] }

interface YarnData {
  sheetId: string
  yarns: {
    id: string
    title: string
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

  // Название цвета по номеру — для цветов, у которых нет образца на странице пряжи
  const names = new Map(data.yarns.flatMap((y) => y.colors.map((c) => [c.code, c.name] as const)))

  return data.yarns.flatMap<Item>((y) => {
    const rows = stock.filter((s) => s.yarn === norm(y.title))
    const seen = new Set<string>()
    const colors: YarnColor[] = []
    for (const s of rows) {
      if (seen.has(s.code)) continue
      seen.add(s.code)
      const known = y.colors.find((c) => c.code === s.code)
      colors.push({
        ...(known ?? { code: s.code, name: names.get(s.code) ?? '', img: null, thumb: null }),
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
