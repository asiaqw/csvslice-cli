import unittest

import csvslice


class WhereErrorTests(unittest.TestCase):
    def test_missing_equals(self):
        with self.assertRaises(csvslice.CsvSliceError):
            csvslice.parse_where('status')

    def test_empty_column(self):
        with self.assertRaises(csvslice.CsvSliceError):
            csvslice.parse_where('=active')

    def test_empty_projection(self):
        with self.assertRaises(csvslice.CsvSliceError):
            csvslice.parse_columns('id,,name')

    def test_empty_value_is_allowed(self):
        self.assertEqual(csvslice.parse_where('status='), ('status', ''))


if __name__ == '__main__':
    unittest.main()
