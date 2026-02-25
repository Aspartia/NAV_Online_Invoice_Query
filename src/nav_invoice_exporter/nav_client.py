from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from xml.etree.ElementTree import Element, SubElement, tostring, fromstring, register_namespace

import requests

from .config import NavConfig

logger = logging.getLogger(__name__)

# Namespaces (NAV v3.0)
API_NS = "http://schemas.nav.gov.hu/OSA/3.0/api"
COMMON_NS = "http://schemas.nav.gov.hu/NTCA/1.0/common"
NS = {"api": API_NS, "common": COMMON_NS}

register_namespace("", API_NS)
register_namespace("common", COMMON_NS)


def q_api(tag: str) -> str:
    return f"{{{API_NS}}}{tag}"


def q_common(tag: str) -> str:
    return f"{{{COMMON_NS}}}{tag}"


@dataclass(frozen=True)
class NavClient:
    cfg: NavConfig
    sleep_seconds: float = 6.0
    timeout_seconds: int = 240

    # ----------------------------
    # Crypto helpers
    # ----------------------------
    @staticmethod
    def sha512_upper_hex(s: str) -> str:
        return hashlib.sha512(s.encode("utf-8")).hexdigest().upper()

    @staticmethod
    def sha3_512_upper_hex(s: str) -> str:
        return hashlib.sha3_512(s.encode("utf-8")).hexdigest().upper()

    @staticmethod
    def utc_timestamp_iso_ms() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

    @staticmethod
    def mask_timestamp(ts_iso: str) -> str:
        digits = "".join(ch for ch in ts_iso if ch.isdigit())
        if len(digits) > 14:
            digits = digits[:-3]
        return digits

    @staticmethod
    def request_id() -> str:
        return datetime.now(timezone.utc).strftime("RID%y%j%H%M%S%f")[:-5]

    def build_basic_headers(self) -> tuple[str, str, str, str]:
        req_id = self.request_id()
        ts = self.utc_timestamp_iso_ms()
        pwd_hash = self.sha512_upper_hex(self.cfg.tech_password or "")
        ts_mask = self.mask_timestamp(ts)
        sign_input = f"{req_id}{ts_mask}{self.cfg.signing_key}"
        req_sig = self.sha3_512_upper_hex(sign_input)
        return req_id, ts, pwd_hash, req_sig

    def add_header_user_software(self, root: Element, req_id: str, ts: str, pwd_hash: str, req_sig: str) -> None:
        header = SubElement(root, q_common("header"))
        SubElement(header, q_common("requestId")).text = req_id
        SubElement(header, q_common("timestamp")).text = ts
        SubElement(header, q_common("requestVersion")).text = self.cfg.api_version
        SubElement(header, q_common("headerVersion")).text = "1.0"

        user = SubElement(root, q_common("user"))
        SubElement(user, q_common("login")).text = self.cfg.tech_user
        ph = SubElement(user, q_common("passwordHash"))
        ph.set("cryptoType", "SHA-512")
        ph.text = pwd_hash
        SubElement(user, q_common("taxNumber")).text = self.cfg.tax_number

        rs = SubElement(user, q_common("requestSignature"))
        rs.set("cryptoType", "SHA3-512")
        rs.text = req_sig

        software = SubElement(root, q_api("software"))
        SubElement(software, q_api("softwareId")).text = self.cfg.software_id
        SubElement(software, q_api("softwareName")).text = self.cfg.software_name
        SubElement(software, q_api("softwareOperation")).text = self.cfg.software_op
        SubElement(software, q_api("softwareMainVersion")).text = self.cfg.software_version
        SubElement(software, q_api("softwareDevName")).text = self.cfg.software_devname
        SubElement(software, q_api("softwareDevContact")).text = self.cfg.software_devcont

    # ----------------------------
    # Utils
    # ----------------------------
    @staticmethod
    def safe_float(val: Any) -> Optional[float]:
        if val is None:
            return None
        try:
            if isinstance(val, (int, float)):
                return float(val)
            s = str(val).strip()
            if s == "":
                return None
            s = s.replace(" ", "").replace(",", ".")
            return float(s)
        except Exception:
            return None

    @staticmethod
    def _t_ns(element: Element, path_with_prefix: str) -> Optional[str]:
        node = element.find(path_with_prefix, NS)
        return node.text.strip() if (node is not None and node.text) else None

    @staticmethod
    def split_date_ranges(start_date: str, end_date: str, max_days: int = 35) -> List[Tuple[str, str]]:
        ranges: List[Tuple[str, str]] = []
        current = datetime.fromisoformat(start_date)
        end = datetime.fromisoformat(end_date)
        if current > end:
            return ranges
        while current <= end:
            slice_end = min(current + timedelta(days=max_days - 1), end)
            ranges.append((current.strftime("%Y-%m-%d"), slice_end.strftime("%Y-%m-%d")))
            current = slice_end + timedelta(days=1)
        return ranges

    # ----------------------------
    # NAV HTTP
    # ----------------------------
    def nav_post(self, path: str, xml_element: Element) -> str:
        url = f"{self.cfg.base_url}/invoiceService/v3/{path}"
        xml_bytes = tostring(xml_element, encoding="utf-8", method="xml")

        try:
            resp = requests.post(
                url,
                data=xml_bytes,
                headers={"Content-Type": "application/xml; charset=utf-8", "Accept": "application/xml"},
                timeout=self.timeout_seconds,
            )
            if resp.status_code != 200:
                # Do not raise immediately: log response body first for troubleshooting
                logger.error("NAV request failed with status=%s", resp.status_code)
                logger.error("NAV response body:\n%s", resp.text)
                resp.raise_for_status()
            return resp.text
        finally:
            # Rate-limit safety
            time.sleep(self.sleep_seconds)

    def query_invoice_digest(self, date_from: str, date_to: str, page_num: int, direction: str) -> str:
        root = Element(q_api("QueryInvoiceDigestRequest"))
        req_id, ts, pwd_hash, req_sig = self.build_basic_headers()
        self.add_header_user_software(root, req_id, ts, pwd_hash, req_sig)

        SubElement(root, q_api("page")).text = str(page_num)
        SubElement(root, q_api("invoiceDirection")).text = direction

        iq = SubElement(root, q_api("invoiceQueryParams"))
        mandatory = SubElement(iq, q_api("mandatoryQueryParams"))
        issue = SubElement(mandatory, q_api("invoiceIssueDate"))
        SubElement(issue, q_api("dateFrom")).text = date_from
        SubElement(issue, q_api("dateTo")).text = date_to

        return self.nav_post("queryInvoiceDigest", root)

    # ----------------------------
    # Public API: fetch
    # ----------------------------
    def fetch_invoices(self, date_from: str, date_to: str, direction: str, max_pages: int) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []

        for page in range(1, max_pages + 1):
            logger.info("Query page %s (%s) for %s -> %s", page, direction, date_from, date_to)

            xml_text = self.query_invoice_digest(date_from, date_to, page_num=page, direction=direction)
            if not xml_text:
                logger.warning("Empty response received.")
                break

            doc = fromstring(xml_text)
            current_page = self._t_ns(doc, ".//api:currentPage")
            available_page = self._t_ns(doc, ".//api:availablePage")
            logger.info("Page %s/%s", current_page, available_page)

            digests = doc.findall(".//api:invoiceDigest", NS)
            if not digests:
                logger.info("No more invoices on this page.")
                break

            for d in digests:
                net = self._t_ns(d, "api:invoiceNetAmount")
                vat = self._t_ns(d, "api:invoiceVatAmount")
                net_huf = self._t_ns(d, "api:invoiceNetAmountHUF")
                vat_huf = self._t_ns(d, "api:invoiceVatAmountHUF")

                net_f = self.safe_float(net)
                vat_f = self.safe_float(vat)
                net_huf_f = self.safe_float(net_huf)
                vat_huf_f = self.safe_float(vat_huf)

                invoice_gross = None
                invoice_gross_huf = None
                if net_f is not None and vat_f is not None:
                    invoice_gross = net_f + vat_f
                elif net_f is not None:
                    invoice_gross = net_f

                if net_huf_f is not None and vat_huf_f is not None:
                    invoice_gross_huf = net_huf_f + vat_huf_f
                elif net_huf_f is not None:
                    invoice_gross_huf = net_huf_f

                raw_insdate = self._t_ns(d, "api:insDate")
                upload_date = raw_insdate
                if raw_insdate:
                    try:
                        upload_date = datetime.fromisoformat(raw_insdate.replace("Z", "+00:00")).strftime("%Y-%m-%d")
                    except Exception:
                        upload_date = raw_insdate

                results.append(
                    {
                        "currentPage": current_page,
                        "availablePage": available_page,
                        "modificationIndex": self._t_ns(d, "api:modificationIndex"),
                        "Original invoice number": self._t_ns(d, "api:originalInvoiceNumber"),
                        "Invoice number": self._t_ns(d, "api:invoiceNumber"),
                        "Invoice issue date": self._t_ns(d, "api:invoiceIssueDate"),
                        "Upload date": upload_date,
                        "Payment due date": self._t_ns(d, "api:paymentDate"),
                        "Delivery/fulfillment date": self._t_ns(d, "api:invoiceDeliveryDate"),
                        "Supplier name": self._t_ns(d, "api:supplierName"),
                        "Customer name": self._t_ns(d, "api:customerName"),
                        "Invoice net amount (invoice currency)": net,
                        "Invoice net amount (HUF)": net_huf,
                        "Invoice VAT amount (invoice currency)": vat,
                        "Invoice VAT amount (HUF)": vat_huf,
                        "Invoice gross amount (invoice currency)": invoice_gross,
                        "Invoice gross amount (HUF)": invoice_gross_huf,
                        "Currency": self._t_ns(d, "api:currency"),
                        "transactionId": self._t_ns(d, "api:transactionId"),
                        "invoiceDirection": direction,
                        "Invoice category": self._t_ns(d, "api:invoiceCategory"),
                        "Invoice operation": self._t_ns(d, "api:invoiceOperation"),
                        "Payment method": self._t_ns(d, "api:paymentMethod"),
                        "Supplier tax number (core)": self._t_ns(d, "api:supplierTaxNumber"),
                        "Supplier group VAT ID": self._t_ns(d, "api:supplierGroupMemberTaxNumber"),
                        "Customer tax number (core)": self._t_ns(d, "api:customerTaxNumber"),
                        "Customer group VAT ID": self._t_ns(d, "api:customerGroupMemberTaxNumber"),
                        "Invoice appearance": self._t_ns(d, "api:invoiceAppearance"),
                        "Data source": self._t_ns(d, "api:source"),
                    }
                )

            if (
                available_page
                and current_page
                and available_page.isdigit()
                and current_page.isdigit()
                and int(current_page) >= int(available_page)
            ):
                logger.info("Reached the last page.")
                break

        return results

    def fetch_invoices_for_long_range(
        self, start_date: str, end_date: str, direction: str, max_pages_per_slice: int
    ) -> List[Dict[str, Any]]:
        ranges = self.split_date_ranges(start_date, end_date, max_days=35)
        logger.info("Splitting range %s -> %s into %s slices.", start_date, end_date, len(ranges))

        all_results: List[Dict[str, Any]] = []
        for idx, (d_from, d_to) in enumerate(ranges, start=1):
            logger.info("Slice %s/%s: %s -> %s (%s)", idx, len(ranges), d_from, d_to, direction)
            slice_rows = self.fetch_invoices(d_from, d_to, direction=direction, max_pages=max_pages_per_slice)
            all_results.extend(slice_rows)
            time.sleep(0.5)

        return all_results