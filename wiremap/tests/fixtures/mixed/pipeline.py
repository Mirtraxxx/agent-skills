from utils import normalize as clean
from absent import unavailable


def process(value):
    # normalize("fake")
    message = "normalize()"
    return clean(value)


def unknown():
    unavailable()
    duplicate()
