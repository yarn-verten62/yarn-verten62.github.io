// Ссылки и контакты. Правьте здесь — больше нигде менять не нужно.
export const SITE_URL = 'https://asiaverten.com'

export const CONTACTS = {
  page: `${SITE_URL}/contact`,
  email: 'administrator@asiaverten.com',
}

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

export const SOCIALS = [
  { id: 'vk', label: 'ВКонтакте', url: 'https://vk.com/id409149375' },
  { id: 'ok', label: 'Одноклассники', url: 'https://ok.ru/ekskryuziv' },
] as const
