import 'dart:convert';
import 'dart:io';

import 'package:drift/drift.dart' show QueryExecutor;
import 'package:drift/native.dart';
import 'package:flutter/foundation.dart' show visibleForTesting;
import 'package:sqlite3/sqlite3.dart';

import 'package:ovica/core/database/database_key_store.dart';
import 'package:ovica/core/database/storage_exception.dart';

/// Opens the encrypted database in [file], creating it the first time.
///
/// Returns a connection for a Drift database, which runs in the background so
/// that slow queries do not freeze the screen. Throws a [StorageException] if
/// anything is unsafe. It never opens or creates an unencrypted database.
///
/// Calls made at the same time share one preparation, so that a first launch
/// can never create two keys. Each call still gets its own connection.
///
/// The checks use `if` and `throw` rather than `assert`, because Dart removes
/// asserts from release builds.
Future<QueryExecutor> openEncryptedDatabase({
  required File file,
  required DatabaseKeyStore keyStore,
  @visibleForTesting String? Function(Database) readCipher = _readCipher,
}) async {
  final key = await _prepareOnce(file, keyStore, readCipher);

  return NativeDatabase.createInBackground(
    file,
    // Runs again here because this is a new connection. Drift's statement
    // logging stays off, as it is by default.
    setup: (database) => _unlock(database, key, _readCipher),
  );
}

/// The preparation that is running now, or null.
({String path, DatabaseKeyStore keyStore, Future<DatabaseKey> key})? _running;

/// Runs [_prepare], but never twice at the same time.
///
/// Callers with the same file and key store share the result, including a
/// failure. Any others wait for their turn, so that they are fully checked.
Future<DatabaseKey> _prepareOnce(
  File file,
  DatabaseKeyStore keyStore,
  String? Function(Database) readCipher,
) async {
  final path = file.absolute.path;
  while (_running != null) {
    final running = _running!;
    if (running.path == path && identical(running.keyStore, keyStore)) {
      return running.key;
    }
    try {
      await running.key;
    } on Object {
      // This failure belongs to the other caller, who also receives it.
    }
  }

  // Nothing may be awaited between the check above and this line. Otherwise
  // two callers could both see that nothing is running.
  final key = _prepare(file, keyStore, readCipher);
  _running = (path: path, keyStore: keyStore, key: key);
  try {
    return await key;
  } finally {
    // Also after a failure, so that the next call can try again.
    _running = null;
  }
}

/// Makes sure that [file] is encrypted, and returns the key that opens it.
Future<DatabaseKey> _prepare(
  File file,
  DatabaseKeyStore keyStore,
  String? Function(Database) readCipher,
) async {
  // First, before any key or file is created.
  final memory = sqlite3.openInMemory();
  try {
    _requireCipher(memory, readCipher);
  } finally {
    memory.close();
  }

  final isNew = !file.existsSync();
  final key = await _loadKey(keyStore, isNew: isNew);
  _verify(file, key, readCipher);
  return key;
}

Future<DatabaseKey> _loadKey(
  DatabaseKeyStore keyStore, {
  required bool isNew,
}) async {
  final stored = await keyStore.read();
  if (stored != null) return stored;

  // A new key cannot open old data. Creating one here would hide the problem
  // and make it look as if the user's records had disappeared.
  if (!isNew) throw const StorageException(StorageFailure.keyMissing);

  final created = DatabaseKey.generate();
  await keyStore.write(created);
  // Make sure the key was really saved before anything is encrypted with it.
  final saved = await keyStore.read();
  if (saved?.hex != created.hex) {
    throw const StorageException(StorageFailure.keychainUnavailable);
  }
  return created;
}

/// Opens [file] once to prove that the key works and the file is encrypted.
void _verify(
  File file,
  DatabaseKey key,
  String? Function(Database) readCipher,
) {
  // Also true if the app was closed in the middle of its first launch.
  final isEmpty = !file.existsSync() || file.lengthSync() == 0;
  try {
    final database = sqlite3.open(file.path);
    try {
      _unlock(database, key, readCipher);
      // SQLite leaves a new file empty until something is written. This
      // writes an empty, encrypted database.
      if (isEmpty) database.execute('VACUUM');
    } finally {
      database.close();
    }
  } on SqliteException {
    throw const StorageException(StorageFailure.cannotOpen);
  }

  // Every unencrypted SQLite file starts with this text.
  final header = file.openSync();
  try {
    final start = latin1.decode(header.readSync(15));
    if (start.isEmpty || start == 'SQLite format 3') {
      throw const StorageException(StorageFailure.encryptionUnavailable);
    }
  } finally {
    header.closeSync();
  }
}

/// Gives [database] its key, then reads from it.
///
/// SQLite accepts any key without checking it. A wrong one only fails when
/// something is read.
void _unlock(
  Database database,
  DatabaseKey key,
  String? Function(Database) readCipher,
) {
  _requireCipher(database, readCipher);
  try {
    // x'...' means these are the key's exact bytes, not a password.
    database
      ..execute("PRAGMA key = \"x'${key.hex}'\"")
      ..select('SELECT count(*) FROM sqlite_master');
  } on SqliteException {
    throw const StorageException(StorageFailure.cannotOpen);
  }
}

/// Stops if SQLite cannot encrypt. Dart can fall back to the iPhone's own
/// SQLite without a warning, and that version ignores the key.
void _requireCipher(Database database, String? Function(Database) readCipher) {
  final cipher = readCipher(database);
  if (cipher == null || cipher.isEmpty) {
    throw const StorageException(StorageFailure.encryptionUnavailable);
  }
}

/// The name of the encryption method. Ordinary SQLite does not know this
/// command and returns nothing.
String? _readCipher(Database database) {
  final rows = database.select('PRAGMA cipher');
  return rows.isEmpty ? null : rows.first.values.first as String?;
}
