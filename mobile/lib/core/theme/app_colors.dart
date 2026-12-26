import 'package:material_ui/material_ui.dart';

/// Ovica's palette, and how it maps to roles in light and dark mode.
///
/// Screens should not use these directly. They should ask the theme for a
/// role, such as `Theme.of(context).colorScheme.primary`, so that the right
/// colour is used in both light and dark mode.
abstract final class AppColors {
  // Lavender and plum: the brand colours.
  static const lavender = Color(0xFFCDB9EB);
  static const softLavender = Color(0xFFE8DFF3);
  static const lavenderMist = Color(0xFFF3EDF7);
  static const plum = Color(0xFF5F4B7D);
  static const deepPlum = Color(0xFF4A3B63);
  static const darkestPlum = Color(0xFF35264D);

  // Sage: the wellness accent.
  static const sage = Color(0xFF55705A);
  static const softSage = Color(0xFFDCE7DA);
  static const lightSage = Color(0xFFA9C7AC);
  static const deepSage = Color(0xFF3F5744);
  static const darkSage = Color(0xFF36493A);

  // Blush: a decorative accent, never used for warnings.
  static const softBlush = Color(0xFFF6E1E2);
  static const deepBlush = Color(0xFF7A4150);
  static const darkBlush = Color(0xFF5A3540);
  static const paleBlush = Color(0xFFF6DDE0);

  // Backgrounds and text.
  static const warmIvory = Color(0xFFFCF8F1);
  static const white = Color(0xFFFFFFFF);
  static const ink = Color(0xFF2E2838);
  static const mutedInk = Color(0xFF5F586B);
  static const plumNight = Color(0xFF1B1722);
  static const plumNightCard = Color(0xFF272231);
  static const plumNightRaised = Color(0xFF322B3E);
  static const moonlight = Color(0xFFEFE9F5);
  static const mutedMoonlight = Color(0xFFBDB4C9);

  // Input borders and errors.
  static const borderLight = Color(0xFF857C92);
  static const borderDark = Color(0xFF8F859D);
  static const errorLight = Color(0xFFA8323E);
  static const errorDark = Color(0xFFF2B0B5);

  static const lightScheme = ColorScheme(
    brightness: Brightness.light,
    primary: plum,
    onPrimary: white,
    primaryContainer: softLavender,
    onPrimaryContainer: deepPlum,
    secondary: sage,
    onSecondary: white,
    secondaryContainer: softSage,
    onSecondaryContainer: deepSage,
    tertiary: deepBlush,
    onTertiary: softBlush,
    tertiaryContainer: softBlush,
    onTertiaryContainer: deepBlush,
    error: errorLight,
    onError: white,
    surface: warmIvory,
    onSurface: ink,
    onSurfaceVariant: mutedInk,
    surfaceContainerLowest: white,
    surfaceContainerLow: white,
    surfaceContainer: lavenderMist,
    surfaceContainerHigh: lavenderMist,
    surfaceContainerHighest: lavenderMist,
    outline: borderLight,
    outlineVariant: softLavender,
    inverseSurface: ink,
    onInverseSurface: warmIvory,
    inversePrimary: lavender,
  );

  static const darkScheme = ColorScheme(
    brightness: Brightness.dark,
    primary: lavender,
    onPrimary: darkestPlum,
    primaryContainer: deepPlum,
    onPrimaryContainer: softLavender,
    secondary: lightSage,
    onSecondary: plumNight,
    secondaryContainer: darkSage,
    onSecondaryContainer: softSage,
    tertiary: paleBlush,
    onTertiary: darkBlush,
    tertiaryContainer: darkBlush,
    onTertiaryContainer: paleBlush,
    error: errorDark,
    onError: plumNight,
    surface: plumNight,
    onSurface: moonlight,
    onSurfaceVariant: mutedMoonlight,
    surfaceContainerLowest: plumNight,
    surfaceContainerLow: plumNightCard,
    surfaceContainer: plumNightRaised,
    surfaceContainerHigh: plumNightRaised,
    surfaceContainerHighest: plumNightRaised,
    outline: borderDark,
    outlineVariant: deepPlum,
    inverseSurface: moonlight,
    onInverseSurface: plumNight,
    inversePrimary: plum,
  );
}
