# SPDX-License-Identifier: Apache-2.0
"""Checking a file against its schema. A small validator, so the kit needs nothing outside the standard library."""

import os

from .base import KIT, load

# Every keyword a schema in kit/schemas/ may use. A test fails if a schema uses one that is not here,
# so a rule written into a schema is never silently ignored.
KEYWORDS = {
    "type", "enum", "const", "minLength", "minimum", "maximum", "exclusiveMinimum", "required", "properties",
    "additionalProperties", "items", "minItems", "maxItems", "maxLength",
}  # fmt: skip
ANNOTATIONS = {"$schema", "$id", "title", "description", "default", "examples"}


def wrong_form(obj, types):
    """What to add to a type fault. A switch written as text or a number is read as its more cautious setting."""
    if "boolean" in types and "string" not in types:
        return f", found {obj!r}. Write true or false without quotes. The more cautious setting applies until then"
    return ""


def check(obj, schema, path, errs):
    """A small validator for the subset of JSON Schema the kit uses."""
    t = schema.get("type")
    if t:
        types = t if isinstance(t, list) else [t]
        ok = any(
            (x == "string" and isinstance(obj, str))
            or (x == "number" and isinstance(obj, (int, float)) and not isinstance(obj, bool))
            or (x == "integer" and isinstance(obj, int) and not isinstance(obj, bool))
            or (x == "boolean" and isinstance(obj, bool))
            or (x == "object" and isinstance(obj, dict))
            or (x == "array" and isinstance(obj, list))
            or (x == "null" and obj is None)
            for x in types
        )
        if not ok:
            errs.append(f"{path}: expected {'/'.join(types)}{wrong_form(obj, types)}")
            return
    if "enum" in schema and obj not in schema["enum"]:
        errs.append(f"{path}: {obj!r} is not one of {schema['enum']}")
    if "const" in schema and obj != schema["const"]:
        errs.append(f"{path}: must be {schema['const']!r}")
    if isinstance(obj, str):
        check_string(obj, schema, path, errs)
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        check_number(obj, schema, path, errs)
    if isinstance(obj, dict):
        for r in schema.get("required", []):
            if r not in obj:
                errs.append(f"{path}: missing '{r}'")
        props = schema.get("properties", {})
        for k, v in obj.items():
            if k in props:
                check(v, props[k], f"{path}.{k}", errs)
            elif isinstance(schema.get("additionalProperties"), dict):
                check(v, schema["additionalProperties"], f"{path}.{k}", errs)
            elif schema.get("additionalProperties") is False:
                errs.append(f"{path}: '{k}' is not a field this file has. Check the spelling")
    if isinstance(obj, list):
        if len(obj) < schema.get("minItems", 0):
            errs.append(f"{path}: needs at least {schema['minItems']}")
        if len(obj) > schema.get("maxItems", len(obj)):
            errs.append(f"{path}: has more than {schema['maxItems']}")
        for i, v in enumerate(obj if "items" in schema else []):
            check(v, schema["items"], f"{path}[{i}]", errs)


def check_string(obj, schema, path, errs):
    if len(obj) < schema.get("minLength", 0):
        errs.append(f"{path}: must not be empty")
    if len(obj) > schema.get("maxLength", len(obj)):
        errs.append(f"{path}: is longer than {schema['maxLength']} characters")


def check_number(obj, schema, path, errs):
    if obj != obj or obj in (float("inf"), float("-inf")):
        errs.append(f"{path}: must be a finite number")
    if "minimum" in schema and obj < schema["minimum"]:
        errs.append(f"{path}: below minimum {schema['minimum']}")
    if "maximum" in schema and obj > schema["maximum"]:
        errs.append(f"{path}: above maximum {schema['maximum']}")
    if "exclusiveMinimum" in schema and obj <= schema["exclusiveMinimum"]:
        errs.append(f"{path}: must be more than {schema['exclusiveMinimum']}")


def validate_file(path, name, errs):
    if not os.path.lexists(path):  # a link to nothing is a file that cannot be read, not a missing one
        errs.append(f"{path}: file missing")
        return None
    try:
        obj = load(path)
    except ValueError as e:
        errs.append(f"{path}: not valid JSON ({e})")
        return None
    except OSError as e:
        errs.append(f"{path}: cannot be read ({e.strerror or e})")
        return None
    check(obj, load(os.path.join(KIT, "schemas", name + ".schema.json")), os.path.basename(path), errs)
    return obj
