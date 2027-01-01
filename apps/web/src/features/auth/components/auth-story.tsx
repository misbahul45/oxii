'use client'
import Image from 'next/image'
import { usePathname } from 'next/navigation'

const stories = {
  login: {
    photo: '/boutique.jpg',
    label: 'Ruang usaha',
    title: 'Lanjutkan pekerjaan Anda',
    text: 'Tinjau perkembangan usaha, periksa usulan, dan lihat pemberitahuan terbaru.',
  },
  register: {
    photo: '/cafe.jpg',
    label: 'Profil bisnis',
    title: 'Mulai dari usaha Anda',
    text: 'Lengkapi jenis usaha dan target omzet bulanan agar OXII dapat membantu Anda memantau perkembangan bisnis.',
  },
  verify: {
    photo: '/coffee.jpg',
    label: 'Keamanan akun',
    title: 'Verifikasi email Anda',
    text: 'Gunakan tautan yang dikirim ke alamat email terdaftar untuk melanjutkan.',
  },
}
export function AuthStory() {
  const path = usePathname()
  const story =
    path === '/login'
      ? stories.login
      : path === '/authentication'
        ? stories.register
        : stories.verify
  return (
    <aside className="hidden overflow-hidden rounded-lg bg-card lg:block">
      <div className="relative aspect-[604/470]">
        <Image
          src={story.photo}
          alt=""
          fill
          priority
          sizes="(min-width: 1296px) 604px, 48vw"
          className="object-cover"
        />
      </div>
      <div className="min-h-56 p-8">
        <p className="text-xs text-muted-foreground">{story.label}</p>
        <h2 className="mt-4 text-3xl font-bold tracking-tight">{story.title}</h2>
        <p className="mt-4 max-w-lg text-lg leading-7 text-muted-foreground">{story.text}</p>
      </div>
    </aside>
  )
}
