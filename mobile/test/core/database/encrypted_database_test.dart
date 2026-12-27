import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:sqlite3/sqlite3.dart';

import 'package:ovica/core/database/database_key_store.dart';
import 'package:ovica/core/database/encrypted_database.dart';
import 'package:ovica/core/database/storage_exception.dart';

import 'test_records_database.dart';

/// Keeps the key in memory, because the Mac tests have no iOS Keychain.
class FakeKeyStore implements DatabaseKeyStore {
  FakeKeyStore([this.key]);

  DatabaseKey? key;
  int writes = 0;

  /// Pretends to save, as a faulty Keychain might.
  bool losesWrites = false;

  @override
  Future<DatabaseKey?> read() async => key;

  @override
  Future<void> write(DatabaseKey key) async {
    writes++;
    if (!losesWrites) this.key = key;
  }

  @override
  Future<void> delete() async => key = null;
}

/// Holds back every key after the first one until the test allows it. This
/// forces the worst order: the first key is already in use when the second one
/// would replace it.
class SlowKeyStore extends FakeKeyStore {
  final allowSecondWrite = Completer<void>();

  @override
  Future<void> write(DatabaseKey key) async {
    if (writes > 0) await allowSecondWrite.future;
    await super.write(key);
  }
}

/// Fails while [locked], as the Keychain does when the iPhone is locked.
class LockableKeyStore extends FakeKeyStore {
  bool locked = true;
  int reads = 0;

  @override
  Future<DatabaseKey?> read() async {
    reads++;
    if (locked) {
      throw const StorageException(StorageFailure.keychainUnavailable);
    }
    return super.read();
  }
}

Matcher throwsStorage(StorageFailure failure) => throwsA(
  isA<StorageException>().having((e) => e.failure, 'failure', failure),
);

