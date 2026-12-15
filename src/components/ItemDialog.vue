<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import chevronLeft from '@/assets/icons/chevron-left.svg'
import chevronRight from '@/assets/icons/chevron-right.svg'
import { assetUrl, formatPrice, hasPrice, inStock, TYPE_LABEL } from '@/format'
import type { Item, Section } from '@/types'

const props = defineProps<{ item: Item | null; sections: Section[] }>()
const emit = defineEmits<{ close: [] }>()

const dialog = ref<HTMLDialogElement | null>(null)
const scroller = ref<HTMLElement | null>(null)
const index = ref(0)
const copied = ref(false)
// Последний открытый товар остаётся в разметке, пока диалог закрывается
const shown = ref<Item | null>(null)

watch(
  () => props.item,
  async (item) => {
    const el = dialog.value
    if (!el) return
    if (item) {
      shown.value = item
      index.value = 0
      copied.value = false
      if (!el.open) {
        el.showModal()
        document.documentElement.style.overflow = 'hidden'
      }
      await nextTick()
      scroller.value?.scrollTo({ top: 0 })
    } else if (el.open) {
      el.close()
    }
  },
  { flush: 'post' },
)

function onClosed() {
  document.documentElement.style.overflow = ''
  if (props.item) emit('close')
}

// У пряжи после фото мотков идут образцы цветов в наличии
const swatches = computed(() => (shown.value?.colors ?? []).filter((c) => c.img))
const gallery = computed(() => [...(shown.value?.gallery ?? []), ...swatches.value.map((c) => c.img!)])
const photoAlt = computed(() => {
  const t = shown.value?.title ?? ''
  const c = swatches.value[index.value - (shown.value?.gallery.length ?? 0)]
  return c ? `${t}, цвет ${c.code} ${c.name}` : `${t}, фото ${index.value + 1}`
})

const galleryEl = ref<HTMLElement | null>(null)
function showColor(code: string) {
  const i = swatches.value.findIndex((c) => c.code === code)
  if (i < 0) return
  index.value = (shown.value?.gallery.length ?? 0) + i
  // На телефоне галерея выше списка цветов — прокручиваем к ней
  const box = galleryEl.value?.getBoundingClientRect()
  if (box && box.top < 0) galleryEl.value?.scrollIntoView({ behavior: 'smooth' })
}
// Лента миниатюр: только у книг и других товаров. У пряжи её нет —
// фото мотков 1–3, а цвета показаны отдельной сеткой
const strip = ref<HTMLElement | null>(null)
const photos = computed(() => (shown.value?.type === 'yarn' ? [] : (shown.value?.gallery ?? [])))
watch(index, async () => {
  await nextTick()
  const box = strip.value
  const el = box?.querySelector<HTMLElement>('[aria-current="true"]')
  if (!box || !el) return
  // Двигаем только ленту, а не весь диалог
  box.scrollTo({ left: el.offsetLeft - (box.clientWidth - el.offsetWidth) / 2, behavior: 'smooth' })
})

const activeOut = computed(() => {
  const c = swatches.value[index.value - (shown.value?.gallery.length ?? 0)]
  return !!c && !c.left
})

const activeColor = computed(() => swatches.value[index.value - (shown.value?.gallery.length ?? 0)]?.code ?? null)
const photo = computed(() => gallery.value[index.value] ?? null)
const next = computed(() => gallery.value[(index.value + 1) % gallery.value.length] ?? null)

function step(d: number) {
  const n = gallery.value.length
  if (n > 1) index.value = (index.value + d + n) % n
}

function onKey(e: KeyboardEvent) {
  if ((e.target as HTMLElement).closest('a, button')) return
  if (e.key === 'ArrowRight') step(1)
  else if (e.key === 'ArrowLeft') step(-1)
}

let touchX: number | null = null
function onTouchStart(e: TouchEvent) { touchX = e.touches[0]?.clientX ?? null }
function onTouchEnd(e: TouchEvent) {
  if (touchX === null) return
  const dx = (e.changedTouches[0]?.clientX ?? touchX) - touchX
  if (Math.abs(dx) > 40) step(dx < 0 ? 1 : -1)
  touchX = null
}

function onBackdrop(e: MouseEvent) {
  if (e.target === dialog.value) emit('close')
}

