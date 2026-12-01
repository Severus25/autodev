import re

FENCE = re.compile(r"```[a-zA-Z0-9_+-]*\n(.*?)```", re.DOTALL)
OPEN_FENCE = re.compile(r"```[a-zA-Z0-9_+-]*\n(.*)$", re.DOTALL)


def extract_code(text):
    match = FENCE.search(text)
    if match:
        return match.group(1).strip()
    match = OPEN_FENCE.search(text)
    if match:
        return match.group(1).strip()
    return text.strip()