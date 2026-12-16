def is_leap_year(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def overlaps(first, second):
    return first[0] < second[1] and second[0] < first[1]


def format_minutes(total):
    return f"{total // 60}:{total % 60:02d}"


def next_weekday(day):
    return (day + 1) % 7


def is_open(hour):
    return 9 <= hour < 17


def chunk(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]


def unique_in_order(items):
    return list(dict.fromkeys(items))
