import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/router/app_routes.dart';
import 'package:ovica/core/theme/app_spacing.dart';
import 'package:ovica/features/education/domain/education.dart';
import 'package:ovica/features/education/presentation/education_providers.dart';
import 'package:ovica/features/education/presentation/education_widgets.dart';

/// Finds passages that share words with the user's. It answers no questions,
/// and no AI is involved.
class SearchScreen extends ConsumerStatefulWidget {
  const SearchScreen({super.key});

  @override
  ConsumerState<SearchScreen> createState() => _SearchScreenState();
}

class _SearchScreenState extends ConsumerState<SearchScreen> {
  final _controller = TextEditingController();
  final _resultsKey = GlobalKey();

  /// The words last searched for. Kept in memory only, never saved.
  String? _words;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _search() {
    final words = _controller.text.trim();
    if (words.isEmpty) return;
    FocusScope.of(context).unfocus();
    // Also asks again if the words are the same as last time.
    ref.invalidate(searchProvider(words));
    setState(() => _words = words);
  }

  /// The results can start below the bottom of the screen.
  void _scrollToResults() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final results = _resultsKey.currentContext;
      if (results != null) Scrollable.ensureVisible(results);
    });
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    if (_words case final words?) {
      ref.listen(searchProvider(words), (_, result) {
        if (!result.isLoading) _scrollToResults();
      });
    }

    return EducationPage(
      title: 'Search the articles',
      children: [
        Text(
          'Finds parts of the articles that share words with yours. It does '
          'not answer questions. Your words are sent to Ovica’s server, so '
          'please leave out names and personal health details.',
          style: theme.textTheme.bodyLarge,
        ),
        const SizedBox(height: AppSpacing.md),
        TextField(
          controller: _controller,
          // Well below the API's own limit of 1000.
          maxLength: 200,
          textInputAction: TextInputAction.search,
          onSubmitted: (_) => _search(),
          decoration: const InputDecoration(
            labelText: 'Words to find',
            hintText: 'Such as: insulin',
          ),
        ),
        const SizedBox(height: AppSpacing.sm),
        FilledButton(onPressed: _search, child: const Text('Search')),
        if (_words case final words?) ...[
          const SizedBox(height: AppSpacing.lg),
          AsyncContent(
            key: _resultsKey,
            value: ref.watch(searchProvider(words)),
            onRetry: () => ref.invalidate(searchProvider(words)),
            builder: _Results.new,
          ),
        ],
      ],
    );
  }
}

class _Results extends StatelessWidget {
  const _Results(this.passages);

  final List<Passage> passages;

  @override
  Widget build(BuildContext context) {
    if (passages.isEmpty) {
      return const EducationMessage(
        title: 'Nothing found',
        explanation:
            'No part of the articles shares enough words with yours. Try '
            'other words, or go back to see all topics.',
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpacing.md,
      children: [
        const Heading('Parts that share your words'),
        for (final passage in passages) ...[
          PassageText(passage),
          TextButton(
            // `push`, so that Back returns to these results.
            onPressed: () => context.push(AppRoutes.topic(passage.articleSlug)),
            child: const Text('Open the full article'),
          ),
          const Divider(),
        ],
      ],
    );
  }
}
