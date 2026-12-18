"""Feature flag and accepted algorithm guard."""

FLAG_PREFIX = "allow_"
COMPAT_KEY = "legacy_hmac"


def compat_flag_name() -> str:
    return f"{FLAG_PREFIX}{COMPAT_KEY}"


def default_flags(env_name: str = "production") -> dict[str, bool]:
    return {
        compat_flag_name(): env_name != "strict",
        "allow_strict_audience": True,
    }


def accepted_algorithms(env_name: str = "production") -> list[str]:
    flags = default_flags(env_name)
    algs = ["Ed25519"]
    if flags.get(compat_flag_name()):
        algs.append("HS256")
    return algs
