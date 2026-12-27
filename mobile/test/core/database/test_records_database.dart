import 'package:drift/drift.dart';

/// A minimal database for checking storage. It holds only test text, never
/// health information. The real tables are planned for MVP-4.
class TestRecordsDatabase extends GeneratedDatabase {
  TestRecordsDatabase(super.executor);

  @override
  int get schemaVersion => 1;

  @override
  Iterable<TableInfo<Table, Object?>> get allTables => const [];

  @override
  MigrationStrategy get migration => MigrationStrategy(
    onCreate: (_) => customStatement(
      'CREATE TABLE test_records (id INTEGER PRIMARY KEY, body TEXT NOT NULL)',
    ),
  );

  Future<void> save(String body) =>
      customStatement('INSERT INTO test_records (body) VALUES (?)', [body]);

  Future<List<String>> readAll() async {
    final rows = await customSelect('SELECT body FROM test_records ORDER BY id')
        .get();
    return [for (final row in rows) row.read<String>('body')];
  }
}
