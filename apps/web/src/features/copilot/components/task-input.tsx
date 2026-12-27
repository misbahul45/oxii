'use client'

import { useState } from 'react'
import { z } from 'zod'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Loader2 } from 'lucide-react'

const TaskSchema = z.object({
  task: z.string().min(1, 'Task must not be empty').max(4000, 'Task too long'),
})

type TaskFormValues = z.infer<typeof TaskSchema>

export function TaskInput({ onSubmit, error }: { onSubmit: (values: TaskFormValues) => void; error?: string }) {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<TaskFormValues>({
    resolver: zodResolver(TaskSchema),
    defaultValues: { task: '' },
    mode: 'onSubmit',
  })

  const pending = isSubmitting || false

  return (
    <form
      onSubmit={handleSubmit((values) => onSubmit(values))}
      className="space-y-4"
      aria-label="Submit task to copilot"
    >
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <div>
        <Label htmlFor="task">Task Description</Label>
        <Input
          id="task"
          placeholder="Describe the work you want OXII to execute"
          aria-invalid={errors.task ? 'true' : 'false'}
          aria-describedby={errors.task ? 'task-error' : undefined}
          disabled={pending}
          {...register('task')}
        />
        {errors.task ? (
          <p id="task-error" role="alert" className="text-sm text-destructive">
            {errors.task.message}
          </p>
        ) : null}
      </div>

      <Button type="submit" disabled={pending} className="w-full">
        {pending ? (
          <>
            <Loader2 className="animate-spin mr-2 size-4" aria-hidden="true" />
            Submitting…
          </>
        ) : (
          'Submit Task'
        )}
      </Button>
    </form>
  )
}