from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import find_dotenv, load_dotenv


@dataclass(frozen=True)
class NavConfig:
    nav_env: str
    base_url: str

    tech_user: str
    tech_password: str
    signing_key: str
    tax_number: str
    api_version: str

    software_id: str
    software_name: str
    software_op: str
    software_version: str
    software_devname: str
    software_devcont: str


REQUIRED_ENV_VARS = [
    "TECH_USER",
    "TECH_PASSWORD",
    "SIGNING_KEY",
    "TAX_NUMBER",
    "API_VERSION",
    "SOFTWARE_ID",
    "SOFTWARE_NAME",
    "SOFTWARE_OP",
    "SOFTWARE_VERSION",
    "SOFTWARE_DEVNAME",
    "SOFTWARE_DEVCONT",
]


def load_config(dotenv_path: str | None = None) -> NavConfig:
    """
    Load configuration from environment variables (optionally from a .env file).
    Raises ValueError if required variables are missing.
    """
    if dotenv_path is None:
        dotenv_path = find_dotenv()
    if dotenv_path:
        load_dotenv(dotenv_path)

    nav_env = os.getenv("NAV_ENV", "test").lower()
    base_url = (
        "https://api-test.onlineszamla.nav.gov.hu"
        if nav_env == "test"
        else "https://api.onlineszamla.nav.gov.hu"
    )

    missing = [k for k in REQUIRED_ENV_VARS if not (os.getenv(k) or "").strip()]
    if missing:
        raise ValueError(f"Missing .env variables: {', '.join(missing)}")

    return NavConfig(
        nav_env=nav_env,
        base_url=base_url,
        tech_user=os.getenv("TECH_USER", "").strip(),
        tech_password=os.getenv("TECH_PASSWORD", "").strip(),
        signing_key=os.getenv("SIGNING_KEY", "").strip(),
        tax_number=(os.getenv("TAX_NUMBER") or "").strip(),
        api_version=os.getenv("API_VERSION", "").strip(),
        software_id=os.getenv("SOFTWARE_ID", "").strip(),
        software_name=os.getenv("SOFTWARE_NAME", "").strip(),
        software_op=os.getenv("SOFTWARE_OP", "").strip(),
        software_version=os.getenv("SOFTWARE_VERSION", "").strip(),
        software_devname=os.getenv("SOFTWARE_DEVNAME", "").strip(),
        software_devcont=os.getenv("SOFTWARE_DEVCONT", "").strip(),
    )