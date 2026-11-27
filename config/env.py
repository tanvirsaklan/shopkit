"""Tiny helpers to read typed values from environment / .env."""
import os


def env(key, default=""):
    return os.getenv(key, default).strip()


def env_bool(key, default=False):
    v = os.getenv(key)
    if v is None or v.strip() == "":
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


def env_int(key, default=0):
    try:
        return int(env(key, str(default)))
    except ValueError:
        return default


def env_float(key, default=0.0):
    try:
        return float(env(key, str(default)))
    except ValueError:
        return default


def env_list(key, default=""):
    return [x.strip().strip("\"'") for x in env(key, default).split(",") if x.strip()]
