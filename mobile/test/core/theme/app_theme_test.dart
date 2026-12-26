import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_colors.dart';
import 'package:ovica/core/theme/app_spacing.dart';
import 'package:ovica/core/theme/app_theme.dart';

/// The WCAG contrast ratio: 1 means identical, 21 means black on white.
double contrast(Color a, Color b) {
  final first = a.computeLuminance();
  final second = b.computeLuminance();
  return (max(first, second) + 0.05) / (min(first, second) + 0.05);
}

void main() {
  // Tests pretend to be Android unless told otherwise, and each theme is built
  // only once. Build them as an iPhone would, so they get the iPhone font.
  debugDefaultTargetPlatformOverride = TargetPlatform.iOS;
  final lightTheme = AppTheme.light;
  final darkTheme = AppTheme.dark;
  debugDefaultTargetPlatformOverride = null;

  test('contrast helper matches known WCAG values', () {
    expect(contrast(Colors.black, Colors.white), closeTo(21, 0.01));
    expect(contrast(Colors.white, Colors.white), 1);
  });

  test('brand colours fill the approved roles', () {
    final light = lightTheme.colorScheme;
    final dark = darkTheme.colorScheme;

    expect(light.brightness, Brightness.light);
    expect(light.primary, AppColors.plum);
    expect(light.surface, AppColors.warmIvory);
    expect(light.secondary, AppColors.sage);

    expect(dark.brightness, Brightness.dark);
    expect(dark.primary, AppColors.lavender);
    expect(dark.surface, AppColors.plumNight);
    expect(dark.secondary, AppColors.lightSage);
  });

  for (final (name, theme) in [('light', lightTheme), ('dark', darkTheme)]) {
    group('$name theme', () {
      final c = theme.colorScheme;
      final backgrounds = {
        'background': c.surface,
        'card': c.surfaceContainerLow,
        'raised': c.surfaceContainer,
        'raised high': c.surfaceContainerHigh,
        'raised highest': c.surfaceContainerHighest,
      };

      test('text has at least 4.5:1 contrast', () {
        final pairs = <String, (Color, Color)>{
          for (final MapEntry(key: where, value: background)
              in backgrounds.entries) ...{
            'main text on $where': (c.onSurface, background),
            'secondary text on $where': (c.onSurfaceVariant, background),
            'primary on $where': (c.primary, background),
            'sage on $where': (c.secondary, background),
            'blush on $where': (c.tertiary, background),
            'error on $where': (c.error, background),
          },
          'on primary': (c.onPrimary, c.primary),
          'on primary container': (c.onPrimaryContainer, c.primaryContainer),
          'on sage': (c.onSecondary, c.secondary),
          'on sage container': (c.onSecondaryContainer, c.secondaryContainer),
          'on blush': (c.onTertiary, c.tertiary),
          'on blush container': (c.onTertiaryContainer, c.tertiaryContainer),
          'on error': (c.onError, c.error),
          'message text': (c.onInverseSurface, c.inverseSurface),
          'message action': (c.inversePrimary, c.inverseSurface),
        };

        for (final MapEntry(key: pair, value: (text, background))
            in pairs.entries) {
          expect(
            contrast(text, background),
            greaterThanOrEqualTo(4.5),
            reason: pair,
          );
        }
      });

      test('input borders and icons have at least 3:1 contrast', () {
        final input = theme.inputDecorationTheme;

        for (final MapEntry(key: where, value: background)
            in backgrounds.entries) {
          for (final (state, border) in [
            ('enabled', input.enabledBorder),
            ('focused', input.focusedBorder),
            ('error', input.errorBorder),
            ('focused error', input.focusedErrorBorder),
          ]) {
            expect(
              contrast(border!.borderSide.color, background),
              greaterThanOrEqualTo(3),
              reason: '$state input border on $where',
            );
          }
        }
        expect(
          contrast(c.secondary, c.secondaryContainer),
          greaterThanOrEqualTo(3),
          reason: 'sage icon on sage container',
        );
      });
    });
  }

  testWidgets('text styles use the iPhone system font and approved sizes', (
    tester,
  ) async {
    for (final theme in [lightTheme, darkTheme]) {
      await tester.pumpWidget(
        MaterialApp(theme: theme, home: const Scaffold()),
      );
      await tester.pumpAndSettle();
      final text = Theme.of(tester.element(find.byType(Scaffold))).textTheme;

      expect(text.headlineLarge!.fontFamily, 'CupertinoSystemDisplay');
      expect(text.bodyLarge!.fontFamily, 'CupertinoSystemText');
      expect(text.headlineLarge!.fontSize, 32);
      expect(text.titleLarge!.fontSize, 22);
      expect(text.titleMedium!.fontSize, 18);
      expect(text.bodyLarge!.fontSize, 16);
      expect(text.bodyMedium!.fontSize, 14);
      expect(text.labelLarge!.fontSize, 14);
      for (final body in [text.bodyLarge, text.bodyMedium, text.bodySmall]) {
        expect(body!.letterSpacing, 0);
      }
    }
  }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));

  test('light and dark share the same shapes and button styles', () {
    for (final theme in [lightTheme, darkTheme]) {
      final button = theme.filledButtonTheme.style!;
      expect(button.shape!.resolve({}), AppShapes.button);
      expect(button.minimumSize!.resolve({})!.height, 56);
      expect(button.textStyle!.resolve({})!.fontSize, 17);

      final card = theme.cardTheme.shape! as RoundedRectangleBorder;
      expect(card.borderRadius, AppShapes.card);
    }
  });
}
