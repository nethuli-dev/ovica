import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_spacing.dart';

/// The first screen a new user sees.
class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  static const _heading = 'Welcome to Ovica';

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;

    // Sets the clock and battery icons to contrast with the background: dark
    // icons in the light theme and light icons in the dark theme.
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: theme.brightness == Brightness.dark
          ? SystemUiOverlayStyle.light
          : SystemUiOverlayStyle.dark,
      child: Scaffold(
        body: SafeArea(
          // Fills the screen when there is room, and scrolls when there is
          // not (small iPhones or large accessibility text sizes).
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: LayoutBuilder(
                builder: (context, constraints) => CustomScrollView(
                  slivers: [
                    SliverFillRemaining(
                      hasScrollBody: false,
                      child: Padding(
                        padding: const EdgeInsets.all(AppSpacing.lg),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            const Spacer(),
                            const _BrandMark(),
                            const SizedBox(height: AppSpacing.xl),
                            Text(
                              _heading,
                              textAlign: TextAlign.center,
                              style: _headingStyle(
                                context,
                                constraints.maxWidth - 2 * AppSpacing.lg,
                              ),
                            ),
                            const SizedBox(height: AppSpacing.md),
                            Text(
                              'A calm, supportive place to track your cycles, '
                              'symptoms and everyday wellness.',
                              textAlign: TextAlign.center,
                              style: theme.textTheme.bodyLarge?.copyWith(
                                color: colors.onSurfaceVariant,
                              ),
                            ),
                            const SizedBox(height: AppSpacing.xl),
                            const Spacer(),
                            // Presentation-only in M0: the empty callbacks keep
                            // the buttons enabled until navigation is added.
                            FilledButton(
                              onPressed: () {},
                              child: const Text('Get Started'),
                            ),
                            const SizedBox(height: AppSpacing.sm),
                            TextButton(
                              onPressed: () {},
                              child: const Text(
                                'I already have an account',
                                textAlign: TextAlign.center,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  /// The normal heading style, unless its longest word is wider than
  /// [maxWidth]. Flutter would then split that word across two lines, so this
  /// uses the largest font size at which the whole word fits.
  ///
  /// The user's text size setting is always applied in full on top of this.
  TextStyle _headingStyle(BuildContext context, double maxWidth) {
    final style = Theme.of(context).textTheme.headlineLarge!;
    final painter = TextPainter(
      text: TextSpan(
        text: _heading,
        // Matches the iPhone's Bold Text setting, which makes words wider.
        style: MediaQuery.boldTextOf(context)
            ? style.copyWith(fontWeight: FontWeight.bold)
            : style,
      ),
      textDirection: Directionality.of(context),
      textScaler: MediaQuery.textScalerOf(context),
    )..layout();
    // The narrowest the text can be without splitting a word.
    final longestWord = painter.minIntrinsicWidth;
    painter.dispose();

    if (longestWord <= maxWidth) return style;
    return style.copyWith(
      fontSize: (style.fontSize! * maxWidth / longestWord).floorToDouble(),
    );
  }
}

/// A simple logo built from shapes and a built-in icon, so no image is needed.
class _BrandMark extends StatelessWidget {
  const _BrandMark();

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;

    return Column(
      children: [
        Container(
          width: 128,
          height: 128,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: colors.primaryContainer,
            shape: BoxShape.circle,
          ),
          child: Container(
            width: 88,
            height: 88,
            decoration: BoxDecoration(
              color: colors.secondaryContainer,
              shape: BoxShape.circle,
            ),
            child: Icon(Icons.spa_outlined, size: 44, color: colors.secondary),
          ),
        ),
        const SizedBox(height: AppSpacing.md),
        Text(
          'Ovica',
          style: theme.textTheme.titleLarge?.copyWith(
            color: colors.primary,
            letterSpacing: 2,
          ),
        ),
      ],
    );
  }
}
