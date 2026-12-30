import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_spacing.dart';
import 'package:ovica/features/education/domain/education.dart';
import 'package:ovica/features/education/presentation/education_providers.dart';
import 'package:ovica/features/education/presentation/education_widgets.dart';

/// One article, followed by its sources.
class ArticleScreen extends ConsumerWidget {
  const ArticleScreen({super.key, required this.slug});

  final String slug;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final article = ref.watch(articleProvider(slug));

    // Lets the user select text, such as a source's address.
    return SelectionArea(
      child: EducationPage(
        title: article.value?.title ?? 'Article',
        children: [
          AsyncContent(
            value: article,
            onRetry: () => ref.invalidate(articleProvider(slug)),
            builder: _ArticleBody.new,
          ),
        ],
      ),
    );
  }
}

class _ArticleBody extends StatelessWidget {
  const _ArticleBody(this.article);

  final Article article;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final written = MaterialLocalizations.of(context)
        .formatShortDate(article.writtenOn);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpacing.lg,
      children: [
        Text(
          '${article.summary}\nWritten on $written.',
          style: theme.textTheme.bodyLarge?.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
        ),
        for (final passage in article.passages) PassageText(passage),
        const Divider(),
        Heading('Sources', style: theme.textTheme.titleLarge),
        for (final source in article.sources) _SourceDetails(source),
      ],
    );
  }
}

class _SourceDetails extends StatelessWidget {
  const _SourceDetails(this.source);

  final Source source;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final checked = MaterialLocalizations.of(context)
        .formatShortDate(source.checkedOn);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: AppSpacing.xs,
      children: [
        Text(source.publisher, style: theme.textTheme.titleMedium),
        Text(source.title, style: theme.textTheme.bodyLarge),
        Text(
          'Name used: ${source.conditionName}\n'
          'Date on the page: ${source.pageDate}\n'
          'Checked by Ovica: $checked',
          style: theme.textTheme.bodyMedium,
        ),
        Text(
          source.url,
          style: theme.textTheme.bodyMedium?.copyWith(
            color: theme.colorScheme.primary,
          ),
        ),
        if (source.attribution case final attribution?)
          Text(attribution, style: theme.textTheme.bodyMedium),
      ],
    );
  }
}
