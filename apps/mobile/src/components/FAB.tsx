import { type ReactNode } from 'react'
import { Pressable, Text } from 'react-native'

export type FABProps = {
  onPress: () => void
  /** Custom icon element. Defaults to a "+" glyph. */
  icon?: ReactNode
  /** Optional text — renders an extended (pill) FAB alongside the icon. */
  label?: string
  /** Required for screen readers (icon-only button). */
  accessibilityLabel: string
  className?: string
  testID?: string
}

/**
 * Floating action button, pinned bottom-right and thumb-reachable (§7.7). The ledger's
 * one-tap "add expense" affordance. Extended form shows a label next to the icon.
 *
 * ALL styling — position, size, shape, colour, press feedback — lives in `className`
 * (NativeWind), with NO inline `style`. When a NativeWind Pressable has both a className
 * and an inline `style`, NativeWind takes over `style` and drops it on native release
 * builds: paint props vanish (invisible FAB) AND `position: absolute`/width vanish (the
 * button stretches to a full-width bar). Keeping everything in className is the only form
 * that renders correctly on release. Icon-only is a fixed square (→ circle via rounded-full);
 * the extended form grows with its label.
 */
export function FAB({
  onPress,
  icon,
  label,
  accessibilityLabel,
  className = '',
  testID,
}: FABProps) {
  const extended = label != null
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      testID={testID}
      className={`absolute bottom-6 right-4 flex-row items-center justify-center gap-2 rounded-full bg-primary shadow-lg shadow-black/25 active:opacity-90 ${
        extended ? 'h-16 min-w-16 px-5' : 'h-16 w-16'
      } ${className}`}
    >
      {icon ?? <Text className="text-4xl leading-none text-primary-fg">+</Text>}
      {extended ? <Text className="text-base font-semibold text-primary-fg">{label}</Text> : null}
    </Pressable>
  )
}
