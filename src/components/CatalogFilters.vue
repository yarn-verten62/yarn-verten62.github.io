<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from 'vue'
import searchIcon from '@/assets/icons/search_icon.svg'
import type { Section } from '@/types'
import { VISIBLE_SECTIONS, isSectionShown } from '@/config'

const props = defineProps<{
  sections: Section[]
  counts: Record<string, number>
  section: Section | null
  category: string | null
  query: string
}>()
const emit = defineEmits<{
  section: [slug: string | null]
  category: [slug: string | null]
  query: [q: string]
}>()

const text = ref(props.query)
watch(() => props.query, (q) => { if (q !== text.value.trim()) text.value = q })

let timer: ReturnType<typeof setTimeout> | undefined
function onInput() {
  clearTimeout(timer)
  timer = setTimeout(() => emit('query', text.value.trim()), 250)
}
function clear() {
  text.value = ''
  emit('query', '')
}

// На узком экране вкладки прокручиваются — показываем выбранную
const tabs = ref<HTMLElement | null>(null)
async function revealActive() {
  await nextTick()
  const box = tabs.value
  const btn = box?.querySelector<HTMLElement>('.tabs__btn_active')
  if (!box || !btn || box.scrollWidth <= box.clientWidth) return
  box.scrollTo({ left: btn.offsetLeft - (box.clientWidth - btn.offsetWidth) / 2, behavior: 'smooth' })
}
watch(() => [props.section?.slug, props.query], revealActive)
onMounted(revealActive)

const total = () => Object.entries(props.counts).reduce((n, [k, v]) => (k.startsWith('cat:') ? n : n + v), 0)
</script>

<template>
  <div class="filters">
    <div class="container filters__container">
      <div ref="tabs" class="filters__tabs" role="group" aria-label="Разделы">
        <button
          type="button"
          class="tabs__btn btn-reset"
          :class="{ tabs__btn_active: !section && !query, 'is-hidden': VISIBLE_SECTIONS.length === 1 }"
          :aria-pressed="!section && !query"
          @click="emit('section', null)"
        >
          Всё <span class="filters__n">{{ total() }}</span>
        </button>
        <button
          v-for="s in sections"
          :key="s.slug"
          type="button"
          class="tabs__btn btn-reset"
          :class="{ tabs__btn_active: section?.slug === s.slug && !query, 'is-hidden': !isSectionShown(s.slug) }"
          :aria-pressed="section?.slug === s.slug && !query"
          @click="emit('section', s.slug)"
        >
          {{ s.name }} <span class="filters__n">{{ counts[s.slug] ?? 0 }}</span>
        </button>
      </div>

      <form class="search" role="search" @submit.prevent="emit('query', text.trim())">
        <label class="visually-hidden" for="search">Поиск по каталогу</label>
        <input
          id="search"
          v-model="text"
          class="search__input"
          type="search"
          placeholder="Поиск по названию и описанию"
          autocomplete="off"
          enterkeyhint="search"
          @input="onInput"
        />
        <button v-if="text" class="search__clear btn-reset" type="button" aria-label="Очистить поиск" @click="clear">×</button>
        <img class="search__icon" :src="searchIcon" alt="" width="20" height="20" />
      </form>
    </div>

    <div v-if="section && section.categories.length && !query" class="container">
      <div class="filters__cats" role="group" :aria-label="`Категории раздела ${section.name}`">
        <button
          type="button"
          class="filters__cat btn-reset"
          :class="{ filters__cat_active: !category }"
          :aria-pressed="!category"
          @click="emit('category', null)"
        >Все</button>
        <button
          v-for="c in section.categories"
          :key="c.slug"
          type="button"
          class="filters__cat btn-reset"
          :class="{ filters__cat_active: category === c.slug }"
          :aria-pressed="category === c.slug"
          @click="emit('category', c.slug)"
        >
          {{ c.name }} <span class="filters__n">{{ counts[`cat:${c.slug}`] ?? 0 }}</span>
        </button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" scoped>
.filters {
  &__container {
    display: flex;
    flex-direction: column-reverse;
    align-items: stretch;
    gap: 24px;
    @include mobile { gap: 16px; }
  }

  &__tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    @include tablet {
      flex-wrap: nowrap;
      overflow-x: auto;
      scrollbar-width: none;
      margin: 0 -20px;
      padding: 0 20px;
      &::-webkit-scrollbar { display: none; }
    }
    @include mobile { gap: 8px; margin: 0 -14px; padding: 0 14px; }
  }

  &__n { margin-left: 4px; font-size: 0.75em; color: var(--color-muted); }

  &__cats {
    display: flex;
    flex-wrap: wrap;
    gap: 10px 26px;
    margin-top: 24px;
    @include mobile { flex-wrap: nowrap; overflow-x: auto; gap: 18px; scrollbar-width: none; margin-top: 16px; }
  }

  &__cat {
    padding: 4px 0;
    font-size: 16px;
    white-space: nowrap;
    color: var(--color-muted);
    border-bottom: 1px solid transparent;
    transition: color 0.3s, border-color 0.3s;
    @include hover { color: var(--color-light); }
    &_active { color: var(--color-light); border-bottom-color: var(--color-primary); }
    @include mobile { font-size: 14px; }
  }
}

.search {
  position: relative;
  width: 100%;
  max-width: 440px;
  display: flex;
  align-items: center;
  @include mobile { max-width: none; }

  &__input {
    width: 100%;
    padding: 10px 40px 10px 40px;
    font-size: 16px;
    background: transparent;
    border: none;
    border-bottom: 1px solid var(--color-light);
    border-radius: 0;
    appearance: none;
    &::placeholder { color: var(--color-storm); }
    &::-webkit-search-cancel-button { display: none; }
    &:focus-visible { outline: none; border-bottom-color: var(--color-primary); }
  }

  &__icon { position: absolute; left: 6px; pointer-events: none; }

  &__clear {
    position: absolute;
    right: 4px;
    width: 30px;
    height: 30px;
    font-size: 24px;
    line-height: 1;
    color: var(--color-muted);
  }
}
</style>
