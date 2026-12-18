<script setup lang="ts">
import { computed, watch } from 'vue'
import SiteHeader from './components/SiteHeader.vue'
import SiteFooter from './components/SiteFooter.vue'
import CatalogFilters from './components/CatalogFilters.vue'
import ItemGrid from './components/ItemGrid.vue'
import ItemDialog from './components/ItemDialog.vue'
import ContactsSection from './components/ContactsSection.vue'
import cover from './assets/brand/cover.webp'
import { useCatalog } from './composables/useCatalog'
import { useHashRoute } from './composables/useHashRoute'
import type { Item } from './types'
import { BRAND, HIDDEN_ITEMS, VISIBLE_SECTIONS, isSectionShown } from './config'

const { catalog, error } = useCatalog()
const { route, go } = useHashRoute()

const sections = computed(() => catalog.value?.sections ?? [])
const items = computed(() =>
  (catalog.value?.items ?? []).filter((i) => isSectionShown(i.section) && !HIDDEN_ITEMS.includes(i.id)),
)
// Если открыт один раздел, он же стартовая страница
const defaultSection = VISIBLE_SECTIONS.length === 1 ? VISIBLE_SECTIONS[0] : null

const openItem = computed<Item | null>(() =>
  route.value.item ? (items.value.find((i) => i.id === route.value.item) ?? null) : null,
)

// Пока открыта карточка, под ней остаётся раздел, из которого её открыли
let lastList = { section: null as string | null, category: null as string | null, q: '' }
const list = computed(() => {
  if (!route.value.item) {
    lastList = { section: route.value.section, category: route.value.category, q: route.value.q }
  } else if (!lastList.section && !lastList.q && openItem.value) {
    lastList = { section: openItem.value.section, category: null, q: '' }
  }
  return lastList
})

const currentSection = computed(() => {
  const slug = list.value.section && isSectionShown(list.value.section) ? list.value.section : defaultSection
  return sections.value.find((s) => s.slug === slug) ?? null
})

const norm = (s: string) => s.toLowerCase().replace(/ё/g, 'е')

const visible = computed<Item[]>(() => {
  const { q, category } = list.value
  if (q.trim()) {
    const words = norm(q).split(/\s+/).filter(Boolean)
    return items.value.filter((i) => {
      const colors = i.colors?.map((c) => `${c.code} ${c.name}`).join(' ') ?? ''
      const hay = norm(`${i.title} ${i.description} ${colors}`)
      return words.every((w) => hay.includes(w))
    })
  }
  if (!currentSection.value) return items.value
  return items.value.filter(
    (i) => i.section === currentSection.value!.slug && (!category || i.category === category),
  )
})

// Блоки по разделам, когда выбран «Весь каталог»
const groups = computed(() => {
  if (list.value.q.trim() || currentSection.value) return null
  return sections.value
    .filter((s) => isSectionShown(s.slug))
    .map((s) => ({ section: s, items: items.value.filter((i) => i.section === s.slug) }))
    .filter((g) => g.items.length)
})

const counts = computed(() => {
  const c: Record<string, number> = {}
  for (const i of items.value) {
    c[i.section] = (c[i.section] ?? 0) + 1
    if (i.category) c[`cat:${i.category}`] = (c[`cat:${i.category}`] ?? 0) + 1
  }
  return c
})

const heading = computed(() => {
  if (list.value.q.trim()) return `Поиск: «${list.value.q.trim()}»`
  if (!currentSection.value) return 'Весь каталог'
  const cat = currentSection.value.categories.find((c) => c.slug === list.value.category)
  return cat?.name ?? currentSection.value.name
})

function setSection(section: string | null) {
  go({ section, category: null, q: '' })
}
function setCategory(category: string | null) {
  go({ section: list.value.section, category, q: '' })
}
function setQuery(q: string) {
  go({ section: q ? null : list.value.section, category: q ? null : list.value.category, q }, { replace: true })
}
// Открыли карточку кликом в каталоге — закрытие вернёт назад по истории.
// Пришли сразу по ссылке на товар — закрытие покажет его раздел.
let openedHere = false
function open(item: Item) {
  openedHere = true
  go({ item: item.id })
}
function close() {
  if (openedHere) history.back()
  else go({ ...list.value }, { replace: true })
  openedHere = false
}
watch(() => route.value.item, (id) => { if (!id) openedHere = false })

function toContacts() {
  document.getElementById('contacts')?.scrollIntoView()
}

const title = computed(() => {
  const base = `Каталог · ${BRAND}`
  if (openItem.value) return `${openItem.value.title} · ${BRAND}`
  return heading.value === 'Весь каталог' ? base : `${heading.value} · ${BRAND}`
})
watch(title, (t) => { document.title = t }, { immediate: true })
</script>

