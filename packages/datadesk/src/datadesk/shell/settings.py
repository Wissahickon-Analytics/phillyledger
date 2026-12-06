"""The settings of the R2 buckets and of Textract, which a command loads from the environment."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import assert_never

VARIABLES = (
    "DATADESK_R2_ENDPOINT_URL",
    "DATADESK_R2_ACCESS_KEY_ID",
    "DATADESK_R2_SECRET_ACCESS_KEY",
    "DATADESK_R2_ARCHIVE_BUCKET",
)
RELEASE_VARIABLE = "DATADESK_R2_RELEASE_BUCKET"
TEXTRACT_VARIABLES = (
    "DATADESK_TEXTRACT_ACCESS_KEY_ID",
    "DATADESK_TEXTRACT_SECRET_ACCESS_KEY",
    "DATADESK_TEXTRACT_REGION",
)


@dataclass(frozen=True, slots=True)
class Settings:
    """Where the archive bucket is, and the keys that open it. Its repr leaves both keys out."""

    endpoint_url: str
    access_key_id: str = field(repr=False)
    secret_access_key: str = field(repr=False)
    archive_bucket: str


@dataclass(frozen=True, slots=True)
class ReleaseSettings:
    """The archive's settings and the release bucket, which `datadesk release` alone reads.

    The release bucket opens with the archive's endpoint and keys (decision 22).
    """

    archive: Settings
    release_bucket: str


@dataclass(frozen=True, slots=True)
class TextractSettings:
    """The keys and the region of Textract, which ``datadesk ocr --spend`` alone reads.

    Its repr leaves both keys out.
    """

    access_key_id: str = field(repr=False)
    secret_access_key: str = field(repr=False)
    region: str


class MissingSettings(Exception):
    """A variable that `load_settings` needs is unset or empty. The message names no value."""


def load_settings(environ: Mapping[str, str]) -> Settings:
    """Read the four DATADESK_R2_* variables from `environ`.

    Raises
    ------
    MissingSettings
        Naming every variable that is unset or empty.
    """
    if missing := [name for name in VARIABLES if not environ.get(name)]:
        raise MissingSettings(f"set {', '.join(missing)} in the environment")
    return Settings(*(environ[name] for name in VARIABLES))


def load_release_settings(environ: Mapping[str, str]) -> ReleaseSettings:
    """Read the four DATADESK_R2_* variables of the archive and DATADESK_R2_RELEASE_BUCKET.

    Raises
    ------
    MissingSettings
        Naming every variable of the five that is unset or empty.
    """
    if missing := [name for name in (*VARIABLES, RELEASE_VARIABLE) if not environ.get(name)]:
        raise MissingSettings(f"set {', '.join(missing)} in the environment")
    return ReleaseSettings(load_settings(environ), environ[RELEASE_VARIABLE])


def load_textract_settings(environ: Mapping[str, str]) -> TextractSettings:
    """Read the three DATADESK_TEXTRACT_* variables from `environ`.

    Raises
    ------
    MissingSettings
        Naming every variable of the three that is unset or empty.
    """
    if missing := [name for name in TEXTRACT_VARIABLES if not environ.get(name)]:
        raise MissingSettings(f"set {', '.join(missing)} in the environment")
    return TextractSettings(*(environ[name] for name in TEXTRACT_VARIABLES))


def hide_keys(text: str, *settings: Settings | TextractSettings) -> str:
    """Replace each non-empty key of each of `settings` in `text` with `$` and its variable's name.

    A service message that echoes the access key then prints `$DATADESK_R2_ACCESS_KEY_ID` in
    its place. Everything `datadesk` prints after the settings load passes through here, with
    every settings the command has loaded.
    """
    for each in settings:
        match each:
            case Settings():
                keys = {
                    "DATADESK_R2_ACCESS_KEY_ID": each.access_key_id,
                    "DATADESK_R2_SECRET_ACCESS_KEY": each.secret_access_key,
                }
            case TextractSettings():
                keys = {
                    "DATADESK_TEXTRACT_ACCESS_KEY_ID": each.access_key_id,
                    "DATADESK_TEXTRACT_SECRET_ACCESS_KEY": each.secret_access_key,
                }
            case _:
                assert_never(each)
        for name, key in keys.items():
            if key:
                text = text.replace(key, f"${name}")
    return text
