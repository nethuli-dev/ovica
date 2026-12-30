import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:ovica/features/education/data/api_education_repository.dart';
import 'package:ovica/features/education/domain/education.dart';

/// Where the content comes from. Tests replace this with their own.
final educationRepositoryProvider = Provider<EducationRepository>(
  (ref) => ApiEducationRepository(),
);

// "autoDispose" forgets the result when its screen closes, so opening the
// screen again asks the API again. Nothing is saved on the iPhone.

final topicsProvider = FutureProvider.autoDispose<List<TopicSummary>>(
  (ref) => ref.watch(educationRepositoryProvider).topics(),
  retry: _never,
);

/// "family" means one separate result for each article name.
final articleProvider = FutureProvider.autoDispose.family<Article, String>(
  (ref, slug) => ref.watch(educationRepositoryProvider).article(slug),
  retry: _never,
);

final searchProvider = FutureProvider.autoDispose.family<List<Passage>, String>(
  (ref, words) => ref.watch(educationRepositoryProvider).search(words),
  retry: _never,
);

/// Riverpod normally repeats a failed request by itself. Here the user sees
/// the problem straight away, and decides with the "Try again" button.
Duration? _never(int retryCount, Object error) => null;
