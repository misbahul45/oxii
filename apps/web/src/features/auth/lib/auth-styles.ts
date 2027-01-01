export const authStyles = {
  card: 'w-full rounded-2xl bg-card/95 text-left',

  heading: `
    font-heading
    text-2xl leading-[1.15]
    font-bold tracking-[-0.03em]
    text-balance
    sm:text-[2rem]
  `,

  description: `
    text-sm leading-6
    text-balance
    text-muted-foreground
  `,

  field: `
    h-12 sm:h-[52px] rounded-md px-3.5
    text-base
  `,

  action: `
    h-12 sm:h-[52px] w-full rounded-md
    text-sm font-semibold
  `,

  inlineLink: `
    rounded-sm
    font-semibold text-foreground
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
    rounded-md border border-border
    bg-muted/40 px-4 py-3.5
    text-sm leading-6
    text-muted-foreground
  `,

  successNotice: `
    rounded-md border border-success/40
    bg-success/10 px-4 py-3.5
    text-sm leading-6
    text-foreground
  `,
} as const
