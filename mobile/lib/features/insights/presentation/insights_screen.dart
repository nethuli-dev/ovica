import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_spacing.dart';

/// The Insights tab: trends from the user's own entries.
class InsightsScreen extends StatelessWidget {
  const InsightsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.lg),
          children: [
            Semantics(
              header: true,
              child: Text('Insights', style: theme.textTheme.titleLarge),
            ),
            const SizedBox(height: AppSpacing.sm),
            Text(
              'Trends from the information you choose to track will '
              'appear here.',
              style: theme.textTheme.bodyLarge?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
