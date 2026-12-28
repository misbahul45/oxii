export const landingStyles = {
  container: `
    mx-auto w-full max-w-7xl
    px-5 sm:px-8 lg:px-10
  `,

  section: `
    py-20 sm:py-24 lg:py-32
  `,

  sectionHeading: `
    font-heading
    text-[clamp(2.25rem,4.4vw,4.25rem)]
    leading-[1.08]
    font-semibold
    tracking-[-0.055em]
    text-balance
    text-foreground
  `,

  sectionDescription: `
    mx-auto mt-5 max-w-xl
    text-base leading-7
    text-balance
    text-muted-foreground
    sm:text-lg sm:leading-8
  `,

  cardHeading: `
    font-heading
    text-3xl
    leading-[1.12]
    font-semibold
    tracking-[-0.045em]
    text-balance
    sm:text-4xl
  `,

  cardDescription: `
    mt-5 text-base
    leading-7 text-muted-foreground
  `,

  primaryButton: `
    group inline-flex h-13
    items-center justify-center
    gap-2 rounded-full
    bg-primary px-7
    text-base font-semibold
    text-primary-foreground
    shadow-[0_8px_24px_rgba(255,138,0,0.16)]
    transition-all duration-300
    hover:-translate-y-0.5
    hover:bg-primary-hover
    hover:shadow-[0_12px_32px_rgba(255,138,0,0.24)]
    motion-reduce:transform-none
  `,

  secondaryButton: `
    group inline-flex h-13
    items-center justify-center
    gap-2 rounded-full
    border border-foreground/20
    bg-background/60 px-7
    text-base font-medium
    text-foreground
    shadow-none
    backdrop-blur-sm
    transition-all duration-300
    hover:border-foreground/40
    hover:bg-card
  `,

  navigationLink: `
    relative text-sm
    font-medium text-muted-foreground
    transition-colors duration-300
    hover:text-foreground
    focus-visible:text-foreground
  `,

  previewCard: `
    relative mx-auto w-full
    max-w-lg rounded-3xl
    border border-border
    bg-card p-5
    shadow-[0_24px_70px_rgba(0,0,0,0.08)]
    sm:p-7
    dark:shadow-[0_24px_70px_rgba(0,0,0,0.3)]
  `,
} as const
