import re


def slugify(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def truncate(text, limit):
    return text if len(text) <= limit else text[:limit - 3] + "..."


def initials(full_name):
    return "".join(word[0].upper() for word in full_name.split())


def word_counts(text):
    counts = {}
    for word in text.lower().split():
        counts[word] = counts.get(word, 0) + 1
    return counts


def mask_card(number):
    return "*" * (len(number) - 4) + number[-4:]


def is_palindrome(text):
    cleaned = [c.lower() for c in text if c.isalnum()]
    return cleaned == cleaned[::-1]


def parse_tags(raw):
    return [tag.strip() for tag in raw.split(",") if tag.strip()]
