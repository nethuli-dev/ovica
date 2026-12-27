// A separate app that demonstrates encrypted storage. It is not part of
// Ovica: nothing in lib/ imports it, so normal builds never include it.
//
//   flutter run -t tool/storage_check.dart
//
// It takes Ovica's place on the simulator until Ovica is run again. It has
// its own database file and Keychain entry, and stores only test text.

import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';
import 'package:path_provider/path_provider.dart';

import 'package:ovica/core/database/database_key_store.dart';
import 'package:ovica/core/database/encrypted_database.dart';
import 'package:ovica/core/database/storage_exception.dart';
import 'package:ovica/core/theme/app_spacing.dart';
import 'package:ovica/core/theme/app_theme.dart';

import '../test/core/database/test_records_database.dart';

void main() => runApp(
  MaterialApp(
    title: 'Storage check',
    theme: AppTheme.light,
    darkTheme: AppTheme.dark,
    home: const StorageCheckScreen(),
  ),
);

/// Always has the same answer, to act out a wrong or a missing key.
class _PretendKeyStore implements DatabaseKeyStore {
  const _PretendKeyStore(this.key);

  final DatabaseKey? key;

  @override
  Future<DatabaseKey?> read() async => key;

  @override
  Future<void> write(DatabaseKey key) async {}

  @override
  Future<void> delete() async {}
}

class StorageCheckScreen extends StatefulWidget {
  const StorageCheckScreen({super.key});

  @override
  State<StorageCheckScreen> createState() => _StorageCheckScreenState();
}

class _StorageCheckScreenState extends State<StorageCheckScreen> {
  static const _keyStore = KeychainKeyStore(name: 'storage_check_key');

  String _result = 'Checking...';
  bool _failed = false;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    // Every start adds a record, so restarting the app shows that the
    // earlier ones were kept.
    _run(() => _saveAndRead('App started'));
  }

  Future<File> _file() async {
    final support = await getApplicationSupportDirectory();
    final folder = Directory('${support.path}/storage_check');
    await folder.create(recursive: true);
    return File('${folder.path}/records.db');
  }

  /// Runs one check, and shows its result or its error.
  Future<void> _run(Future<String> Function() check) async {
    setState(() => _busy = true);
    var failed = false;
    String result;
    try {
      result = await check();
    } on StorageException catch (error) {
      failed = true;
      result = error.failure.message;
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _failed = failed;
      _result = result;
    });
  }

  Future<String> _read(DatabaseKeyStore keyStore, {String? save}) async {
    final database = TestRecordsDatabase(
      await openEncryptedDatabase(file: await _file(), keyStore: keyStore),
    );
    try {
      if (save != null) await database.save(save);
      final records = await database.readAll();
      return [
        'Records: ${records.length}',
        for (final (index, record) in records.indexed) '${index + 1}. $record',
      ].join('\n');
    } finally {
      await database.close();
    }
  }

  Future<String> _saveAndRead(String text) => _read(_keyStore, save: text);

  Future<String> _delete() async {
    await (await _file()).parent.delete(recursive: true);
    await _keyStore.delete();
    return 'The test records and their key were deleted.';
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final checks = <(String, Future<String> Function())>[
      ('Save a test record', () => _saveAndRead('Test record')),
      ('Read the records', () => _read(_keyStore)),
      (
        'Try a wrong key',
        () => _read(_PretendKeyStore(DatabaseKey.generate())),
      ),
      ('Pretend the key is missing', () => _read(const _PretendKeyStore(null))),
      ('Delete the test data', _delete),
    ];

    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.lg),
          children: [
            Semantics(
              header: true,
              child: Text('Storage check', style: theme.textTheme.titleLarge),
            ),
            const SizedBox(height: AppSpacing.sm),
            Text(
              'Development tool, not part of Ovica. Test text only.\n'
              'Build: ${kReleaseMode ? 'release' : 'debug or profile'}',
              style: theme.textTheme.bodyMedium,
            ),
            const SizedBox(height: AppSpacing.md),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Text(
                  _failed ? 'Refused: $_result' : _result,
                  style: theme.textTheme.bodyLarge?.copyWith(
                    color: _failed ? theme.colorScheme.error : null,
                  ),
                ),
              ),
            ),
            const SizedBox(height: AppSpacing.md),
            for (final (label, check) in checks) ...[
              FilledButton(
                onPressed: _busy ? null : () => _run(check),
                child: Text(label),
              ),
              const SizedBox(height: AppSpacing.sm),
            ],
          ],
        ),
      ),
    );
  }
}
