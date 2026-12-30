import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:ovica/features/education/data/api_education_repository.dart';
import 'package:ovica/features/education/domain/education.dart';

// These tests talk to a small real web server on this Mac, so they also check
// the addresses, the request body and the error handling.

Map<String, Object?> source({String id = 'who', String section = 'Overview'}) =>
    {
      'id': id,
      'publisher': 'Example publisher',
      'title': 'Example page',
      'url': 'https://example.org/page',
      'condition_name': 'PCOS',
      'page_date': '22 January 2026',
      'checked_on': '2026-12-28',
      'attribution': null,
      'section': section,
    };

Map<String, Object?> passage({List<Object?>? sources}) => {
  'id': 'one',
  'article_slug': 'about-pcos',
  'heading': 'Heading é',
  'text': 'Some text.',
  'sources': sources ?? [source()],
};

Map<String, Object?> article({List<Object?>? passages}) => {
  'slug': 'about-pcos',
  'title': 'About PCOS',
  'summary': 'A summary.',
  'written_on': '2026-12-28',
  'passages': passages ?? [passage()],
  'notice': 'A notice.',
};

Matcher failsWith(EducationProblem problem) => throwsA(
  isA<EducationException>().having((e) => e.problem, 'problem', problem),
);

void main() {
  late HttpServer server;
  late ApiEducationRepository repository;

  /// "METHOD path" to a status and a body. Anything else is a 404.
  late Map<String, (int, Object?)> replies;
  late List<(String, String)> received;

  setUp(() async {
    replies = {};
    received = [];
    server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    server.listen((request) async {
      final name = '${request.method} ${request.requestedUri.path}';
      received.add((name, await utf8.decodeStream(request)));
      final (status, body) = replies[name] ?? (404, {'detail': 'none'});
      request.response.statusCode = status;
      request.response.add(
        utf8.encode(body is String ? body : jsonEncode(body)),
      );
      await request.response.close();
    });
    repository = ApiEducationRepository(
      baseUrl: Uri.parse('http://127.0.0.1:${server.port}'),
    );
  });
  tearDown(() => server.close(force: true));

  test('reads the topics in the order of the API', () async {
    replies['GET /v1/topics'] = (
      200,
      {
        'topics': [
          for (final slug in ['b', 'a'])
            {
              'slug': slug,
              'title': 'Title $slug',
              'summary': 'Summary $slug',
              'written_on': '2026-12-28',
            },
        ],
      },
    );
    final topics = await repository.topics();
    expect(topics.map((t) => t.slug), ['b', 'a']);
    expect(topics.first.title, 'Title b');
    expect(topics.first.summary, 'Summary b');
  });

  test('an empty topic list is not an error', () async {
    replies['GET /v1/topics'] = (200, {'topics': <Object>[]});
    expect(await repository.topics(), isEmpty);
  });

  test('reads an article with every source field', () async {
    final nhs = source(id: 'nhs')..['attribution'] = 'Licence wording.';
    replies['GET /v1/topics/about-pcos'] = (
      200,
      article(
        passages: [
          passage(
            sources: [
              source(),
              source(section: 'Causes'),
              nhs,
            ],
          ),
          passage(),
        ],
      ),
    );
    final result = await repository.article('about-pcos');
    expect(result.title, 'About PCOS');
    expect(result.writtenOn, DateTime(2026, 12, 28));
    final first = result.passages.first;
    expect(first.heading, 'Heading é');
    expect(first.text, 'Some text.');
    expect(first.articleSlug, 'about-pcos');
    expect(first.citations.map((c) => c.section), [
      'Overview',
      'Causes',
      'Overview',
    ]);
    // Each page is listed once, although it is cited several times.
    expect(result.sources.map((s) => s.id), ['who', 'nhs']);
    final who = result.sources.first;
    expect(who.publisher, 'Example publisher');
    expect(who.title, 'Example page');
    expect(who.url, 'https://example.org/page');
    expect(who.conditionName, 'PCOS');
    expect(who.pageDate, '22 January 2026');
    expect(who.checkedOn, DateTime(2026, 12, 28));
    expect(who.attribution, isNull);
    expect(result.sources.last.attribution, 'Licence wording.');
  });

  test('an unusual article name cannot change the address', () async {
    await expectLater(
      repository.article('../health?x=1'),
      failsWith(EducationProblem.notFound),
    );
    expect(received.single.$1, 'GET /v1/topics/..%2Fhealth%3Fx=1');
  });

  test('search sends only the words, in the body', () async {
    replies['POST /v1/retrieve'] = (
      200,
      {
        'passages': [passage()],
        'notice': 'A notice.',
      },
    );
    final found = await repository.search('insulin é');
    expect(found.single.heading, 'Heading é');
    final (name, body) = received.single;
    expect(name, 'POST /v1/retrieve');
    expect(jsonDecode(body), {'question': 'insulin é'});
  });

  test('finding nothing is not an error while the content is there', () async {
    replies['POST /v1/retrieve'] = (200, {'passages': <Object>[]});
    replies['GET /v1/health'] = (200, {'server': 'ok', 'database': 'ok'});
    expect(await repository.search('bicycle'), isEmpty);
  });

  test('finding nothing is a problem if the API has no content', () async {
    replies['POST /v1/retrieve'] = (200, {'passages': <Object>[]});
    replies['GET /v1/health'] = (
      200,
      {'server': 'ok', 'database': 'unavailable'},
    );
    await expectLater(
      repository.search('insulin'),
      failsWith(EducationProblem.unavailable),
    );
  });

  for (final (status, problem) in [
    (404, EducationProblem.notFound),
    (503, EducationProblem.unavailable),
    (422, EducationProblem.unexpected),
    (500, EducationProblem.unexpected),
  ]) {
    test('status $status becomes ${problem.name}', () async {
      replies['GET /v1/topics/a'] = (status, {'detail': 'private detail'});
      await expectLater(repository.article('a'), failsWith(problem));
    });
  }

  test('an error does not repeat the server or the search words', () async {
    replies['POST /v1/retrieve'] = (500, {'detail': 'private detail'});
    try {
      await repository.search('my words');
      fail('should have thrown');
    } on EducationException catch (error) {
      expect('$error', 'EducationException: unexpected');
    }
  });

  for (final (name, body) in [
    ('not JSON', '<html>'),
    ('a list', <Object>[]),
    ('a missing field', article()..remove('title')),
    ('a wrong type', article()..['summary'] = 5),
    ('a date that is not a date', article()..['written_on'] = 'soon'),
    ('a passage without sources', article(passages: [passage(sources: [])])),
    (
      'a source without its address',
      article(
        passages: [
          passage(sources: [source()..remove('url')]),
        ],
      ),
    ),
  ]) {
    test('refuses a reply with $name', () async {
      replies['GET /v1/topics/a'] = (200, body);
      await expectLater(
        repository.article('a'),
        failsWith(EducationProblem.unexpected),
      );
    });
  }

  test('nothing answering is reported as unreachable', () async {
    await server.close(force: true);
    await expectLater(
      repository.topics(),
      failsWith(EducationProblem.unreachable),
    );
  });

  test('a server that never replies is given up on', () async {
    final silent = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    addTearDown(() => silent.close(force: true));
    silent.listen((_) {});
    final impatient = ApiEducationRepository(
      baseUrl: Uri.parse('http://127.0.0.1:${silent.port}'),
      timeout: const Duration(milliseconds: 200),
    );
    await expectLater(
      impatient.topics(),
      failsWith(EducationProblem.unreachable),
    );
  });
}
