import json, re, os
from house_design.brief import FIELDS, from_strings, validate
from config import MODEL


def offline(text):
    t = text.lower().replace("×", "x")
    for i, w in enumerate("zero one two three four five six seven eight nine ten".split()):
        t = re.sub(r"\b" + w + r"\b", str(i), t)
    t = re.sub(r"\bfeet\b", "ft", t)
    if re.search(
        r"\b(no|without|remove|delete|except|don't|not|instead|minus|less|more)\b|-\s*\d", t
    ):
        raise ValueError("For removal or negation, specify the exact field, e.g. balcony=no")
    patch = {}
    m = re.search(
        r"(?<![\d.])(\d+(?:\.\d+)?)\s*(ft|m|mm)?\s*(?:x|by)\s*(\d+(?:\.\d+)?)\s*(ft|mm|m)\b", t
    )
    if m:
        patch.update(
            width=m[1] + (m[2] or m[4]), depth=m[3] + m[4], display="ft" if m[4] == "ft" else "m"
        )
    for field in ("floors", "bedrooms", "bathrooms"):
        m = re.search(r"(?<![\d.])(\d+)\s*" + field[:-1] + r"s?\b", t)
        if m:
            patch[field] = m[1]
    m = re.search(r"\b(?:ground|g)\s*(?:plus|\+)\s*(\d+)\b", t)
    if m:
        patch["floors"] = str(1 + int(m[1]))
    for k in ("kitchen", "living", "dining", "balcony", "terrace"):
        if re.search(r"\b" + k + r"\b", t):
            patch[k] = "yes"
    if not patch:
        raise ValueError("Try width=35 ft; depth=50 ft or enter the brief in the editor.")
    return from_strings(patch)


def online(text, brief, client=None):
    if client is None:
        if not os.getenv("OPENAI_API_KEY"):
            raise ValueError("Set OPENAI_API_KEY to enable online commands")
        from openai import OpenAI

        client = OpenAI(timeout=35, max_retries=1)
    item = {
        "type": "object",
        "additionalProperties": False,
        "required": ["key", "value"],
        "properties": {
            "key": {"type": "string", "enum": list(FIELDS)},
            "value": {"type": "string"},
        },
    }
    tool = {
        "type": "function",
        "name": "revise_brief",
        "strict": True,
        "description": "Extract explicit edits only. Use empty edits if ambiguous. Never approve or export.",
        "parameters": {
            "type": "object",
            "additionalProperties": False,
            "required": ["edits"],
            "properties": {"edits": {"type": "array", "items": item}},
        },
    }
    r = client.responses.create(
        model=MODEL,
        store=False,
        tools=[tool],
        tool_choice="required",
        parallel_tool_calls=False,
        instructions="Update only supplied details. Prior numeric lengths in metres. Output lengths with m or ft suffix. hall is corridor width. height is storey height. Floors include ground. parking is a car count. Flags yes/no. display m or ft. shape rectangle. Never infer regulations or missing values.",
        input=json.dumps({"current": brief, "request": text}),
    )
    calls = [c for c in r.output if c.type == "function_call"]
    if len(calls) != 1 or calls[0].name != "revise_brief":
        raise ValueError("Unexpected tool request")
    data = json.loads(calls[0].arguments)
    if (
        type(data) != dict
        or set(data) != {"edits"}
        or type(data["edits"]) != list
        or not 0 < len(data["edits"]) <= len(FIELDS)
    ):
        raise ValueError("Specify the exact fields to change")
    patch = {}
    for e in data["edits"]:
        if (
            type(e) != dict
            or set(e) != {"key", "value"}
            or e["key"] not in FIELDS
            or e["key"] in patch
        ):
            raise ValueError("Invalid edit")
        patch[e["key"]] = e["value"]
    return from_strings(patch)


def route(text, brief, cloud=False):
    if type(text) != str or not text.strip() or len(text) > 2000:
        raise ValueError("Enter 1 to 2000 characters")
    if "=" in text:
        fields = {}
        for part in text.split(";"):
            k, sep, v = part.strip().partition("=")
            if not sep or k.lower() in fields:
                raise ValueError("Use unique key=value pairs separated by semicolons")
            fields[k.lower()] = v
        patch = from_strings(fields)
    else:
        patch = online(text, brief) if cloud else offline(text)
    return validate({**brief, **patch})
