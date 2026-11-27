import re
from urllib.parse import urlsplit
from config import env_int


def valid_company(name):
    name = name.strip()
    min_len = env_int('COMPANY_MIN_LEN', 2)
    max_len = env_int('COMPANY_MAX_LEN', 100)
    if not min_len <= len(name) <= max_len or not re.fullmatch(r"[\w .,&'()\-+]+", name):
        raise ValueError(f'Enter a company name ({min_len}–{max_len} characters).')
    return name


def safe_url(url):
    try:
        p = urlsplit(url)
        host = p.hostname or ''
        return p.scheme == 'https' and '.' in host and not p.username and not p.password and not re.fullmatch(r'[\d.]+', host) and not host.endswith(('.local', '.internal', '.localhost')) and p.port in (None, 443)
    except (ValueError, TypeError):
        return False


def public_data(value):
    """Remove common contact fields before passing evidence to a model."""
    max_list = env_int('PUBLIC_DATA_MAX_LIST', 15)
    max_str = env_int('PUBLIC_DATA_MAX_STR', 10000)
    if isinstance(value, dict):
        return {k: public_data(v) for k,v in value.items() if not any(s in k.lower() for s in ('email','phone','mobile','address','contact','password','token'))}
    if isinstance(value, list):
        return [public_data(v) for v in value[:max_list]]
    if isinstance(value, str):
        return re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', '[redacted]', value)[:max_str]
    return value