<template>
  <div class="site-container">
    <SiteHeader :sections="sections" :active="currentSection?.slug ?? null" @select="setSection" />

    <main id="main" class="catalog">
      <section class="catalog__intro container" aria-labelledby="intro-title">
        <div class="catalog__intro-text">
          <h1 id="intro-title" class="section-title section-title_minus">Каталог</h1>
          <p class="section-text catalog__lead">
            Пряжа и книги Аси Вертен, которые сейчас есть в&nbsp;магазине.
            Чтобы заказать,
            <button class="btn-reset catalog__link" type="button" @click="toContacts">напишите нам</button>
            в&nbsp;любой удобный мессенджер.
          </p>
        </div>
        <img class="catalog__cover" :src="cover" :alt="`${BRAND}: клубки и катушки пряжи, крючки и ирландское кружево`" width="960" height="859" />
      </section>

      <CatalogFilters
        :sections="sections"
        :counts="counts"
        :section="currentSection"
        :category="list.category"
        :query="list.q"
        @section="setSection"
        @category="setCategory"
        @query="setQuery"
      />

      <div class="container catalog__body">
        <p v-if="error" class="catalog__state" role="alert">
          Не удалось загрузить каталог ({{ error }}). Обновите страницу.
        </p>
        <p v-else-if="!catalog" class="catalog__state" aria-live="polite">Загружаем каталог…</p>

        <template v-else-if="groups">
          <section v-for="g in groups" :key="g.section.slug" class="catalog__group" :aria-labelledby="`g-${g.section.slug}`">
            <div class="catalog__group-head">
              <h2 :id="`g-${g.section.slug}`" class="section-title section-title_minus catalog__group-title">
                {{ g.section.name }}
              </h2>
              <button class="btn btn--stroke catalog__more" type="button" @click="setSection(g.section.slug)">
                Только этот раздел
              </button>
            </div>
            <ItemGrid :items="g.items" @open="open" />
          </section>
        </template>

        <section v-else aria-labelledby="list-title">
          <h2 id="list-title" class="catalog__list-title">
            {{ heading }} <span class="catalog__count">{{ visible.length }}</span>
          </h2>
          <ItemGrid v-if="visible.length" :items="visible" @open="open" />
          <p v-else class="catalog__state">
            Ничего не нашлось. Попробуйте другое слово или
            <button class="btn-reset catalog__link" type="button" @click="setSection(null)">откройте весь каталог</button>.
          </p>
        </section>
      </div>
    </main>

    <ContactsSection />

    <SiteFooter :sections="sections" :updated-at="catalog?.updatedAt ?? null" @select="setSection" />

    <ItemDialog :item="openItem" :sections="sections" @close="close" />
  </div>
</template>

<style lang="scss" scoped>
.catalog {
  flex: 1;

  &__intro {
    padding-top: 60px;
    padding-bottom: 40px;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 460px);
    align-items: center;
    gap: 40px;
    @include tablet { grid-template-columns: minmax(0, 1fr) minmax(0, 320px); gap: 30px; }
    @include mobile { grid-template-columns: minmax(0, 1fr); padding-top: 28px; padding-bottom: 24px; gap: 20px; }
  }

  &__intro-text { display: grid; gap: 24px; @include mobile { gap: 16px; } }

  // Логотип магазина — фото на белом, поэтому показываем его белой карточкой
  &__cover {
    width: 100%;
    height: auto;
    border-radius: var(--radius);
    background-color: #fff;
    @include mobile { order: -1; max-width: 420px; border-radius: 16px; }
  }

  &__lead { max-width: 720px; }

  &__body { padding-bottom: 100px; @include mobile { padding-bottom: 50px; } }

  &__group { padding-top: 70px; @include mobile { padding-top: 40px; } }

  &__group-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    margin-bottom: 40px;
    @include mobile { margin-bottom: 20px; }
  }

  &__group-title { font-size: 48px; @include tablet { font-size: 32px; } @include mobile { font-size: 24px; } }

  &__more { flex-shrink: 0; padding: 10px 20px; font-size: 13px; @include mobile { display: none; } }

  &__list-title {
    margin: 50px 0 40px;
    font-family: 'Lenora', serif;
    font-weight: 500;
    font-size: 40px;
    line-height: 1.2;
    @include mobile { margin: 28px 0 20px; font-size: 24px; }
  }

  &__count {
    vertical-align: super;
    font-family: 'Raleway', sans-serif;
    font-size: 0.4em;
    color: var(--color-primary);
  }

  &__state { padding: 60px 0; font-size: 18px; color: var(--color-muted); }

  &__link { color: var(--color-primary); text-decoration: underline; }
}
</style>
