import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import csvslice

SAMPLE = (
    'id,name,status,host,port\n'
    '1,web-01,active,10.0.0.5,22\n'
    '2,bastion,active,10.0.0.7,2222\n'
    '3,legacy,retired,10.0.0.9,22\n'
)


class ParseTests(unittest.TestCase):
    def test_where_splits_on_first_equals(self):
        self.assertEqual(csvslice.parse_where('note=a=b'), ('note', 'a=b'))

    def test_where_trims_column(self):
        self.assertEqual(csvslice.parse_where(' status=active'), ('status', 'active'))

    def test_where_rejects_missing_equals(self):
        with self.assertRaises(csvslice.CsvSliceError):
            csvslice.parse_where('status')

    def test_where_rejects_empty_column(self):
        with self.assertRaises(csvslice.CsvSliceError):
            csvslice.parse_where('=active')

    def test_columns_none(self):
        self.assertIsNone(csvslice.parse_columns(None))

    def test_columns_trims_names(self):
        self.assertEqual(csvslice.parse_columns(' id, name '), ['id', 'name'])

    def test_columns_rejects_empty_name(self):
        with self.assertRaises(csvslice.CsvSliceError):
            csvslice.parse_columns('id,,name')


class StreamTests(unittest.TestCase):
    def test_filters_and_projects(self):
        target = io.StringIO()
        written = csvslice.slice_stream(
            io.StringIO(SAMPLE),
            target,
            [('status', 'active')],
            ['id', 'name', 'port'],
        )
        self.assertEqual(written, 2)
        self.assertEqual(target.getvalue(), 'id,name,port\n1,web-01,22\n2,bastion,2222\n')

    def test_keeps_header_order_without_columns(self):
        target = io.StringIO()
        csvslice.slice_stream(io.StringIO(SAMPLE), target, [('status', 'retired')])
        self.assertEqual(target.getvalue(), 'id,name,status,host,port\n3,legacy,retired,10.0.0.9,22\n')

    def test_multiple_predicates_are_and(self):
        target = io.StringIO()
        written = csvslice.slice_stream(
            io.StringIO(SAMPLE),
            target,
            [('status', 'active'), ('port', '22')],
            ['id'],
        )
        self.assertEqual(written, 1)
        self.assertEqual(target.getvalue(), 'id\n1\n')

    def test_unknown_predicate_column(self):
        with self.assertRaises(csvslice.CsvSliceError):
            csvslice.slice_stream(io.StringIO(SAMPLE), io.StringIO(), [('owner', 'ops')])

    def test_unknown_projection_column(self):
        with self.assertRaises(csvslice.CsvSliceError):
            csvslice.slice_stream(io.StringIO(SAMPLE), io.StringIO(), [], ['id', 'owner'])

    def test_missing_header(self):
        with self.assertRaises(csvslice.CsvSliceError):
            csvslice.slice_stream(io.StringIO(''), io.StringIO())


class CliTests(unittest.TestCase):
    def test_main_writes_output_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'hosts.csv'
            source.write_text(SAMPLE, encoding='utf-8')
            output = Path(tmp) / 'active.csv'
            code = csvslice.main([
                str(source),
                '--where', 'status=active',
                '--columns', 'id,name',
                '--output', str(output),
            ])
            self.assertEqual(code, 0)
            self.assertEqual(output.read_text(encoding='utf-8'), 'id,name\n1,web-01\n2,bastion\n')

    def test_main_reports_bad_predicate(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = csvslice.main(['missing.csv', '--where', 'status'])
        self.assertEqual(code, 2)
        self.assertIn('predicate must contain', stderr.getvalue())

    def test_main_stdout(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'hosts.csv'
            source.write_text(SAMPLE, encoding='utf-8')
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = csvslice.main([str(source), '--where', 'status=retired', '--columns', 'id'])
            self.assertEqual(code, 0)
            self.assertEqual(stdout.getvalue(), 'id\n3\n')


if __name__ == '__main__':
    unittest.main()
