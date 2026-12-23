from pathlib import Path
from urllib.parse import urlparse

try:
    from .extract_fitur import PUBLIC_HOSTINGS
except ImportError:
    from extract_fitur import PUBLIC_HOSTINGS

# shortcut: daftar statis Tranco top 10k; perbarui file-nya beberapa bulan sekali.
ALLOWLIST = {
    line.strip()
    for line in Path(__file__).with_name("allowlist_top10k.txt").read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith("#")
}

# Domain populer yang menampung konten buatan pengguna atau pengalihan: sering dipakai phishing, jadi tetap dicek.
NOT_ALLOWLISTED = PUBLIC_HOSTINGS + [
    # hosting / penyimpanan
    "amazonaws.com", "amazonaws.com.cn", "googleapis.com", "googleapis.cn", "cloudfront.net", "sharepoint.com",
    "windows.net", "googleusercontent.com", "b-cdn.net", "wordpress.com", "workers.dev", "dropbox.com",
    "azurewebsites.net", "azureedge.net", "azureedge.us", "wixsite.com", "myshopify.com", "weebly.com",
    "appspot.com", "onrender.com", "railway.app", "notion.site", "notion.so", "jimdofree.com", "altervista.org",
    "square.site", "canva.site", "canva.com", "webflow.io", "mystrikingly.com", "tilda.ws", "r2.dev", "carrd.co",
    "vercel.app", "beget.tech", "ucoz.ru", "framer.app", "framer.website", "ipfs.io", "dweb.link",
    "cloudflare-ipfs.com", "translate.goog",
    # formulir dan dokumen
    "docs.google.com", "drive.google.com", "sites.google.com", "script.google.com", "storage.cloud.google.com",
    "forms.gle", "forms.office.com", "onedrive.live.com", "onedrive.com", "1drv.ms", "jotform.com", "typeform.com",
    # pemendek URL dan tautan
    "bit.ly", "t.co", "tinyurl.com", "lnkd.in", "cutt.ly", "is.gd", "ow.ly", "t.me", "linktr.ee",
]


def is_allowlisted(url):
    """True jika host (atau domain induknya) ada di daftar domain populer dan bukan platform konten pengguna."""
    hostname = (urlparse(url if "://" in url else "http://" + url).hostname or "").lower().rstrip(".")
    if not hostname or ".blogspot." in f".{hostname}":
        return False
    if any(hostname == d or hostname.endswith("." + d) for d in NOT_ALLOWLISTED):
        return False
    parts = hostname.split(".")
    return any(".".join(parts[i:]) in ALLOWLIST for i in range(len(parts) - 1))
