// Checks encrypted storage inside a real app, with the real iOS Keychain:
//
//   flutter test integration_test/storage_test.dart -d <device-id>

import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:path_provider/path_provider.dart';

import 'package:ovica/core/database/database_key_store.dart';
import 'package:ovica/core/database/encrypted_database.dart';
import 'package:ovica/core/database/storage_exception.dart';

import '../test/core/database/test_records_database.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  const marker = 'OVICA_TEST_RECORD_MARKER';
  // Separate from the name that the real app will use.
  const keyStore = KeychainKeyStore(name: 'storage_test_key');
  const otherKeyStore = KeychainKeyStore(name: 'storage_test_other_key');

  late Directory support;
  late Directory folder;
  late File file;

  setUp(() async {
    support = await getApplicationSupportDirectory();
    folder = Directory('${support.path}/storage_test');
    if (folder.existsSync()) folder.deleteSync(recursive: true);
    folder.createSync(recursive: true);
    file = File('${folder.path}/records.db');
    await keyStore.delete();
    await otherKeyStore.delete();
  });
  tearDown(() async {
    folder.deleteSync(recursive: true);
    await keyStore.delete();
    await otherKeyStore.delete();
  });

  Future<TestRecordsDatabase> open(DatabaseKeyStore keyStore) async =>
      TestRecordsDatabase(
        await openEncryptedDatabase(file: file, keyStore: keyStore),
      );

  Future<void> createRecords() async {
    final database = await open(keyStore);
    await database.save(marker);
    await database.close();
  }

  Matcher throwsStorage(StorageFailure failure) => throwsA(
    isA<StorageException>().having((e) => e.failure, 'failure', failure),
  );

  testWidgets('the key in the Keychain opens the records again', (_) async {
    expect(await keyStore.read(), isNull);
    await createRecords();
    final key = await keyStore.read();
    expect(key, isNotNull);

    final database = await open(keyStore);
    expect(await database.readAll(), [marker]);
    await database.close();
    expect((await keyStore.read())!.hex, key!.hex);
  });

  testWidgets('a wrong key is refused', (_) async {
    await createRecords();
    await otherKeyStore.write(DatabaseKey.generate());

    await expectLater(
      open(otherKeyStore),
      throwsStorage(StorageFailure.cannotOpen),
    );
  });

  testWidgets('a missing key is not replaced', (_) async {
    await createRecords();
    final before = file.readAsBytesSync();
    await keyStore.delete();

    await expectLater(open(keyStore), throwsStorage(StorageFailure.keyMissing));
    expect(await keyStore.read(), isNull);
    expect(file.readAsBytesSync(), before);
  });

  testWidgets('no file in the app holds the key or plain text', (_) async {
    final database = await open(keyStore);
    await database.save(marker);
    final key = (await keyStore.read())!.hex;

    // The whole of the app's private storage: Documents, Library and tmp.
    final container = support.parent.parent;
    var checked = 0;
    for (final entry in container.listSync(recursive: true)) {
      if (entry is! File) continue;
      final content = latin1.decode(entry.readAsBytesSync());
      expect(content.contains(marker), isFalse, reason: entry.path);
      expect(content.contains(key), isFalse, reason: entry.path);
      checked++;
    }
    expect(checked, greaterThan(0));
    expect(
      latin1.decode(file.readAsBytesSync()),
      isNot(startsWith('SQLite format 3')),
    );
    await database.close();
  });
}
