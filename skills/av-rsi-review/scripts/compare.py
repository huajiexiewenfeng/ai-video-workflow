"""Compare saves per 1,000 plays in one pre-aligned cohort. No network access."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

GROUP = ('platform', 'account', 'distribution', 'cohort', 'age_hours')
FIELDS = (*GROUP, 'work', 'version', 'plays', 'saves')


def compare(rows, target):
    cohort = None
    data = {}
    for n, row in enumerate(rows, 2):
        if set(row) != set(FIELDS) or any(not (row[x] or '').strip() for x in FIELDS):
            raise ValueError(f'第 {n} 行缺字段、缺读数或列名不一致')
        item = {key: val.strip() for key, val in row.items()}
        if any(item[key].lower() in {'unknown', 'na', 'null', '-', '未知'} for key in FIELDS):
            raise ValueError(f'第 {n} 行含未核字段，请单列')
        key = tuple(item[x] for x in GROUP)
        if cohort is not None and cohort != key:
            raise ValueError('平台、账号、分发、组别或片龄不一致，请分组')
        cohort = key
        work = item['work']
        if work in data:
            raise ValueError(f'作品 {work} 有多条记录。请先核版本及累计读数')
        if any(not item[x].isascii() or not item[x].isdecimal()
               for x in ('age_hours', 'plays', 'saves')):
            raise ValueError(f'第 {n} 行的片龄和计数必须为非负整数')
        plays, saves = int(item['plays']), int(item['saves'])
        if plays == 0 or not int(item['age_hours']):
            raise ValueError('片龄或播放量为零，无法参与本次比较')
        data[work] = plays, saves
    if len(data) < 2 or target not in data or data[target][1] == 0:
        raise ValueError('至少两部不同作品，且目标作品须有一次以上收藏')

    def rank(minus):
        scores = {work: Fraction((saves - (minus if work == target else 0)) * 1000, plays)
                  for work, (plays, saves) in data.items()}
        return {work: (value, 1 + sum(x > value for x in scores.values()))
                for work, value in scores.items()}

    return rank(0), rank(1)


def main():
    parser = argparse.ArgumentParser(description='同组作品每千次播放收藏数。原始 CSV 保持只读。')
    parser.add_argument('csv_file', type=Path)
    parser.add_argument('--target', required=True, help='假设少一次收藏的作品代号')
    args = parser.parse_args()
    try:
        with args.csv_file.open(encoding='utf-8-sig', newline='') as src:
            table = csv.DictReader(src)
            if len(table.fieldnames or []) != len(FIELDS):
                raise ValueError('请按示例表头提供九列数据')
            before, after = compare(table, args.target)
    except (OSError, ValueError, csv.Error) as err:
        parser.error(str(err))
    print(f'每千次播放收藏数 | 假设 {args.target} 少一次收藏 | 同分并列')
    for key, (rate, place) in before.items():
        new, nxt = after[key]
        print(f'{key}  {float(rate):.2f}（第 {place}）→ {float(new):.2f}（第 {nxt}）')
    changed = before[args.target][1] != after[args.target][1]
    print('一次互动就改变名次，先找更多可比样本。' if changed else '此次名次未变，仍需更多独立样本。')


if __name__ == '__main__':
    main()
