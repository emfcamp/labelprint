import subprocess
from typing import Optional

from brother_ql import BrotherQLRaster, convert  # type: ignore[import-untyped]

from .rendering import render_asset_label, render_box_label


def is_brother_ql_printer(name: str) -> bool:
    n = name.lower()
    return "_ql_" in n or n.startswith("ql_") or n.endswith("_ql")


def get_supported_printers() -> list[str]:
    lines = subprocess.check_output(["lpstat", "-p"]).decode("utf-8").split("\n")
    names = [line.split()[1] for line in lines if line.startswith("printer")]
    return [n for n in names if is_brother_ql_printer(n)]


def send_brother_ql_label(  # pylint: disable=too-many-arguments
    tag: str,
    name: str,
    qr_url: str,
    contents: Optional[str],
    template: str,
    printer: str,
    model: str,
    copies: int = 1,
) -> None:
    if template == "box":
        image = render_box_label(tag, name, qr_url, contents)
    else:
        image = render_asset_label(tag, name, qr_url)

    qlr = BrotherQLRaster(model)
    instructions = convert(qlr, [image], "62", cut=True, rotate=0)

    for _ in range(copies):
        subprocess.run(
            ["lp", "-d", printer, "-o", "raw", "-s", "-"],
            input=instructions,
            check=True,
        )
