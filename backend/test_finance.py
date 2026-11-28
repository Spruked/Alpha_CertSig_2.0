import unittest
from backend.finance import quote
class FinanceTest(unittest.TestCase):
    def test_schedule(self):
        for n,fee in ((6,38800),(12,68800),(18,98800)):
            q=quote(1000000,250000,n)
            self.assertEqual(q["fee"],fee)
            self.assertEqual(q["balance"],750000+fee)
            self.assertEqual(q["payment"]*(n-1)+q["final_payment"],q["balance"])
            self.assertEqual(q["total"],1000000+fee)
    def test_cash(self):
        self.assertEqual(quote(1000000,1000000,18)["fee"],0)
    def test_invalid(self):
        for args in ((1000001,250000,6),(1000000,250000,24),(1000000,1000001,6),(True,1,6)):
            with self.assertRaises(ValueError): quote(*args)
if __name__=="__main__":unittest.main()