void main() {
  const marker = 'OVICA_TEST_RECORD_MARKER';

  late Directory folder;
  late File file;

  setUp(() {
    folder = Directory.systemTemp.createTempSync('ovica_storage_test');
    file = File('${folder.path}/records.db');
  });
  tearDown(() => folder.deleteSync(recursive: true));

  Future<TestRecordsDatabase> open(DatabaseKeyStore keyStore) async =>
      TestRecordsDatabase(
        await openEncryptedDatabase(file: file, keyStore: keyStore),
      );

  /// Creates a database that holds the marker, and returns its key.
  Future<DatabaseKey> createRecords() async {
    final keyStore = FakeKeyStore();
    final database = await open(keyStore);
    await database.save(marker);
    await database.close();
    return keyStore.key!;
  }

  /// Every file in the folder, including SQLite's temporary ones.
  Map<String, String> filesOnDisk() => {
    for (final entry in folder.listSync().whereType<File>())
      entry.uri.pathSegments.last: latin1.decode(entry.readAsBytesSync()),
  };

  test('the correct key reads the records after reopening', () async {
    final key = await createRecords();

    final keyStore = FakeKeyStore(key);
    final database = await open(keyStore);
    expect(await database.readAll(), [marker]);
    await database.close();
    expect(keyStore.writes, 0, reason: 'an existing key is never replaced');
  });

  test('a wrong key is refused and the file is unchanged', () async {
    await createRecords();
    final before = file.readAsBytesSync();

    final wrong = FakeKeyStore(DatabaseKey.generate());
    await expectLater(open(wrong), throwsStorage(StorageFailure.cannotOpen));
    expect(file.readAsBytesSync(), before);
  });

  test('a missing key is never replaced when there is data', () async {
    await createRecords();
    final before = file.readAsBytesSync();

    final empty = FakeKeyStore();
    await expectLater(open(empty), throwsStorage(StorageFailure.keyMissing));
    expect(empty.writes, 0);
    expect(file.readAsBytesSync(), before);
  });

  test('without encryption support, nothing is created', () async {
    for (final cipher in [null, '']) {
      final keyStore = FakeKeyStore();
      await expectLater(
        openEncryptedDatabase(
          file: file,
          keyStore: keyStore,
          readCipher: (_) => cipher,
        ),
        throwsStorage(StorageFailure.encryptionUnavailable),
      );
      expect(keyStore.writes, 0);
      expect(folder.listSync(), isEmpty);
    }
  });

  test('a key that was not really saved is not used', () async {
    final keyStore = FakeKeyStore()..losesWrites = true;
    await expectLater(
      open(keyStore),
      throwsStorage(StorageFailure.keychainUnavailable),
    );
    expect(folder.listSync(), isEmpty);
  });

  test('an unencrypted database is refused and left alone', () async {
    sqlite3.open(file.path)
      ..execute("CREATE TABLE t (x); INSERT INTO t VALUES ('$marker')")
      ..close();
    // Shows that the search used in the next tests does find plain text.
    expect(filesOnDisk()['records.db'], contains(marker));
    final before = file.readAsBytesSync();

    await expectLater(
      open(FakeKeyStore(DatabaseKey.generate())),
      throwsStorage(StorageFailure.cannotOpen),
    );
    expect(file.readAsBytesSync(), before);
  });

  test('recovers if the first launch was interrupted', () async {
    file.createSync();
    final database = await open(FakeKeyStore(DatabaseKey.generate()));
    await database.save(marker);
    expect(await database.readAll(), [marker]);
    await database.close();
    expect(filesOnDisk()['records.db'], isNot(contains(marker)));
  });

  group('opening twice at the same time', () {
    test('creates one key, and the records stay readable', () async {
      final keyStore = SlowKeyStore();
      final first = open(keyStore);
      final second = openEncryptedDatabase(file: file, keyStore: keyStore);

      final database = await first;
      await database.save(marker);
      await database.close();
      keyStore.allowSecondWrite.complete();

      final other = TestRecordsDatabase(await second);
      expect(await other.readAll(), [marker]);
      await other.close();
      expect(keyStore.writes, 1);

      // As after a restart, when only the saved key is left.
      final reopened = await open(FakeKeyStore(keyStore.key));
      expect(await reopened.readAll(), [marker]);
      await reopened.close();
    });

    test('gives both callers the failure, then allows a retry', () async {
      final keyStore = LockableKeyStore();
      final refused = throwsStorage(StorageFailure.keychainUnavailable);
      await Future.wait([
        expectLater(open(keyStore), refused),
        expectLater(open(keyStore), refused),
      ]);
      expect(keyStore.reads, 1, reason: 'the attempt was shared');
      expect(keyStore.writes, 0);
      expect(folder.listSync(), isEmpty);

      keyStore.locked = false;
      final database = await open(keyStore);
      await database.save(marker);
      expect(await database.readAll(), [marker]);
      await database.close();
    });

    test('still checks a different key or a different file', () async {
      final keyStore = FakeKeyStore(await createRecords());
      final wrong = FakeKeyStore(DatabaseKey.generate());
      final plain = File('${folder.path}/plain.db');
      sqlite3.open(plain.path)
        ..execute('CREATE TABLE t (x)')
        ..close();

      final refused = throwsStorage(StorageFailure.cannotOpen);
      final correct = open(keyStore);
      await Future.wait([
        expectLater(open(wrong), refused),
        expectLater(
          openEncryptedDatabase(file: plain, keyStore: keyStore),
          refused,
        ),
      ]);
      final database = await correct;
      expect(await database.readAll(), [marker]);
      await database.close();
    });
  });

  test('a connection without encryption support is refused', () async {
    final keyStore = FakeKeyStore(await createRecords());
    final key = keyStore.key!.hex;
    final before = file.readAsBytesSync();

    for (final missing in [null, '']) {
      var checks = 0;
      await expectLater(
        openEncryptedDatabase(
          file: file,
          keyStore: keyStore,
          // The first check passes, so only the connection's own can refuse.
          readCipher: (_) => ++checks == 1 ? 'chacha20' : missing,
        ),
        throwsStorage(StorageFailure.encryptionUnavailable),
      );
      expect(checks, 2);
      expect(file.readAsBytesSync(), before);
      expect(keyStore.writes, 0);
      expect(keyStore.key!.hex, key);
    }
  });

  test('a file with an ordinary SQLite header is refused', () async {
    final keyStore = FakeKeyStore(await createRecords());
    final key = keyStore.key!.hex;
    final plain = File('${folder.path}/plain.db');
    sqlite3.open(plain.path)
      ..execute("CREATE TABLE t (x); INSERT INTO t VALUES ('$marker')")
      ..close();
    final before = plain.readAsBytesSync();
    expect(latin1.decode(before), startsWith('SQLite format 3'));

    // The key works on the encrypted file. Replacing the file just after it is
    // opened means that only the header check can notice the ordinary one.
    var checks = 0;
    await expectLater(
      openEncryptedDatabase(
        file: file,
        keyStore: keyStore,
        readCipher: (_) {
          if (++checks == 2) plain.renameSync(file.path);
          return 'chacha20';
        },
      ),
      throwsStorage(StorageFailure.encryptionUnavailable),
    );
    expect(checks, 2);
    expect(file.readAsBytesSync(), before);
    expect(keyStore.writes, 0);
    expect(keyStore.key!.hex, key);
  });

  for (final journal in ['delete', 'wal']) {
    test('no plain text in any file, journal mode $journal', () async {
      final database = await open(FakeKeyStore());
      await database.customStatement('PRAGMA journal_mode = $journal');
      // Large enough to spread over many pages.
      final text = List.filled(2000, marker).join(' ');
      await database.save(text);

      Map<String, String>? during;
      await database.transaction(() async {
        // Changing a saved row makes SQLite copy the old one to a temporary
        // file, so that the change can be undone.
        await database.customStatement(
          "UPDATE test_records SET body = body || ' $marker'",
        );
        // Sorting is another reason for SQLite to use temporary storage.
        await database
            .customSelect('SELECT body FROM test_records ORDER BY body DESC')
            .get();
        during = filesOnDisk();
      });

      expect(
        during!.keys,
        contains(journal == 'wal' ? 'records.db-wal' : 'records.db-journal'),
      );
      final after = filesOnDisk();
      await database.close();
      for (final files in [during!, after, filesOnDisk()]) {
        for (final MapEntry(key: name, value: content) in files.entries) {
          expect(content.contains(marker), isFalse, reason: name);
          expect(content, isNot(startsWith('SQLite format 3')), reason: name);
        }
      }
    });
  }

  test('the key never appears in files, errors or printed output', () async {
    final printed = StringBuffer();
    late DatabaseKey key;
    final wrong = DatabaseKey.generate();
    await runZoned(
      () async {
        key = await createRecords();
        try {
          await open(FakeKeyStore(wrong));
          fail('the wrong key was accepted');
        } on StorageException catch (error, stack) {
          printed.write('$error $stack');
        }
        // An error from the background connection, after it has the key.
        final database = await open(FakeKeyStore(key));
        try {
          await database.customStatement('NOT VALID SQL');
          fail('the statement was accepted');
        } catch (error, stack) {
          printed.write('$error $stack');
        }
        await database.close();
        printed.write('$key');
      },
      zoneSpecification: ZoneSpecification(
        print: (_, _, _, line) => printed.writeln(line),
      ),
    );

    expect(printed.toString(), contains('could not be opened'));
    for (final secret in [key.hex, wrong.hex]) {
      expect(printed.toString().toLowerCase(), isNot(contains(secret)));
      expect(filesOnDisk().values.join(), isNot(contains(secret)));
    }
  });

  group('DatabaseKey', () {
    test('is 256 bits and different every time', () {
      final keys = {for (var i = 0; i < 100; i++) DatabaseKey.generate().hex};
      expect(keys, hasLength(100));
      expect(keys, everyElement(matches(r'^[0-9a-f]{64}$')));
    });

    test('rejects empty and malformed values', () {
      final good = DatabaseKey.generate().hex;
      for (final bad in [
        '',
        ' ',
        good.substring(1),
        '${good}0',
        '$good\n',
        'g${good.substring(1)}',
        "${good.substring(2)}'\"",
        'password',
        String.fromCharCodes(List.filled(64, Random().nextInt(10))),
      ]) {
        expect(
          () => DatabaseKey.parse(bad),
          throwsStorage(StorageFailure.keyInvalid),
        );
      }
    });
  });
}
