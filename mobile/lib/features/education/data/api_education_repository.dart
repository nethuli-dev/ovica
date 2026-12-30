import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:ovica/features/education/domain/education.dart';

/// Reads the educational content from Ovica's own backend.
///
/// Uses Dart's built-in HTTP client, so no extra package is needed. It never
/// logs anything, and sends only the topic name or the words to search for.
class ApiEducationRepository implements EducationRepository {
  ApiEducationRepository({
    Uri? baseUrl,
    this.timeout = const Duration(seconds: 10),
  }) : _baseUrl = baseUrl ?? Uri.parse(_defaultUrl);

  /// The iOS simulator uses the Mac's own network, so 127.0.0.1 is the Mac.
  /// That is not true of a physical iPhone, where it is the iPhone itself.
  ///
  /// To use another port: `--dart-define=OVICA_API_URL=http://127.0.0.1:8001`
  static const _defaultUrl = String.fromEnvironment(
    'OVICA_API_URL',
    defaultValue: 'http://127.0.0.1:8000',
  );

  final Uri _baseUrl;
  final Duration timeout;

  @override
  Future<List<TopicSummary>> topics() async {
    final reply = await _send('GET', ['topics']);
    return _read(() => _list(reply['topics'], _topicSummary));
  }

  @override
  Future<Article> article(String slug) async {
    final reply = await _send('GET', ['topics', slug]);
    return _read(() => _article(reply));
  }

  @override
  Future<List<Passage>> search(String words) async {
    // POST, so that the words are not part of an address, which servers log.
    final reply = await _send('POST', ['retrieve'], {'question': words});
    final passages = _read(() => _list(reply['passages'], _passage));
    // An API without any content also finds nothing. Ask which one it is, so
    // that the user is not told that their words were the problem.
    if (passages.isEmpty) await _checkHealth();
    return passages;
  }

  Future<void> _checkHealth() async {
    final health = await _send('GET', ['health']);
    if (health['database'] != 'ok') {
      throw const EducationException(EducationProblem.unavailable);
    }
  }

  Future<Map<String, Object?>> _send(
    String method,
    List<String> path, [
    Map<String, Object?>? body,
  ]) async {
    final client = HttpClient();
    try {
      return await _exchange(client, method, path, body).timeout(timeout);
    } on EducationException {
      rethrow;
    } on FormatException {
      // Not JSON, or not UTF-8 text.
      throw const EducationException(EducationProblem.unexpected);
    } on IOException {
      throw const EducationException(EducationProblem.unreachable);
    } on TimeoutException {
      throw const EducationException(EducationProblem.unreachable);
    } finally {
      // Also stops a request that took too long.
      client.close(force: true);
    }
  }

  Future<Map<String, Object?>> _exchange(
    HttpClient client,
    String method,
    List<String> path,
    Map<String, Object?>? body,
  ) async {
    // pathSegments also makes any unusual character in a name safe.
    final request = await client.openUrl(
      method,
      _baseUrl.replace(pathSegments: ['v1', ...path]),
    );
    if (body != null) {
      request.headers.contentType = ContentType.json;
      request.write(jsonEncode(body));
    }
    final response = await request.close();
    final problem = switch (response.statusCode) {
      HttpStatus.ok => null,
      HttpStatus.notFound => EducationProblem.notFound,
      HttpStatus.serviceUnavailable => EducationProblem.unavailable,
      _ => EducationProblem.unexpected,
    };
    if (problem != null) throw EducationException(problem);
    final text = await response.transform(utf8.decoder).join();
    return switch (jsonDecode(text)) {
      final Map<String, Object?> reply => reply,
      _ => throw const FormatException(),
    };
  }
}

// The functions below turn JSON into the app's own types. A missing field or
// a wrong type refuses the whole reply: showing the rest could leave out a
// source without anyone noticing.

T _read<T>(T Function() convert) {
  try {
    return convert();
  } on FormatException {
    throw const EducationException(EducationProblem.unexpected);
  }
}

List<T> _list<T>(Object? json, T Function(Object?) convert) => switch (json) {
  final List<Object?> items => items.map(convert).toList(),
  _ => throw const FormatException(),
};

TopicSummary _topicSummary(Object? json) => switch (json) {
  {
    'slug': final String slug,
    'title': final String title,
    'summary': final String summary,
  } =>
    TopicSummary(slug: slug, title: title, summary: summary),
  _ => throw const FormatException(),
};

Article _article(Object? json) => switch (json) {
  {
    'title': final String title,
    'summary': final String summary,
    'written_on': final String writtenOn,
    'passages': final List<Object?> passages,
  } =>
    Article(
      title: title,
      summary: summary,
      writtenOn: DateTime.parse(writtenOn),
      passages: _list(passages, _passage),
    ),
  _ => throw const FormatException(),
};

Passage _passage(Object? json) => switch (json) {
  {
    'article_slug': final String articleSlug,
    'heading': final String heading,
    'text': final String text,
    // At least one: a passage without a source must not be shown.
    'sources': final List<Object?> sources && [_, ...],
  } =>
    Passage(
      articleSlug: articleSlug,
      heading: heading,
      text: text,
      citations: _list(sources, _citation),
    ),
  _ => throw const FormatException(),
};

Citation _citation(Object? json) => switch (json) {
  {
    'id': final String id,
    'publisher': final String publisher,
    'title': final String title,
    'url': final String url,
    'condition_name': final String conditionName,
    'page_date': final String pageDate,
    'checked_on': final String checkedOn,
    'attribution': final String? attribution,
    'section': final String section,
  } =>
    Citation(
      source: Source(
        id: id,
        publisher: publisher,
        title: title,
        url: url,
        conditionName: conditionName,
        pageDate: pageDate,
        checkedOn: DateTime.parse(checkedOn),
        attribution: attribution,
      ),
      section: section,
    ),
  _ => throw const FormatException(),
};
