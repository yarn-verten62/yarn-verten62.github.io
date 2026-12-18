<script setup lang="ts">
import { CONTACT_GROUPS } from '@/config'
import { CONTACT_ICONS } from '@/icons'
</script>

<template>
  <section id="contacts" class="contacts" aria-labelledby="contacts-title">
    <div class="container">
      <h2 id="contacts-title" class="section-title section-title_minus contacts__title">Как связаться</h2>
      <p class="section-text contacts__lead">
        Чтобы заказать или спросить о&nbsp;наличии, напишите в&nbsp;любой удобный мессенджер.
      </p>

      <div class="contacts__grid">
        <div v-for="g in CONTACT_GROUPS" :key="g.title" class="contacts__group">
          <h3 class="contacts__name">{{ g.title }}</h3>
          <p class="contacts__note">{{ g.note }}</p>
          <ul class="list-reset contacts__list">
            <li v-for="l in g.links" :key="l.url">
              <a class="contacts__link" :href="l.url" :target="l.icon === 'mail' ? undefined : '_blank'" rel="noopener">
                <span class="contacts__icon" aria-hidden="true" v-html="CONTACT_ICONS[l.icon]" />
                <span class="contacts__label">{{ l.label }}</span>
              </a>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </section>
</template>

<style lang="scss" scoped>
.contacts {
  padding: 80px 0 90px;
  scroll-margin-top: 20px;
  background-color: var(--color-ebony);
  @include mobile { padding: 44px 0 50px; }

  &__title { font-size: 48px; @include tablet { font-size: 32px; } @include mobile { font-size: 24px; } }

  &__lead { max-width: 640px; margin-top: 24px; @include mobile { margin-top: 16px; } }

  &__grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--grid-gap);
    margin-top: 50px;
    @include tablet { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    @include mobile { grid-template-columns: minmax(0, 1fr); gap: 16px; margin-top: 28px; }
  }

  &__group {
    padding: 28px 30px 30px;
    border-radius: var(--radius);
    background-color: var(--color-steel-gray);
    @include mobile { padding: 22px 20px; border-radius: 16px; }
  }

  &__name { margin: 0; font-family: 'Lenora', serif; font-weight: 500; font-size: 26px; line-height: 1.2; }

  &__note { margin: 6px 0 20px; font-size: 14px; color: var(--color-muted); }

  &__list { display: grid; gap: 12px; }

  &__link {
    display: flex;
    align-items: center;
    gap: 14px;
    transition: color 0.3s;
    @include hover {
      color: var(--color-primary);
      .contacts__icon { background-color: var(--color-primary); color: var(--color-light); }
    }
  }

  &__icon {
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 38px;
    height: 38px;
    padding: 9px;
    border-radius: 50%;
    background-color: var(--color-martinique);
    transition: background-color 0.3s;
    :deep(svg) { width: 100%; height: 100%; }
  }

  // Длинная почта переносится, а не распирает карточку
  &__label { min-width: 0; overflow-wrap: anywhere; font-size: 16px; line-height: 1.3; }
}
</style>
