import 'package:material_ui/material_ui.dart';

import 'package:ovica/core/theme/app_theme.dart';
import 'package:ovica/features/onboarding/presentation/welcome_screen.dart';

void main() {
  runApp(const OvicaApp());
}

/// The root widget: sets the app-wide title, theme and first screen.
class OvicaApp extends StatelessWidget {
  const OvicaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Ovica',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      // Follows the light or dark setting on the user's iPhone.
      themeMode: ThemeMode.system,
      home: const WelcomeScreen(),
    );
  }
}
