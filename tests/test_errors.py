"""LociError crosses a process boundary whole: T0's process pool lost a worker's error to "LociError.__init__()
missing 1 required positional argument", and with it what was wrong and where."""
from __future__ import annotations

import pickle

from loci.errors import LociError, join


def test_an_error_pickles_with_its_code_message_where_and_allowed():
    error = LociError("invalid_record", "a box is four finite numbers", where="things[0].box", allowed=['"box": [1, 2, 3, 4]'])
    again = pickle.loads(pickle.dumps(error))
    assert (again.code, again.message, again.where, again.allowed) == (error.code, error.message, error.where, error.allowed)
    assert str(again) == str(error)


def test_the_place_of_a_key_inside_a_field_is_the_field_dot_key_and_the_key_alone_at_the_top():
    assert join("seen[0].at", "x") == "seen[0].at.x" and join("", "files") == "files"
