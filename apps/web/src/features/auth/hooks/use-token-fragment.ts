'use client'

import { useCallback, useEffect, useRef, useSyncExternalStore } from 'react'

import { parseTokenFragment, withoutFragment, type TokenFragment } from '../lib/token-fragment'

const EMPTY_HASH = ''

function subscribeToNothing(): () => void {
  return () => {}
}

export function useTokenFragment(): TokenFragment {
  const capturedHash = useRef<string | null>(null)
  const readHash = useCallback(() => {
    capturedHash.current ??= window.location.hash
    return capturedHash.current
  }, [])
  const hash = useSyncExternalStore(subscribeToNothing, readHash, () => EMPTY_HASH)

  useEffect(() => {
    if (window.location.hash) {
      window.history.replaceState(null, '', withoutFragment(window.location.href))
    }
  }, [])

  return parseTokenFragment(hash)
}
