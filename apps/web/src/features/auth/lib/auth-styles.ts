export const authStyles = {
  description: `
    text-sm leading-6
    text-balance
    text-muted-foreground
  `,

  field: `
    h-12 sm:h-[52px] rounded-xl px-3.5
    text-base
  `,

  action: `
    h-12 sm:h-[52px] w-full rounded-xl
    text-sm font-semibold bg-primary text-primary-foreground hover:bg-primary-hover
    shadow-[0_8px_24px_rgba(255,138,0,0.15)]
  `,

  inlineLink: `
    rounded-sm
    font-semibold text-foreground hover:text-orange-700 dark:hover:text-brand-orange
    underline-offset-4
    hover:underline
    focus-visible:underline
  `,

  helper: `
    text-xs leading-5
    text-muted-foreground
  `,

  fieldError: 'text-sm text-destructive',

  notice: `
    rounded-xl border border-border
    bg-muted/40 px-4 py-3.5
    text-sm leading-6
    text-muted-foreground
  `,

  successNotice: `
    rounded-xl border border-success/40
    bg-success/10 px-4 py-3.5
    text-sm leading-6
    text-foreground
  `,
} as const
