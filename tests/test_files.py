import json

import pytest

from node.files import assemble_file, get_cid, make_manifest, split_chunks


@pytest.mark.parametrize(("data", "expected"), [
    (b"", []), (b"ab", [b"ab"]), (b"abcd", [b"ab", b"cd"]),
    (b"abcde", [b"ab", b"cd", b"e"]),
])
def test_chunks(data, expected):
    assert split_chunks(data, 2) == expected


def test_cid():
    assert get_cid(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_assemble():
    blocks = {get_cid(chunk): chunk for chunk in [b"aa", b"bb"]}
    ids = [get_cid(chunk) for chunk in [b"bb", b"aa", b"bb"]]
    manifest = make_manifest(ids)
    assert json.loads(manifest) == {"chunks": ids}
    assert assemble_file(manifest, blocks.__getitem__) == b"bbaabb"
    assert assemble_file(make_manifest([]), blocks.__getitem__) == b""
