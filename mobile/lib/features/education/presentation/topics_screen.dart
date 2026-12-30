import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/router/app_routes.dart';
import 'package:ovica/core/theme/app_spacing.dart';
import 'package:ovica/features/education/presentation/education_providers.dart';
import 'package:ovica/features/education/presentation/education_widgets.dart';

/// The list of educational topics.
class TopicsScreen extends ConsumerWidget {
  const TopicsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return EducationPage(
      title: 'Learn about PCOS',
      children: [
        AsyncContent(
          value: ref.watch(topicsProvider),
          onRetry: () => ref.invalidate(topicsProvider),
          builder: (topics) {
            if (topics.isEmpty) {
              return const EducationMessage(
                title: 'No topics yet',
                explanation: 'Educational topics will appear here.',
              );
            }
            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              spacing: AppSpacing.md,
              children: [
                for (final topic in topics)
                  LinkCard(
                    title: topic.title,
                    description: topic.summary,
                    onTap: () => context.go(AppRoutes.topic(topic.slug)),
                  ),
                TextButton.icon(
                  onPressed: () => context.go(AppRoutes.searchTopics),
                  icon: const Icon(Icons.search),
                  label: const Text('Search the articles'),
                ),
              ],
            );
          },
        ),
      ],
    );
  }
}
