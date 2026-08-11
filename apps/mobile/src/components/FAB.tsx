import { type ReactNode } from 'react'
import { Pressable, Text } from 'react-native'

import { useThemeColors } from '../theme/useThemeColors'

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

/** Diameter of the icon-only FAB (also the pill height for the extended form). */
const SIZE = 64

/**
 * Floating action button, pinned bottom-right and thumb-reachable (§7.7). The ledger's
 * one-tap "add expense" affordance. Extended form shows a label next to the icon.
 *
 * Its shape, colour, size and position are set with EXPLICIT inline styles (not NativeWind
 * classes) so the button always renders as a solid circular FAB — className-based styling
 * was silently not landing on release builds, leaving a tiny unstyled "+". The parent
 * <Screen> already applies safe-area insets, so this only offsets from that padded region
 * (no manual inset here, or it would double up and float too high).
 */
export function FAB({
  onPress,
  icon,
  label,
  accessibilityLabel,
  className = '',
  testID,
}: FABProps) {
  const colors = useThemeColors()
  const extended = label != null
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      testID={testID}
      className={className}
      style={({ pressed }) => ({
        position: 'absolute',
        right: 16,
        bottom: 24,
        height: SIZE,
        minWidth: SIZE,
        paddingHorizontal: extended ? 20 : 0,
        borderRadius: SIZE / 2,
        backgroundColor: colors.primary,
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'center',
        gap: extended ? 8 : 0,
        // Float above the list (iOS shadow + Android elevation).
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 4 },
        shadowOpacity: 0.3,
        shadowRadius: 8,
        elevation: 6,
        opacity: pressed ? 0.9 : 1,
        transform: [{ scale: pressed ? 0.96 : 1 }],
      })}
    >
      {icon ?? (
        <Text style={{ color: colors.primaryFg, fontSize: 32, lineHeight: 34, marginTop: -2 }}>
          +
        </Text>
      )}
      {extended ? (
        <Text style={{ color: colors.primaryFg, fontSize: 16, fontWeight: '600' }}>{label}</Text>
      ) : null}
    </Pressable>
  )
}
