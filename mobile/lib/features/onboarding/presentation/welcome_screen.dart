import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/router/app_routes.dart';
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
                            const _Actions(),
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

/// The two buttons at the bottom of the screen.
class _Actions extends StatelessWidget {
  const _Actions();

  static const _signInMessage = 'Sign-in is coming soon!';

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        FilledButton(
          onPressed: () => _openHome(context),
          child: const Text('Get Started'),
        ),
        const SizedBox(height: AppSpacing.sm),
        // Builder provides a context for this button alone, which is needed
        // to find out where it is on the screen.
        Builder(
          builder: (buttonContext) => TextButton(
            onPressed: () => _showSignInMessage(context, buttonContext),
            child: const Text(
              'I already have an account',
              textAlign: TextAlign.center,
            ),
          ),
        ),
      ],
    );
  }

  void _openHome(BuildContext context) {
    // A SnackBar belongs to the whole app, not to one screen. Without this,
    // the sign-in message would still be showing on Home.
    ScaffoldMessenger.of(context)
      ..clearSnackBars()
      ..removeCurrentSnackBar();
    // `go` replaces this screen, so swiping back from Home does not return
    // here.
    context.go(AppRoutes.home);
  }

  /// Stands in for sign-in until it is built.
  ///
  /// A SnackBar normally sits at the bottom of the screen, on top of the
  /// buttons. This one floats just above them instead.
  Future<void> _showSignInMessage(
    BuildContext context,
    BuildContext buttonContext,
  ) async {
    // With large text the button can be partly off the screen. Scroll it into
    // view, then wait for the new layout before measuring.
    Scrollable.ensureVisible(
      buttonContext,
      alignmentPolicy: ScrollPositionAlignmentPolicy.keepVisibleAtEnd,
    );
    await WidgetsBinding.instance.endOfFrame;
    if (!context.mounted || !buttonContext.mounted) return;
    // Get Started may have been tapped in the meantime. This screen stays
    // around while Home slides in, so check that it is still the current one.
    if (ModalRoute.of(context)?.isCurrent != true) return;

    final screen = Scaffold.of(context).context;
    final safeArea = MediaQuery.viewPaddingOf(screen);
    double spaceAbove(BuildContext widget) {
      final box = widget.findRenderObject()! as RenderBox;
      return box.localToGlobal(Offset.zero).dy - safeArea.top - AppSpacing.sm;
    }

    // Above both buttons if there is room for a few lines of the largest
    // text. If not, directly above the sign-in button.
    var space = spaceAbove(context);
    if (space < 160) space = spaceAbove(buttonContext);

    ScaffoldMessenger.of(context)
      // Without this, repeated taps would queue the message several times.
      ..clearSnackBars()
      ..showSnackBar(
        SnackBar(
          behavior: SnackBarBehavior.floating,
          // Twice the usual time, as large text takes longer to read.
          duration: const Duration(seconds: 8),
          shape: const RoundedRectangleBorder(borderRadius: AppShapes.card),
          padding: const EdgeInsets.all(AppSpacing.md),
          margin: EdgeInsets.only(
            left: AppSpacing.lg,
            right: AppSpacing.lg,
            bottom:
                MediaQuery.sizeOf(screen).height - safeArea.vertical - space,
          ),
          // VoiceOver announces the label when the message appears. The scroll
          // view would hide the text from it, so the label is set here.
          content: Semantics(
            label: _signInMessage,
            excludeSemantics: true,
            child: ConstrainedBox(
              constraints: BoxConstraints(maxHeight: space - 2 * AppSpacing.md),
              // Scrolls in the rare case that the text is taller than the
              // space. Not primary, so that tapping the status bar scrolls
              // only the page.
              child: const SingleChildScrollView(
                primary: false,
                child: Text(_signInMessage, textAlign: TextAlign.center),
              ),
            ),
          ),
        ),
      );
  }
}
