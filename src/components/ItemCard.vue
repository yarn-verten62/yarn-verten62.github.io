<script setup lang="ts">
import { computed } from 'vue'
import { assetUrl, colorsLabel, formatPrice, hasPrice, inStock, TYPE_LABEL } from '@/format'
import type { Item } from '@/types'

const props = defineProps<{ item: Item; eager?: boolean }>()
defineEmits<{ open: [] }>()

const badge = computed(() => {
  switch (props.item.status) {
    case 'free': return 'Бесплатно'
    case 'soldout': return 'Распродано'
    case 'example': return 'Пример работы'
    default: return props.item.category === 'master-klassy-na-angliyskom-yazyke-english' ? 'English' : null
  }
})
</script>

<template>
  <a :href="`#/item/${item.id}`" class="card" @click.prevent="$emit('open')">
    <div class="card__wrapper">
      <img
        v-if="item.thumb"
        :src="assetUrl(item.thumb.src)"
        :width="item.thumb.w"
        :height="item.thumb.h"
        :loading="eager ? 'eager' : 'lazy'"
        :fetchpriority="eager ? 'high' : undefined"
        decoding="async"
        alt=""
      />
      <span v-if="badge" class="card__badge" :class="`card__badge_${item.status}`">{{ badge }}</span>
    </div>
    <h3 class="card__title">{{ item.title }}</h3>
    <div class="card__footer">
      <span class="card__desc">{{ item.colors ? `${TYPE_LABEL.yarn} · в наличии ${colorsLabel(inStock(item))}` : TYPE_LABEL[item.type] }}</span>
      <span v-if="hasPrice(item)" class="card__price">{{ formatPrice(item) }}</span>
    </div>
  </a>
</template>

<style lang="scss" scoped>
// Карточка по образцу .book из макета (asiaverten/src/scss/components/_book.scss)
.card {
  display: flex;
  flex-direction: column;
  height: 100%;

  &__wrapper {
    position: relative;
    aspect-ratio: 4 / 5;
    margin-bottom: 18px;
    border-radius: var(--radius);
    background-color: var(--color-martinique);
    overflow: hidden;

    &::after {
      content: '';
      position: absolute;
      inset: 0;
      background-image: linear-gradient(180deg, rgba(47, 42, 66, 0) 0%, rgba(47, 42, 66, 0.3) 100%);
      transition: background-color 0.3s ease-in-out;
    }

    img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      transition: transform 0.5s ease-in-out;
    }

    @include mobile { margin-bottom: 10px; border-radius: 16px; }
  }

  @include hover {
    .card__wrapper img { transform: scale(1.04); }
    .card__title { color: var(--color-primary); }
  }

  &__badge {
    position: absolute;
    top: 14px;
    left: 14px;
    z-index: 1;
    padding: 5px 12px;
    font-size: 13px;
    font-weight: 600;
    background-color: var(--color-bastille);
    border-radius: 4px;

    &_free { background-color: var(--color-primary); }
    &_soldout { background-color: var(--color-storm); }

    @include mobile { top: 8px; left: 8px; padding: 4px 8px; font-size: 11px; }
  }

  &__title {
    margin: 0 0 10px;
    font-weight: 500;
    font-size: 22px;
    line-height: 1.25;
    transition: color 0.3s ease-in-out;
    overflow-wrap: anywhere;

    @include mobile { font-size: 15px; margin-bottom: 6px; }
  }

  &__footer {
    margin-top: auto;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 10px;
  }

  &__desc {
    font-size: 16px;
    color: var(--color-muted);
    @include mobile { font-size: 12px; }
  }

  &__price {
    flex-shrink: 0;
    font-size: 22px;
    font-weight: 500;
    @include mobile { font-size: 15px; }
  }
}
</style>
