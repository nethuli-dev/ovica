import 'package:material_ui/material_ui.dart';

/// The only gaps and paddings screens should use, in logical pixels.
abstract final class AppSpacing {
  static const double xs = 4;
  static const double sm = 8;
  static const double md = 16;
  static const double lg = 24;
  static const double xl = 40;
}

/// Corner rounding, from slightly rounded inputs to fully rounded buttons.
abstract final class AppShapes {
  static const input = BorderRadius.all(Radius.circular(12));
  static const card = BorderRadius.all(Radius.circular(20));
  static const button = StadiumBorder();
}
