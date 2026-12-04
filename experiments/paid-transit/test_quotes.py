"""Arithmetic experiment only: no Cashu, radio, or delivery claims."""
import unittest
from quotes import quote_chain


class QuotesTest(unittest.TestCase):
    def test_examples(self):
        for costs in ([2], [2, 3, 1], [1, 2, 3, 4, 5], [0, 0, 0]):
            for fee in (0, 7):
                with self.subTest(costs=costs, fee=fee):
                    rows = quote_chain(costs, fee)
                    self.assertEqual(len(rows), len(costs))
                    for i, row in enumerate(rows):
                        self.assertEqual(row, (sum(costs[i:]) + fee,
                                               costs[i], sum(costs[i+1:]) + fee))
                        self.assertEqual(row[0], row[1] + row[2])
                    self.assertEqual(rows[0][0], sum(r[1] for r in rows) + fee)
                    self.assertEqual(rows[-1][2], fee)

    def test_recursive_example(self):
        self.assertEqual(quote_chain([2, 3, 1]), [(6, 2, 4), (4, 3, 1), (1, 1, 0)])

    def test_invalid(self):
        for value in (-1, 1.5, True, '2', None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    quote_chain([value])
                with self.assertRaises(ValueError):
                    quote_chain([1], value)
        with self.assertRaises(ValueError):
            quote_chain([])

    def test_big_integer_and_input_unchanged(self):
        costs = [10**100, 2]
        original = costs.copy()
        self.assertEqual(quote_chain(costs)[0][0], 10**100 + 2)
        self.assertEqual(costs, original)


if __name__ == '__main__':
    unittest.main()
