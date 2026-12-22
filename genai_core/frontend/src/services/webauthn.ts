/** Browser-side WebAuthn serialization and binary conversion helpers. */

import type { PasskeyOptionsResponse } from './api'

type JsonDescriptor = {
  id: string
  type?: PublicKeyCredentialType
}

type JsonCreationOptions = Record<string, unknown> & {
  challenge: string
  user: { id: string; [key: string]: unknown }
  excludeCredentials?: JsonDescriptor[]
}

type JsonRequestOptions = Record<string, unknown> & {
  challenge: string
  allowCredentials?: JsonDescriptor[]
}

function fromBase64Url(value: string): Uint8Array<ArrayBuffer> {
  const base64 = value.replace(/-/g, '+').replace(/_/g, '/')
  const padded = base64 + '='.repeat((4 - (base64.length % 4)) % 4)
  const binary = window.atob(padded)
  const bytes = new Uint8Array(binary.length)

  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index)
  }

  return bytes
}

function toBase64Url(value: ArrayBuffer): string {
  const bytes = new Uint8Array(value)
  let binary = ''

  for (const byte of bytes) {
    binary += String.fromCharCode(byte)
  }

  return window.btoa(binary)
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/g, '')
}

function requireWebAuthnSupport() {
  if (
    !window.isSecureContext ||
    !window.PublicKeyCredential ||
    !navigator.credentials
  ) {
    throw new Error(
      'Passkeys require a supported browser and a secure origin (HTTPS or localhost).'
    )
  }
}

function serializeCredential(
  credential: PublicKeyCredential,
  response: AuthenticatorAttestationResponse | AuthenticatorAssertionResponse
): Record<string, unknown> {
  const serializedResponse: Record<string, unknown> = {
    clientDataJSON: toBase64Url(response.clientDataJSON),
  }

  if ('attestationObject' in response) {
    serializedResponse.attestationObject = toBase64Url(
      response.attestationObject
    )
    serializedResponse.transports = response.getTransports?.() ?? []
  } else {
    serializedResponse.authenticatorData = toBase64Url(
      response.authenticatorData
    )
    serializedResponse.signature = toBase64Url(response.signature)
    serializedResponse.userHandle = response.userHandle
      ? toBase64Url(response.userHandle)
      : null
  }

  return {
    id: credential.id,
    rawId: toBase64Url(credential.rawId),
    type: credential.type,
    response: serializedResponse,
    clientExtensionResults: credential.getClientExtensionResults(),
    authenticatorAttachment: credential.authenticatorAttachment,
  }
}

export async function createPasskeyCredential(
  result: PasskeyOptionsResponse
): Promise<Record<string, unknown>> {
  requireWebAuthnSupport()

  const options = result.options as JsonCreationOptions
  const publicKeyOptions = {
    ...options,
    challenge: fromBase64Url(options.challenge),
    user: {
      ...options.user,
      id: fromBase64Url(options.user.id),
    },
    excludeCredentials: options.excludeCredentials?.map((item) => ({
      ...item,
      id: fromBase64Url(item.id),
    })),
  } as unknown as PublicKeyCredentialCreationOptions
  const credential = (await navigator.credentials.create({
    publicKey: publicKeyOptions,
  })) as PublicKeyCredential | null

  if (!credential || !('attestationObject' in credential.response)) {
    throw new Error('Passkey setup was cancelled or could not be completed.')
  }

  return serializeCredential(
    credential,
    credential.response as AuthenticatorAttestationResponse
  )
}

export async function getPasskeyAssertion(
  result: PasskeyOptionsResponse
): Promise<Record<string, unknown>> {
  requireWebAuthnSupport()

  const options = result.options as JsonRequestOptions
  const publicKeyOptions = {
    ...options,
    challenge: fromBase64Url(options.challenge),
    allowCredentials: options.allowCredentials?.map((item) => ({
      ...item,
      id: fromBase64Url(item.id),
    })),
  } as unknown as PublicKeyCredentialRequestOptions
  const credential = (await navigator.credentials.get({
    publicKey: publicKeyOptions,
  })) as PublicKeyCredential | null

  if (!credential || !('authenticatorData' in credential.response)) {
    throw new Error('Passkey sign-in was cancelled or could not be completed.')
  }

  return serializeCredential(
    credential,
    credential.response as AuthenticatorAssertionResponse
  )
}
