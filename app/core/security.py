from passlib.context import CryptContext

_crypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return _crypt_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _crypt_context.verify(plain, hashed)
