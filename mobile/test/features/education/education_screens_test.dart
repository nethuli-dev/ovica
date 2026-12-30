import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_theme.dart';
import 'package:ovica/features/education/domain/education.dart';
import 'package:ovica/features/education/presentation/article_screen.dart';
import 'package:ovica/features/education/presentation/education_providers.dart';
import 'package:ovica/features/education/presentation/education_widgets.dart';
import 'package:ovica/features/education/presentation/search_screen.dart';
import 'package:ovica/features/education/presentation/topics_screen.dart';
import 'package:ovica/features/home/presentation/home_screen.dart';
import 'package:ovica/main.dart';

final _source = Source(
  id: 'nhs',
  publisher: 'Example publisher',
  title: 'Example page title',
  url: 'https://example.org/a-long-address/that-has-to-wrap-on-small-screens',
  conditionName: 'PMOS',
  pageDate: 'Last reviewed 30 June 2026',
  checkedOn: DateTime(2026, 12, 28),
  attribution: 'Licence wording from the source.',
);

final _passage = Passage(
  articleSlug: 'topic-1',
  heading: 'Example heading',
  text: 'Example passage text, long enough to need more than one line.',
  citations: [
    Citation(source: _source, section: 'Key facts'),
    Citation(source: _source, section: 'Overview'),
  ],
);

/// Answers from memory. Set [problem] or [waiting] to change what happens.
class FakeRepository implements EducationRepository {
  EducationProblem? problem;
  Completer<void>? waiting;
  int topicCount = 6;
  List<Passage> found = [_passage];
  final calls = <String>[];

  Future<T> _reply<T>(String call, T value) async {
    calls.add(call);
    await waiting?.future;
    if (problem case final problem?) throw EducationException(problem);
    return value;
  }

  @override
  Future<List<TopicSummary>> topics() => _reply('topics', [
    for (var i = 1; i <= topicCount; i++)
      TopicSummary(slug: 'topic-$i', title: 'Topic $i', summary: 'About $i.'),
  ]);

  @override
  Future<Article> article(String slug) => _reply(
    'article $slug',
    Article(
      title: 'Title of $slug',
      summary: 'Article summary.',
      writtenOn: DateTime(2026, 12, 28),
      passages: [_passage],
    ),
  );

  @override
  Future<List<Passage>> search(String words) => _reply('search $words', found);
}

