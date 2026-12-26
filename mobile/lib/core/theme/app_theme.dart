import 'package:material_ui/material_ui.dart';

/// Ovica's brand colours. Screens should read these through
/// `Theme.of(context).colorScheme` rather than using them directly.
abstract final class AppColors {
  static const plum = Color(0xFF5F4B7D);
  static const softLavender = Color(0xFFE8DFF3);
  static const sage = Color(0xFF55705A);
  static const softSage = Color(0xFFDCE7DA);
  static const warmIvory = Color(0xFFFCF8F1);
  static const ink = Color(0xFF2E2838);
  static const mutedInk = Color(0xFF5F586B);
}

/// The app-wide visual style, defined once so that every screen matches.
abstract final class AppTheme {
  static final ThemeData light = _buildLight();

  static ThemeData _buildLight() {
    final colorScheme = ColorScheme.fromSeed(seedColor: AppColors.plum)
        .copyWith(
          primary: AppColors.plum,
          onPrimary: Colors.white,
          primaryContainer: AppColors.softLavender,
          onPrimaryContainer: AppColors.plum,
          secondary: AppColors.sage,
          onSecondary: Colors.white,
          secondaryContainer: AppColors.softSage,
          onSecondaryContainer: AppColors.sage,
          surface: AppColors.warmIvory,
          onSurface: AppColors.ink,
          onSurfaceVariant: AppColors.mutedInk,
        );

    const buttonSize = Size.fromHeight(56);
    const buttonShape = StadiumBorder();
    const buttonText = TextStyle(fontSize: 17, fontWeight: FontWeight.w600);

    return ThemeData(
      colorScheme: colorScheme,
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: buttonSize,
          shape: buttonShape,
          textStyle: buttonText,
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          minimumSize: buttonSize,
          shape: buttonShape,
          textStyle: buttonText,
        ),
      ),
    );
  }
}
