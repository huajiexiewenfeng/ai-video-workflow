"""Compare saves per 1,000 plays in one pre-aligned cohort. No network access."""
import argparse
import csv
from pathlib import Path

GROUP = ('platform', 'account', 'distribution', 'cohort', 'age_hours')
FIELDS = (*GROUP, 'work', 'version', 'plays', 'saves')


def compare(rows, target=None):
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
    if not data or (target is not None and target not in data):
        raise ValueError('表格为空或找不到指定作品')
    return [(work, plays, saves, 1000 * saves / plays)
            for work, (plays, saves) in data.items() if target is None or work == target]


def main():
    parser = argparse.ArgumentParser(description='同组作品每千次播放收藏数。原始 CSV 保持只读。')
    parser.add_argument('csv_file', type=Path)
    parser.add_argument('--target', help='只展示该作品代号')
    args = parser.parse_args()
    try:
        with args.csv_file.open(encoding='utf-8-sig', newline='') as src:
            table = csv.DictReader(src)
            if len(table.fieldnames or []) != len(FIELDS):
                raise ValueError('请按示例表头提供九列数据')
            results = compare(table, args.target)
    except (OSError, ValueError, csv.Error) as err:
        parser.error(str(err))
    print("作品  播放  收藏  每千次播放收藏数")
    for work, plays, saves, rate in results:
        print(f"{work}  {plays}  {saves}  {rate:.2f}")


if __name__ == "__main__":
    main()
