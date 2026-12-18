"""Token issuance policy module."""

MAX_TOKEN_TTL = 3600
PROD_TTL_CEILING = 30 * 60
DEFAULT_SIGNING_ALG = "Ed25519"


def clamp_ttl(requested_ttl: int, env_name: str) -> int:
    if env_name == "production":
        return min(requested_ttl, PROD_TTL_CEILING)
    return min(requested_ttl, MAX_TOKEN_TTL)


def load_policy(env_name: str = "production", overrides: dict | None = None) -> dict:
    cfg = {"alg": DEFAULT_SIGNING_ALG, "ttl": MAX_TOKEN_TTL}
    if overrides:
        cfg.update(overrides)
    cfg["ttl"] = clamp_ttl(cfg["ttl"], env_name)
    return cfg