const categoryName = computed(() => {
  const it = shown.value
  if (!it) return ''
  if (it.type === 'yarn') return 'Filati Mafil, Италия'
  const sec = props.sections.find((s) => s.slug === it.section)
  return sec?.categories.find((c) => c.slug === it.category)?.name ?? sec?.name ?? ''
})

const paragraphs = computed(() => (shown.value?.description ?? '').split(/\n{2,}/).map((p) => p.trim()).filter(Boolean))

const note = computed(() => {
  switch (shown.value?.status) {
    case 'example': return 'Пример работы мастерской. Похожую модель можно заказать — напишите нам.'
    case 'soldout': return shown.value.type === 'yarn'
      ? 'Сейчас все цвета закончились. Напишите нам, чтобы узнать о поступлении.'
      : 'Сейчас распродано. Напишите нам, чтобы узнать о новом тираже.'
    case 'free': return 'Бесплатно.'
    default: return null
  }
})

async function copyLink() {
  const url = location.href
  try {
    if (navigator.share && matchMedia('(pointer: coarse)').matches) {
      await navigator.share({ title: shown.value?.title, url })
      return
    }
    await navigator.clipboard.writeText(url)
    copied.value = true
    setTimeout(() => { copied.value = false }, 2000)
  } catch { /* пользователь отменил «Поделиться» */ }
}
</script>

<template>
  <dialog
    ref="dialog"
    class="dialog"
    aria-labelledby="dialog-title"
    @close="onClosed"
    @cancel.prevent="emit('close')"
    @click="onBackdrop"
    @keydown="onKey"
  >
    <div v-if="shown" ref="scroller" class="dialog__inner">
      <button class="dialog__close btn-reset" type="button" aria-label="Закрыть" @click="emit('close')">×</button>

      <div class="dialog__grid">
        <div ref="galleryEl" class="gallery" @touchstart.passive="onTouchStart" @touchend="onTouchEnd">
          <div class="gallery__frame">
            <span v-if="activeOut" class="gallery__badge">Нет в наличии</span>
            <img
              v-if="photo"
              :key="photo.src"
              class="gallery__img"
              :src="assetUrl(photo.src)"
              :width="photo.w"
              :height="photo.h"
              :alt="photoAlt"
            />
            <!-- Подгружаем следующее фото заранее -->
            <link v-if="next && gallery.length > 1" rel="prefetch" :href="assetUrl(next.src)" as="image" />
          </div>
          <ul v-if="photos.length > 1" ref="strip" class="gallery__strip list-reset" aria-label="Все фото">
            <li v-for="(p, i) in photos" :key="p.src">
              <button
                type="button"
                class="gallery__thumb btn-reset"
                :aria-current="index === i ? 'true' : undefined"
                :aria-label="`Фото ${i + 1}`"
                @click="index = i"
              >
                <img :src="assetUrl(p.s ?? p.src)" width="72" height="72" loading="lazy" decoding="async" alt="" />
              </button>
            </li>
          </ul>
          <div v-if="gallery.length > 1" class="gallery__nav">
            <button class="gallery__btn btn-reset" type="button" aria-label="Предыдущее фото" @click="step(-1)">
              <img :src="chevronLeft" alt="" width="12" height="22" />
            </button>
            <span class="gallery__count" aria-live="polite">{{ index + 1 }} / {{ gallery.length }}</span>
            <button class="gallery__btn btn-reset" type="button" aria-label="Следующее фото" @click="step(1)">
              <img :src="chevronRight" alt="" width="12" height="22" />
            </button>
          </div>
        </div>

        <div class="info">
          <p class="info__subtitle">{{ TYPE_LABEL[shown.type] }}<template v-if="categoryName"> · {{ categoryName }}</template></p>
          <h2 id="dialog-title" class="info__title">{{ shown.title }}</h2>
          <p v-if="hasPrice(shown)" class="info__price">{{ formatPrice(shown) }}</p>
          <p v-if="note" class="info__note">{{ note }}</p>

          <div class="info__actions">
            <button class="btn btn--stroke" type="button" @click="copyLink">
              {{ copied ? 'Ссылка скопирована' : 'Поделиться' }}
            </button>
          </div>

          <section v-if="shown.colors?.length" class="colors" aria-labelledby="colors-title">
            <h3 id="colors-title" class="colors__title">
              Цвета <span class="colors__n">в наличии {{ inStock(shown) }} из {{ shown.colors.length }}</span>
            </h3>
            <ul class="colors__list list-reset">
              <li v-for="c in shown.colors" :key="c.code">
                <component
                  :is="c.thumb ? 'button' : 'div'"
                  :type="c.thumb ? 'button' : undefined"
                  class="colors__item"
                  :class="{ 'btn-reset': c.thumb, colors__item_active: activeColor === c.code, colors__item_out: !c.left }"
                  :aria-pressed="c.thumb ? activeColor === c.code : undefined"
                  @click="c.thumb && showColor(c.code)"
                >
                  <span class="colors__pic">
                    <img v-if="c.thumb" :src="assetUrl(c.thumb.src)" :width="c.thumb.w" :height="c.thumb.h" loading="lazy" decoding="async" alt="" />
                    <span v-else class="colors__swatch" aria-hidden="true">нет фото</span>
                    <span v-if="!c.left" class="colors__out">нет в наличии</span>
                  </span>
                  <span class="colors__row">
                    <span class="colors__code">{{ c.code }}</span>
                    <span v-if="c.left" class="colors__left">{{ c.left }} шт.</span>
                  </span>
                  <span class="colors__name">{{ c.name }}</span>
                </component>
              </li>
            </ul>
          </section>

          <div v-if="paragraphs.length" class="info__text">
            <p v-for="(p, i) in paragraphs" :key="i">{{ p }}</p>
          </div>

          <ul v-if="shown.videos.length" class="info__videos list-reset">
            <li v-for="(v, i) in shown.videos" :key="v">
              <a :href="`https://www.youtube.com/watch?v=${v}`" target="_blank" rel="noopener">
                ▶ Видео{{ shown.videos.length > 1 ? ` ${i + 1}` : '' }} на YouTube
              </a>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </dialog>
