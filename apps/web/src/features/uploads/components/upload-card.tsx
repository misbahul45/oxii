'use client'

import { Download, Loader2, Upload } from 'lucide-react'
import { useEffect, useId, useRef, useState, type ChangeEvent, type FormEvent } from 'react'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

import { uploadFile, type UploadResult } from './upload-api'
import { checkUpload, formatFileSize, MAX_UPLOAD_LABEL } from './upload-policy'

type UploadState =
  | { status: 'empty' }
  | { status: 'invalid'; message: string }
  | { status: 'ready'; file: File }
  | { status: 'uploading'; file: File }
  | { status: 'success'; result: UploadResult }
  | { status: 'error'; file: File; message: string }

function selectedFile(state: UploadState): File | null {
  switch (state.status) {
    case 'ready':
    case 'uploading':
    case 'error':
      return state.file
    default:
      return null
  }
}

function canSubmit(state: UploadState): boolean {
  return state.status === 'ready' || state.status === 'error'
}

function failureMessage(error: unknown): string {
  if (error instanceof Error && error.message.trim()) return error.message.trim()
  return 'Unggah gagal. Coba lagi.'
}

export function UploadCard() {
  const [state, setState] = useState<UploadState>({ status: 'empty' })
  const fieldId = useId()
  const hintId = useId()
  const input = useRef<HTMLInputElement>(null)
  const inFlight = useRef(false)
  const controller = useRef<AbortController | null>(null)

  useEffect(() => {
    return () => {
      controller.current?.abort()
    }
  }, [])

  function handleChoose(event: ChangeEvent<HTMLInputElement>) {
    const candidate = event.target.files?.[0]
    if (!candidate) {
      setState({ status: 'empty' })
      return
    }
    const check = checkUpload(candidate)
    if (!check.ok) {
      setState({ status: 'invalid', message: check.message })
      return
    }
    setState({ status: 'ready', file: candidate })
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (inFlight.current || !canSubmit(state)) return

    const file = selectedFile(state)
    if (!file) {
      setState({ status: 'empty' })
      return
    }

    const check = checkUpload(file)
    if (!check.ok) {
      setState({ status: 'invalid', message: check.message })
      return
    }

    inFlight.current = true
    const abort = new AbortController()
    controller.current = abort
    setState({ status: 'uploading', file })

    try {
      const result = await uploadFile(file, abort.signal)
      setState({ status: 'success', result })
      if (input.current) input.current.value = ''
    } catch (error) {
      if (!abort.signal.aborted) {
        setState({ status: 'error', file, message: failureMessage(error) })
      }
    } finally {
      inFlight.current = false
      controller.current = null
    }
  }

  const uploading = state.status === 'uploading'
  const chosen = selectedFile(state)

  return (
    <Card>
      <CardHeader>
        <h2 className="text-lg font-semibold">Unggah berkas</h2>
        <p className="text-sm text-muted-foreground">
          Unggah satu berkas apa pun, maksimal {MAX_UPLOAD_LABEL}.
        </p>
      </CardHeader>
      <CardContent>
        <form className="flex flex-col gap-3" onSubmit={handleSubmit} noValidate>
          <div className="flex flex-col gap-2">
            <Label htmlFor={fieldId}>Berkas</Label>
            <Input
              id={fieldId}
              name="file"
              type="file"
              ref={input}
              onChange={handleChoose}
              disabled={uploading}
              aria-invalid={state.status === 'invalid'}
              aria-describedby={hintId}
            />
            <p id={hintId} className="text-xs text-muted-foreground">
              Format bebas. Tautan unduh bersifat sementara.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Button type="submit" disabled={!canSubmit(state)}>
              {uploading ? (
                <Loader2 className="animate-spin" aria-hidden="true" />
              ) : (
                <Upload aria-hidden="true" />
              )}
              {uploading ? 'Mengunggah…' : 'Unggah berkas'}
            </Button>
            {chosen ? (
              <span className="text-sm text-muted-foreground">
                {chosen.name} · {formatFileSize(chosen.size)}
              </span>
            ) : null}
          </div>

          {state.status === 'invalid' || state.status === 'error' ? (
            <Alert variant="destructive">
              <AlertDescription>{state.message}</AlertDescription>
            </Alert>
          ) : null}

          {state.status === 'success' ? (
            <div role="status" className="flex flex-col gap-1 rounded-lg bg-muted/50 p-3">
              <p className="font-medium">Berhasil diunggah</p>
              <p className="text-sm text-muted-foreground">
                {state.result.name} · {formatFileSize(state.result.size)}
              </p>
              <a
                href={state.result.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-9 w-fit items-center gap-1.5 text-sm font-medium text-primary underline-offset-4 hover:underline"
              >
                <Download aria-hidden="true" className="size-4" />
                Unduh berkas
              </a>
              <p className="text-xs text-muted-foreground">
                Tautan berlaku sementara. Unduh sebelum kedaluwarsa. Pilih berkas lain untuk
                mengunggah lagi.
              </p>
            </div>
          ) : null}
        </form>
      </CardContent>
    </Card>
  )
}
