"""The tests run as if it were 6 Jan 2027, 10:30 in India, the day the synthetic cases are written around."""
import os

os.environ["GHA_TEST_NOW"] = "2027-01-06T10:30"
