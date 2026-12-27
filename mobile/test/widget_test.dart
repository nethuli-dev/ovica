import 'package:flutter/foundation.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_colors.dart';
import 'package:ovica/core/theme/app_theme.dart';
import 'package:ovica/features/home/presentation/home_screen.dart';
import 'package:ovica/features/onboarding/presentation/welcome_screen.dart';
import 'package:ovica/main.dart';

void main() {
  // Each theme is built only once, for the platform in use at that moment.
  // Tests pretend to be Android unless told otherwise, so build them now as an
  // iPhone would. Status bar taps, for example, only work with an iOS theme.
  debugDefaultTargetPlatformOverride = TargetPlatform.iOS;
  AppTheme.light;
  AppTheme.dark;
  debugDefaultTargetPlatformOverride = null;

  final getStarted = find.widgetWithText(FilledButton, 'Get Started');
  final existingAccount = find.widgetWithText(
    TextButton,
    'I already have an account',
  );

  testWidgets('app launches on the Ovica welcome screen', (tester) async {
    await tester.pumpWidget(const OvicaApp());

    expect(tester.takeException(), isNull);
    expect(find.byType(WelcomeScreen), findsOneWidget);
    expect(find.text('Ovica'), findsOneWidget);
    expect(find.text('Welcome to Ovica'), findsOneWidget);
  });

  testWidgets('description mentions what Ovica helps track', (tester) async {
    await tester.pumpWidget(const OvicaApp());

    expect(
      find.textContaining('track your cycles, symptoms and everyday wellness'),
      findsOneWidget,
    );
  });

  testWidgets('both actions are enabled', (tester) async {
    await tester.pumpWidget(const OvicaApp());

    expect(tester.widget<FilledButton>(getStarted).enabled, isTrue);
    expect(tester.widget<TextButton>(existingAccount).enabled, isTrue);
  });

  testWidgets('sign-in shows a coming soon message and stays on welcome', (
    tester,
  ) async {
    await tester.pumpWidget(const OvicaApp());
    expect(find.text('Sign-in is coming soon!'), findsNothing);

    await tester.tap(existingAccount);
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(
      find.widgetWithText(SnackBar, 'Sign-in is coming soon!'),
      findsOneWidget,
    );
    expect(find.byType(WelcomeScreen), findsOneWidget);
  });

  testWidgets('sign-in message disappears after 8 seconds', (tester) async {
    await tester.pumpWidget(const OvicaApp());
    await tester.tap(existingAccount);
    await tester.pumpAndSettle();
    await tester.pump(const Duration(seconds: 7));
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsOneWidget);

    // It shows for 8 seconds, then animates away.
    await tester.pump(const Duration(seconds: 1));
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsNothing);
  });

  testWidgets('repeated sign-in taps do not queue more messages', (
    tester,
  ) async {
    await tester.pumpWidget(const OvicaApp());
    await tester.tap(existingAccount);
    await tester.pumpAndSettle();

    // Quick taps, while the first message is still animating away.
    for (var i = 0; i < 4; i++) {
      await tester.tap(existingAccount);
      await tester.pump(const Duration(milliseconds: 20));
    }
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsOneWidget);

    // Once that message times out, no other one takes its place.
    await tester.pump(const Duration(seconds: 8));
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsNothing);
  });

  testWidgets('Get Started dismisses the sign-in message', (tester) async {
    await tester.pumpWidget(const OvicaApp());
    await tester.tap(existingAccount);
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsOneWidget);

    await tester.tap(getStarted);
    await tester.pump();
    expect(find.byType(SnackBar), findsNothing);

    await tester.pumpAndSettle();
    expect(find.byType(HomeScreen), findsOneWidget);
    expect(find.byType(SnackBar), findsNothing);
  });

  // Each case is two taps so close together that the first has no time to
  // finish: in the same frame, or one frame apart.
  for (final (name, signInFirst, gap) in [
    ('sign-in then Get Started, same frame', true, Duration.zero),
    ('Get Started then sign-in, same frame', false, Duration.zero),
    ('sign-in then Get Started', true, const Duration(milliseconds: 16)),
    ('Get Started then sign-in', false, const Duration(milliseconds: 16)),
  ]) {
    testWidgets('rapid taps never show the message on Home: $name', (
      tester,
    ) async {
      await tester.pumpWidget(const OvicaApp());
      final signInAt = tester.getCenter(existingAccount);
      final startAt = tester.getCenter(getStarted);

      await tester.tapAt(signInFirst ? signInAt : startAt);
      if (gap > Duration.zero) await tester.pump(gap);
      await tester.tapAt(signInFirst ? startAt : signInAt);

      // Checked while Home is still sliding in, and after it has arrived.
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(find.byType(SnackBar), findsNothing);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.byType(HomeScreen), findsOneWidget);
      expect(find.byType(SnackBar), findsNothing);
    });
  }

  for (final textScale in [1.0, 3.2]) {
    testWidgets('VoiceOver announces the whole message, text x$textScale', (
      tester,
    ) async {
      final semantics = tester.ensureSemantics();
      tester.platformDispatcher.textScaleFactorTestValue = textScale;
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await tester.pumpWidget(const OvicaApp());
      await tester.ensureVisible(existingAccount);
      await tester.pumpAndSettle();
      await tester.tap(existingAccount);
      await tester.pumpAndSettle();

      // iOS reads out the label of a live region when it appears, so the
      // label must be on the live region itself and not on a part inside it.
      expect(
        tester.getSemantics(find.text('Sign-in is coming soon!')),
        isSemantics(isLiveRegion: true, label: 'Sign-in is coming soon!'),
      );
      semantics.dispose();
    });
  }

  testWidgets(
    'a message too tall for its card scrolls to its last line, by itself',
    (tester) async {
      tester.view.physicalSize = const Size(320, 568);
      tester.view.devicePixelRatio = 1;
      tester.view.padding = const FakeViewPadding(top: 20);
      tester.view.viewPadding = const FakeViewPadding(top: 20);
      tester.platformDispatcher.textScaleFactorTestValue = 3.2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await tester.pumpWidget(const OvicaApp());
      await tester.ensureVisible(existingAccount);
      await tester.pumpAndSettle();
      await tester.tap(existingAccount);
      await tester.pumpAndSettle();

      final card = find.descendant(
        of: find.byType(SnackBar),
        matching: find.byType(Scrollable),
      );
      final text = find.text('Sign-in is coming soon!');
      final page = tester
          .state<ScrollableState>(find.byType(Scrollable).first)
          .position;
      final message = tester.state<ScrollableState>(card).position;
      expect(
        tester.getRect(text).bottom,
        greaterThan(tester.getRect(card).bottom),
      );

      await tester.drag(card, Offset(0, -message.maxScrollExtent - 50));
      await tester.pumpAndSettle();
      expect(
        tester.getRect(text).bottom,
        lessThanOrEqualTo(tester.getRect(card).bottom),
      );
      final messageOffset = message.pixels;
      expect(messageOffset, greaterThan(0));
      expect(page.pixels, greaterThan(0));

      // What iOS sends when the status bar is tapped: scroll the page to the
      // top. The message is not part of the page, so it should not move.
      await tester.binding.defaultBinaryMessenger.handlePlatformMessage(
        SystemChannels.statusBar.name,
        SystemChannels.statusBar.codec.encodeMethodCall(
          const MethodCall('handleScrollToTop'),
        ),
        (_) {},
      );
      await tester.pumpAndSettle();
      expect(page.pixels, 0);
      expect(message.pixels, messageOffset);
    },
    variant: TargetPlatformVariant.only(TargetPlatform.iOS),
  );

  testWidgets('counter demo is gone', (tester) async {
    await tester.pumpWidget(const OvicaApp());

    expect(find.byType(FloatingActionButton), findsNothing);
    expect(find.byIcon(Icons.add), findsNothing);
    expect(find.textContaining('pushed the button'), findsNothing);
    expect(find.text('0'), findsNothing);
  });

  // Flutter reports a layout overflow as an exception, which fails the test.
  for (final (name, size, textScale) in [
    ('small iPhone', const Size(320, 568), 1.0),
    ('small iPhone with large text', const Size(320, 568), 2.0),
    ('large iPhone', const Size(440, 956), 1.0),
    ('wide screen', const Size(1024, 600), 1.0),
  ]) {
    testWidgets('layout fits and actions are reachable: $name', (tester) async {
      tester.view.physicalSize = size;
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = textScale;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearAllTestValues);

      await tester.pumpWidget(const OvicaApp());
      expect(tester.takeException(), isNull);

      await tester.ensureVisible(existingAccount);
      await tester.pumpAndSettle();
      expect(getStarted.hitTestable(), findsOneWidget);
      expect(existingAccount.hitTestable(), findsOneWidget);
    });
  }

  group('light and dark appearance', () {
    Brightness appBrightness(WidgetTester tester) =>
        Theme.of(tester.element(find.byType(WelcomeScreen))).brightness;

    testWidgets('app and status bar follow the iPhone setting while running', (
      tester,
    ) async {
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await tester.pumpWidget(const OvicaApp());

      // On iOS, statusBarBrightness describes the area behind the icons,
      // so Brightness.dark means light icons.
      for (final brightness in [
        Brightness.light,
        Brightness.dark,
        Brightness.light,
      ]) {
        tester.platformDispatcher.platformBrightnessTestValue = brightness;
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(appBrightness(tester), brightness);
        expect(SystemChrome.latestStyle!.statusBarBrightness, brightness);
      }
    }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));

    for (final (brightness, buttonColor) in [
      (Brightness.light, AppColors.plum),
      (Brightness.dark, AppColors.lavender),
    ]) {
      testWidgets('welcome screen is accessible in ${brightness.name} mode', (
        tester,
      ) async {
        final semantics = tester.ensureSemantics();
        tester.platformDispatcher.platformBrightnessTestValue = brightness;
        addTearDown(tester.platformDispatcher.clearAllTestValues);
        await tester.pumpWidget(const OvicaApp());
        await tester.pumpAndSettle();

        expect(appBrightness(tester), brightness);
        expect(find.text('Welcome to Ovica'), findsOneWidget);
        final button = tester.widget<Material>(
          find.descendant(of: getStarted, matching: find.byType(Material)),
        );
        expect(button.color, buttonColor);

        // Checks the pixels actually drawn, not just the theme's values.
        await expectLater(tester, meetsGuideline(textContrastGuideline));
        await expectLater(tester, meetsGuideline(iOSTapTargetGuideline));
        await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
        semantics.dispose();
      });
    }

    testWidgets('dark mode fits a small iPhone with large text', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 568);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearAllTestValues);

      await tester.pumpWidget(const OvicaApp());
      expect(tester.takeException(), isNull);

      await tester.ensureVisible(existingAccount);
      await tester.pumpAndSettle();
      expect(getStarted.hitTestable(), findsOneWidget);
      expect(existingAccount.hitTestable(), findsOneWidget);
    });
  });

  group('heading never splits a word', () {
    for (final (size, textScale, boldText) in [
      (const Size(320, 568), 1.0, false),
      (const Size(320, 568), 3.2, false),
      (const Size(402, 874), 3.2, false),
      (const Size(402, 874), 3.2, true),
      (const Size(440, 956), 3.2, false),
    ]) {
      testWidgets('${size.width} wide, text x$textScale, bold: $boldText', (
        tester,
      ) async {
        tester.view.physicalSize = size;
        tester.view.devicePixelRatio = 1;
        tester.platformDispatcher.textScaleFactorTestValue = textScale;
        tester.platformDispatcher.accessibilityFeaturesTestValue =
            FakeAccessibilityFeatures(boldText: boldText);
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearAllTestValues);

        await tester.pumpWidget(const OvicaApp());
        expect(tester.takeException(), isNull);

        const heading = 'Welcome to Ovica';
        final paragraph = tester.renderObject<RenderParagraph>(
          find.text(heading),
        );
        for (final word in heading.split(' ')) {
          final start = heading.indexOf(word);
          final boxes = paragraph.getBoxesForSelection(
            TextSelection(baseOffset: start, extentOffset: start + word.length),
          );
          final lines = boxes.map((box) => box.top).toSet();
          expect(lines, hasLength(1), reason: '"$word" is on one line');
          expect(boxes.first.left, greaterThanOrEqualTo(0));
          expect(boxes.last.right, lessThanOrEqualTo(paragraph.size.width));
        }

        // The user's text size is applied in full, never capped.
        expect(paragraph.textScaler.scale(10), closeTo(10 * textScale, 0.01));

        await tester.ensureVisible(existingAccount);
        await tester.pumpAndSettle();
        expect(existingAccount.hitTestable(), findsOneWidget);
      });
    }

    testWidgets('normal text size keeps the approved 32 point heading', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(402, 874);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(const OvicaApp());

      final heading = tester.widget<Text>(find.text('Welcome to Ovica'));
      expect(heading.style!.fontSize, 32);
    });
  });

  // Tests draw every letter as a wide square, so enlarged text takes up more
  // space here than on a real iPhone. That makes these checks stricter.
  group('sign-in message leaves the sign-in button visible', () {
    for (final (
          name,
          size,
          padding,
          textScale,
          startsPartlyHidden,
          coversGetStarted,
        )
        in [
          ('iPhone 17', const Size(402, 874), (62.0, 34.0), 1.0, false, false),
          ('iPhone 17', const Size(402, 874), (62.0, 34.0), 3.2, true, false),
          ('iPhone SE', const Size(375, 667), (20.0, 0.0), 1.0, false, false),
          ('iPhone SE', const Size(375, 667), (20.0, 0.0), 3.2, true, false),
          (
            'smallest iPhone',
            const Size(320, 568),
            (20.0, 0.0),
            1.0,
            true,
            false,
          ),
          (
            'smallest iPhone',
            const Size(320, 568),
            (20.0, 0.0),
            2.0,
            true,
            false,
          ),
          // The buttons fill the screen here, so the message has to cover one.
          (
            'smallest iPhone',
            const Size(320, 568),
            (20.0, 0.0),
            3.2,
            true,
            true,
          ),
        ]) {
      testWidgets('$name, text x$textScale', (tester) async {
        final (top, bottom) = padding;
        tester.view.physicalSize = size;
        tester.view.devicePixelRatio = 1;
        tester.view.padding = FakeViewPadding(top: top, bottom: bottom);
        tester.view.viewPadding = FakeViewPadding(top: top, bottom: bottom);
        tester.platformDispatcher.textScaleFactorTestValue = textScale;
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearAllTestValues);
        await tester.pumpWidget(const OvicaApp());

        // With large text the button starts below the screen. Scroll until
        // only its top edge shows, then tap that. Bringing the rest into view
        // is the app's job, so the test must not do it.
        final visibleBottom = size.height - bottom;
        final hiddenBy =
            tester.getRect(existingAccount).top - (visibleBottom - 40);
        if (hiddenBy > 0) {
          final page = tester.state<ScrollableState>(
            find.byType(Scrollable).first,
          );
          page.position.jumpTo(hiddenBy);
          await tester.pumpAndSettle();
        }
        final before = tester.getRect(existingAccount);
        expect(before.bottom > visibleBottom, startsPartlyHidden);
        await tester.tapAt(before.topCenter + const Offset(0, 20));
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        final message = tester.getRect(
          find
              .descendant(
                of: find.byType(SnackBar),
                matching: find.byType(Material),
              )
              .first,
        );
        final button = tester.getRect(existingAccount);
        final safeArea = Rect.fromLTRB(
          0,
          top,
          size.width,
          size.height - bottom,
        );
        expect(message.overlaps(button), isFalse);
        expect(safeArea.expandToInclude(button), safeArea);
        expect(safeArea.expandToInclude(message), safeArea);
        expect(message.overlaps(tester.getRect(getStarted)), coversGetStarted);

        // The user's text size is applied in full, never capped.
        final text = tester.renderObject<RenderParagraph>(
          find.text('Sign-in is coming soon!'),
        );
        expect(text.textScaler.scale(10), closeTo(10 * textScale, 0.01));

        // Still tappable, without the message in the way.
        expect(existingAccount.hitTestable(), findsOneWidget);
      });
    }
  });
}
