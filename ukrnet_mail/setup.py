"""Interactive local setup; passwords are never accepted as arguments."""
import argparse
import getpass
import warnings

from .credentials import delete_password, save_password


def main(argv=None):
    parser = argparse.ArgumentParser(description='Manage a UKR.NET application password in macOS Keychain.')
    parser.add_argument('action', choices=['connect', 'disconnect'])
    args = parser.parse_args(argv)
    account = input('Full lowercase UKR.NET email address: ').strip()
    if account != account.lower() or not account.endswith('@ukr.net') or len(account) <= len('@ukr.net'):
        print('Enter a full lowercase @ukr.net address.')
        return 1
    try:
        if args.action == 'connect':
            with warnings.catch_warnings():
                warnings.simplefilter('error', getpass.GetPassWarning)
                password = getpass.getpass('UKR.NET application password (never your main password): ')
            if not password:
                print('No password entered; nothing saved.')
                return 1
            save_password(account, password)
            print('Application password saved to macOS Keychain.')
        else:
            delete_password(account)
            print('Saved credential removed. Revoke the application password at UKR.NET as well.')
    except Exception:
        print('Credential operation failed. Use an interactive terminal and unlock macOS Keychain; no plaintext fallback is used.')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
