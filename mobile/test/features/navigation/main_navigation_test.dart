import 'dart:io';

import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/features/cycle/presentation/cycle_screen.dart';
import 'package:ovica/features/home/presentation/home_screen.dart';
import 'package:ovica/features/insights/presentation/insights_screen.dart';
import 'package:ovica/features/navigation/presentation/main_navigation_screen.dart';
import 'package:ovica/features/onboarding/presentation/welcome_screen.dart';
import 'package:ovica/features/profile/presentation/profile_screen.dart';
import 'package:ovica/features/track/presentation/track_screen.dart';
import 'package:ovica/main.dart' as app;

/// The five tabs, in the order they should appear.
const tabs = [
  ('Home', HomeScreen),
  ('Cycle', CycleScreen),
  ('Track', TrackScreen),
  ('Insights', InsightsScreen),
  ('Profile', ProfileScreen),
];

/// A tab in the navigation bar, not the screen title with the same name.
Finder tab(String label) => find.widgetWithText(NavigationDestination, label);

int selectedIndex(WidgetTester tester) =>
    tester.widget<NavigationBar>(find.byType(NavigationBar)).selectedIndex;

Future<void> tapTab(WidgetTester tester, String label) async {
  await tester.tap(tab(label));
  await tester.pumpAndSettle();
}

