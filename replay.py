"""按送达顺序读取本地设备记录。"""
import argparse
import json
from pathlib import Path


FIXTURES = Path(__file__).resolve().parent / 'fixtures'


def load_feed(directory=FIXTURES):
    contract = json.loads((directory / 'contract.json').read_text(encoding='utf-8'))
    events = json.loads((directory / 'records.json').read_text(encoding='utf-8'))
    references = set()
    for event in events:
        if set(event) != {'origin', 'kind', 'ref', 'data'} or not isinstance(event['data'], dict):
            raise ValueError('记录封套格式无效')
        if event['origin'] not in contract['origins_by_kind'].get(event['kind'], []):
            raise ValueError(f"来源或记录类型未登记：{event['ref']}")
        if not isinstance(event['ref'], str) or not event['ref'] or event['ref'] in references:
            raise ValueError('记录引用为空或重复')
        references.add(event['ref'])
    return events


def read_page(events, after=0, limit=50):
    if after < 0 or after > len(events) or limit < 1:
        raise ValueError('游标超出记录范围，或读取条数小于一')
    stop = min(after + limit, len(events))
    return {
        'after': stop,
        'remaining': len(events) - stop,
        'records': [{'cursor': index + 1, **events[index]} for index in range(after, stop)],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--after', type=int, default=0, help='上一页返回的游标')
    parser.add_argument('--limit', type=int, default=50, help='最多读取的记录数')
    args = parser.parse_args()
    try:
        page = read_page(load_feed(), args.after, args.limit)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(page, ensure_ascii=False))


if __name__ == '__main__':
    main()
