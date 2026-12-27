import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:ovica/core/database/database_key_store.dart';
import 'package:ovica/core/database/storage_exception.dart';

void main() {
  final binding = TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('plugins.it_nomads.com/flutter_secure_storage');
  const keyStore = KeychainKeyStore();

  void reply(Future<Object?> Function(MethodCall) handler) {
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, handler);
    addTearDown(
      () => binding.defaultBinaryMessenger.setMockMethodCallHandler(
        channel,
        null,
      ),
    );
  }

  Matcher throwsStorage(StorageFailure failure) => throwsA(
    isA<StorageException>().having((e) => e.failure, 'failure', failure),
  );

  testWidgets('asks for a device-only key that is not synchronized', (
    tester,
  ) async {
    final calls = <MethodCall>[];
    reply((call) async {
      calls.add(call);
      return null;
    });

    await keyStore.write(DatabaseKey.generate());
    expect(await keyStore.read(), isNull);
    await keyStore.delete();

    expect(calls.map((call) => call.method), ['write', 'read', 'delete']);
    for (final call in calls) {
      final options = (call.arguments as Map)['options'] as Map;
      expect(options['accessibility'], 'unlocked_this_device');
      expect(options['synchronizable'], 'false');
      expect(options['useSecureEnclave'], 'false');
    }
  }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));

  testWidgets('an error is not mistaken for a missing key', (tester) async {
    reply((_) async => throw PlatformException(code: '-25308'));
    await expectLater(
      keyStore.read(),
      throwsStorage(StorageFailure.keychainUnavailable),
    );
  }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));

  testWidgets('an empty or damaged stored key is rejected', (tester) async {
    for (final stored in ['', 'damaged']) {
      reply((_) async => stored);
      await expectLater(
        keyStore.read(),
        throwsStorage(StorageFailure.keyInvalid),
      );
    }
  }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));
}