/// Starts the real app and opens the main tabs, as a user would.
Future<void> openTabs(WidgetTester tester) async {
  app.main();
  await tester.pumpAndSettle();
  await tester.ensureVisible(find.text('Get Started'));
  await tester.pumpAndSettle();
  await tester.tap(find.text('Get Started'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('app starts on welcome, without the navigation bar', (
    tester,
  ) async {
    app.main();
    await tester.pumpAndSettle();

    expect(find.byType(WelcomeScreen), findsOneWidget);
    expect(find.byType(NavigationBar), findsNothing);
    expect(find.byType(ProviderScope), findsOneWidget);
  });

  testWidgets('Get Started opens Home and leaves welcome behind', (
    tester,
  ) async {
    await openTabs(tester);

    expect(find.byType(HomeScreen), findsOneWidget);
    expect(selectedIndex(tester), 0);
    // Not even kept underneath, so there is nothing to swipe back to.
    expect(find.byType(WelcomeScreen, skipOffstage: false), findsNothing);
  });

  testWidgets('shows the five destinations in order', (tester) async {
    await openTabs(tester);

    final labels = tester
        .widgetList<NavigationDestination>(find.byType(NavigationDestination))
        .map((destination) => destination.label);
    expect(labels, [for (final (label, _) in tabs) label]);
  });

  testWidgets('each tab opens its own screen and is marked as selected', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    await openTabs(tester);

    // Ends by going back to the first tab.
    for (final (label, screen) in [...tabs.skip(1), tabs.first]) {
      await tapTab(tester, label);

      expect(tester.takeException(), isNull);
      for (final (otherLabel, otherScreen) in tabs) {
        final isCurrent = otherLabel == label;
        expect(
          find.byType(otherScreen),
          isCurrent ? findsOneWidget : findsNothing,
        );
        // What VoiceOver announces, not just what is drawn.
        expect(
          tester.getSemantics(tab(otherLabel)),
          isSemantics(isSelected: isCurrent, isButton: true),
          reason: '$otherLabel while on $label',
        );
      }
      expect(find.byType(screen), findsOneWidget);
    }
    semantics.dispose();
  });

  testWidgets('a tab keeps its scroll position while another is open', (
    tester,
  ) async {
    // Small and enlarged, so that the short placeholder text can scroll.
    tester.view.physicalSize = const Size(320, 400);
    tester.view.devicePixelRatio = 1;
    tester.platformDispatcher.textScaleFactorTestValue = 3;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    await openTabs(tester);
    await tapTab(tester, 'Track');

    double scrollOffset() => tester
        .state<ScrollableState>(
          find.descendant(
            of: find.byType(TrackScreen),
            matching: find.byType(Scrollable),
          ),
        )
        .position
        .pixels;

    await tester.drag(find.byType(TrackScreen), const Offset(0, -100));
    await tester.pumpAndSettle();
    final offset = scrollOffset();
    expect(offset, greaterThan(0));

    await tapTab(tester, 'Home');
    await tapTab(tester, 'Track');
    expect(scrollOffset(), offset);
  });

  // The real tabs have only one screen each so far. This gives them a second
  // one, to test the real MainNavigationScreen with some history to keep.
  testWidgets('switching keeps a tab\'s place; tapping it again resets it', (
    tester,
  ) async {
    final router = GoRouter(
      initialLocation: '/0/details',
      routes: [
        StatefulShellRoute.indexedStack(
          builder: (context, state, shell) =>
              MainNavigationScreen(navigationShell: shell),
          branches: [
            for (var i = 0; i < tabs.length; i++)
              StatefulShellBranch(
                routes: [
                  GoRoute(
                    path: '/$i',
                    builder: (context, state) => Text('first $i'),
                    routes: [
                      GoRoute(
                        path: 'details',
                        builder: (context, state) => Text('details $i'),
                      ),
                    ],
                  ),
                ],
              ),
          ],
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.pumpAndSettle();
    expect(find.text('details 0'), findsOneWidget);

    await tapTab(tester, 'Cycle');
    expect(find.text('first 1'), findsOneWidget);
    await tapTab(tester, 'Home');
    expect(find.text('details 0'), findsOneWidget);

    await tapTab(tester, 'Home');
    expect(find.text('first 0'), findsOneWidget);
    expect(find.text('details 0'), findsNothing);
  });

  testWidgets('changing appearance updates the tabs and keeps the user there', (
    tester,
  ) async {
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.light;
    await openTabs(tester);
    await tapTab(tester, 'Insights');

    for (final brightness in [Brightness.dark, Brightness.light]) {
      tester.platformDispatcher.platformBrightnessTestValue = brightness;
      await tester.pumpAndSettle();

      final context = tester.element(find.byType(InsightsScreen));
      expect(Theme.of(context).brightness, brightness);
      expect(selectedIndex(tester), 3);
      // On iOS this describes the area behind the icons, so dark means
      // light icons.
      expect(SystemChrome.latestStyle!.statusBarBrightness, brightness);
    }
  }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));

  for (final brightness in Brightness.values) {
    testWidgets('tabs are accessible in ${brightness.name} mode', (
      tester,
    ) async {
      final semantics = tester.ensureSemantics();
      tester.platformDispatcher.platformBrightnessTestValue = brightness;
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await openTabs(tester);

      for (final (label, _) in tabs) {
        await tapTab(tester, label);
        await expectLater(tester, meetsGuideline(textContrastGuideline));
        await expectLater(tester, meetsGuideline(iOSTapTargetGuideline));
        await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
      }
      semantics.dispose();
    });
  }

  testWidgets('bar stays above the home indicator on a small iPhone', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(320, 568);
    tester.view.devicePixelRatio = 1;
    tester.view.padding = const FakeViewPadding(top: 47, bottom: 34);
    tester.platformDispatcher.textScaleFactorTestValue = 3.2;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    await openTabs(tester);

    for (final (label, screen) in tabs) {
      await tapTab(tester, label);
      expect(tester.takeException(), isNull);
      expect(tester.getRect(tab(label)).bottom, lessThanOrEqualTo(568 - 34));
      final title = find.descendant(
        of: find.byType(screen),
        matching: find.text(label),
      );
      expect(tester.getRect(title).top, greaterThanOrEqualTo(47));
    }
  });

  // Tests normally draw every letter as a wide square, which never fits. This
  // one needs the real shapes of Apple's system font, which every Mac has.
  final appleFont = File('/System/Library/Fonts/SFNS.ttf');

  testWidgets(
    'tab labels stay on one line on a narrow iPhone with large, bold text',
    (tester) async {
      tester.view.physicalSize = const Size(320, 568);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 3.2;
      tester.platformDispatcher.accessibilityFeaturesTestValue =
          const FakeAccessibilityFeatures(boldText: true);
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await openTabs(tester);

      RenderParagraph paragraph(String label) => tester.renderObject(
        find.descendant(of: tab(label), matching: find.text(label)),
      );

      // Loads Apple's font under the name that the labels ask for.
      final fontName = paragraph('Insights').text.style!.fontFamily!;
      await tester.runAsync(() async {
        final bytes = await appleFont.readAsBytes();
        final loader = FontLoader(fontName)
          ..addFont(Future.value(ByteData.sublistView(bytes)));
        await loader.load();
      });
      await tester.pumpAndSettle();

      for (final (label, _) in tabs) {
        final text = paragraph(label);
        expect(text.text.style!.fontWeight, FontWeight.bold);
        // Flutter's own size for enlarged tab labels, not reduced by Ovica.
        expect(text.textScaler.scale(10), closeTo(13, 0.01));
        expect(
          text.getMaxIntrinsicWidth(double.infinity),
          lessThanOrEqualTo(text.constraints.maxWidth),
          reason: '"$label" fits on one line',
        );
      }
    },
    skip: !appleFont.existsSync(),
  );
}
