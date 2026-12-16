def valid_username(name):
    return len(name.strip()) >= 3


def normalize_email(email):
    return email.strip().lower()


def page(items, number, size):
    start = (number - 1) * size
    return items[start:start + size]
