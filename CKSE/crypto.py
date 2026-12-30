import hashlib

from coincurve import PrivateKey, PublicKey
from Crypto.Cipher import AES
from Crypto.Hash import CMAC

N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141  # secp256k1 的群階


def F(key: bytes, data: bytes, output_len: int = 32) -> bytes:
    output = b""
    counter = 0

    while len(output) < output_len:
        message = data + bytes([counter])

        cmac = CMAC.new(
            key=key,
            msg=message,
            ciphermod=AES,
        )
        output += cmac.digest()

        counter += 1

    return output[:output_len]


def Fp(key: bytes, data: bytes) -> int:
    output = F(key, data, output_len=48)
    value = int.from_bytes(output, byteorder="big") % N

    return value or 1


def H(tag: int, key: bytes, data: bytes, output_len: int = 32) -> bytes:
    output = b""
    counter = 0

    while len(output) < output_len:
        message = bytes([tag, counter]) + key + data
        output += hashlib.sha256(message).digest()
        counter += 1

    return output[:output_len]


def encode_fields(*parts) -> bytes:
    output = bytearray()

    for part in parts:
        if isinstance(part, str):
            part = part.encode("utf-8")
        elif isinstance(part, int):
            part = part.to_bytes(8, byteorder="big")
        elif not isinstance(part, bytes):
            raise TypeError(f"Unsupported type: {type(part)}")

        output.extend(len(part).to_bytes(2, byteorder="big"))
        output.extend(part)

    return bytes(output)


def xor(data_a: bytes, data_b: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(data_a, data_b))


def g_pow(x: int) -> bytes:
    return PrivateKey(x.to_bytes(32, "big")).public_key.format()


def pow_point(p: bytes, x: int) -> bytes:
    return PublicKey(p).multiply(x.to_bytes(32, "big")).format()