</template>

<style lang="scss" scoped>
.dialog {
  width: min(1140px, calc(100% - 40px));
  max-width: none;
  max-height: calc(100dvh - 40px);
  padding: 0;
  border: none;
  color: var(--color-light);
  background-color: var(--color-steel-gray);
  box-shadow: 0 30px 80px rgba(0, 0, 0, 0.5);
  overflow: hidden;

  &::backdrop { background: rgba(27, 25, 35, 0.85); }
  &:focus-visible { outline: none; }

  &[open] { animation: dialog-in 0.25s ease-out; }

  @include mobile {
    width: 100%;
    height: 100%;
    max-height: none;
    margin: 0;
  }

  &__inner {
    position: relative;
    max-height: calc(100dvh - 40px);
    overflow-y: auto;
    overscroll-behavior: contain;
    @include mobile { max-height: 100dvh; height: 100%; }
  }

  &__close {
    position: sticky;
    top: 12px;
    float: right;
    z-index: 2;
    width: 44px;
    height: 44px;
    margin: 12px 12px -56px 0;
    font-size: 32px;
    line-height: 1;
    background: var(--color-bastille);
    border-radius: 50%;
    transition: background-color 0.3s;
    @include hover { background-color: var(--color-primary); }
  }

  &__grid {
    display: grid;
    grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr);
    gap: 40px;
    padding: 40px;
    @include tablet { grid-template-columns: minmax(0, 1fr); gap: 24px; padding: 0 0 30px; }
  }
}

@keyframes dialog-in {
  from { opacity: 0; transform: translateY(16px); }
}

.gallery {
  align-self: start;
  position: sticky;
  top: 0;
  @include tablet { position: static; }

  &__frame {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    aspect-ratio: 4 / 5;
    background-color: var(--color-bastille);
    border-radius: var(--radius);
    overflow: hidden;
    @include tablet { border-radius: 0; aspect-ratio: auto; height: min(62dvh, 115vw); }
  }

  &__img { width: 100%; height: 100%; object-fit: contain; }

  &__strip {
    display: flex;
    gap: 8px;
    margin-top: 12px;
    padding: 3px;
    overflow-x: auto;
    scrollbar-width: none;
    &::-webkit-scrollbar { display: none; }
    @include tablet { padding: 3px 20px; scroll-padding-inline: 20px; }
  }

  &__thumb {
    display: block;
    flex-shrink: 0;
    width: 72px;
    height: 72px;
    border-radius: 10px;
    overflow: hidden;
    opacity: 0.55;
    outline: 2px solid transparent;
    outline-offset: 2px;
    transition: opacity 0.2s, outline-color 0.2s;

    img { width: 100%; height: 100%; object-fit: cover; }

    @include hover { opacity: 0.85; }
    &[aria-current='true'] { opacity: 1; outline-color: var(--color-primary); }
    &:focus-visible { opacity: 1; outline-color: var(--color-light); }

    @include mobile { width: 60px; height: 60px; }
  }

  &__badge {
    position: absolute;
    top: 14px;
    left: 14px;
    z-index: 1;
    padding: 5px 12px;
    font-size: 13px;
    font-weight: 600;
    background-color: var(--color-storm);
    border-radius: 4px;
  }

  &__nav {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 24px;
    margin-top: 14px;
  }

  &__btn {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    border-radius: 50%;
    background-color: var(--color-martinique);
    transition: background-color 0.3s;
    @include hover { background-color: var(--color-smoky); }
  }

  &__count { min-width: 56px; text-align: center; font-size: 16px; color: var(--color-muted); }
}

