import 'dart:math';

import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import 'package:ovica/core/database/storage_exception.dart';

/// The secret that encrypts the database: 32 random bytes (256 bits),
/// written as 64 hexadecimal characters.
class DatabaseKey {
  /// Accepts only a complete key. SQLite would accept an empty one and then
  /// save everything without encryption.
  DatabaseKey.parse(this.hex) {
    if (!_validHex.hasMatch(hex)) {
      throw const StorageException(StorageFailure.keyInvalid);
    }
  }

  /// Creates a new key. `Random.secure` uses the operating system's
  /// cryptographic generator. A plain `Random` can be predicted.
  factory DatabaseKey.generate() {
    final random = Random.secure();
    return DatabaseKey.parse(
      List.generate(
        32,
        (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
      ).join(),
    );
  }

  static final _validHex = RegExp(r'^[0-9a-f]{64}$');

  /// The secret itself. Never log it or show it.
  final String hex;

  /// Hides the key, in case one is ever printed by mistake.
  @override
  String toString() => 'DatabaseKey(hidden)';
}

/// Where the database key is kept. Tests can use their own version.
abstract interface class DatabaseKeyStore {
  /// Returns null only if there is no key. Any other problem throws, so that
  /// an error is never mistaken for a missing key.
  Future<DatabaseKey?> read();

  Future<void> write(DatabaseKey key);

  Future<void> delete();
}

/// Keeps the database key in the iOS Keychain.
class KeychainKeyStore implements DatabaseKeyStore {
  const KeychainKeyStore({this.name = 'database_key'});

  /// The name of the entry in the Keychain.
  final String name;

  static const options = IOSOptions(
    accountName: 'com.ovica.wellness.database',
    // Readable only while the iPhone is unlocked, and never moved to another
    // device. The package's own default does allow moving.
    accessibility: KeychainAccessibility.unlocked_this_device,
    // Never copied to iCloud Keychain.
    synchronizable: false,
  );

  static const _storage = FlutterSecureStorage(iOptions: options);

  @override
  Future<DatabaseKey?> read() async {
    final value = await _guard(() => _storage.read(key: name));
    return value == null ? null : DatabaseKey.parse(value);
  }

  @override
  Future<void> write(DatabaseKey key) =>
      _guard(() => _storage.write(key: name, value: key.hex));

  @override
  Future<void> delete() => _guard(() => _storage.delete(key: name));

  Future<T> _guard<T>(Future<T> Function() action) async {
    try {
      return await action();
    } on PlatformException {
      throw const StorageException(StorageFailure.keychainUnavailable);
    } on MissingPluginException {
      throw const StorageException(StorageFailure.keychainUnavailable);
    }
  }
}
