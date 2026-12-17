// Keep these client-side limits aligned with security/password_policy.py.
// The backend remains authoritative and applies the same limits to every API path.
export const MIN_PASSWORD_LENGTH = 15
export const MAX_PASSWORD_LENGTH = 128
