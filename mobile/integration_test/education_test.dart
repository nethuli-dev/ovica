import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/features/education/presentation/education_widgets.dart';
import 'package:ovica/main.dart' as app;

/// The educational journey on the iOS simulator, with the real backend and
/// its real content. Start the backend first. Then, from mobile/:
///
///     flutter test integration_test/education_test.dart -d DEVICE_ID
void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  const topics = [
    'About PCOS',
    'Symptoms',
    'Causes and risk factors',
    'How PCOS is diagnosed',
    'Fertility and pregnancy',
    'Long-term health and wellbeing',
  ];
  final notice = find.text(EducationNotice.text);

  /// Waits for a real reply, which pumpAndSettle alone does not do.
  Future<void> waitFor(WidgetTester tester, Finder finder) async {
    for (var i = 0; i < 100 && finder.evaluate().isEmpty; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    await tester.pumpAndSettle();
    expect(finder, findsWidgets);
  }

  /// Leaves the screen still for a moment, so that a person can see it.
  Future<void> show(WidgetTester tester) =>
      tester.pump(const Duration(seconds: 2));

  Future<void> tap(WidgetTester tester, Finder finder) async {
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
  }

  testWidgets('home, every topic, its article and its sources', (tester) async {
    app.main();
    await tester.pumpAndSettle();
    await tap(tester, find.text('Get Started'));
    await tester.pumpAndSettle();
    await show(tester);
    await tap(tester, find.text('Learn about PCOS'));
    await waitFor(tester, find.text(topics.first));
    expect(notice.hitTestable(), findsOneWidget);
    await show(tester);
    for (final topic in topics) {
      expect(find.text(topic), findsOneWidget);
    }

    for (final topic in topics) {
      await tap(tester, find.text(topic));
      await waitFor(tester, find.text('Sources'));
      expect(notice.hitTestable(), findsOneWidget);
      await show(tester);
      await tester.ensureVisible(find.text('Sources'));
      await tester.pumpAndSettle();
      expect(find.textContaining('https://'), findsWidgets);
      await show(tester);
      await tester.pageBack();
      await tester.pumpAndSettle();
    }

    await tap(tester, find.text('Search the articles'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'insulin');
    await tap(tester, find.widgetWithText(FilledButton, 'Search'));
    await waitFor(tester, find.text('Androgens and insulin'));
    await show(tester);
    // Opened again, because on a simulator enterText works only once for each
    // field: the test keyboard does not notice that the field lost its focus.
    await tester.pageBack();
    await tester.pumpAndSettle();
    await tap(tester, find.text('Search the articles'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'bicycle');
    await tap(tester, find.widgetWithText(FilledButton, 'Search'));
    await waitFor(tester, find.text('Nothing found'));
    await show(tester);
  });
}
