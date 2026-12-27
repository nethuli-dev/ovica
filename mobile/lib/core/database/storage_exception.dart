/// The reasons that encrypted storage can refuse to open.
enum StorageFailure {
  /// The app is running without a version of SQLite that can encrypt.
  encryptionUnavailable(
    'Encryption is not available, so no data was read or saved.',
  ),

  /// There is a database, but the Keychain no longer has its key.
  keyMissing(
    'The key for the existing data is missing. The data was not changed.',
  ),

  /// The stored key is empty or not in the expected form.
  keyInvalid('The stored key is not valid. The data was not changed.'),

  /// The Keychain reported an error, for example because the iPhone is locked.
  keychainUnavailable('The Keychain could not be used.'),

  /// Wrong key, damaged file or a file that is not encrypted. SQLite reports
  /// the same error for all three, so they cannot be told apart.
  cannotOpen('The encrypted data could not be opened with this key.');

  const StorageFailure(this.message);

  final String message;
}

/// Thrown when encrypted storage cannot be opened safely.
///
/// This deliberately leaves out the original error. An SQLite error can
/// include the statement that failed, and that statement can contain the key.
class StorageException implements Exception {
  const StorageException(this.failure);

  final StorageFailure failure;

  @override
  String toString() => 'StorageException: ${failure.message}';
}
