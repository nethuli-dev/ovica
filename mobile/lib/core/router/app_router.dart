import 'package:go_router/go_router.dart';

import 'package:ovica/core/router/app_routes.dart';
import 'package:ovica/features/cycle/presentation/cycle_screen.dart';
import 'package:ovica/features/education/presentation/article_screen.dart';
import 'package:ovica/features/education/presentation/search_screen.dart';
import 'package:ovica/features/education/presentation/topics_screen.dart';
import 'package:ovica/features/home/presentation/home_screen.dart';
import 'package:ovica/features/insights/presentation/insights_screen.dart';
import 'package:ovica/features/navigation/presentation/main_navigation_screen.dart';
import 'package:ovica/features/onboarding/presentation/welcome_screen.dart';
import 'package:ovica/features/profile/presentation/profile_screen.dart';
import 'package:ovica/features/track/presentation/track_screen.dart';

/// Creates the app's router: the map from each address to its screen.
///
/// The router remembers where the user is, so call this once and keep the
/// result. Calling it inside a `build` method would lose the user's place.
GoRouter createAppRouter() {
  return GoRouter(
    initialLocation: AppRoutes.welcome,
    routes: [
      // Outside the shell, so it has no navigation bar.
      GoRoute(
        path: AppRoutes.welcome,
        builder: (context, state) => const WelcomeScreen(),
      ),
      // Each branch is one tab with its own history. The indexed stack keeps
      // visited tabs alive while another tab is showing.
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) =>
            MainNavigationScreen(navigationShell: navigationShell),
        // Keep this order the same as the destinations in
        // MainNavigationScreen: they are matched by position.
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.home,
                builder: (context, state) => const HomeScreen(),
                // Inside Home, so Back returns to it and the tabs stay.
                routes: [
                  GoRoute(
                    path: 'topics',
                    builder: (context, state) => const TopicsScreen(),
                    routes: [
                      GoRoute(
                        path: 'search',
                        builder: (context, state) => const SearchScreen(),
                      ),
                      GoRoute(
                        path: 'article/:slug',
                        builder: (context, state) =>
                            ArticleScreen(slug: state.pathParameters['slug']!),
                      ),
                    ],
                  ),
                ],
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.cycle,
                builder: (context, state) => const CycleScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.track,
                builder: (context, state) => const TrackScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.insights,
                builder: (context, state) => const InsightsScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: AppRoutes.profile,
                builder: (context, state) => const ProfileScreen(),
              ),
            ],
          ),
        ],
      ),
    ],
  );
}