void main() {
  // As in widget_test.dart: build the themes as an iPhone would.
  debugDefaultTargetPlatformOverride = TargetPlatform.iOS;
  AppTheme.light;
  AppTheme.dark;
  debugDefaultTargetPlatformOverride = null;

  late FakeRepository repository;
  setUp(() => repository = FakeRepository());

  final notice = find.text(EducationNotice.text);

  Future<void> tap(WidgetTester tester, Finder finder) async {
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  /// Opens the real app, with only the content replaced, up to Home.
  Future<void> openHome(WidgetTester tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [educationRepositoryProvider.overrideWithValue(repository)],
        child: const OvicaApp(),
      ),
    );
    await tap(tester, find.text('Get Started'));
  }

  Future<void> openTopics(WidgetTester tester) async {
    await openHome(tester);
    await tap(tester, find.text('Learn about PCOS'));
  }

  Future<void> openSearch(WidgetTester tester) async {
    await openTopics(tester);
    await tap(tester, find.text('Search the articles'));
  }

  Future<void> search(WidgetTester tester, String words) async {
    await tester.enterText(find.byType(TextField), words);
    await tap(tester, find.widgetWithText(FilledButton, 'Search'));
  }

  testWidgets('nothing is requested before the user opens the topics', (
    tester,
  ) async {
    await openHome(tester);
    expect(repository.calls, isEmpty);
  });

  testWidgets('home, topics, article and sources, then back again', (
    tester,
  ) async {
    await openTopics(tester);
    expect(find.byType(TopicsScreen), findsOneWidget);
    expect(notice.hitTestable(), findsOneWidget);
    for (var i = 1; i <= 6; i++) {
      expect(find.text('Topic $i'), findsOneWidget);
      expect(find.text('About $i.'), findsOneWidget);
    }

    await tap(tester, find.text('Topic 2'));
    expect(repository.calls, ['topics', 'article topic-2']);
    expect(find.byType(ArticleScreen), findsOneWidget);
    expect(find.text('Title of topic-2'), findsOneWidget);
    expect(notice.hitTestable(), findsOneWidget);
    expect(find.textContaining('Written on Dec 28, 2026'), findsOneWidget);
    expect(find.text(_passage.text), findsOneWidget);
    expect(find.text('Source: Example publisher, “Key facts”'), findsOneWidget);
    expect(find.text('Source: Example publisher, “Overview”'), findsOneWidget);

    // Every detail of the source, once.
    await tester.ensureVisible(find.text(_source.attribution!));
    await tester.pumpAndSettle();
    for (final text in [
      _source.publisher,
      _source.title,
      _source.url,
      _source.attribution!,
    ]) {
      expect(find.text(text), findsOneWidget);
    }
    for (final text in [
      'Name used: PMOS',
      'Last reviewed 30 June 2026',
      'Checked by Ovica: Dec 28, 2026',
    ]) {
      expect(find.textContaining(text), findsOneWidget);
    }
    // The tabs are still there.
    expect(find.byType(NavigationBar), findsOneWidget);

    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.byType(TopicsScreen), findsOneWidget);
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.byType(HomeScreen), findsOneWidget);
  });

  testWidgets('the notice says what the content is not', (tester) async {
    expect(
      EducationNotice.text,
      allOf(
        contains('has not been reviewed by a clinician'),
        contains('not a substitute for professional medical advice'),
      ),
    );
  });

  testWidgets('shows a loading sign, with the notice, until topics arrive', (
    tester,
  ) async {
    repository.waiting = Completer();
    await openHome(tester);
    await tester.tap(find.text('Learn about PCOS'));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(notice, findsOneWidget);

    repository.waiting!.complete();
    await tester.pumpAndSettle();
    expect(find.byType(CircularProgressIndicator), findsNothing);
    expect(find.text('Topic 1'), findsOneWidget);
  });

  testWidgets('says so when there are no topics', (tester) async {
    repository.topicCount = 0;
    await openTopics(tester);
    expect(find.text('No topics yet'), findsOneWidget);
    expect(notice, findsOneWidget);
  });

  for (final (problem, title) in [
    (EducationProblem.unreachable, 'Cannot connect'),
    (EducationProblem.unavailable, 'Content unavailable'),
    (EducationProblem.unexpected, 'Something went wrong'),
  ]) {
    testWidgets('topics: explains ${problem.name}, and can try again', (
      tester,
    ) async {
      repository.problem = problem;
      await openTopics(tester);
      expect(find.text(title), findsOneWidget);
      expect(notice, findsOneWidget);

      // It does not repeat the request by itself.
      await tester.pump(const Duration(minutes: 1));
      expect(repository.calls, ['topics']);

      repository.problem = null;
      await tap(tester, find.text('Try again'));
      expect(repository.calls, ['topics', 'topics']);
      expect(find.text(title), findsNothing);
      expect(find.text('Topic 1'), findsOneWidget);
    });
  }

  testWidgets('trying again shows the loading sign, not the old problem', (
    tester,
  ) async {
    repository.problem = EducationProblem.unreachable;
    await openTopics(tester);
    repository.waiting = Completer();
    await tester.tap(find.text('Try again'));
    await tester.pump();
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(find.text('Cannot connect'), findsNothing);
    repository.waiting!.complete();
    await tester.pumpAndSettle();
    expect(find.text('Cannot connect'), findsOneWidget);
  });

  testWidgets('article: explains a problem, and can try again', (tester) async {
    await openTopics(tester);
    repository.problem = EducationProblem.unreachable;
    await tap(tester, find.text('Topic 1'));
    expect(find.text('Cannot connect'), findsOneWidget);
    expect(notice, findsOneWidget);

    repository.problem = null;
    await tap(tester, find.text('Try again'));
    expect(find.text(_passage.text), findsOneWidget);
  });

  testWidgets('article: a missing one cannot be tried again', (tester) async {
    await openTopics(tester);
    repository.problem = EducationProblem.notFound;
    await tap(tester, find.text('Topic 1'));
    expect(find.text('Article not found'), findsOneWidget);
    expect(find.text('Try again'), findsNothing);
  });

  testWidgets('search shows passages with sources and opens the article', (
    tester,
  ) async {
    await openSearch(tester);
    expect(notice, findsOneWidget);
    expect(find.textContaining('not answer questions'), findsOneWidget);
    expect(find.textContaining('personal health details'), findsOneWidget);

    await search(tester, '  insulin ');
    expect(repository.calls.last, 'search insulin');
    // Scrolled into view, not left below the bottom of the screen.
    expect(find.text(_passage.text).hitTestable(), findsOneWidget);
    expect(find.text('Source: Example publisher, “Key facts”'), findsOneWidget);

    await tap(tester, find.text('Open the full article'));
    expect(find.text('Title of topic-1'), findsOneWidget);
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.byType(SearchScreen), findsOneWidget);
    expect(find.text(_passage.text), findsOneWidget);
  });

  testWidgets('each search sends its own words, exactly once', (tester) async {
    await openSearch(tester);
    await search(tester, 'insulin');
    repository.found = [];
    await search(tester, 'bicycle');
    expect(find.text('Nothing found'), findsOneWidget);
    expect(find.text(_passage.text), findsNothing);
    // The same words again ask again, in case the content has changed.
    await search(tester, 'bicycle');
    expect(repository.calls, [
      'topics',
      'search insulin',
      'search bicycle',
      'search bicycle',
    ]);
  });

  testWidgets('search sends nothing for empty words', (tester) async {
    await openSearch(tester);
    await search(tester, '   ');
    expect(repository.calls, ['topics']);
  });

  testWidgets('search says so when nothing matches, or something fails', (
    tester,
  ) async {
    repository.found = [];
    await openSearch(tester);
    await search(tester, 'bicycle');
    expect(find.text('Nothing found'), findsOneWidget);

    repository.problem = EducationProblem.unavailable;
    await search(tester, 'bicycle');
    expect(find.text('Content unavailable'), findsOneWidget);
    expect(find.text('Nothing found'), findsNothing);
  });

  // Flutter reports a layout overflow as an exception, which fails the test.
  for (final brightness in Brightness.values) {
    for (final scale in [1.0, 3.2]) {
      testWidgets('fits and is accessible: 320 wide, ${brightness.name}, '
          'text x$scale', (tester) async {
        final semantics = tester.ensureSemantics();
        tester.view.physicalSize = const Size(320, 568);
        tester.view.devicePixelRatio = 1;
        tester.platformDispatcher.platformBrightnessTestValue = brightness;
        tester.platformDispatcher.textScaleFactorTestValue = scale;
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearAllTestValues);

        Future<void> check() async {
          expect(tester.takeException(), isNull);
          await expectLater(tester, meetsGuideline(textContrastGuideline));
          await expectLater(tester, meetsGuideline(iOSTapTargetGuideline));
          await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
        }

        await openHome(tester);
        await check();
        // Home is a ListView, so the card may not exist until it is near.
        await tester.scrollUntilVisible(
          find.text('Learn about PCOS'),
          100,
          scrollable: find.descendant(
            of: find.byType(HomeScreen),
            matching: find.byType(Scrollable),
          ),
        );
        await tap(tester, find.text('Learn about PCOS'));
        await check();
        // The user's text size is applied in full, never capped.
        final context = tester.element(notice);
        expect(MediaQuery.textScalerOf(context).scale(10), 10 * scale);

        await tap(tester, find.text('Topic 1'));
        await check();
        await tester.ensureVisible(find.text(_source.url));
        await tester.pumpAndSettle();
        await check();
        await tester.pageBack();
        await tester.pumpAndSettle();
        await tap(tester, find.text('Search the articles'));
        await search(tester, 'insulin');
        await check();
        semantics.dispose();
      }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));
    }
  }

  testWidgets('VoiceOver reads a topic as one button, and problems aloud', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    await openTopics(tester);
    expect(
      tester.getSemantics(find.text('Topic 1')),
      isSemantics(
        label: 'Topic 1\nAbout 1.',
        isButton: true,
        hasTapAction: true,
      ),
    );
    repository.problem = EducationProblem.unreachable;
    await tap(tester, find.text('Topic 1'));
    expect(
      tester.getSemantics(find.text('Cannot connect')),
      isSemantics(isLiveRegion: true),
    );
    semantics.dispose();
  });
}
