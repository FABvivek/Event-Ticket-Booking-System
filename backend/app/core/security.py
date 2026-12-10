import hashlib
import secrets


def hash_password(password: str) -> str:
    """Hash a plaintext password using scrypt with a random salt."""
    salt = secrets.token_bytes(16)
    derived_key = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt${salt.hex()}${derived_key.hex()}"
