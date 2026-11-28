"""Read a catalogue for vocabulary construction. Never read evaluation data."""
import csv
import math


def load_catalogue(path):
    with open(path, encoding='utf-8-sig', newline='') as stream:
        raw = list(csv.DictReader(stream))
    rows, seen = [], set()
    for index, row in enumerate(raw, 2):
        pid = row.get('product_id', row.get('id', '')).strip()
        if not pid or pid in seen:
            raise ValueError(f'Catalogue row {index}: missing or duplicate product ID')
        seen.add(pid)
        price = float(row['price'])
        if not math.isfinite(price) or price < 0:
            raise ValueError(f'Catalogue row {index}: invalid price')
        rows.append(dict(id=pid, name=row.get('title', row.get('name', '')),
                         category=row['category'].strip().lower(),
                         colour=row.get('colour', row.get('color', '')).strip().lower(),
                         size=row['size'].strip().lower(),
                         brand=row['brand'].strip().lower(), price=price))
    if not rows:
        raise ValueError('Catalogue is empty')
    return rows
