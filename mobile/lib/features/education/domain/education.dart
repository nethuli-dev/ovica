/// The educational content, and where the app gets it from.
///
/// Plain Dart with no Flutter and no networking, so that screens and tests do
/// not depend on how the content arrives.
library;

/// What the topic list shows about an article.
class TopicSummary {
  const TopicSummary({
    required this.slug,
    required this.title,
    required this.summary,
  });

  /// The article's permanent name, such as `about-pcos`.
  final String slug;
  final String title;
  final String summary;
}

/// A complete article.
class Article {
  const Article({
    required this.title,
    required this.summary,
    required this.writtenOn,
    required this.passages,
  });

  final String title;
  final String summary;
  final DateTime writtenOn;
  final List<Passage> passages;

  /// Each source page once, although several passages may use it.
  List<Source> get sources => {
    for (final passage in passages)
      for (final citation in passage.citations)
        citation.source.id: citation.source,
  }.values.toList();
}

/// One section of an article, with the sources it was written from.
class Passage {
  const Passage({
    required this.articleSlug,
    required this.heading,
    required this.text,
    required this.citations,
  });

  final String articleSlug;
  final String heading;
  final String text;
  final List<Citation> citations;
}

/// A source page, and the section of it that a passage is based on.
class Citation {
  const Citation({required this.source, required this.section});

  final Source source;
  final String section;
}

/// A web page that the content is based on.
class Source {
  const Source({
    required this.id,
    required this.publisher,
    required this.title,
    required this.url,
    required this.conditionName,
    required this.pageDate,
    required this.checkedOn,
    this.attribution,
  });

  final String id;
  final String publisher;
  final String title;
  final String url;

  /// The name this page uses: PCOS, PMOS or both.
  final String conditionName;

  /// The date as the page itself writes it.
  final String pageDate;
  final DateTime checkedOn;

  /// Wording that the source's licence asks us to show.
  final String? attribution;
}

/// Why the content could not be shown.
enum EducationProblem {
  /// Nothing answered: the API is not running, or there is no connection.
  unreachable,

  /// The API answered, but it cannot read its content.
  unavailable,

  /// There is no such article.
  notFound,

  /// The API refused the request, or its reply was not understood.
  unexpected,
}

/// Never contains what the user typed, or the server's own message.
class EducationException implements Exception {
  const EducationException(this.problem);

  final EducationProblem problem;

  @override
  String toString() => 'EducationException: ${problem.name}';
}

/// Every method throws only [EducationException].
abstract interface class EducationRepository {
  Future<List<TopicSummary>> topics();

  Future<Article> article(String slug);

  /// Passages that share words with [words], or an empty list. They do not
  /// answer a question.
  Future<List<Passage>> search(String words);
}