.info {
  @include tablet { padding: 0 20px; }

  &__subtitle { margin: 0 0 10px; font-weight: 300; font-size: 14px; color: var(--color-muted); }

  &__title {
    margin: 0 50px 20px 0;
    font-family: 'Lenora', serif;
    font-weight: 500;
    font-size: 44px;
    line-height: 1.2;
    overflow-wrap: anywhere;
    @include tablet { margin-right: 0; font-size: 32px; }
    @include mobile { font-size: 26px; }
  }

  &__price { margin: 0 0 20px; font-size: 32px; font-weight: 500; color: var(--color-primary); }

  &__note {
    margin: 0 0 24px;
    padding-left: 16px;
    border-left: 2px solid var(--color-primary);
    font-size: 16px;
    line-height: 1.5;
  }

  &__actions {
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    margin-bottom: 16px;
    .btn { flex: 1 1 200px; }
  }

  &__ask {
    display: inline-block;
    margin-bottom: 30px;
    font-size: 16px;
    color: var(--color-muted);
    text-decoration: underline;
    text-underline-offset: 3px;
    @include hover { color: var(--color-primary); }
  }

  &__text {
    padding-top: 24px;
    border-top: 1px solid var(--color-martinique);
    font-size: 17px;
    line-height: 1.6;
    white-space: pre-line;
    overflow-wrap: anywhere;
    p { margin: 0 0 14px; }
    @include mobile { font-size: 15px; }
  }

  &__videos {
    display: grid;
    gap: 10px;
    margin-top: 16px;
    a { color: var(--color-primary); @include hover { text-decoration: underline; } }
  }
}

.colors {
  padding-top: 24px;
  border-top: 1px solid var(--color-martinique);

  &__title { margin: 0 0 16px; font-weight: 600; font-size: 20px; }
  &__n { margin-left: 6px; font-weight: 400; font-size: 15px; color: var(--color-muted); }

  &__list {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(96px, 1fr));
    gap: 14px 10px;
    @include mobile { grid-template-columns: repeat(auto-fill, minmax(84px, 1fr)); }
  }

  &__item {
    display: flex;
    flex-direction: column;
    width: 100%;
    text-align: left;

    @include hover { .colors__pic { outline-color: var(--color-smoky); } }
    &_active .colors__pic { outline-color: var(--color-primary); }
    &:focus-visible { outline: none; .colors__pic { outline-color: var(--color-light); } }
  }

  &__pic {
    position: relative;
    display: block;
    width: 100%;
    aspect-ratio: 1;
    margin-bottom: 6px;
    border-radius: 10px;
    overflow: hidden;
    outline: 2px solid transparent;
    outline-offset: 2px;
    transition: outline-color 0.2s;

    img, .colors__swatch { width: 100%; height: 100%; object-fit: cover; }
  }

  // Закончившийся цвет: серая пелена и подпись, но фото можно открыть
  &__out {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 6px;
    font-size: 12px;
    font-weight: 600;
    line-height: 1.2;
    text-align: center;
    color: #fff;
    background-color: rgba(47, 42, 66, 0.72);
  }

  &__item_out &__code,
  &__item_out &__name { color: var(--color-storm); }

  &__row { display: flex; justify-content: space-between; align-items: baseline; gap: 6px; }
  &__left { font-size: 13px; color: var(--color-muted); white-space: nowrap; }

  &__swatch {
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 12px;
    color: var(--color-storm);
    background-color: var(--color-martinique);
  }

  &__code { font-weight: 600; font-size: 14px; }
  &__name { font-size: 13px; line-height: 1.3; color: var(--color-muted); overflow-wrap: anywhere; }
}
</style>
