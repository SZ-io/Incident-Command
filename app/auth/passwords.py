"""Password hashing with Argon2id."""

from threading import BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

# The OWASP minimum: 19 MiB, 2 passes, 1 thread. Argon2id is the library's default type.
HASHER = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
NOTHING = "no account has this password"
NOTHING_HASH = HASHER.hash(NOTHING)

# At most 4 hashes at once, about 76 MiB, so a burst of logins cannot fill a small host.
_slots = BoundedSemaphore(4)


def hash_password(password: str) -> str:
    with _slots:
        return HASHER.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """False only for a wrong password. A damaged hash raises an error."""
    with _slots:
        try:
            return HASHER.verify(password_hash, password)
        except VerifyMismatchError:
            return False


def verify_nothing() -> None:
    """Take as long as a real check, so a login's time does not show if a name exists."""
    verify_password(NOTHING_HASH, NOTHING)
