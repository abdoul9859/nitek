"""
PDF Generator Service
Fetches rendered HTML from internal print endpoints and converts to PDF
using WeasyPrint. Returns base64-encoded PDF for Evolution API sendMedia.
"""

import asyncio
import base64
import logging
import os

import httpx
import weasyprint

logger = logging.getLogger(__name__)


async def generate_pdf_from_url(html_path: str) -> bytes:
    """Fetch HTML from an internal print endpoint and convert to PDF bytes.

    Args:
        html_path: The local URL path, e.g. "/invoices/print/42"

    Returns:
        Raw PDF bytes.
    """
    port = os.getenv("PORT", "8000")
    url = f"http://127.0.0.1:{port}{html_path}"
    logger.info("PDF generator: fetching HTML from %s", url)

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        html_content = resp.text

    # WeasyPrint is synchronous / CPU-bound → run in thread-pool executor
    loop = asyncio.get_event_loop()
    pdf_bytes = await loop.run_in_executor(
        None,
        lambda: weasyprint.HTML(string=html_content, base_url=url).write_pdf(),
    )
    logger.info("PDF generator: produced %d bytes", len(pdf_bytes))
    return pdf_bytes


async def generate_pdf_base64(html_path: str) -> str:
    """Generate a PDF and return it as a base64 data-URI string.

    The returned string is ready to be used as the ``media`` value in
    Evolution API's ``sendMedia`` endpoint.
    """
    pdf_bytes = await generate_pdf_from_url(html_path)
    b64 = base64.b64encode(pdf_bytes).decode("utf-8")
    return f"data:application/pdf;base64,{b64}"
