"""Select an explicitly configured credential source for an account."""
import os
import re
import sys

SERVICE = 'ukrnet-mail'


class CredentialConfigurationError(Exception):
    """A safe, actionable credential configuration error."""


def backend():
    if sys.platform != 'darwin':
        raise RuntimeError('macOS Keychain is required')
    from keyring.backends.macOS import Keyring
    return Keyring()


def get_password(account):
    source = os.environ.get('UKRNET_CREDENTIAL_SOURCE', 'keychain')
    if source == 'environment':
        configured_account = os.environ.get('UKRNET_ACCOUNT', '')
        if not re.fullmatch(r'[^@\s\x00-\x1f\x7f]+@ukr\.net', configured_account) or configured_account != configured_account.lower() or len(configured_account) > 320:
            raise CredentialConfigurationError('Set UKRNET_ACCOUNT to the full lowercase account address for environment credentials.')
        if account != configured_account:
            raise CredentialConfigurationError('Requested account does not match UKRNET_ACCOUNT for environment credentials.')
        password = os.environ.get('UKRNET_APP_PASSWORD', '')
        if not password:
            raise CredentialConfigurationError('Set UKRNET_APP_PASSWORD in the client environment and restart the server.')
        return password
    if source != 'keychain':
        raise CredentialConfigurationError('UKRNET_CREDENTIAL_SOURCE must be keychain or environment.')
    return backend().get_password(SERVICE, account)


def save_password(account, password):
    backend().set_password(SERVICE, account, password)


def delete_password(account):
    backend().delete_password(SERVICE, account)
