import { shallowRef, ref } from 'vue'
import type { Catalog } from '@/types'
import { applyPriceEdits, loadPriceEdits } from '@/prices'
import { YARN_SECTION, loadYarn } from '@/yarn'

const catalog = shallowRef<Catalog | null>(null)
const error = ref<string | null>(null)
let pending: Promise<void> | null = null

export function useCatalog() {
  if (!pending) {
    const base = import.meta.env.BASE_URL
    const edits = loadPriceEdits(`${base}prices.csv`)
    // Пряжа не должна ломать каталог: если не загрузилась, её просто нет
    const yarn = loadYarn(base).catch((e: unknown) => {
      console.warn('Пряжа не загрузилась', e)
      return []
    })
    pending = fetch(`${base}catalog.json`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json() as Promise<Catalog>
      })
      .then(async (data) => {
        catalog.value = {
          ...data,
          sections: [...data.sections, YARN_SECTION],
          items: [...applyPriceEdits(data.items, await edits), ...(await yarn)],
        }
      })
      .catch((e: unknown) => {
        error.value = e instanceof Error ? e.message : String(e)
        pending = null
      })
  }
  return { catalog, error }
}
