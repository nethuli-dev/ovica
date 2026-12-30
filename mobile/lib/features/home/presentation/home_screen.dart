import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/router/app_routes.dart';
import 'package:ovica/core/theme/app_spacing.dart';
import 'package:ovica/features/education/presentation/education_widgets.dart';

/// The Home tab: today's overview.
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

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
              child: Text('Home', style: theme.textTheme.titleLarge),
            ),
            const SizedBox(height: AppSpacing.sm),
            Text(
              'Your daily wellness overview will appear here.',
              style: theme.textTheme.bodyLarge?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ),
            const SizedBox(height: AppSpacing.lg),
            LinkCard(
              title: 'Learn about PCOS',
              description: 'Educational articles, with their sources.',
              onTap: () => context.go(AppRoutes.topics),
            ),
          ],
        ),
      ),
    );
  }
}
