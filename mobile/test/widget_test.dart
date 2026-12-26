import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_colors.dart';
import 'package:ovica/features/onboarding/presentation/welcome_screen.dart';
import 'package:ovica/main.dart';

void main() {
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

  testWidgets('both actions are enabled and stay on this screen for now', (
    tester,
  ) async {
    await tester.pumpWidget(const OvicaApp());

    expect(tester.widget<FilledButton>(getStarted).enabled, isTrue);
    expect(tester.widget<TextButton>(existingAccount).enabled, isTrue);

    await tester.tap(getStarted);
    await tester.tap(existingAccount);
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.byType(WelcomeScreen), findsOneWidget);
  });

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
}
