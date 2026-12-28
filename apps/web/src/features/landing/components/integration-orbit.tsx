import type { IconType } from 'react-icons'

import {
  SiFacebook,
  SiGoogledrive,
  SiGooglesheets,
  SiInstagram,
  SiShopee,
  SiTiktok,
  SiWhatsapp,
} from 'react-icons/si'

import { FaFileExcel } from 'react-icons/fa6'

import { cn } from '@/lib/utils'

type IntegrationStatus = 'Official API' | 'Access-dependent' | 'Sandbox' | 'File import'

interface Integration {
  name: string
  icon: IconType
  color: string
  status: IntegrationStatus
}

const integrations: Integration[] = [
  {
    name: 'Google Sheets',
    icon: SiGooglesheets,
    color: 'text-[#16A34A]',
    status: 'Official API',
  },
  {
    name: 'Instagram',
    icon: SiInstagram,
    color: 'text-[#E1306C]',
    status: 'Access-dependent',
  },
  {
    name: 'TikTok',
    icon: SiTiktok,
    color: 'text-foreground',
    status: 'Sandbox',
  },
  {
    name: 'Facebook',
    icon: SiFacebook,
    color: 'text-[#1877F2]',
    status: 'Access-dependent',
  },
  {
    name: 'Shopee',
    icon: SiShopee,
    color: 'text-[#EE4D2D]',
    status: 'Sandbox',
  },
  {
    name: 'Google Drive',
    icon: SiGoogledrive,
    color: 'text-[#4285F4]',
    status: 'Access-dependent',
  },
  {
    name: 'WhatsApp',
    icon: SiWhatsapp,
    color: 'text-[#16A34A]',
    status: 'Official API',
  },
  {
    name: 'Excel / CSV',
    icon: FaFileExcel,
    color: 'text-[#15803D] dark:text-[#4ADE80]',
    status: 'File import',
  },
]

interface IntegrationOrbitProps {
  side: 'left' | 'right'
}

export function IntegrationOrbit({ side }: IntegrationOrbitProps) {
  const items = side === 'left' ? integrations.slice(0, 4) : integrations.slice(4)

  return (
    <div
      aria-hidden="true"
      className="
        pointer-events-none
        hidden min-w-0
        flex-col justify-between
        gap-9 py-5
        xl:flex
      "
    >
      {items.map(({ name, icon: Icon, color }, index) => {
        const isOuter = index === 1 || index === 2

        return (
          <div
            key={name}
            data-orbit-item=""
            className={cn(
              'flex w-full',
              side === 'left'
                ? isOuter
                  ? 'justify-start'
                  : 'justify-end'
                : isOuter
                  ? 'justify-end'
                  : 'justify-start',
            )}
          >
            <div data-float="">
              <div
                className="
                  flex size-22 flex-col
                  items-center justify-center
                  gap-2 rounded-[22px]
                  border border-border/80
                  bg-card/85
                  shadow-[0_12px_32px_rgba(0,0,0,0.055)]
                  backdrop-blur-lg
                  dark:bg-card/90
                  dark:shadow-[0_12px_36px_rgba(0,0,0,0.24)]
                  2xl:size-25
                "
              >
                <Icon className={cn('size-7 2xl:size-8', color)} />

                <span
                  className="
                    text-center text-[10px]
                    font-medium tracking-tight
                    text-muted-foreground
                    2xl:text-[11px]
                  "
                >
                  {name}
                </span>
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}

export function MobileIntegrations() {
  return (
    <div
      data-hero-intro=""
      className="
        mx-auto mt-10 grid
        w-full max-w-xs
        grid-cols-4 gap-3
        sm:max-w-lg sm:grid-cols-8
        xl:hidden
      "
    >
      {integrations.map(({ name, icon: Icon, color, status }) => (
        <div
          key={name}
          title={`${name} — ${status}`}
          className="
            grid aspect-square
            min-w-0 place-items-center
            rounded-2xl border border-border
            bg-card/80 shadow-sm
          "
        >
          <Icon aria-label={name} className={cn('size-5 sm:size-6', color)} />
        </div>
      ))}
    </div>
  )
}

export function IntegrationAvailability() {
  return (
    <details
      className="
        group mx-auto mt-7
        w-full max-w-lg
        text-sm text-muted-foreground
      "
    >
      <summary
        className="
          cursor-pointer text-center
          text-xs leading-5
          transition-colors
          hover:text-foreground
        "
      >
        Integration availability and access
      </summary>

      <div
        className="
          mt-4 grid gap-3
          rounded-2xl border border-border
          bg-card p-4 text-left
          sm:grid-cols-2
        "
      >
        {integrations.map(({ name, status, icon: Icon, color }) => (
          <div key={name} className="flex items-center gap-3">
            <Icon className={cn('size-5 shrink-0', color)} />

            <div className="min-w-0">
              <p className="text-xs font-medium text-foreground">{name}</p>

              <p className="text-[11px]">{status}</p>
            </div>
          </div>
        ))}

        <p className="text-xs leading-5 sm:col-span-2">
          Provider access may require authorization, app review, or sandbox approval. Availability
          does not imply an active connection.
        </p>
      </div>
    </details>
  )
}
