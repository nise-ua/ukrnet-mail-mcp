"""Only the macOS system keychain is currently supported."""
import sys

SERVICE = 'ukrnet-mail'


def backend():
    if sys.platform != 'darwin':
        raise RuntimeError('macOS Keychain is required')
    from keyring.backends.macOS import Keyring
    return Keyring()


def get_password(account):
    return backend().get_password(SERVICE, account)


def save_password(account, password):
    backend().set_password(SERVICE, account, password)


def delete_password(account):
    backend().delete_password(SERVICE, account)
