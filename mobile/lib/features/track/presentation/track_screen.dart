import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_spacing.dart';

/// The Track tab: where daily entries are logged.
class TrackScreen extends StatelessWidget {
  const TrackScreen({super.key});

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
              child: Text('Track', style: theme.textTheme.titleLarge),
            ),
            const SizedBox(height: AppSpacing.sm),
            Text(
              'You will be able to log symptoms, sleep, mood and other '
              'everyday habits here.',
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
