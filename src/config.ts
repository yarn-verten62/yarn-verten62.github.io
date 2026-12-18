// Название магазина: шапка, подвал, заголовок вкладки
export const BRAND = 'Раскрашу нитками мечту'

// Какие разделы показывать. Пустой список — все разделы.
// Возможные: 'products', 'lessons', 'books', 'ebooks', 'online-lessons', 'yarn'
export const VISIBLE_SECTIONS: string[] = ['books', 'yarn']

// Скрытые товары (id из таблицы prices.csv)
export const HIDDEN_ITEMS: string[] = [
  'book/risuyu-kruzhevom-mechtu-kniga-5',
  'book/risuyu-kruzhevom-mechtu-kniga-4',
  'book/risuyu-kruzhevom-mechtu-kniga-3',
]

export const isSectionShown = (slug: string) => !VISIBLE_SECTIONS.length || VISIBLE_SECTIONS.includes(slug)

export type ContactIcon = 'vk' | 'whats' | 'telegram' | 'max' | 'mail'

export interface ContactLink { icon: ContactIcon; label: string; url: string }

// Контакты. Правьте здесь — больше нигде менять не нужно.
export const CONTACT_GROUPS: { title: string; note: string; links: ContactLink[] }[] = [
  {
    title: 'Магазин',
    note: 'Заказы, наличие и доставка',
    links: [
      { icon: 'vk', label: 'Чат магазина ВКонтакте', url: 'https://vk.me/join/YAMy_00o3TRU0Xwzf5wkr/29Ib0pniXHjY4=' },
      { icon: 'whats', label: 'WhatsApp', url: 'https://wa.me/message/CX7ZR5QRR34XO1' },
      { icon: 'telegram', label: 'Telegram @yarn_verten62', url: 'https://t.me/yarn_verten62' },
      { icon: 'max', label: 'Канал в MAX', url: 'https://max.ru/se13298240_biz' },
      { icon: 'max', label: 'Чат в MAX', url: 'https://max.ru/join/Qsu_NPx-QrCqbkn40c5UZ64eJMx92uZhFRL_cfg5a4Y' },
    ],
  },
  {
    title: 'Вопросы по пряже',
    note: 'Состав, толщина, подбор цвета',
    links: [
      { icon: 'vk', label: 'Написать ВКонтакте', url: 'https://vk.ru/ummabdullah15' },
      { icon: 'mail', label: 'Написать на почту', url: 'mailto:madaevamadina1997@gmail.com' },
    ],
  },
  {
    title: 'Магазин и Ася Вертен',
    note: 'Новости, работы и общение',
    links: [
      { icon: 'vk', label: 'Группа ВКонтакте', url: 'https://vk.ru/asiaverten62' },
      { icon: 'vk', label: 'Чат ВКонтакте', url: 'https://vk.me/join/1gSSHE/URhDagwcCByXeIjzminPfpJFChTg=' },
    ],
  },
]

// Значки в подвале
export const SOCIALS: ContactLink[] = [
  CONTACT_GROUPS[2].links[0],
  CONTACT_GROUPS[0].links[1],
  CONTACT_GROUPS[0].links[2],
  CONTACT_GROUPS[0].links[3],
]
