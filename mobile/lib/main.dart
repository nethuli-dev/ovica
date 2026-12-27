import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/router/app_router.dart';
import 'package:ovica/core/theme/app_theme.dart';

void main() {
  // ProviderScope stores the state of every Riverpod provider. The app needs
  // exactly one, around everything else.
  runApp(const ProviderScope(child: OvicaApp()));
}

/// The root widget: sets the app-wide title, theme and navigation.
class OvicaApp extends StatefulWidget {
  const OvicaApp({super.key});

  @override
  State<OvicaApp> createState() => _OvicaAppState();
}

class _OvicaAppState extends State<OvicaApp> {
  // Kept here, not in build, so that a rebuild (such as switching to dark
  // mode) does not send the user back to the welcome screen.
  final _router = createAppRouter();

  @override
  void dispose() {
    _router.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      title: 'Ovica',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      // Follows the light or dark setting on the user's iPhone.
      themeMode: ThemeMode.system,
      routerConfig: _router,
    );
  }
}
