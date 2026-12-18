import vk from '@/assets/icons/vk.svg?raw'
import whats from '@/assets/icons/whats.svg?raw'
import telegram from '@/assets/icons/telegram.svg?raw'
import max from '@/assets/icons/max.svg?raw'
import mail from '@/assets/icons/mail.svg?raw'
import type { ContactIcon } from '@/config'

/** Значки контактов: SVG вставляется в разметку и красится через currentColor */
export const CONTACT_ICONS: Record<ContactIcon, string> = { vk, whats, telegram, max, mail }
