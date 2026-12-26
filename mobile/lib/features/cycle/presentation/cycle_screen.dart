import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_spacing.dart';

/// The Cycle tab: period calendar and history.
class CycleScreen extends StatelessWidget {
  const CycleScreen({super.key});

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
              child: Text('Cycle', style: theme.textTheme.titleLarge),
            ),
            const SizedBox(height: AppSpacing.sm),
            Text(
              'Your cycle calendar and history will appear here.',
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
