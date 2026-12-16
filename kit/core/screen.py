# SPDX-License-Identifier: Apache-2.0
"""What is never written to the record: a secret, and contact details where the business names people
by reference only (spec §9.1). The record itself applies this to every entry, so a new command cannot
write round it. The gate applies it first, to refuse a request in the gate's own words."""

import os
import re
import unicodedata

from .base import load

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}(?![\w-])(?!:[\w/~])")  # not user@host:path
PHONE = re.compile(
    r"\+\d{1,3}(?:[ .-]?\(?\d{2,5}\)?){2,5}"  # with a country code
    r"|(?<![\w.-])\(?[2-9]\d{2}\)?[\s.-]?[2-9]\d{2}[\s.-]?\d{4}(?![\w-])"  # ten digits, area code first
    r"|(?<![\w.-])0\d{2,4}[\s-]\d{3,4}[\s-]\d{3,4}(?![\w-])"  # a national number with a leading zero
)
LABELLED = re.compile(r"(?i)(inv(oice)?|ref(erence)?|order|po|no|id|#)[\s.:#-]*$")  # a reference number

SECRET_NAME = re.compile(
    r"(pass(word|wd|phrase)?|pwd|secret|clientsecret|apikey|accesstoken|refreshtoken|token|otp|mfa(code)?|"
    r"2fa(code)?|verificationcode|onetimecode|privatekey|credential|cookie|auth(orization)?|bearer|sessionid)s?"
)
# A longer name that ends in one of these is a secret too, as `portal_password` or `client_api_key` is.
# The short words above are left out here, since `compass` ends in "pass" and `max_tokens` in "tokens".
SECRET_SUFFIX = re.compile(
    r".+(password|passwd|passphrase|pwd|secret|apikey|(access|refresh|auth|api|bearer|session|id)token|"
    r"mfacode|2facode|verificationcode|onetimecode|privatekey|sessionid)s?"
)
SECRET_NUMBER = re.compile(
    r"(pass(word|wd|phrase)?|pwd|otp|mfa(code)?|2fa(code)?|verificationcode|onetimecode|pin)s?"
)
SECRET_VALUE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}"  # a signed web token
    r"|\b(sk|pk|rk)[-_](live|test|proj|ant)[-_][\w-]{16,}"
    r"|\bsk-[A-Za-z0-9]{20,}"
    r"|\b(ghp|gho|ghu|ghs|github_pat)_\w{20,}"
    r"|\bxox[abprs]-[\w-]{10,}"
    r"|\bAKIA[0-9A-Z]{16}\b"
    r"|\bBearer\s+[\w.~+/-]{20,}"
    r"|(?i:\b(pass(word|wd|phrase)?|pwd|api[ _-]?key|otp|one[ -]time code|verification code)(\s*[:=]\s*|\s+is\s+)"
    r"(?=\S*[\d!@#$%^&*])\S{6,})"  # a secret given in a sentence, as `password: ...` or `the password is ...`
)

SECRET = (
    "it carries a password, a key, a token or a one-time code. A seat never holds one: the person "
    "signs in or submits from their own session (spec §9.1)"
)
CONTACT = (
    "it carries an email address or a telephone number, and the boundaries say this kind of data is "
    "named by reference only. Use the person's reference and ask again (spec §9.1)"
)


def plain(text):
    return unicodedata.normalize("NFKC", str(text))


def text_of(value):
    """Every piece of text in a value, keys included. A long whole number is read as text too, since
    a telephone number is often stored as one."""
    if isinstance(value, str):
        yield plain(value)
    elif isinstance(value, dict):
        for k, v in value.items():
            yield plain(k)
            yield from text_of(v)
    elif isinstance(value, list):
        for v in value:
            yield from text_of(v)
    elif isinstance(value, int) and not isinstance(value, bool) and 10**9 <= abs(value) < 10**15:
        yield str(abs(value))


def has_contact(value):
    for t in text_of(value):
        if EMAIL.search(t):
            return True
        for m in PHONE.finditer(t):
            if not LABELLED.search(t[max(0, m.start() - 12) : m.start()]):
                return True
    return False


def has_secret(value):
    if isinstance(value, dict):
        for k, v in value.items():
            name = re.sub(r"[^a-z0-9]", "", plain(k).lower())
            named = SECRET_NAME.fullmatch(name) or SECRET_SUFFIX.fullmatch(name)
            if named and isinstance(v, str) and v.strip():
                return True
            if SECRET_NUMBER.fullmatch(name) and isinstance(v, int) and not isinstance(v, bool):
                return True
            if has_secret(v):
                return True
        return False
    if isinstance(value, list):
        return any(map(has_secret, value))
    return isinstance(value, str) and bool(SECRET_VALUE.search(plain(value)))


def by_reference(d):
    path = os.path.join(d, "BOUNDARIES.json")
    classes = load(path).get("by_reference") if os.path.exists(path) else None
    return classes if classes and isinstance(classes, list) else None


def carries_a_secret(req):
    """A password, key, token or one-time code never passes through a seat (spec §9.1). A request that
    carries one is refused and is not written to the record, whatever the business has configured."""
    return "this request is refused: " + SECRET if has_secret(req) else None


def names_someone(d, req):
    """Data a business names by reference only (spec §9.1): a request about it that carries an email
    address or a telephone number is refused, and is not written to the record. A class the request
    leaves out is read as one of those the boundaries name."""
    classes = by_reference(d)
    if not classes:
        return None
    named = req.get("data_class") if isinstance(req, dict) else None
    if isinstance(named, str) and named not in classes and named:
        return None
    return "this request is refused: " + CONTACT if has_contact(req) else None


def unwritable(d, type_, fields, from_a_seat):
    """Why this entry may not be written, or None. A secret is refused in every entry. Contact details
    are refused in the entries that carry what a seat wrote, where the boundaries name data by reference."""
    if has_secret(fields):
        return SECRET
    if type_ in from_a_seat and by_reference(d):
        req = fields.get("request")
        if type_ == "gate" and isinstance(req, dict):
            return CONTACT if names_someone(d, req) else None
        if has_contact(fields):
            return CONTACT
    return None
