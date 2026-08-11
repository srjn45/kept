import { useLiveQuery } from 'drizzle-orm/expo-sqlite'
import { router, useFocusEffect } from 'expo-router'
import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from 'react'

import { cursorOf, ledgerLiveQuery, listEntriesKeyset, type EntryWithTags } from '@/data'
import { getDatabase } from '@/db/client'

import { LedgerManager } from './LedgerManager'
import { filterSignature, toListFilters, useLedgerFilterStore } from './filterStore'

/** First page size / load-more increment (§8 Phase 4 perf guardrail: windowed, never unbounded). */
const PAGE_SIZE = 100

/**
 * Fixed size of the native change-signal window. Independent of how far the user has scrolled,
 * so appending a page never trips the signal (only real DB writes do). A change to a row below
 * this many newest rows won't auto-refresh while on-screen — vanishingly rare, and the focus
 * refresh catches it on the next navigation.
 */
const LIVE_SIGNAL_LIMIT = 200

/**
 * Route-level ledger screen — the app's HOME (§8 Phase 4). The ONLY piece here that touches
 * expo-sqlite; it delegates all UI + mutations to the pure, DB-injected {@link LedgerManager}.
 *
 * Pagination is KEYSET (cursor), not OFFSET: the on-screen window lives in state, and "load
 * more" APPENDS exactly one page fetched with `after = cursor(lastRow)` — an O(PAGE_SIZE) read.
 * The old approach re-read rows 0..N (growing LIMIT) and re-attached tags for the whole list on
 * every scroll step, which is what lagged more and more the further you scrolled.
 *
 * Reactivity: three signals RESET the window (re-read it fresh from the top) — a filter change,
 * the focus/`onChanged` refresh, and native DB-change ticks from `useLiveQuery`. Scrolling does
 * NOT go through the reset path, so appends stay cheap. On web (WASM) the live-query is silent,
 * so in-app mutations also call `onChanged`, and returning to the screen re-reads on focus.
 */
export function LedgerScreen() {
  const db = getDatabase()

  // Filter selections (Phase 5) live in a Zustand singleton so they survive navigation.
  const categoryId = useLedgerFilterStore((s) => s.categoryId)
  const tags = useLedgerFilterStore((s) => s.tags)
  const search = useLedgerFilterStore((s) => s.search)
  const selection = { categoryId, tags, search }
  const signature = filterSignature(selection)
  // A filters object that is stable until the selection actually changes — `signature` encodes
  // the whole selection, so it is the correct (and only needed) dependency here.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const filters = useMemo(() => toListFilters(selection), [signature])

  // The accumulated, on-screen window. Kept in STATE (not re-read in render) so load-more can
  // append a single keyset page instead of re-reading the whole window.
  const [entries, setEntries] = useState<EntryWithTags[]>(() =>
    listEntriesKeyset(db, { ...filters, limit: PAGE_SIZE })
  )
  const [hasMore, setHasMore] = useState(false)

  // Target window size for a RESET read (grows by PAGE_SIZE per load-more). A ref, not state, so
  // growing it during load-more does not itself re-trigger the reset effect below.
  const windowSizeRef = useRef(PAGE_SIZE)
  // Guards against onEndReached firing twice for the same last row before the append commits.
  const pagedFromRef = useRef<string | null>(null)

  const [resetTick, refresh] = useReducer((n: number) => n + 1, 0)

  // Reset the window: re-read the current window fresh from the top. Runs on filter change and
  // on every refresh tick (focus / onChanged / native DB change) — never on scroll.
  const prevSignatureRef = useRef(signature)
  useEffect(() => {
    if (prevSignatureRef.current !== signature) {
      prevSignatureRef.current = signature
      windowSizeRef.current = PAGE_SIZE // new filter → back to the first page
    }
    const size = windowSizeRef.current
    const rows = listEntriesKeyset(db, { ...filters, limit: size })
    pagedFromRef.current = null
    setEntries(rows)
    setHasMore(rows.length === size)
  }, [db, filters, signature, resetTick])

  // Grow the window (reach-end): append exactly one keyset page after the current last row.
  const loadMore = useCallback(() => {
    if (!hasMore) return
    const last = entries[entries.length - 1]
    if (!last || pagedFromRef.current === last.id) return
    pagedFromRef.current = last.id
    const next = listEntriesKeyset(db, { ...filters, after: cursorOf(last), limit: PAGE_SIZE })
    if (next.length === 0) {
      setHasMore(false)
      return
    }
    windowSizeRef.current += next.length
    setEntries((prev) => [...prev, ...next])
    setHasMore(next.length === PAGE_SIZE)
  }, [db, filters, entries, hasMore])

  // Native reactivity: expo-sqlite re-runs this on every write. We diff the id window (fixed
  // size — appending never changes it) and refresh only on a real change. `.data` is otherwise
  // unused; the rows are read via the repo. Web (WASM) stays silent → covered by onChanged/focus.
  const live = useLiveQuery(ledgerLiveQuery(db, LIVE_SIGNAL_LIMIT))
  const liveKey = (live.data ?? []).map((r) => r.id).join(',')
  const seenLiveKeyRef = useRef<string | null>(null)
  useEffect(() => {
    if (seenLiveKeyRef.current !== null && seenLiveKeyRef.current !== liveKey) refresh()
    seenLiveKeyRef.current = liveKey
  }, [liveKey])

  // Re-read on focus so returning from Settings after a bulk JSON restore / CSV import, or from
  // Categories after a rename, shows the changes live (the WASM change-listener is silent for
  // writes made off this screen). Harmless on native (useLiveQuery already covers most cases).
  useFocusEffect(useCallback(() => refresh(), []))

  return (
    <LedgerManager
      db={db}
      entries={entries}
      hasMore={hasMore}
      onLoadMore={loadMore}
      onChanged={refresh}
      onAddEntry={() => router.push('/entry')}
      onEditEntry={(entry) => router.push({ pathname: '/entry', params: { id: entry.id } })}
      onOpenCategories={() => router.push('/categories')}
      onOpenStats={() => router.push('/stats')}
      onOpenSettings={() => router.push('/settings')}
    />
  )
}
