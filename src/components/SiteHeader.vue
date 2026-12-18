<script setup lang="ts">
import { ref } from 'vue'
import { BRAND, isSectionShown } from '@/config'
import type { Section } from '@/types'

defineProps<{ sections: Section[]; active: string | null }>()
const emit = defineEmits<{ select: [slug: string | null] }>()

const menuOpen = ref(false)

function pick(slug: string | null) {
  menuOpen.value = false
  emit('select', slug)
  document.getElementById('main')?.scrollIntoView()
}
</script>

<template>
  <header class="header">
    <a class="header__skip" href="#main">Перейти к каталогу</a>
    <div class="container header__container">
      <a href="#/" class="header__logo brand" :aria-label="`${BRAND}, на главную`" @click.prevent="pick(null)">{{ BRAND }}</a>

      <nav id="header-nav" class="nav" :class="{ nav_active: menuOpen }" aria-label="Разделы каталога">
        <ul class="nav__list list-reset">
          <li v-for="s in sections" :key="s.slug" :class="{ 'is-hidden': !isSectionShown(s.slug) }">
            <a
              :href="`#/${s.slug}`"
              class="nav__link"
              :aria-current="active === s.slug ? 'page' : undefined"
              @click.prevent="pick(s.slug)"
            >{{ s.name }}</a>
          </li>
        </ul>
      </nav>

      <button
        class="nav-burger btn-reset"
        :class="{ 'nav-burger_active': menuOpen }"
        type="button"
        :aria-expanded="menuOpen"
        aria-controls="header-nav"
        :aria-label="menuOpen ? 'Закрыть меню' : 'Открыть меню'"
        @click="menuOpen = !menuOpen"
      >
        <span />
      </button>
    </div>
  </header>
</template>

<style lang="scss" scoped>
.header {
  position: sticky;
  top: 0;
  z-index: 20;
  background-color: var(--color-bastille);
  padding: 20px 0;
  // Спрятанное за правым краем мобильное меню не должно давать прокрутку вбок
  overflow-x: clip;

  @include tablet { padding: 10px 0; }

  &__container { display: flex; align-items: center; gap: 40px; }

  &__logo {
    flex-shrink: 0;
    display: block;
    padding: 6px 0 10px;
    font-size: 40px;
    transition: color 0.3s ease-in-out;
    @include hover { color: var(--color-primary); }
    @include tablet { margin-right: auto; font-size: 32px; }
    @include mobile { font-size: 27px; }
  }

  &__skip {
    position: absolute;
    left: 10px;
    top: -60px;
    padding: 10px 16px;
    background: var(--color-primary);
    z-index: 30;
    &:focus { top: 10px; }
  }
}

.nav {
  flex: 1;

  &__list { display: flex; align-items: center; gap: 40px; }

  &__link {
    position: relative;
    display: block;
    padding: 6px 0;
    font-size: 16px;
    white-space: nowrap;
    transition: color 0.3s ease-in-out;

    &::after {
      content: '';
      position: absolute;
      left: 0;
      right: 0;
      bottom: 0;
      height: 2px;
      background: var(--color-primary);
      transform: scaleX(0);
      transition: transform 0.3s ease-in-out;
    }

    @include hover { color: var(--color-primary); }
    &[aria-current='page']::after { transform: scaleX(1); }
  }

  @include tablet {
    position: absolute;
    top: 100%;
    left: 0;
    right: 0;
    padding: 10px 20px 40px;
    background-color: var(--color-bastille);
    visibility: hidden;
    transform: translateX(100%);
    transition: transform 0.3s ease-in-out, visibility 0.3s;

    &_active { visibility: visible; transform: translateX(0); }

    &__list { flex-direction: column; align-items: flex-start; gap: 14px; }
    &__link { font-size: 20px; }
  }
}

// Бургер из макета (asiaverten/src/scss/components/_nav.scss)
.nav-burger {
  display: none;
  position: relative;
  flex-direction: column;
  justify-content: center;
  width: 34px;
  height: 30px;

  @include tablet { display: flex; }

  & span,
  & span::before,
  & span::after {
    width: 100%;
    height: 2px;
    border-radius: 15px;
    background-color: #fff;
    transition: transform 0.3s ease-in-out, top 0.3s ease-in-out, bottom 0.3s ease-in-out, width 0.3s;
  }

  & span::before,
  & span::after { content: ''; display: block; position: absolute; }

  & span::before { top: 2px; }
  & span::after { bottom: 2px; }

  &_active {
    & span { width: 0; }
    & span::before { top: 14px; width: 34px; transform: rotate(225deg); }
    & span::after { bottom: 14px; width: 34px; transform: rotate(-225deg); }
  }
}
</style>
