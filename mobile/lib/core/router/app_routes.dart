/// The address of every main screen, kept in one place so that a path is
/// never typed by hand elsewhere.
abstract final class AppRoutes {
  static const welcome = '/welcome';
  static const home = '/home';
  static const cycle = '/cycle';
  static const track = '/track';
  static const insights = '/insights';
  static const profile = '/profile';

  // Opened from Home, so the paths continue from it.
  static const topics = '$home/topics';
  static const searchTopics = '$topics/search';

  /// The address of one article. [slug] is its name in the API.
  static String topic(String slug) =>
      '$topics/article/${Uri.encodeComponent(slug)}';
}
