'use client'

import { ArrowLeft } from 'lucide-react'
import Link from 'next/link'
import { useEffect } from 'react'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'

export function InvitationRespondPage() {
  useEffect(() => {
    if (window.location.hash) {
      window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}`)
    }
  }, [])

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
      <Card>
        <CardHeader>
          <h1 className="type-page-heading">Undangan tim sudah ditutup</h1>
          <CardDescription>
            OXII kini beroperasi dalam mode bisnis tunggal. Tautan penerimaan dan penolakan undangan
            tidak lagi aktif.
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
