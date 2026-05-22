'''Filter and project CSV rows using equality predicates.'''
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Iterable, Sequence, TextIO


class CsvSliceError(ValueError):
    '''Raised when a query or CSV header cannot be used.'''


def parse_where(text: str) -> tuple[str, str]:
    '''Parse a single COLUMN=VALUE predicate.'''
    if '=' not in text:
        raise CsvSliceError('predicate must contain an equals sign: ' + repr(text))
    column, value = text.split('=', 1)
    column = column.strip()
    if not column:
        raise CsvSliceError('predicate column is empty')
    return column, value


def parse_columns(text: str | None) -> list[str] | None:
    '''Parse a comma-separated projection list.'''
    if text is None:
        return None
    parts = [part.strip() for part in text.split(',')]
    if not parts or any(not part for part in parts):
        raise CsvSliceError('column list contains an empty name')
    return parts


def _validate_columns(header: Sequence[str], columns: Iterable[str], kind: str) -> None:
    available = set(header)
    missing = [column for column in columns if column not in available]
    if missing:
        joined = ', '.join(missing)
        raise CsvSliceError(f'unknown {kind} column(s): {joined}')


def _read_header(reader: csv.DictReader) -> list[str]:
    if reader.fieldnames is None:
        raise CsvSliceError('CSV file has no header row')
    header = list(reader.fieldnames)
    if any(not name.strip() for name in header):
        raise CsvSliceError('CSV header contains an empty column')
    return header


def _selected_columns(header: Sequence[str], columns: list[str] | None) -> list[str]:
    if columns is None:
        return list(header)
    _validate_columns(header, columns, 'projection')
    return list(columns)


def _matches(row: dict[str, str], predicates: Sequence[tuple[str, str]]) -> bool:
    return all(row.get(column) == value for column, value in predicates)


def slice_stream(
    source: TextIO,
    target: TextIO,
    predicates: Sequence[tuple[str, str]] = (),
    columns: list[str] | None = None,
) -> int:
    '''Copy matching rows from source to target and return the row count.'''
    reader = csv.DictReader(source)
    header = _read_header(reader)
    _validate_columns(header, (column for column, _ in predicates), 'predicate')
    selected = _selected_columns(header, columns)
    writer = csv.writer(target, lineterminator='\n')
    writer.writerow(selected)
    written = 0
    for row in reader:
        if _matches(row, predicates):
            writer.writerow([row.get(column, '') for column in selected])
            written += 1
    return written


def slice_path(
    input_path: Path,
    output_path: Path | None,
    predicates: Sequence[tuple[str, str]] = (),
    columns: list[str] | None = None,
) -> int:
    '''Slice a CSV file, writing to stdout when output_path is None.'''
    try:
        with input_path.open('r', encoding='utf-8', newline='') as source:
            if output_path is None:
                return slice_stream(source, sys.stdout, predicates, columns)
            with output_path.open('w', encoding='utf-8', newline='') as target:
                return slice_stream(source, target, predicates, columns)
    except OSError as exc:
        raise CsvSliceError(str(exc)) from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='csvslice',
        description='Filter CSV rows by equality predicates and project columns.',
    )
    parser.add_argument('csv_file', type=Path, help='input CSV file')
    parser.add_argument(
        '--where',
        action='append',
        default=[],
        metavar='COLUMN=VALUE',
        help='equality predicate; repeat for AND semantics',
    )
    parser.add_argument(
        '--columns',
        metavar='LIST',
        help='comma-separated columns to keep, in output order',
    )
    parser.add_argument(
        '--output',
        type=Path,
        metavar='FILE',
        help='write sliced CSV to FILE instead of stdout',
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        predicates = [parse_where(item) for item in args.where]
        columns = parse_columns(args.columns)
        written = slice_path(args.csv_file, args.output, predicates, columns)
    except CsvSliceError as exc:
        print(f'csvslice: {exc}', file=sys.stderr)
        return 2
    if args.output is not None:
        print(f'wrote {written} row(s) to {args.output}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
