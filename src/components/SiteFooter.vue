<script setup lang="ts">
import { computed } from 'vue'
import logo from '@/assets/logo.svg'
import vk from '@/assets/icons/vk.svg?raw'
import ok from '@/assets/icons/ok.svg?raw'
import { SOCIALS, isSectionShown } from '@/config'
import type { Section } from '@/types'

const props = defineProps<{ sections: Section[]; updatedAt: string | null }>()
const emit = defineEmits<{ select: [slug: string] }>()

const icons: Record<string, string> = { vk, ok }

const updated = computed(() =>
  props.updatedAt
    ? new Date(props.updatedAt).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' })
    : null,
)

function pick(slug: string) {
  emit('select', slug)
  document.getElementById('main')?.scrollIntoView()
}
</script>

<template>
  <footer class="footer">
    <div class="container">
      <div class="footer__top">
        <img class="footer__logo" :src="logo" alt="Ася Вертен" width="180" height="60" />
        <ul class="social list-reset">
          <li v-for="s in SOCIALS" :key="s.id">
            <a :href="s.url" class="social__link" target="_blank" rel="noopener" :aria-label="s.label" v-html="icons[s.id]" />
          </li>
        </ul>
      </div>

      <nav class="footer-nav" aria-label="Разделы каталога">
        <div v-for="s in sections" :key="s.slug" class="footer-nav__col" :class="{ 'is-hidden': !isSectionShown(s.slug) }">
          <h3 class="footer-nav__title">
            <a :href="`#/${s.slug}`" @click.prevent="pick(s.slug)">{{ s.name }}</a>
          </h3>
        </div>
      </nav>

      <p class="footer__copy">
        © Ася Вертен, авторское ирландское кружево.
        <!-- Дата уже заканчивается на «г.», своя точка не нужна -->
        <span v-if="updated">Каталог обновлён {{ updated }}</span>
      </p>
    </div>
  </footer>
</template>

<style lang="scss" scoped>
// По образцу футера макета (asiaverten/src/scss/components/_footer*.scss)
.footer {
  margin-top: auto;
  padding-top: 65px;
  background-color: var(--color-bastille);
  @include mobile { padding-top: 40px; }

  &__top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    @include mobile { flex-direction: column; }
  }

  &__logo { width: 180px; height: 60px; object-fit: contain; }

  &__copy {
    margin: 0;
    padding: 20px 0 24px;
    border-top: 1px solid var(--color-martinique);
    font-size: 13px;
    line-height: 1.5;
    color: var(--color-storm);
    @include mobile { text-align: center; }
  }
}

.social {
  display: flex;
  gap: var(--grid-gap);

  &__link {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 35px;
    height: 35px;
    padding: 8px;
    border-radius: 50%;
    background-color: var(--color-martinique);
    transition: background-color 0.3s;
    @include hover { background-color: var(--color-primary); }

    :deep(svg) { width: 100%; height: 100%; }
  }
}

.footer-nav {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 20px;
  padding: 40px 0 30px;
  @include mobile { flex-direction: column; align-items: center; text-align: center; gap: 14px; }

  &__title {
    margin: 0;
    font-weight: 700;
    font-size: 18px;
    a { transition: color 0.3s; @include hover { color: var(--color-primary); } }
  }
}

</style>
