import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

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
}
