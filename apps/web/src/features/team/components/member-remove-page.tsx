'use client'

import { ArrowLeft } from 'lucide-react'
import Link from 'next/link'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'

export function MemberRemovePage() {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
      <Card>
        <CardHeader>
          <h1 className="type-page-heading">Penghapusan anggota sudah ditutup</h1>
          <CardDescription>
            Pengelolaan anggota dan pengalihan peran telah dipensiunkan dalam mode bisnis tunggal.
            Riwayat lama tetap dapat dilihat pada halaman arsip audit.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button asChild size="sm" className="h-9 rounded-lg px-4">
            <Link href="/workspace">Buka Bisnis Saya</Link>
          </Button>
          <Button asChild variant="outline" size="sm" className="h-9 rounded-lg px-4">
            <Link href="/team">
              <ArrowLeft aria-hidden="true" className="mr-1.5 size-4" />
              Lihat arsip audit tim
            </Link>
          </Button>
        </CardContent>
      </Card>
    </main>
  )
}
