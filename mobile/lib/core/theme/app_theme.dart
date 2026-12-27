import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_colors.dart';
import 'package:ovica/core/theme/app_spacing.dart';

/// The app-wide visual style, defined once so that every screen matches.
abstract final class AppTheme {
  static final ThemeData light = _build(AppColors.lightScheme);
  static final ThemeData dark = _build(AppColors.darkScheme);

  /// Only sizes, weights and spacing are set here. Flutter fills in the
  /// iPhone system font and a text colour that suits the theme.
  static const _textTheme = TextTheme(
    headlineLarge: TextStyle(
      fontSize: 32,
      fontWeight: FontWeight.w600,
      letterSpacing: -0.5,
    ),
    titleLarge: TextStyle(fontSize: 22, fontWeight: FontWeight.w600),
    titleMedium: TextStyle(fontSize: 18, fontWeight: FontWeight.w600),
    bodyLarge: TextStyle(fontSize: 16, height: 1.5, letterSpacing: 0),
    bodyMedium: TextStyle(fontSize: 14, letterSpacing: 0),
    bodySmall: TextStyle(letterSpacing: 0),
    labelLarge: TextStyle(fontSize: 14, fontWeight: FontWeight.w500),
    // Used by the tab labels. Extra spacing would split "Insights" across two
    // lines on narrow iPhones with large, bold text.
    labelMedium: TextStyle(letterSpacing: 0),
  );

  /// Builds both themes, so light and dark can only differ in colour.
  static ThemeData _build(ColorScheme colors) {
    const buttonSize = Size.fromHeight(56);
    const buttonText = TextStyle(fontSize: 17, fontWeight: FontWeight.w600);

    OutlineInputBorder inputBorder(Color color, {double width = 1}) {
      return OutlineInputBorder(
        borderRadius: AppShapes.input,
        borderSide: BorderSide(color: color, width: width),
      );
    }

    return ThemeData(
      colorScheme: colors,
      textTheme: _textTheme,
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: buttonSize,
          shape: AppShapes.button,
          textStyle: buttonText,
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          minimumSize: buttonSize,
          shape: AppShapes.button,
          textStyle: buttonText,
        ),
      ),
      cardTheme: CardThemeData(
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: AppShapes.card,
          side: BorderSide(color: colors.outlineVariant),
        ),
      ),
      inputDecorationTheme: InputDecorationThemeData(
        enabledBorder: inputBorder(colors.outline),
        focusedBorder: inputBorder(colors.primary, width: 2),
        errorBorder: inputBorder(colors.error),
        focusedErrorBorder: inputBorder(colors.error, width: 2),
      ),
    );
  }
}
