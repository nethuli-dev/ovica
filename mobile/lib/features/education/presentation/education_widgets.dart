import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_spacing.dart';
import 'package:ovica/features/education/domain/education.dart';

/// The frame of every education screen: a back button, a title that scrolls
/// with the page, and the notice, which shows even while loading or after an
/// error.
class EducationPage extends StatelessWidget {
  const EducationPage({super.key, required this.title, required this.children});

  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      // Without a title, because Flutter limits the text size inside an AppBar.
      appBar: AppBar(),
      body: SafeArea(
        top: false,
        // Not a ListView, which leaves out parts that are far off the screen.
        // These pages are short, and search scrolls to its results.
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.lg,
            0,
            AppSpacing.lg,
            AppSpacing.lg,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Heading(title, style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: AppSpacing.md),
              const EducationNotice(),
              const SizedBox(height: AppSpacing.lg),
              ...children,
            ],
          ),
        ),
      ),
    );
  }
}

/// Text that VoiceOver treats as a heading.
class Heading extends StatelessWidget {
  const Heading(this.text, {super.key, this.style});

  final String text;
  final TextStyle? style;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      header: true,
      child: Text(
        text,
        style: style ?? Theme.of(context).textTheme.titleMedium,
      ),
    );
  }
}

/// Says what this content is not. Shown on every education screen.
///
/// The wording is in the app, so that it never depends on the API's reply. If
/// a clinician ever reviews the content, change the backend's notice too.
class EducationNotice extends StatelessWidget {
  const EducationNotice({super.key});

  static const text =
      'This educational content has not been reviewed by a clinician. It is '
      'not a substitute for professional medical advice. For questions about '
      'your own health, speak to a healthcare professional. If it may be '
      'urgent, contact your local emergency services.';

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;

    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.primaryContainer,
        borderRadius: AppShapes.input,
      ),
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.md),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(Icons.info_outline, color: colors.onPrimaryContainer),
            const SizedBox(width: AppSpacing.sm),
            Expanded(
              child: Text(
                text,
                style: theme.textTheme.bodyMedium?.copyWith(
                  color: colors.onPrimaryContainer,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Shows a loading sign, an explained problem, or the result.
class AsyncContent<T> extends StatelessWidget {
  const AsyncContent({
    super.key,
    required this.value,
    required this.onRetry,
    required this.builder,
  });

  final AsyncValue<T> value;
  final VoidCallback onRetry;
  final Widget Function(T content) builder;

  @override
  Widget build(BuildContext context) {
    return switch (value) {
      // First, so that "Try again" replaces the old problem.
      AsyncValue(isLoading: true) => const Padding(
        padding: EdgeInsets.all(AppSpacing.xl),
        child: Center(
          child: CircularProgressIndicator(semanticsLabel: 'Loading'),
        ),
      ),
      AsyncValue(:final error?) => _Problem(error: error, onRetry: onRetry),
      AsyncValue(:final value) => builder(value as T),
    };
  }
}

class _Problem extends StatelessWidget {
  const _Problem({required this.error, required this.onRetry});

  final Object error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final problem = switch (error) {
      EducationException(:final problem) => problem,
      _ => EducationProblem.unexpected,
    };
    final (title, explanation) = switch (problem) {
      EducationProblem.unreachable => (
        'Cannot connect',
        'Ovica could not reach its educational content. Check your '
            'connection, then try again.',
      ),
      EducationProblem.unavailable => (
        'Content unavailable',
        'The educational content cannot be shown at the moment. Please try '
            'again later.',
      ),
      EducationProblem.notFound => (
        'Article not found',
        'This article is no longer available. Go back to see the other '
            'topics.',
      ),
      EducationProblem.unexpected => (
        'Something went wrong',
        'Ovica could not show this content. Please try again.',
      ),
    };

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // VoiceOver reads this out when it appears.
        Semantics(
          liveRegion: true,
          child: EducationMessage(title: title, explanation: explanation),
        ),
        if (problem != EducationProblem.notFound) ...[
          const SizedBox(height: AppSpacing.md),
          FilledButton(onPressed: onRetry, child: const Text('Try again')),
        ],
      ],
    );
  }
}

/// A short title and explanation, for problems and empty results.
class EducationMessage extends StatelessWidget {
  const EducationMessage({
    super.key,
    required this.title,
    required this.explanation,
  });

  final String title;
  final String explanation;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: theme.textTheme.titleMedium),
        const SizedBox(height: AppSpacing.xs),
        Text(explanation, style: theme.textTheme.bodyLarge),
      ],
    );
  }
}

/// A passage and, directly below it, what it is based on.
class PassageText extends StatelessWidget {
  const PassageText(this.passage, {super.key});

  final Passage passage;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Heading(passage.heading),
        const SizedBox(height: AppSpacing.sm),
        Text(passage.text, style: theme.textTheme.bodyLarge),
        const SizedBox(height: AppSpacing.sm),
        for (final citation in passage.citations)
          Text(
            'Source: ${citation.source.publisher}, “${citation.section}”',
            style: theme.textTheme.bodyMedium?.copyWith(
              color: theme.colorScheme.onSurfaceVariant,
            ),
          ),
      ],
    );
  }
}

/// A card that opens another screen.
class LinkCard extends StatelessWidget {
  const LinkCard({
    super.key,
    required this.title,
    required this.description,
    required this.onTap,
  });

  final String title;
  final String description;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      clipBehavior: Clip.antiAlias,
      // One item for VoiceOver, instead of a title, a text and a button.
      child: MergeSemantics(
        child: Semantics(
          button: true,
          child: InkWell(
            onTap: onTap,
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.md),
              child: Row(
                children: [
                  Expanded(
                    child: EducationMessage(
                      title: title,
                      explanation: description,
                    ),
                  ),
                  const SizedBox(width: AppSpacing.sm),
                  Icon(Icons.chevron_right, color: theme.colorScheme.primary),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
