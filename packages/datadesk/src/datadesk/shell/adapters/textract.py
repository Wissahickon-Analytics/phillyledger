"""An `OcrService` adapter for Amazon Textract, which costs money for each page it reads."""

from dataclasses import dataclass
from typing import Any

from boto3.session import Session
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from botocore.session import Session as BotocoreSession

from datadesk.core.ocr import OCR_CONFIG
from datadesk.shell.adapters.s3 import QUIET_SESSION_VARIABLES
from datadesk.shell.ports import EffectError
from datadesk.shell.settings import TextractSettings

_PARSED = "before-parse.textract.AnalyzeDocument"


@dataclass(frozen=True, slots=True)
class TextractOcr:
    """Amazon Textract, asked AnalyzeDocument with the TABLES feature, as the old repo asked it.

    `client` is a boto3 Textract client whose own retries are off, so the executor's tries are
    the only ones, and each is a call that may be paid for.
    """

    client: Any

    def analyze(self, page_png: bytes, config: str) -> bytes:
        """Return the body of Textract's response to one page's PNG, the bytes it sent.

        botocore reads the body into a dict and drops it, so a handler of its ``before-parse``
        event keeps the bytes of this one call.

        Raises
        ------
        ValueError
            When `config` is not `OCR_CONFIG`, the one call this adapter makes.
        EffectError
            For any client or botocore error, chained.
        """
        if config != OCR_CONFIG:
            raise ValueError(f"the Textract adapter makes the call {OCR_CONFIG!r}, not {config!r}")
        bodies: list[bytes] = []

        def keep(response_dict: dict[str, Any], **_: Any) -> None:
            bodies.append(response_dict["body"])

        events = self.client.meta.events
        events.register(_PARSED, keep)
        try:
            self.client.analyze_document(Document={"Bytes": page_png}, FeatureTypes=["TABLES"])
        except (ClientError, BotoCoreError) as error:
            raise EffectError(f"Textract AnalyzeDocument: {error}") from error
        finally:
            events.unregister(_PARSED, keep)
        return bodies[-1]


def textract_ocr(settings: TextractSettings) -> TextractOcr:
    """Build the Textract adapter from `settings` alone, isolated as `s3_store` is.

    The botocore session maps none of its session variables to the environment and reads
    `os.devnull` as its config and credentials files, so no AWS_* variable or profile gives
    the keys or the region. The client ignores a configured endpoint, so
    AWS_ENDPOINT_URL_TEXTRACT and AWS_ENDPOINT_URL send the page nowhere else.
    """
    session = Session(botocore_session=BotocoreSession(session_vars=QUIET_SESSION_VARIABLES))
    config = Config(
        region_name=settings.region,
        ignore_configured_endpoint_urls=True,
        retries={"mode": "standard", "total_max_attempts": 1},
    )
    client = session.client(
        "textract",
        aws_access_key_id=settings.access_key_id,
        aws_secret_access_key=settings.secret_access_key,
        config=config,
    )
    return TextractOcr(client)
