import type { Item } from './types'

/**
 * Ручные цены из public/prices.csv (таблица для Excel/Numbers, разделитель «;»).
 * Колонка «Моя цена»:
 *   пусто        — цена с сайта
 *   65 или 65,50 — эта цена (0 — «Бесплатно»)
 *   -            — цену не показывать
 *   любой текст  — показать как есть, например «по запросу»
 * Колонка «Валюта»: EUR, RUB, USD (или €, ₽, $, евро, руб). Пусто — валюта с сайта, иначе EUR.
 */

const CURRENCY: Record<string, string> = {
  eur: 'EUR', '€': 'EUR', 'евро': 'EUR', euro: 'EUR',
  rub: 'RUB', '₽': 'RUB', 'руб': 'RUB', 'руб.': 'RUB', 'р': 'RUB', 'р.': 'RUB', 'рубли': 'RUB', 'рублей': 'RUB',
  usd: 'USD', '$': 'USD', 'долл': 'USD', 'доллары': 'USD',
}

function decode(buf: ArrayBuffer): string {
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(buf).replace(/^﻿/, '')
  } catch {
    // Excel на Windows иногда сохраняет CSV в cp1251
    return new TextDecoder('windows-1251').decode(buf)
  }
}

export function parseCsv(text: string): string[][] {
  const firstLine = text.slice(0, text.indexOf('\n') >>> 0)
  const d = (firstLine.match(/;/g)?.length ?? 0) >= (firstLine.match(/,/g)?.length ?? 0) ? ';' : ','
  const rows: string[][] = []
  let row: string[] = []
  let cell = ''
  let quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++ }
      else if (c === '"') quoted = false
      else cell += c
    } else if (c === '"') quoted = true
    else if (c === d) { row.push(cell); cell = '' }
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++
      row.push(cell); rows.push(row); row = []; cell = ''
    } else cell += c
  }
  if (cell || row.length) { row.push(cell); rows.push(row) }
  return rows
}

export interface PriceEdit {
  value: string
  currency: string
}

export async function loadPriceEdits(url: string): Promise<Map<string, PriceEdit>> {
  const edits = new Map<string, PriceEdit>()
  try {
    // no-cache: после замены файла на хостинге новые цены видны сразу
    const r = await fetch(url, { cache: 'no-cache' })
    if (!r.ok) return edits
    const rows = parseCsv(decode(await r.arrayBuffer()))
    const head = (rows.shift() ?? []).map((h) => h.trim().toLowerCase())
    const col = (name: string) => head.indexOf(name)
    const iId = col('id')
    const iVal = col('моя цена')
    const iCur = col('валюта')
    if (iId < 0 || iVal < 0) return edits
    for (const r of rows) {
      const id = r[iId]?.trim()
      const value = r[iVal]?.trim() ?? ''
      const currency = (iCur >= 0 ? r[iCur]?.trim() : '') ?? ''
      if (id && (value || currency)) edits.set(id, { value, currency })
    }
  } catch {
    /* без таблицы показываем цены с сайта */
  }
  return edits
}

export function applyPriceEdits(items: Item[], edits: Map<string, PriceEdit>): Item[] {
  if (!edits.size) return items
  return items.map((item) => {
    const e = edits.get(item.id)
    if (!e) return item
    const cur = CURRENCY[e.currency.toLowerCase()] ?? (e.currency ? e.currency.toUpperCase() : null)
    const v = e.value

    if (!v) {
      // Поменяли только валюту
      return item.price && cur ? { ...item, price: { ...item.price, currency: cur } } : item
    }
    if (v === '-' || v === '—' || v.toLowerCase() === 'скрыть') {
      return { ...item, price: null, priceNote: null, status: item.status === 'example' ? 'example' : 'sale', hidePrice: true }
    }
    const num = Number(v.replace(/\s/g, '').replace(',', '.'))
    if (Number.isFinite(num)) {
      const status = num === 0 ? 'free' : item.status === 'soldout' ? 'soldout' : 'sale'
      return { ...item, price: { amount: num, currency: cur ?? item.price?.currency ?? 'EUR' }, priceNote: null, status }
    }
    return { ...item, priceNote: v, status: item.status === 'example' ? 'sale' : item.status }
  })
}
